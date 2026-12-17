import pytest
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from backend.reading.diagnosis import create_diagnosis
from test_reading import reading_api  # shared in-memory API fixture


async def submit(client, id="diagnose-001", **extra):
    return await client.post("/api/reading/attempts", json={
        "id": id, "exercise_id": 1, "answers": {str(n): "A" for n in range(46, 56)},
        "duration_ms": 1000, "diagnose": True, **extra,
    })


async def step(client, version, action, **extra):
    return await client.post("/api/reading/attempts/diagnose-001/diagnosis/step",
                             json={"version": version, "action": action, **extra})


@pytest.mark.asyncio
async def test_answers_hidden_across_submit_retry_and_restore(reading_api):
    first = (await submit(reading_api)).json()
    assert first["diagnosis_available"] and not first["revealed"]
    for response in (first, (await submit(reading_api)).json(),
                     (await reading_api.get("/api/reading/attempts/diagnose-001")).json()):
        q = response["questions"][0]
        assert q["answer"] == q["evidence"] == q["explanation_zh"] == ""
    public = (await reading_api.get("/api/reading/attempts/diagnose-001/diagnosis")).json()
    assert "answer" not in public and public["evidence"] is None
    assert not public["trace"]
    assert (await step(reading_api, 0, "interpret", answer="B")).status_code == 422
    assert (await step(reading_api, 0, "start")).json()["stage"] == "locate"
    assert (await step(reading_api, 0, "skip")).status_code == 409
    assert (await step(reading_api, 1, "locate", quote="Invented evidence not in the text")).status_code == 422
    assert (await step(reading_api, 1, "locate", quote="")).json()["stage"] == "interpret"
    assert (await step(reading_api, 2, "interpret", answer="B", unknown_words=["fabricated"])).status_code == 422
    completed = (await step(reading_api, 2, "interpret", answer="B")).json()
    assert completed["revealed"] and completed["cause"] == "evidence_helped"
    assert len(completed["trace"]) == 2
    result = (await reading_api.get("/api/reading/attempts/diagnose-001")).json()
    assert result["questions"][0]["answer"] == "B"
    assert result["correct"] == 0  # assisted retry never rewrites the original grade
    assert (await step(reading_api, 3, "start")).status_code == 422


@pytest.mark.asyncio
@pytest.mark.parametrize("answer,unknown,cause", [
    ("B", [], "retry_helped"), ("A", [], "unresolved"),
    ("B", ["exclusively"], "reported_vocabulary"),
])
async def test_observations_are_limited_and_persisted(reading_api, answer, unknown, cause):
    await submit(reading_api)
    await step(reading_api, 0, "start")
    await step(reading_api, 1, "locate", quote="The service is exclusively for registered members.")
    result = (await step(reading_api, 2, "interpret", answer=answer, unknown_words=unknown)).json()
    assert result["cause"] == cause
    restored = (await reading_api.get("/api/reading/attempts/diagnose-001/diagnosis")).json()
    assert restored == result
    assert "confidence" not in result


@pytest.mark.asyncio
async def test_skip_repeated_and_correct_attempts(reading_api):
    await submit(reading_api)
    result = (await step(reading_api, 0, "skip")).json()
    assert result["cause"] == "skipped" and result["revealed"]
    assert (await submit(reading_api)).json()["revealed"]
    repeated = (await submit(reading_api, id="diagnose-002")).json()
    assert repeated["revealed"] and not repeated["diagnosis_available"]
    assert "巩固" in repeated["diagnosis_note"]


@pytest.mark.asyncio
async def test_correct_or_opted_out_attempts_do_not_block(reading_api):
    result = (await submit(reading_api, answers={str(n): "B" for n in range(46, 56)})).json()
    assert result["revealed"] and not result["diagnosis_available"]
    assert (await reading_api.get("/api/reading/attempts/nonexistent")).status_code == 404


@pytest.mark.asyncio
async def test_old_client_can_submit_without_diagnosis(reading_api):
    result = (await submit(reading_api, diagnose=False)).json()
    assert result["revealed"] and not result["diagnosis_available"]


@pytest.mark.asyncio
async def test_changed_payload_rejected(reading_api):
    await submit(reading_api)
    assert (await submit(reading_api, answers={str(n): "B" for n in range(46, 56)})).status_code == 409


@pytest.mark.asyncio
async def test_independent_passages_each_get_first_diagnosis_without_other_answers(reading_api):
    for index, start in ((1, 46), (2, 51)):
        response = await submit(reading_api, id=f"passage-{index}", passage_index=index,
                                answers={str(n): "A" for n in range(start, start + 5)})
        assert response.status_code == 200, response.text
        result = response.json()
        assert result["diagnosis_available"] and not result["revealed"]
        assert [q["q_no"] for q in result["questions"]] == list(range(start, start + 5))
        assert all(not q["answer"] for q in result["questions"])
    repeated = (await submit(reading_api, id="repeat-passage-2", passage_index=2,
                            answers={str(n): "A" for n in range(51, 56)})).json()
    assert repeated["revealed"] and not repeated["diagnosis_available"]


@pytest.mark.asyncio
@pytest.mark.parametrize("evidence", ["", "invented sentence missing from original", "members"])
async def test_missing_or_short_evidence_falls_back_without_blocking(evidence):
    session = SimpleNamespace(scalars=AsyncMock(return_value=SimpleNamespace(all=lambda: [])), add=Mock())
    exercise = SimpleNamespace(id=1, content_json=json.dumps({"passages": [
        {"text": "Only registered members can use this service."}]}))
    question = SimpleNamespace(q_no=46, evidence=evidence)
    result = {"questions": [{"q_no": 46, "is_correct": False}]}
    await create_diagnosis(session, SimpleNamespace(diagnose=True, id="test-id", answers={46: "A"}, passage_index=None),
                           exercise, [question], result)
    session.add.assert_not_called()
    assert "暂不诊断" in result["diagnosis_note"]


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["banked_cloze", "paragraph_matching"])
async def test_non_multiple_choice_types_use_their_own_options(kind):
    session = SimpleNamespace(scalars=AsyncMock(return_value=SimpleNamespace(all=lambda: [])), add=Mock())
    text = "Only registered members can use this service."
    exercise = SimpleNamespace(id=1, exercise_type=kind, content_json=json.dumps({
        "passages": [{"label": "A", "text": text}], "word_bank": ["members", "visitors"]}))
    question = SimpleNamespace(q_no=26, evidence=text, options_json=None, answer="A", stem="Select the answer")
    result = {"questions": [{"q_no": 26, "is_correct": False}]}
    await create_diagnosis(session, SimpleNamespace(diagnose=True, id="test-id", answers={26: "B"}, passage_index=None),
                           exercise, [question], result)
    data = json.loads(session.add.call_args.args[0].data_json)
    assert data["options"]["A"] == ("members" if kind == "banked_cloze" else text)
