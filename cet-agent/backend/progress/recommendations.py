"""Small deterministic task catalogue. Plans can be rebuilt against current source records."""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlencode

from sqlalchemy import select

from backend.config import settings
from backend.db.models import (
    Book,
    GeneratedListeningPassage,
    ListeningPassage,
    Review,
    TimedExamSession,
    Word,
)
from backend.progress.evidence import fresh_material
from backend.progress.trail import NAMES, PATHS, digest, utc
from backend.progress.translation import MODES
from backend.vocab.ebbinghaus import study_date, study_start
from backend.vocab.service import today_due_lists

POLICY = "cet-2.1-r1"
TITLES = {
    "reading": "独立完成一篇新阅读",
    "listening": "盲听一段新材料",
    "dictation": "隔日默写同一个词",
    "coach": "先找证据，再选答案",
    "synonyms": "辨认一组同义改写",
    "writing": "独立写一篇新稿",
    "pronunciation": "换词跟读",
}
TRANSFER = {
    "coach": "reading",
    "synonyms": "reading",
    "reading": "reading",
    "listening": "listening",
    "typing": "dictation",
    "dictation": "dictation",
    "rewrite": "writing",
    "blocks": "writing",
    "upgrade": "writing",
    "writing": "writing",
    "pronunciation": "pronunciation",
}
CHECKS = {
    "reading": "下一个学习日，换一份未见阅读独立作答，核对定位和改写。",
    "listening": "下一个学习日，换一段新材料，不看原文再答题。",
    "dictation": "隔一个学习日，遮住提示，再默写同一个词。",
    "writing": "下次换题独立写初稿，再核对同类问题。",
    "pronunciation": "下次换词跟读，观察相同量表下的表现。",
}


def matches(fact, spec, *, verify=False):
    m = spec["module"]
    if fact["module"] != m:
        return False
    d = fact.get("data") or {}
    if spec.get("target") is not None and str(d.get("material_id", fact.get("material_id"))) != str(
        spec["target"]
    ):
        return False
    if spec.get("source") and fact.get("source") != spec["source"]:
        return False
    if m == "listening" and spec.get("intensive"):
        return fact.get("action") == "complete" and d.get("mode") == "intensive"
    if m in ("reading", "listening"):
        return (
            fact["kind"] == "first" and fact.get("scene") != "mock" and bool(fact.get("item_ids"))
        )
    if m in ("typing", "dictation"):
        return (
            fact.get("action") == "step"
            and d.get("step") == "recall"
            and "correct" in d
            and (not verify or (d.get("assisted") is False and d.get("skill") == "spelling"))
        )
    if m == "coach":
        return fact.get("action") == "complete" and d.get("step") != "timeout"
    if m == "translation":
        mode = spec.get("key","").removeprefix("translation-")
        return (fact.get("action") == "complete" and d.get("mode") in MODES
                and (mode not in MODES or mode == d["mode"]))
    if m == "writing":
        return fact["kind"] == "assessment" and fact.get("new_draft") is True
    if m in ("pronunciation", "assessment"):
        return fact["kind"] == "assessment"
    if m in ("speaking", "exam"):
        return not fact.get("action") and fact.get("participated", True)
    return fact.get("action") == "complete"


def resolve_runs(events, facts, now):
    """One completion per run. Deleting its source removes the derived result."""
    starts = [e for e in events if e["action"] == "launch"]
    done, checks = [], []
    stopped = {e["data"]["run"]: utc(e["at"]) for e in events if e["action"] == "stop"}
    used = set()
    ordered = sorted(facts, key=lambda f: utc(f["at"]))
    times = [utc(f["at"]) for f in ordered]
    days = [study_date(at) for at in times]
    reserved = {}
    for index, e in enumerate(starts):
        spec = e["data"]
        start = utc(e["at"])
        stop = min(
            start + timedelta(hours=6),
            utc(starts[index - 1]["at"]) if index else now,
            stopped.get(e["id"], now),
        )
        proof = next(
            (
                f
                for f in ordered[bisect_left(times, start) : bisect_right(times, stop)]
                if matches(f, spec, verify=spec["kind"] == "retest")
            ),
            None,
        )
        if proof is None:
            continue
        done.append((e, proof))
        module = spec["module"]
        target = TRANSFER.get(module)
        if spec.get("follow"):
            # A retest launched explicitly belongs to the selected practice, even
            # when other sessions targeted the same skill in the meantime.
            reserved[proof["id"]] = spec["follow"]
        if not target or spec["kind"] == "retest":
            continue
        day = study_date(utc(proof["at"])) + timedelta(days=1)
        eligible = {"module": target}
        if module in ("coach", "synonyms"):
            eligible["activity"] = "careful_reading"
        elif target in ("reading", "listening") and proof.get("activity"):
            eligible["activity"] = proof["activity"]
        if target == "dictation":
            word_id = proof.get("data", {}).get("material_id")
            if not str(word_id).isdecimal():
                continue
            eligible["target"] = word_id
        if (
            target in ("reading", "listening")
            and proof["module"] == target
            and proof.get("source") in ("ai", "exam")
        ):
            eligible["source"] = proof.get("source")
        after = next(
            (
                f
                for f in ordered[
                    bisect_left(days, day) : bisect_right(days, day + timedelta(days=14))
                ]
                if f["id"] not in used
                and reserved.get(f["id"], e["id"]) == e["id"]
                and matches(f, eligible, verify=True)
                and not set(f.get("item_ids", [])).intersection(proof.get("item_ids", []))
                and not (target == "pronunciation" and f.get("word_key") == proof.get("word_key"))
                and not (target == "writing" and f.get("topic_key") == proof.get("topic_key"))
                and (not eligible.get("activity") or eligible["activity"] == f.get("activity"))
            ),
            None,
        )
        status = (
            "verified"
            if after
            else (
                "expired"
                if study_date(now) > day + timedelta(days=14)
                else "due"
                if study_date(now) >= day
                else "waiting"
            )
        )
        result = None
        if after:
            used.add(after["id"])
            result = after["detail"] + "。仅代表本次复测，仍需后续验证。"
        checks.append(
            {
                "id": e["id"],
                "title": TITLES[target],
                "module": target,
                "due_on": day.isoformat(),
                "detail": CHECKS[target],
                "status": status,
                "result": result,
                "proof": proof,
                "after": after,
                "match": eligible,
            }
        )
    return done, checks


def public_check(check):
    return {k: v for k, v in check.items() if k not in ("proof", "after", "match")}


def _available_words(level):
    return (
        select(Word)
        .join(Book)
        .outerjoin(Review, (Review.word_id == Word.id) & (Review.user_id == 1))
        .where(Book.code == level, (Review.id.is_(None)) | (Review.flag < 2))
    )


async def due_review(session, level, verified):
    today = await today_due_lists(session, level, 1, new_list_quota=0)
    groups = [g["list_no"] for g in today["lists"] if g["hit_reason"] == "review"]
    if not groups:
        return 0, None
    rows = await session.scalars(
        _available_words(level)
        .where(Word.list_no.in_(groups))
        .order_by(Review.rate.desc(), Word.id)
    )
    words = [w for w in rows if w.en.lower() not in verified]
    return len(words), words[0] if words else None


def _word_path(word, module):
    params = {"list": word.list_no, "word": word.en}
    params.update({"mode": "zh_to_en_full"} if module == "dictation" else {"review": "1"})
    return "/" + module + "?" + urlencode(params)


async def catalogue(
    session,
    *,
    owner_id,
    level,
    prefs,
    minutes,
    audio,
    mic,
    now,
    days,
    facts,
    events,
    metrics,
    groups,
    memories,
    due,
    completed,
    checks,
    warnings,
    unavailable,
    verified,
):
    context = f"{days}-{minutes}-{int(audio)}-{int(mic)}"
    use = prefs["personalized"]
    focus = prefs["focus"] if use else []
    today = study_date(now)
    recent = [f for f in facts if utc(f["at"]) >= study_start(now, 7)] if use else []
    finished = {r["data"]["key"] for r, p in completed if study_date(utc(p["at"])) == today}
    hidden = {
        r["data"]["key"]
        for r in events
        if r["action"] in ("skip", "dislike", "not_now")
        and (
            now - utc(r["at"]) < timedelta(days=14)
            if r["action"] == "dislike"
            else study_date(utc(r["at"])) == today
        )
    }
    if not settings.text_model("speaking").api_key or not settings.effective_asr_api_key:
        unavailable.add("speaking")
    if not settings.effective_writing_api_key:
        unavailable.update(("writing", "upgrade"))
    offers = []

    def add(
        key,
        mod,
        skill,
        title,
        desc,
        why,
        cost,
        priority,
        kind="train",
        path=None,
        refs=(),
        target=None,
        source=None,
        intensive=False,
        follow=None,
    ):
        if cost > minutes or key in hidden or key in finished or mod in unavailable:
            return
        if not audio and mod in ("listening", "shadowing", "pronunciation", "speaking", "exam"):
            return
        if not mic and mod in ("pronunciation", "speaking", "shadowing"):
            return
        route = path or PATHS[mod]
        weight = priority
        if skill in focus or mod in focus:
            weight -= 12
            why += " 这是你选择的重点。"
        if use and prefs["exam_date"] and prefs["target_level"] == level:
            left = (date.fromisoformat(prefs["exam_date"]) - today).days
            if 0 <= left <= 14 and (mod in ("exam", "coach") or kind in ("review", "retest")):
                weight -= 3
                why += f" 距设定的考试还有 {left} 天。"
        if any(
            f["module"] == mod
            and study_date(utc(f["at"])) == today
            and f.get("action", "complete") == "complete"
            for f in recent
        ):
            weight += 3
        change = TRANSFER.get(mod)
        check = CHECKS.get(change, "完成后回看本次记录，确认下一步需要练什么。")
        if kind == "retest":
            check = "单独记录这次表现，不把一次正确当成稳定掌握。"
        if not prefs["tracking"]:
            check = "补充轨迹已暂停。本次可自行练习，不会建立推荐任务或复测安排。"
        signature = digest(
            POLICY, owner_id, level, today.isoformat(), context, key, route, target, source
        )
        offers.append(
            {
                "id": context + "." + signature,
                "module": mod,
                "title": title,
                "detail": desc,
                "reason": why,
                "minutes": cost,
                "skill": skill,
                "path": route,
                "check": check,
                "kind": kind,
                "evidence_ids": list(refs)[:8],
                "key": key,
                "rank": weight,
                "target": target,
                "source": source,
                "intensive": intensive,
                "follow": follow,
            }
        )

    async def has_audio(source, material):
        if source not in ("exam", "ai") or not str(material).isdecimal() or len(str(material)) > 15:
            return False
        model = ListeningPassage if source == "exam" else GeneratedListeningPassage
        query = select(model.audio_path).where(model.level == level, model.id == int(material))
        if source == "ai":
            query = query.where(model.pool_hidden.is_(False))
        filename = await session.scalar(query)
        return bool(filename and Path(filename).is_file())

    # A checkpoint is only useful if it is still the latest state for that material.
    if use and audio:
        closed = set()
        for f in recent:
            if f["module"] != "listening" or not f.get("action"):
                continue
            d = f["data"]
            k = (d.get("source"), d.get("material_id"))
            if k in closed or f["action"] not in ("complete", "dismiss", "checkpoint"):
                continue
            closed.add(k)
            if (
                f["action"] == "checkpoint"
                and "index" in d
                and "?source=" in f["path"]
                and d["index"] < d.get("total", 10_000_000)
                and await has_audio(*k)
            ):
                add(
                    "continue-audio",
                    "listening",
                    "listening",
                    "接着听上次的材料",
                    f"从第 {d['index'] + 1} 句继续，完成剩下的精听。",
                    "上次听到这里，已保留断点。暂停不影响能力评价。",
                    5,
                    5,
                    "resume",
                    f["path"],
                    [f["id"]],
                    target=k[1],
                    source=k[0],
                    intensive=True,
                )
                break
    fresh = {}

    async def unseen(mod, activity=None, source=None):
        key = (mod, activity, source)
        if key not in fresh:
            fresh[key] = await fresh_material(
                session, level, mod, activity, owner_id=owner_id, source=source
            )
        return fresh[key]

    async def word_by_id(word_id):
        if not str(word_id).isdecimal() or len(str(word_id)) > 15:
            return None
        word = await session.scalar(_available_words(level).where(Word.id == int(word_id)))
        return word if word and word.en.lower() not in verified else None

    if use:
        for f in checks:
            if f["status"] != "due":
                continue
            mod = f["module"]
            target = None
            source = None
            path = PATHS.get(mod)
            cost = 5
            if mod in ("reading", "listening"):
                kind = f["match"].get("activity")
                obj = await unseen(mod, kind, f["match"].get("source"))
                if not obj["material_id"] or (
                    f["match"].get("source") and f["match"]["source"] != obj["source"]
                ):
                    warnings.append("到期复测暂缺同条件新材料，已保留待复测项。")
                    continue
                target, source = obj["material_id"], obj["source"]
                path = (
                    f"/reading?exercise={target}"
                    if mod == "reading"
                    else f"/listening?source={source}&passage={target}"
                )
                cost = 10 if mod == "reading" else 6
            elif mod == "dictation":
                word = await word_by_id(f["match"]["target"])
                if word is None:
                    continue
                target = word.id
                path = _word_path(word, mod)
            elif mod == "writing":
                cost = 30
            add(
                "retest-" + f["id"],
                mod,
                mod,
                f["title"],
                f["detail"],
                "上次针对性练习已完成，现在可以检验效果。",
                cost,
                12,
                "retest",
                path,
                [f["proof"]["id"]],
                target=target,
                source=source,
                follow=f["id"],
            )
    count, word = due
    if word:
        add(
            "due-words",
            "typing",
            "vocab",
            "回忆今天到期的词",
            f"从第 {word.list_no} 组开始，先遮住提示回忆一个到期词。",
            f"复习排期中有 {count} 个词到期。分段完成，避免挤占其他训练。",
            5,
            19,
            "review",
            _word_path(word, "typing"),
            target=word.id,
        )
    coach_cases = [0] if level == "cet4" else [1, 4, 5, 2, 3]
    stars = [25, 26] if level == "cet4" else list(range(12))

    def next_id(mod, ids):
        used = {str(f.get("data", {}).get("material_id")) for f in recent if f["module"] == mod}
        return next((i for i in ids if str(i) not in used), ids[0])

    case = next_id("coach", coach_cases)
    star = next_id("synonyms", stars)

    def coach(priority, why, refs=()):
        add(
            "coach",
            "coach",
            "reading",
            "先找证据，再选答案",
            "做一道真题，依次标出关键词、同义改写和原文证据。",
            why,
            5,
            priority,
            "train" if refs else "baseline",
            f"/coach?case={case}&mode=guide",
            refs,
            target=case,
        )

    def synonyms(priority, why, refs=()):
        add(
            "pairs",
            "synonyms",
            "reading",
            "辨认一组同义替换",
            "先独立选择对应改写，再对照原句，完成这组小测。",
            why,
            5,
            priority,
            "train" if refs else "explore",
            f"/synonyms?star={star}&quiz=1",
            refs,
            target=star,
        )

    fresh_read = await unseen("reading") if minutes >= 10 else None
    fresh_audio = await unseen("listening") if audio else None
    for memory in memories if use else []:
        sig = memory["signal"]
        refs = memory["evidence_ids"]
        why = f"近 30 个学习日的 {memory['count']} 份记录提示，{memory['text']}。"
        priority = 29 if memory["count"] >= 2 else 43
        if sig == "pair":
            synonyms(priority, why, refs)
        elif sig in ("evidence_helped", "locate", "retry_helped", "unresolved"):
            coach(priority, why, refs)
        elif sig in ("language", "task"):
            mod = "rewrite" if sig == "language" else "blocks"
            add(
                mod,
                mod,
                "writing",
                "改写一个句子" if mod == "rewrite" else "练习作文结构",
                "做一次句子升级，检查语法。" if mod == "rewrite" else "用积木拼出一篇完整范文。",
                why,
                8,
                priority,
                refs=refs,
            )
        elif sig in ("vocabulary", "reported_vocabulary", "comprehension"):
            add(
                "phrase",
                "phrases",
                "vocab",
                "用句子记住搭配",
                "完成一次短语练习，再回看错题中的搭配。",
                why,
                5,
                priority,
                refs=refs,
            )
        elif sig in ("replay_helped", "audio_text_gap"):
            f = next((x for x in facts if x["id"] in refs and x.get("material_id")), None)
            if f and audio and await has_audio(f.get("source"), f["material_id"]):
                path = "/listening?" + urlencode(
                    {"source": f["source"], "passage": f["material_id"], "index": 0}
                )
                add(
                    "intensive",
                    "listening",
                    "listening",
                    "对照文字逐句精听",
                    "回到这段材料，从第一句听到结尾，再关闭原文复述。",
                    why,
                    8,
                    priority,
                    path=path,
                    refs=refs,
                    target=f["material_id"],
                    source=f["source"],
                    intensive=True,
                )
        elif sig == "spelling":
            f = next((f for f in facts if f["id"] in refs), None)
            w = (
                await word_by_id(f["data"]["material_id"])
                if f and f["data"].get("material_id")
                else None
            )
            if w:
                add(
                    "dictation",
                    "dictation",
                    "vocab",
                    "遮住提示，默写错词",
                    "先做上次拼写遇到困难的那个词。",
                    why,
                    5,
                    priority,
                    path=_word_path(w, "dictation"),
                    refs=refs,
                    target=w.id,
                )
    weak = (
        {
            m["module"]
            for m in metrics
            if m["status"] == "observed" and m["rate"] is not None and m["rate"] < 0.60
        }
        if use
        else set()
    )

    def weak_refs(module, tag=None):
        metric = next(
            (
                m
                for m in metrics
                if m["module"] == module
                and m["status"] == "observed"
                and m["rate"] is not None
                and m["rate"] < 0.6
                and (not tag or m["id"].endswith(tag))
            ),
            None,
        )
        return [f["id"] for f in groups[metric["id"]] if f["kind"] == "first"][:8] if metric else []

    if "reading" in weak:
        if any(
            x["id"].endswith(":tag-paraphrase") and x["status"] == "observed" and x["rate"] < 0.6
            for x in metrics
        ):
            synonyms(
                33,
                "近期同义改写题在当前来源下首答低于六成。试一次替换关系练习。",
                weak_refs("reading", ":tag-paraphrase"),
            )
        else:
            coach(
                34, "阅读存在样本较充分且首答低于六成的分项。先分步找出卡点。", weak_refs("reading")
            )
    if fresh_read and fresh_read["material_id"]:
        add(
            "read-new",
            "reading",
            "reading",
            "独立完成一份阅读",
            "先不查提示，完成新材料后再看解析。",
            "补充同级新题的首答证据，避免用重做成绩判断能力。",
            10,
            52,
            "baseline",
            f"/reading?exercise={fresh_read['material_id']}",
            target=fresh_read["material_id"],
            source=fresh_read["source"],
        )
    if fresh_audio and fresh_audio["material_id"]:
        add(
            "audio-new",
            "listening",
            "listening",
            "盲听一段新材料",
            "先不看原文，作答后再逐句核对。",
            "部分听力首答低于六成，换一段新材料验证。"
            if "listening" in weak
            else "用未看原文的新题观察听力表现。",
            5,
            35 if "listening" in weak else 53,
            "baseline",
            f"/listening?source={fresh_audio['source']}&passage={fresh_audio['material_id']}",
            refs=weak_refs("listening") if "listening" in weak else (),
            target=fresh_audio["material_id"],
            source=fresh_audio["source"],
        )
    coach(56, "一次分步练习能区分读题、原文定位和同义表达。")
    synonyms(66, "用一道短测了解同义改写，适合碎片时间。")
    if minutes >= 10 and not any(f["module"] == "assessment" for f in recent):
        add(
            "word-check",
            "assessment",
            "vocab",
            "做一次词义快测",
            "完成一轮词义辨认，估计当前词库范围。",
            "词书浏览量无法说明词义掌握，先用短测取得依据。",
            10,
            55,
            "baseline",
        )
    add(
        "phrase",
        "phrases",
        "vocab",
        "在句子里练一个搭配",
        "完成一条短语练习，检查词序和搭配。",
        "练习熟悉单词在句子中的用法。",
        5,
        63,
        "explore",
    )
    add(
        "cloze",
        "cloze",
        "vocab",
        "用上下文补全句子",
        "独立填空后核对词形与词义。",
        "用不同语境检验词汇运用。",
        5,
        68,
        "explore",
    )
    add(
        "rewrite",
        "rewrite",
        "writing",
        "升级一个英语句子",
        "写出自己的表达，再核对改写建议。",
        "短时练习也能检查句式和语法。",
        5,
        59,
        "explore",
    )
    add(
        "blocks",
        "blocks",
        "writing",
        "练一次作文结构",
        "用积木搭建开头、论点和结尾。",
        "先理清提纲，再独立写作。",
        10,
        65,
        "explore",
    )
    add(
        "upgrade",
        "upgrade",
        "writing",
        "精炼一段语料",
        "提交一段自己的英文，比较不同改写。",
        "结合自己的表达练习选词。",
        10,
        66,
        "explore",
    )
    profile = (
        next((m.get("translation") for m in metrics if m["id"] == "translation"), None)
        if use
        else None
    )
    if profile and profile["focus"] in ("误译", "用词") and not profile.get("tree", {}).get("finished"):
        add(
            "translation-tree", "translation", "translation", "全文思维树 · 换一种说法",
            "先用熟词写出原意，再对照普通和精准表达，逐句确认全文。",
            "不同专题的独立首答反复出现" + profile["focus"] + "问题，可尝试分档表达。",
            10, 27, "train", "/translation?train=tree",
            refs=[f["id"] for f in groups["translation"]
                  if f.get("independent") and profile["focus"] in f["data"].get("grade", {}).get("issues", [])],
        )
    elif profile and profile["focus"]:
        mode = profile["mode"]
        issue = profile["focus"]
        refs = [
            f["id"]
            for f in groups["translation"]
            if f.get("independent") and issue in f["data"].get("grade", {}).get("issues", [])
        ]
        add(
            "translation-" + mode,
            "translation",
            "translation",
            MODES[mode] + " · 核对" + issue,
            profile["advice"],
            f"至少两份不同专题的独立首答中，AI 提示可能存在{issue}问题。换题验证一次。",
            5 if mode == "term" else 10,
            27,
            "train",
            "/translation?train=" + mode,
            refs=refs,
        )
    elif profile and profile.get("tree", {}).get("finished") and not profile["groups"]:
        add(
            "translation-passage", "translation", "translation",
            "换篇独立翻译", "先独立提交新段落，再对照思维树里的表达策略。",
            "已经练过思维树，换一篇未看过提示的段落检验迁移效果。",
            15, 29, "train", "/translation?train=passage",
        )
    elif profile and profile["submitted"] and not profile["groups"] and minutes >= 30:
        add(
            "translation-passage",
            "translation",
            "translation",
            "独立翻译一篇新段落",
            "先独立交卷，再按需请求 AI 批改。",
            "已有翻译练习，尚缺独立段落批改样本。",
            30,
            44,
            "baseline",
            "/translation?train=passage",
        )
    else:
        add(
            "translation",
            "translation",
            "translation",
            "完成一组汉译英训练",
            "从热词或逐句训练开始，先独立翻译，再对照译文。",
            "检查译文是否保留原意，重译一处不够准确的表达。",
            10,
            60,
            "explore",
        )
    add(
        "essay",
        "writing",
        "writing",
        "换一个题目写初稿",
        "填入新题目，提交未评审过的英文初稿，核对原文建议。",
        "从完整表达观察内容、组织和语言。",
        30,
        57,
        "baseline",
    )
    if mic and audio:
        add(
            "shadow",
            "shadowing",
            "speaking",
            "跟读一段影视对白",
            "选择一段对白，听完录下自己的跟读。",
            "对照原声检查停顿和重音。录音仅记参与。",
            5,
            62,
            "explore",
        )
        add(
            "speak",
            "speaking",
            "speaking",
            "做一轮话题练习",
            "选择话题并开口，结束后点结束练习。",
            "用短对话练习组织表达。轮数只作参与记录。",
            10,
            60,
            "explore",
            "/speaking?mode=practice",
        )
        scores = [f for f in recent if f["module"] == "pronunciation" and f["kind"] == "assessment"]
        retry = len({f["word_key"] for f in scores if f["score"] < 75}) >= 2
        add(
            "word-voice",
            "pronunciation",
            "pronunciation",
            "跟读一个单词",
            "听示范后录音，查看自己的发音反馈。",
            "最近有多次单词跟读评分低于 75，换词练习。"
            if retry
            else "补充发音表现，和口语对话轮数分开观察。",
            5,
            32 if retry else 61,
            "train" if retry else "explore",
            "/pronunciation?tab=words",
            [f["id"] for f in scores],
        )
    if (
        audio
        and minutes >= 125
        and await session.scalar(
            select(TimedExamSession.id)
            .where(
                TimedExamSession.level == level,
                TimedExamSession.status.in_(["ready", "running"]),
                TimedExamSession.user_id == 1,
            )
            .limit(1)
        )
    ):
        add(
            "mock",
            "exam",
            "exam",
            "限时完成一套模考",
            "一次完成全卷，检查各部分的时间安排。",
            "有可用整卷，当前时间预算允许完整模拟。",
            125,
            47,
            "train",
        )
    if use and any(f["module"] == "games" for f in recent):
        add(
            "game",
            "games",
            "vocab",
            "用一关故事复习词汇",
            "完成一关阅读练习，核对用词。",
            "你近期练过故事游戏，可以换一种方式复习。通关只记活动。",
            5,
            54,
            "explore",
            "/games/inn",
            target="inn",
        )
    # Avoid serving all three slots from one module. Reserve at least one alternative skill.
    selected = []
    for task in sorted(offers, key=lambda t: t["rank"]):
        if any(s["module"] == task["module"] for s in selected):
            continue
        selected.append(task)
    if len(selected) > 2 and selected[0]["skill"] == selected[1]["skill"]:
        other = next((t for t in selected[2:] if t["skill"] != selected[0]["skill"]), None)
        if other:
            selected.remove(other)
            selected.insert(1, other)
    return selected


def public_task(task):
    return {
        k: task[k]
        for k in (
            "id",
            "module",
            "title",
            "detail",
            "reason",
            "minutes",
            "skill",
            "path",
            "check",
            "kind",
            "evidence_ids",
            "evidence",
        )
    }


def daily_plan(tasks, minutes):
    lines = []
    for task in tasks:
        if task["minutes"] > minutes:
            continue
        lines.append(f"{task['minutes']} 分钟 · {NAMES[task['module']]}　{task['title']}")
        minutes -= task["minutes"]
        if len(lines) == 3:
            break
    if minutes >= 3 and lines:
        lines.append("按剩余时间复盘一道错题，写下下一次要检查的步骤。")
    return lines or ["没有符合当前条件的任务。可以调整时间或选择自由练习。"]
