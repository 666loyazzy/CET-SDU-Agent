import json

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.api import wrong_answer_diagnosis as diagnosis_api
from backend.db.models import (
    Base,
    ListeningAttempt,
    ListeningPassage,
    ListeningQuestion,
    ReadingAttempt,
    ReadingDiagnosis,
    ListeningCoach,
    ReadingExercise,
    ReadingQuestion,
)
from backend.db.session import get_session
from backend.diagnosis.schemas import (
    AdviceItem,
    AgentOpinion,
    CauseCandidate,
    DiagnosisReport,
)


def candidate(code="distractor_trap"):
    labels = {
        "distractor_trap": "干扰项辨析失误",
        "sound_mapping": "声音与词形映射不稳",
    }
    return CauseCandidate(
        code=code, label=labels[code], confidence=0.8, basis_zh="测试依据",
    )


def report_for(context):
    cause = candidate("sound_mapping" if context.module == "listening" else "distractor_trap")
    views = [AgentOpinion(
        agent=role,
        title=f"{role} Agent",
        finding_zh="根据已提供的题目和行为记录得到测试结论。",
        evidence=["可验证事实"],
        causes=[cause],
        suggestions=["完成一次针对性复测。"],
        confidence=0.8,
        used_model=True,
    ) for role in ("evidence", "skill", "behavior", "coach")]
    return DiagnosisReport(
        module=context.module, attempt_id=context.attempt_id, q_no=context.q_no,
        generated_by="multi_agent", summary_zh="本题错误来自可核验的候选原因。",
        primary_cause=cause, candidate_causes=[cause], agent_views=views,
        advice=[AdviceItem(title="立刻纠错", action="重新核对证据并复答。", rationale="验证候选原因是否成立。")],
        next_step_zh="换一道同类题验证迁移。",
        limitations=["单题不代表长期能力。"],
    )


@pytest.fixture
async def diagnosis_client(monkeypatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    async with sessions() as session:
        reading = ReadingExercise(
            source="exam", level="cet4", exercise_type="careful_reading",
            title="Reading", instruction="Read.",
            content_json=json.dumps({"passages": [{"label": "Passage One", "text": "The city reduced traffic by expanding bus services."}]}),
        )
        session.add(reading)
        await session.flush()
        session.add(ReadingQuestion(
            exercise_id=reading.id, q_no=46, passage_index=1,
            stem="How did the city reduce traffic?",
            options_json=json.dumps({"A": "By building roads", "B": "By expanding buses", "C": "By raising fares", "D": "By closing schools"}),
            answer="B", explanation_zh="原文说城市扩充了公交服务。",
            evidence="expanding bus services", ability_tags_json='["detail", "paraphrase"]',
        ))
        session.add(ReadingAttempt(
            id="reading-attempt-001", user_id=1, exercise_id=reading.id,
            payload_json='{"answers":{"46":"A"}}',
            result_json=json.dumps({
                "questions": [{"q_no": 46, "user_answer": "A", "answer": "B", "is_correct": False}],
            }), duration_ms=15000,
        ))
        # Pending probes and another user's attempt must never expose answers.
        for identifier, owner in (("reading-hidden", 1), ("reading-other", 2)):
            session.add(ReadingAttempt(
                id=identifier, user_id=owner, exercise_id=reading.id,
                payload_json='{}', duration_ms=1000,
                result_json=json.dumps({"questions": [
                    {"q_no": 46, "user_answer": "A", "answer": "B", "is_correct": False},
                ]}),
            ))
        session.add(ReadingDiagnosis(
            attempt_id="reading-hidden", data_json='{"revealed": false}',
        ))

        passage = ListeningPassage(
            level="cet4", exam_year=2026, exam_month=6, set_no=98,
            section="news", index_in_section=1,
            transcript="The train was delayed because heavy rain flooded the tracks.",
            speakers="single", audio_path="test.mp3", tags_json='["detail"]',
        )
        session.add(passage)
        await session.flush()
        session.add(ListeningQuestion(
            passage_id=passage.id, q_no=1, stem="Why was the train delayed?",
            options_json=json.dumps({"A": "A strike", "B": "Heavy rain", "C": "A broken signal", "D": "Snow"}),
            answer="B",
        ))
        session.add(ListeningAttempt(
            id="listening-attempt-001", source="exam", passage_id=passage.id,
            payload_json=json.dumps({
                "duration_ms": 12000, "play_count": 1, "pause_count": 0,
                "replay_count": 0, "speech_rate": 1, "script_viewed": False,
            }),
            result_json=json.dumps({
                "id": "listening-attempt-001", "source": "exam", "passage_id": passage.id,
                "level": "cet4", "section": "news", "created_at": "2026-10-28T00:00:00Z",
                "correct": 0, "graded": 1, "total": 1, "score": 0,
                "questions": [{"q_no": 1, "user_answer": "A", "answer": "B", "is_correct": False}],
                "analysis": None, "script_viewed": False,
            }),
        ))
        session.add(ListeningAttempt(
            id="listening-hidden", source="exam", passage_id=passage.id,
            payload_json='{}', result_json=json.dumps({"questions": [
                {"q_no": 1, "user_answer": "A", "answer": "B", "is_correct": False},
            ]}),
        ))
        session.add(ListeningCoach(attempt_id="listening-hidden", data_json='{"revealed": false}'))
        await session.commit()

    calls = []

    async def fake_diagnose(context):
        calls.append((context.module, context.attempt_id, context.q_no))
        return report_for(context)

    monkeypatch.setattr(diagnosis_api, "diagnose_wrong_answer", fake_diagnose)
    app = FastAPI()
    app.include_router(diagnosis_api.router, prefix="/api")

    async def db():
        async with sessions() as session:
            yield session

    app.dependency_overrides[get_session] = db
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client, calls
    await engine.dispose()


@pytest.mark.asyncio
async def test_reading_diagnosis_is_on_demand_and_cached(diagnosis_client):
    client, calls = diagnosis_client
    path = "/api/reading/attempts/reading-attempt-001/questions/46/supplemental-diagnosis"
    first = await client.post(path)
    assert first.status_code == 200
    assert first.json()["primary_cause"]["code"] == "distractor_trap"
    assert first.json()["cached"] is False
    assert first.json()["learning_context"]["status"] == "disabled"

    second = await client.post(path)
    assert second.status_code == 200
    assert second.json()["cached"] is True
    assert calls == [("reading", "reading-attempt-001", 46)]


@pytest.mark.asyncio
async def test_listening_diagnosis_uses_saved_behavior(diagnosis_client):
    client, calls = diagnosis_client
    response = await client.post(
        "/api/listening/attempts/listening-attempt-001/questions/1/supplemental-diagnosis"
    )
    assert response.status_code == 200
    body = response.json()
    assert body["module"] == "listening"
    assert body["primary_cause"]["code"] == "sound_mapping"
    assert calls[-1] == ("listening", "listening-attempt-001", 1)


@pytest.mark.asyncio
async def test_diagnosis_rejects_unknown_question(diagnosis_client):
    client, _ = diagnosis_client
    response = await client.post(
        "/api/reading/attempts/reading-attempt-001/questions/99/supplemental-diagnosis"
    )
    assert response.status_code == 404


@pytest.mark.asyncio
@pytest.mark.parametrize("path,status", [
    ("reading/attempts/reading-hidden/questions/46", 409),
    ("reading/attempts/reading-other/questions/46", 404),
    ("listening/attempts/listening-hidden/questions/1", 409),
])
async def test_supplement_cannot_bypass_reveal_or_reading_ownership(diagnosis_client, path, status):
    client, calls = diagnosis_client
    response = await client.post(f"/api/{path}/supplemental-diagnosis")
    assert response.status_code == status
    assert not calls


@pytest.mark.asyncio
async def test_memory_is_opt_in_and_does_not_change_diagnosis(diagnosis_client, monkeypatch):
    from unittest.mock import AsyncMock
    from backend.diagnosis import memory
    prepare = AsyncMock(return_value={"status": "ready", "memories": [], "note": "历史线索"})
    monkeypatch.setattr(memory, "prepare_context", prepare)
    client, calls = diagnosis_client
    path = "/api/reading/attempts/reading-attempt-001/questions/46/supplemental-diagnosis"
    first = (await client.post(path)).json()
    prepare.assert_not_awaited()
    second = (await client.post(path + "?use_memory=true")).json()
    prepare.assert_awaited_once()
    assert prepare.call_args.kwargs["exclude_attempt_id"] == "reading-attempt-001"
    assert second["primary_cause"] == first["primary_cause"]
    assert len(calls) == 1  # history did not rerun or bias the specialists


@pytest.mark.asyncio
async def test_provider_failure_produces_uncached_bounded_fallback(diagnosis_client, monkeypatch):
    from backend.diagnosis import agents, service
    from unittest.mock import AsyncMock
    monkeypatch.setattr(agents, "_ask_agent", AsyncMock(side_effect=RuntimeError("unavailable")))
    monkeypatch.setattr(diagnosis_api, "diagnose_wrong_answer", service.diagnose_wrong_answer)
    client, _ = diagnosis_client
    path = "/api/reading/attempts/reading-attempt-001/questions/46/supplemental-diagnosis"
    for _ in range(2):
        response = await client.post(path)
        assert response.status_code == 200
        report = response.json()
        assert report["generated_by"] == "rule_fallback"
        assert report["cached"] is False
        assert len(report["agent_views"]) == 4
        assert any("准确率" in item for item in report["limitations"])
