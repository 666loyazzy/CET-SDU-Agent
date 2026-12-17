"""Home assistant contracts. Only temporary in-memory records and local model doubles."""

import json
from datetime import UTC, datetime, timedelta

import pytest
from test_personal_progress import configure, post, reading

from backend.agent.site_guide import GUIDE
from backend.api import chat, home_context

pytest_plugins = ("test_personal_progress",)


def offline():
    raise ValueError("TEST_SECRET")


async def ask(client, question, history=(), **fields):
    request = {
        "messages": [*history, {"role": "user", "content": question}],
        "skill_id": None,
        **fields,
    }
    result = await client.post("/api/chat", json=request)
    result.raise_for_status()
    assert "event: done" in result.text and "TEST_SECRET" not in result.text
    frames = [
        json.loads(line[6:]) for line in result.text.splitlines() if line.startswith("data: {")
    ]
    return frames[0], "".join(frame.get("text", frame.get("message", "")) for frame in frames[1:])


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("如何使用该系统？", "guide"),
        ("怎么查看我的能力画像", "guide"),
        ("系统怎么用", "guide"),
        ("我最近七天练了什么", "personal"),
        ("我的学习轨迹", "personal"),
        ("我学了多久", "personal"),
        ("分析我的能力画像", "personal"),
        ("我接下来该练什么", "personal"),
        ("我最近的阅读正确率", "personal"),
        ("我今天心情很好", "ordinary"),
        ("如何使用 Python？", "ordinary"),
        ("解释一下潮汐", "ordinary"),
        ("我昨天做了蛋糕，怎么保存？", "ordinary"),
        ("我看过三体，推荐类似的书", "ordinary"),
        ("推荐 Python 模块", "ordinary"),
        ("Python 有什么功能？", "ordinary"),
        ("我每天有 45 分钟备考，请帮我制定一周的复习计划。", "ordinary"),
        ("根据我的学习轨迹推荐合适的模块", "personal"),
        ("我最近使用过哪些功能？", "personal"),
        ("我最近的备考情况怎么样？", "personal"),
        ("我还有多少单词要复习？", "personal"),
    ],
)
def test_questions(query, expected):
    assert home_context.classify(query) == expected


@pytest.mark.asyncio
async def test_guide_and_fallback(env, monkeypatch):
    c, _ = env
    monkeypatch.setattr(chat, "get_llm_client", offline)
    meta, body = await ask(c, "翻译页在哪里？")
    assert meta["mode"] == "guide" and "段落实战" in body
    assert [link["path"] for link in meta["links"]] == ["/translation", "/?practice=translation"]
    meta, body = await ask(c, "作文实战评审怎么用？")
    assert "/writing?mode=review" in str(meta) and "多智能体" in body
    meta, body = await ask(c, "需要配置哪些模型？")
    assert meta["mode"] == "guide" and "主文本模型" in body and "语音识别" in body
    assert "步骤" in home_context.guide_context("怎么配置 API？")["settings"]
    meta, body = await ask(c, "如何退出对话？")
    assert meta["mode"] == "guide" and "返回首页" in body and "继续对话" in body
    meta, body = await ask(c, "请介绍一下这个系统")
    assert "目标与记忆" in body and "方法市场" in body
    assert all(item["steps"] and item["path"].startswith("/") for item in GUIDE.values())


@pytest.mark.asyncio
async def test_private_offline_scoped_history_and_profile(env, monkeypatch):
    c, db = env
    calls = []
    monkeypatch.setattr(chat, "get_llm_client", lambda: calls.append(True))
    await post(c, "complete", "today", "coach", material_id=2)
    meta, body = await ask(c, "我今天的学习轨迹")
    assert meta["mode"] == "personal" and meta["local_only"]
    assert "练习 1 次" in body and "真题带练" in body and "tab=history" in str(meta)
    assert "练习 0 次" in (await ask(c, "昨天的学习记录"))[1]
    assert "练习 0 次" in (await ask(c, "六级学习轨迹"))[1]
    c.cookies.clear()
    assert "练习 0 次" in (await ask(c, "四级学习轨迹"))[1]
    async with db() as session:
        session.add(reading("a", 1))
        session.add(reading("b", 2, "hint"))
        session.add(reading("c", 3, at=datetime.now(UTC) - timedelta(days=12)))
        await session.commit()
    meta, body = await ask(c, "近7天我的阅读正确率")
    assert "tab=profile" in str(meta) and "独立首答 1/1" in body and "样本有限" in body
    assert "NEVER_EXPORT" not in body and not calls
    _, body = await ask(
        c,
        "那近30天呢？",
        history=[{"role": "user", "content": "分析我的阅读能力画像", "local_only": True}],
    )
    assert "独立首答 2/2" in body and not calls


@pytest.mark.asyncio
async def test_opt_in_and_change_topic(env, monkeypatch):
    c, db = env
    calls = []

    class Client:
        async def stream(self, messages, system):
            calls.append((messages, system))
            yield "OK"

    monkeypatch.setattr(chat, "get_llm_client", Client)
    await configure(c, ai_memory=True, interests="NEVER_EXPORT")
    async with db() as session:
        session.add(reading("x", 7))
        await session.commit()
    meta, body = await ask(c, "帮我分析我的能力画像")
    assert meta["local_only"] and body == "OK"
    assert "learning_profile" in calls[0][1] and "独立首答" in calls[0][1]
    assert "NEVER_EXPORT" not in str(calls) and "material_id" not in str(calls)
    await configure(c, ai_memory=False)
    history = [
        {"role": "user", "content": "我的阅读记录", "local_only": True},
        {"role": "assistant", "content": "NEVER_EXPORT", "local_only": True},
    ]
    meta, _ = await ask(c, "解释一下光合作用", history)
    assert meta["mode"] == "general"
    assert "NEVER_EXPORT" not in str(calls) and len(calls[-1][0]) == 1
    assert "各种领域" in calls[-1][1] and "First Interaction Rule" not in calls[-1][1]
    assert "learning_profile" not in calls[-1][1] and "vocabulary_assessment" not in calls[-1][1]
    meta, _ = await ask(c, "如何使用方法市场？")
    assert (
        meta["mode"] == "guide"
        and "方法市场" in calls[-1][1]
        and "learning_profile" not in calls[-1][1]
    )
    await ask(c, "我的学习轨迹")
    assert len(calls) == 3


@pytest.mark.asyncio
async def test_new_topic_and_vocabulary_consent(env, monkeypatch):
    c, _ = env
    prompts = []

    class Client:
        async def stream(self, messages, system):
            prompts.append(system.rsplit("<runtime-context>", 1)[-1].split("</runtime-context>")[0])
            yield "OK"

    monkeypatch.setattr(chat, "get_llm_client", Client)
    monkeypatch.setattr(chat.assessment, "memory_summary", lambda *args: {"source": "TEST_VOCAB"})
    history = [{"role": "user", "content": "我的学习轨迹", "local_only": True}]
    for q in ["今天天气如何？", "帮我写个单词计数程序", "帮我做一个假期旅行计划"]:
        meta, _ = await ask(c, q, history)
        assert meta["mode"] == "general" and "TEST_VOCAB" not in prompts[-1]
    meta, _ = await ask(c, "教我记单词")
    assert meta["mode"] == "vocab" and "TEST_VOCAB" in prompts[-1]
    assert "recent_error_words" not in prompts[-1]
    await configure(c, ai_memory=True)
    await ask(c, "教我记单词")
    assert "recent_error_words" in prompts[-1]
    await configure(c, personalized=False)
    await ask(c, "教我记单词")
    assert "recent_error_words" not in prompts[-1]


@pytest.mark.asyncio
async def test_recommendation_and_goal_fallback(env, monkeypatch):
    c, _ = env
    monkeypatch.setattr(chat, "get_llm_client", offline)
    await configure(c, ai_memory=True, daily_minutes=45, target_score=527, target_level="cet6")
    meta, body = await ask(c, "我的备考目标是什么")
    assert "527" in body and "每天 45 分钟" in body and "tab=settings" in str(meta)
    meta, body = await ask(c, "今天该练什么", minutes=5, audio=False, mic=False)
    assert "5 分钟" in body and "/coach" in str(meta)
    _, body = await ask(c, "我的词汇掌握了多少")
    assert "当前词库" in body
