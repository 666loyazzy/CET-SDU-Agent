from __future__ import annotations

import asyncio
import html
import json
import re
import sqlite3
import time
import unicodedata
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import parse_qs, unquote, urlencode, urlsplit
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from backend.api.pronunciation import owner
from backend.config import settings

router = APIRouter(prefix="/skills", tags=["skills"])
Category = Literal["阅读", "写作", "听力", "口语", "词汇", "翻译", "综合"]
SkillId = Annotated[str, Field(strict=True, pattern=r"^[a-zA-Z0-9_-]{1,64}$")]
TIMEOUT = 120
BUILTINS = (
    (
        "style-socratic", "苏格拉底追问", "综合",
        "通过短问题引导自己寻找依据，再用反例检验判断。",
        [
            "先请我说出当前判断和一条依据。一次只问一个问题，留出作答机会。",
            "顺着我的回答，追问最关键的词、条件或推理环节，卡住时给一个最小提示。",
            "请我比较一个容易混淆的例子，解释原判断是否仍成立。",
            "最后依据题目给出明确反馈，让我用自己的话总结可复用的判断方法。",
        ],
    ),
    (
        "style-exam", "考场速讲", "综合",
        "保留结论、关键依据和最容易踩的陷阱，适合限时复盘。",
        [
            "先用一句话点出当前要解决的问题，已完成的题目直接说明核对结果。",
            "只选一条能决定结论的原文、语法或语音证据，说明它怎样支持判断。",
            "指出最有迷惑性的一处差异，给出一个下一题能马上使用的检查动作。",
        ],
    ),
    (
        "style-guided", "逐步精讲", "综合",
        "把推理拆成小步，逐个解释依据，再迁移到相近的练习。",
        [
            "先确认目标和已知条件，用简明中文解释必需的英文术语。",
            "把关键推理按顺序拆开，每步说清使用的证据和得到的结论。",
            "在最难的一步给一个对比例子，请我解释两者差异，再针对回答纠偏。",
            "最后把各步串起来复盘，请我在一个相近情境中独立试一次。",
        ],
    ),
    (
        "reading-evidence", "仔细阅读 · 证据与语气", "阅读",
        "用题干缩小范围，比较原文和选项的语气强度。",
        [
            "先隐藏选项，让我圈出题干里的对象、时间和问题类型。",
            "请我找出原文定位句，连同前后一句标出转折、否定和条件。",
            "请我用一句话复述证据，再逐项对照对象、因果方向和可能性。",
            "让我指出干扰项多承诺了什么，例如把 may 换成 always，最后核对答案。",
        ],
    ),
    (
        "reading-match", "段落匹配 · 双线索定位", "阅读",
        "先排除反复出现的主题词，靠两条独立线索确认段落。",
        [
            "请我浏览标题和全部题干，划去各题重复的主题词。",
            "每题保留一个独特对象和一个动作、时间或比较关系，先做区分度高的题。",
            "按段寻找同义表达，要求我同时给出对象和关系的证据，只有一处相似时先保留候选。",
            "回看未匹配的题，检查否定、年代和主客体，允许同一段对应多题。",
        ],
    ),
    (
        "writing-argument", "议论文 · 把理由写成论证", "写作",
        "从一条可检验的主张出发，通过具体情境补足推理。",
        [
            "读题后让我写出任务对象、立场和一条理由，检查是否回应题目。",
            "追问这条理由为什么会产生所说的结果，让我补出中间环节。",
            "请我给出一个有行动和结果的校园情境，用它验证理由，避免编造统计数据。",
            "让我写成英文段落，逐句标出主张、解释、例证和回扣，最后只改最薄弱的一句。",
        ],
    ),
    (
        "listening-turn", "听力 · 追踪立场变化", "听力",
        "用说话人、转折和最终决定还原对话。",
        [
            "先让我从选项预测人物关系和分歧点，暂时隐藏听力原文。",
            "第一遍只记录每个人的初始意见，用箭头记下转折后的决定。",
            "请我依据最后一次明确表态选答案，并指出哪个干扰项只复述了先前计划。",
            "第二遍只重听意见变化处，再对照原文补出漏听的否定、弱读或替换词。",
        ],
    ),
    (
        "speaking-focus", "口语 · 意群与重音复述", "口语",
        "按意思组织停顿，用不同重音练习表达重点。",
        [
            "让我用斜线标记一句话的意群，每组只选一个最重要的信息词。",
            "请我慢读一次，把重音放在信息词上，连读其余短词。",
            "改变一个关键信息，让我重新分配重音，并解释听者会注意到什么变化。",
            "请我合上文本复述，再对照录音或自评记录一次最值得调整的停顿。",
        ],
    ),
    (
        "vocab-recall", "词汇 · 搭配提取与延迟回忆", "词汇",
        "把孤立的单词转换为可以主动调用的搭配。",
        [
            "给出原句并隐藏目标词，让我根据句法位置猜词性和大意。",
            "揭示单词，请我摘出上下文中与它搭配的动词、名词或介词。",
            "请我在新的校园情境中使用整个搭配，纠正一次搭配或语域错误。",
            "隔两道题后只给中文情境，让我回忆英文搭配，错词再用一次新语境。",
        ],
    ),
    (
        "translation-core", "段落翻译 · 主干先行", "翻译",
        "先确定谁做了什么，再安排时间、地点和补充信息。",
        [
            "请我把中文长句分成事实单元，圈出每个单元的主语、动作和对象。",
            "先译出英文主干，核对时态、单复数和语态，再补入时间与地点。",
            "判断相邻事实是因果、并列还是补充，选择连接词或分句处理。",
            "按原文顺序核对数字、专名和逻辑，再回译检查有无遗漏或夸大。",
        ],
    ),
)

_UNSAFE = re.compile(
    r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2066-\u2069\ud800-\udfff]"
    r"|<\s*[/!?a-z]|(?:javascript|vbscript|data|file|blob|shell|about)\s*:"
    r"|\bon[a-z]{3,}\s*=|\]\s*\(|\{\{|\x60{3}", re.I
)
_VIDEO = r"[Bb][Vv][a-zA-Z0-9]{10}"


def plain(value: str, *, multiline: bool = False) -> str:
    check = unicodedata.normalize("NFKC", html.unescape(unquote(value)))
    if _UNSAFE.search(check) or (not multiline and re.search(r"[\r\n\t]", check)):
        raise ValueError("请填写纯文本，不要包含脚本、标签或控制字符。")
    return value


def video(value: str) -> str:
    if re.fullmatch(_VIDEO, value):
        return "BV" + value[2:]
    if re.fullmatch(_VIDEO + r"\?p=[1-9][0-9]{0,3}", value):
        value = "https://www.bilibili.com/video/" + value
    if value.startswith(("www.bilibili.com/", "m.bilibili.com/", "bilibili.com/", "b23.tv/")):
        value = "https://" + value
    error = ValueError("请输入 BV 号或哔哩哔哩视频地址。")
    if not re.fullmatch(r"https?://[^\s\\]+", value):
        raise error
    parts = urlsplit(value)
    if parts.netloc == "b23.tv" and re.fullmatch(r"/[a-zA-Z0-9_-]{1,48}/?", parts.path):
        base = "https://b23.tv" + parts.path
    elif (parts.netloc in {"bilibili.com", "www.bilibili.com", "m.bilibili.com"}
          and re.fullmatch(r"/video/" + _VIDEO + "/?", parts.path)):
        base = "https://www.bilibili.com/video/BV" + parts.path[9:]
    else:
        raise error
    query = parse_qs(parts.query, keep_blank_values=True, max_num_fields=64)
    keep = {}
    for key, pattern in (("p", "[1-9][0-9]{0,3}"), ("t", "[0-9]{1,7}")):
        if key in query:
            if len(query[key]) != 1 or not re.fullmatch(pattern, query[key][0]):
                raise error
            keep[key] = query[key][0]
    return base + ("?" + urlencode(keep) if keep else "")


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class Extraction(Payload):
    url: str = Field(default="", max_length=2048)
    notes: str = Field(default="", max_length=30000)
    category: Category = "综合"
    title: str = Field(default="", max_length=60)

    @model_validator(mode="after")
    def check_input(self):
        if not self.url and not self.notes:
            raise ValueError("请提供视频或笔记。")
        if self.url:
            self.url = video(self.url)
        plain(self.notes, multiline=True)
        plain(self.title)
        return self


Phrase = Annotated[str, Field(min_length=1, max_length=600)]
Triple = Annotated[list[Phrase], Field(min_length=3, max_length=3)]


class Drill(Payload):
    prompt: Phrase
    options: Triple
    answer: int = Field(ge=0, le=2)
    hints: list[Annotated[str, Field(max_length=400)]] = Field(min_length=3, max_length=3)
    why: Phrase
    audio: Phrase | None = None

    @model_validator(mode="after")
    def validate_options(self):
        if len(set(self.options)) != 3 or [i for i, v in enumerate(self.hints) if not v] != [self.answer]:
            raise ValueError("请提供三个不同的选项，并为两个错项分别填写提示。")
        return self


class Workshop(Payload):
    fit: Phrase
    limit: Phrase
    example: Phrase
    moves: Triple
    tasks: list[Drill] = Field(min_length=3, max_length=3)

    @model_validator(mode="after")
    def validate_lesson(self):
        if len({task.prompt for task in self.tasks}) != 3:
            raise ValueError("三轮练习需要不同的题目。")
        fields = [self.fit, self.limit, self.example, *self.moves]
        for task in self.tasks:
            fields.extend([task.prompt, task.why, task.audio or "", *task.options, *task.hints])
        if any("://" in plain(text, multiline=True) for text in fields):
            raise ValueError("链接请填写在来源栏。")
        return self


class Method(Payload):
    title: str = Field(min_length=1, max_length=96)
    category: Category
    summary: str = Field(min_length=1, max_length=600)
    steps: list[Annotated[str, Field(min_length=1, max_length=400)]] = Field(
        min_length=1, max_length=16
    )
    source: str = Field(default="", max_length=512)
    author: str = Field(default="", max_length=48)
    workshop: Workshop | None = None
    version: str = Field(default="1.0.0", pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._+-]{0,31}$")

    @field_validator("source")
    @classmethod
    def clean_source(cls, value):
        if "://" in value:
            return video(value)
        if value.startswith(("//", "\\")) or re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", value):
            raise ValueError("来源地址无效。")
        return plain(value)

    @model_validator(mode="after")
    def check_text(self):
        for text in [self.title, self.summary, self.author, *self.steps]:
            if "://" in plain(text):
                raise ValueError("链接请填写在来源栏。")
        return self


class Activation(Payload):
    skill_id: SkillId | None


class Installation(Payload):
    installed: bool


class Publication(Payload):
    public: bool = Field(description="设为 true 表示已确认原创或获授权，并同意按 CC BY 4.0 发布。")
    author: str = Field(max_length=48)

    @model_validator(mode="after")
    def check_consent(self):
        if self.public and not self.author:
            raise ValueError("公开发布需要填写署名。")
        if "://" in plain(self.author):
            raise ValueError("请使用纯文本署名。")
        return self


COURSES = {
    item["id"]: item
    for item in json.loads((Path(__file__).resolve().parents[1] / "bilibili_methods.json").read_text("utf-8"))
}
BUILTIN_ROWS = tuple(
    (key, Method(
        title=title, category=category, summary=summary, steps=steps,
        source="内置教学方法", author="CET-Agent",
    ).model_dump_json(exclude_none=True))
    for key, title, category, summary, steps in BUILTINS
) + tuple(
    (key, Method.model_validate({field: row[field] for field in Method.model_fields if field in row}).model_dump_json(exclude_none=True))
    for key, row in COURSES.items()
)


def identity(response: Response, user: str = Depends(owner)):
    response.headers["Cache-Control"] = "private, no-store"
    return user


User = Annotated[str, Depends(identity)]


@contextmanager
def database():
    folder = settings.data_dir / "skills"
    folder.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(folder / "market.sqlite3", timeout=5)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript("""
            CREATE TABLE IF NOT EXISTS skills (
                id TEXT PRIMARY KEY, owner TEXT NOT NULL, visibility TEXT NOT NULL,
                body TEXT NOT NULL, created REAL NOT NULL, published REAL
            );
            CREATE TABLE IF NOT EXISTS installations (
                skill_id TEXT REFERENCES skills(id) ON DELETE CASCADE, owner TEXT NOT NULL,
                PRIMARY KEY(skill_id, owner)
            );
            CREATE TABLE IF NOT EXISTS active_skills (
                owner TEXT PRIMARY KEY NOT NULL, skill_id TEXT NOT NULL,
                FOREIGN KEY(skill_id, owner) REFERENCES installations(skill_id, owner)
                    ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY, owner TEXT NOT NULL, created REAL NOT NULL,
                status TEXT NOT NULL, message TEXT NOT NULL,
                skill_id TEXT REFERENCES skills(id) ON DELETE SET NULL
            );
            CREATE INDEX IF NOT EXISTS owner_jobs ON jobs(owner, created);
            CREATE INDEX IF NOT EXISTS recent_jobs ON jobs(created);
            CREATE INDEX IF NOT EXISTS owner_skills ON skills(owner, created);
        """)
        db.execute("BEGIN IMMEDIATE")
        db.executemany(
            """INSERT INTO skills VALUES (?, '', 'builtin', ?, 0, NULL)
               ON CONFLICT(id) DO UPDATE SET body=excluded.body
               WHERE skills.visibility='builtin' AND skills.owner='' AND skills.body<>excluded.body""",
            BUILTIN_ROWS,
        )
        now = time.time()
        db.execute(
            "UPDATE jobs SET status='failed', message='提取超时或服务已重启，请重新提交。' "
            "WHERE status IN ('queued','running') AND created < ?", (now - TIMEOUT - 20,)
        )
        db.execute("DELETE FROM jobs WHERE created < ?", (now - 7 * 86400,))
        yield db


def find(db, key, user, *, owned=False):
    row = db.execute("SELECT * FROM skills WHERE id=?", (key,)).fetchone()
    if not row or (row["owner"] != user and (owned or row["visibility"] == "private")):
        raise HTTPException(404, "未找到该方法。")
    return row


def present(db, row, user):
    count, installed = db.execute(
        "SELECT count(*), max(owner=?) FROM installations WHERE skill_id=?", (user, row["id"])
    ).fetchone()
    return {
        **json.loads(row["body"]), "id": row["id"], "visibility": row["visibility"],
        **({"course": {**COURSES[row["id"]]["course"], "quiz": COURSES[row["id"]]["workshop"]["tasks"][0]}}
           if row["id"] in COURSES else {}),
        "mine": row["owner"] == user, "installed": bool(installed), "installs": count,
    }


def store(db, user, method):
    count = db.execute("SELECT count(*) FROM skills WHERE owner=?", (user,)).fetchone()[0]
    if count >= 200:
        raise HTTPException(429, "个人方法已达 200 条，请先整理。")
    key = uuid4().hex
    db.execute("INSERT INTO skills VALUES (?, ?, 'private', ?, ?, NULL)",
               (key, user, method.model_dump_json(exclude_none=True), time.time()))
    return key


def _lesson(db, user: str, skill_id: str | None = None) -> dict | None:
    row = db.execute(
        """SELECT s.id, s.body FROM installations i
           JOIN skills s ON s.id = i.skill_id
           WHERE i.owner = ? AND i.skill_id = COALESCE(
               ?, (SELECT skill_id FROM active_skills WHERE owner = ?)
           ) AND (s.visibility IN ('builtin','public') OR
                  (s.visibility = 'private' AND s.owner = i.owner))""",
        (user, skill_id, user),
    ).fetchone()
    if row:
        method = Method.model_validate_json(row["body"])
        return {
            "id": row["id"], "title": method.title, "category": method.category,
            "summary": method.summary, "steps": method.steps,
            **({"workshop": method.workshop.model_dump(exclude={"tasks"})} if method.workshop else {}),
        }
    if skill_id is not None:
        raise HTTPException(404, "该方法未安装或已不可用，请重新选择。")
    return None


def current_skill(user: str) -> dict | None:
    with database() as db:
        return _lesson(db, user)


def installed_skill(user: str, skill_id: str) -> dict:
    with database() as db:
        return _lesson(db, user, skill_id)


@router.post("/active")
def activate(payload: Activation, user: User):
    with database() as db:
        if payload.skill_id is None:
            db.execute("DELETE FROM active_skills WHERE owner=?", (user,))
        else:
            _lesson(db, user, payload.skill_id)
            db.execute(
                """INSERT INTO active_skills(owner, skill_id) VALUES (?, ?)
                   ON CONFLICT(owner) DO UPDATE SET skill_id=excluded.skill_id""",
                (user, payload.skill_id),
            )
    return {"active_id": payload.skill_id}


@router.get("")
def market(user: User):
    with database() as db:
        skills = [
            present(db, row, user) for row in db.execute(
                "SELECT * FROM skills WHERE owner=? OR visibility IN ('builtin','public') "
                "ORDER BY created DESC, rowid", (user,)
            )
        ]
        jobs = db.execute(
            "SELECT id,status,message,skill_id FROM jobs WHERE owner=? ORDER BY created DESC LIMIT 30",
            (user,)
        ).fetchall()
        selected = _lesson(db, user)
        return {
            "skills": skills, "jobs": [dict(job) for job in jobs],
            "active_id": selected["id"] if selected else None,
        }


@router.post("/import")
def import_skill(payload: Method, user: User):
    with database() as db:
        recent = db.execute("SELECT count(*) FROM skills WHERE owner=? AND created>?",
                            (user, time.time() - 60)).fetchone()[0]
        if recent >= 20:
            raise HTTPException(429, "导入过于频繁，请稍后再试。")
        return present(db, find(db, store(db, user, payload), user), user)


def start_job(job_id):
    with database() as db:
        return db.execute(
            "UPDATE jobs SET status='running', message='正在提取教学步骤。' "
            "WHERE id=? AND status='queued'", (job_id,)
        ).rowcount


def finish_job(job_id, method=None, error=""):
    with database() as db:
        job = db.execute("SELECT owner FROM jobs WHERE id=? AND status='running'",
                         (job_id,)).fetchone()
        if not job:
            return
        key = None
        if method:
            try:
                key = store(db, job["owner"], method)
            except HTTPException as exc:
                error = exc.detail
        db.execute(
            "UPDATE jobs SET status=?, message=?, skill_id=? WHERE id=?",
            ("done" if key else "failed", "已保存到私人方法。" if key else error, key, job_id)
        )


async def run_extraction(job_id, payload):
    if not await run_in_threadpool(start_job, job_id):
        return
    error = "暂时无法提取，请稍后重试或补充课程笔记。"
    method = None
    try:
        from backend.skill_extraction import extract_skill

        raw = await asyncio.wait_for(
            extract_skill(payload.url, payload.notes, payload.category, payload.title),
            timeout=TIMEOUT,
        )
        result = Method.model_validate(raw)
        material = "".join(payload.notes.split())
        fields = [result.title, result.summary, *result.steps, result.source]
        if len(material) >= 60 and material in "".join("".join(fields).split()):
            error = "提取结果含有笔记原文，请精简后重试。"
        else:
            method = result.model_copy(update={"author": "", "version": "1.0.0"})
    except asyncio.CancelledError:
        await run_in_threadpool(finish_job, job_id, None, "提取任务已中断，请重新提交。")
        raise
    except TimeoutError:
        error = "提取超时，请缩短笔记后重试。"
    except ValidationError:
        error = "未能生成符合格式的教学方法，请补充笔记。"
    except ValueError as exc:
        reason = str(exc)
        if re.fullmatch(r"[\u4e00-\u9fff，。！？、；：‘’“”（）. 0-9A-Za-z]{1,160}", reason):
            if re.search(r"[\u4e00-\u9fff]", reason):
                error = reason
    except Exception:
        pass
    await run_in_threadpool(finish_job, job_id, method, error)


@router.post("/extract")
def extract(payload: Extraction, user: User, background: BackgroundTasks):
    now = time.time()
    with database() as db:
        active, mine, recent, personal = db.execute(
            """SELECT count(*) FILTER (WHERE status IN ('queued','running')),
                      count(*) FILTER (WHERE status IN ('queued','running') AND owner=?),
                      count(*), count(*) FILTER (WHERE owner=?)
               FROM jobs WHERE created >= ?""", (user, user, now - 300)
        ).fetchone()
        if active >= 4 or mine >= 2 or recent >= 60 or personal >= 6:
            raise HTTPException(429, "提取任务较多，请稍后再试。", headers={"Retry-After": "60"})
        key = uuid4().hex
        message = "已加入提取队列。"
        db.execute("INSERT INTO jobs VALUES (?, ?, ?, 'queued', ?, NULL)",
                   (key, user, now, message))
    background.add_task(run_extraction, key, payload)
    return {"id": key, "status": "queued", "message": message, "skill_id": None}


@router.post("/{id}/install")
def install(id: str, payload: Installation, user: User):
    with database() as db:
        row = find(db, id, user)
        if payload.installed:
            db.execute("INSERT OR IGNORE INTO installations VALUES (?, ?)", (id, user))
        else:
            db.execute("DELETE FROM installations WHERE skill_id=? AND owner=?", (id, user))
        return present(db, row, user)


@router.post("/{id}/publish")
def publish(id: str, payload: Publication, user: User):
    with database() as db:
        row = find(db, id, user, owned=True)
        method = json.loads(row["body"])
        if payload.public:
            method["author"] = payload.author
        else:
            db.execute("DELETE FROM installations WHERE skill_id=? AND owner<>?", (id, user))
        db.execute(
            "UPDATE skills SET visibility=?, body=?, published=? WHERE id=?",
            ("public" if payload.public else "private", json.dumps(method, ensure_ascii=False),
             time.time() if payload.public else None, id)
        )
        return present(db, find(db, id, user), user)


@router.delete("/{id}")
def remove(id: str, user: User):
    with database() as db:
        find(db, id, user, owned=True)
        db.execute("UPDATE jobs SET message='方法已删除。' WHERE skill_id=?", (id,))
        db.execute("DELETE FROM skills WHERE id=?", (id,))
    return {"ok": True}
