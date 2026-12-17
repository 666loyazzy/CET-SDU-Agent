import json
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import httpx
import pytest
from pydantic import ValidationError

from backend.api import reading as api
from backend.config import TextModel
from backend.reading import generator
from backend.reading.schemas import GeneratedReadingExercise, word_count
from test_reading import reading_api


@pytest.mark.parametrize("level", ["cet4", "cet6"])
@pytest.mark.parametrize("kind,first_number", [
    ("banked_cloze", 26), ("paragraph_matching", 36), ("careful_reading", 46),
])
def test_prompt_json_example_matches_requested_reading_type(level, kind, first_number):
    prompt = generator.build_generation_prompt(level, kind)
    example, _ = json.JSONDecoder().raw_decode(prompt[prompt.index('{'):])
    assert example["exercise_type"] == kind
    question = example["questions"][0]
    assert question["q_no"] == first_number
    assert question["passage_index"] == 1
    if kind == "careful_reading":
        assert set(question["options"]) == set("ABCD")
        assert len(set(question["options"].values())) == 4
        assert all(value.strip() for value in question["options"].values())
        assert example["word_bank"] == []
    else:
        assert question["options"] is None
        if kind == "banked_cloze":
            assert len(example["word_bank"]) == 15
            assert len(set(word.lower() for word in example["word_bank"])) == 15
            assert question["stem"] == "Blank 26"
        else:
            assert example["word_bank"] == []
            assert example["passages"][0]["label"] == "A"


@pytest.mark.parametrize("level,kind,target,paragraph_plan", [
    ("cet4", "careful_reading", 325, "5 prose paragraphs of 65 words"),
    ("cet6", "careful_reading", 430, "4 prose paragraphs of 108 words"),
    ("cet4", "paragraph_matching", 1000, "67 words per labelled paragraph"),
    ("cet6", "paragraph_matching", 1200, "80 words per labelled paragraph"),
    ("cet4", "banked_cloze", 225, "3 prose paragraphs of 75 words"),
    ("cet6", "banked_cloze", 275, "3 prose paragraphs of 92 words"),
])
def test_prompt_targets_midpoint_with_prose_word_budget(level, kind, target, paragraph_plan):
    prompt = generator.build_generation_prompt(level, kind)
    assert f"Aim for {target} words" in prompt
    assert paragraph_plan in prompt
    assert "questions, options and explanations do not count" in prompt
    assert "one concise Chinese sentence" in prompt


def payload(kind):
    def passage(label, sentence, count):
        return {"label": label, "title": "Study", "text": sentence + " " + " ".join(["practice"] * count)}
    def question(number, answer, quote, index=1, options=None):
        return {"q_no": number, "stem": f"Question {number}", "passage_index": index,
                "answer": answer, "options": options, "evidence": quote,
                "explanation_zh": "根据原文可以确定答案。", "ability_tags": ["detail"]}
    if kind == "banked_cloze":
        quotes = [f"The students choose [{n}] during their daily activities." for n in range(26, 36)]
        passages = [passage("Passage", " ".join(quotes), 130)]
        questions = [question(n, chr(65+i), quotes[i]) for i, n in enumerate(range(26, 36))]
        bank = ["active", "balance", "careful", "daily", "energy", "fitness", "growth", "healthy",
                "improve", "joyful", "kindly", "lively", "mental", "natural", "outdoor"]
    elif kind == "paragraph_matching":
        quotes = [f"Section {letter} explains a different approach to learning." for letter in "ABCDEFGHIJKLMNO"]
        passages = [passage(chr(65+i), quote, 55) for i, quote in enumerate(quotes)]
        questions = [question(n, chr(65+i), quotes[i]) for i, n in enumerate(range(36, 46))]
        bank = []
    else:
        quotes = [f"Students in group {name} prefer independent study." for name in ("one",)]
        passages = [passage(f"Passage {i+1}", quote, 300) for i, quote in enumerate(quotes)]
        questions = [question(n, "B", quotes[i//5], i//5+1,
                     {"A": "Teamwork", "B": "Independent study", "C": "No study", "D": "Sports"})
                     for i, n in enumerate(range(46, 51))]
        bank = []
    return {"exercise_type": kind, "title": "Learning habits", "passages": passages,
            "word_bank": bank, "questions": questions}


def configure(monkeypatch, responses):
    monkeypatch.setattr(generator.settings, "openai_api_key", "test-key")
    monkeypatch.setattr(api, "schedule_refill", lambda **kwargs: None)
    call = AsyncMock(side_effect=[json.dumps(item) for item in responses])
    monkeypatch.setattr(generator, "_call", call)
    return call


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["banked_cloze", "paragraph_matching", "careful_reading"])
async def test_generated_sections_can_be_loaded_answered_and_diagnosed(reading_api, monkeypatch, kind):
    generated = payload(kind)
    call = configure(monkeypatch, [generated])
    response = await reading_api.post("/api/reading/exercises", json={
        "level": "cet4", "exercise_type": kind, "topic_hint": "campus learning"})
    assert response.status_code == 200, response.text
    exercise = response.json()
    assert exercise["source"] == "ai" and len(exercise["questions"]) == (5 if kind == "careful_reading" else 10)
    assert "answer" not in exercise["questions"][0]
    assert "private answers" in call.call_args.args[2]
    assert "campus learning" in call.call_args.args[3]
    history = (await reading_api.get(f"/api/reading/exercises?source=ai&level=cet4&exercise_type={kind}")).json()
    assert len(history) == 1 and history[0]["id"] == exercise["id"]
    detail = (await reading_api.get(f"/api/reading/exercises/{exercise['id']}")).json()
    assert detail["content"] == exercise["content"]
    answers = {str(q["q_no"]): q["answer"] for q in generated["questions"]}
    first = str(generated["questions"][0]["q_no"])
    answers[first] = "C" if answers[first] != "C" else "D"
    result = (await reading_api.post("/api/reading/attempts", json={
        "id": "generated-attempt", "exercise_id": exercise["id"], "answers": answers,
        "duration_ms": 1000, "diagnose": True})).json()
    assert result["correct"] == len(generated["questions"]) - 1 and result["diagnosis_available"] and not result["revealed"]
    await reading_api.post("/api/reading/attempts/generated-attempt/diagnosis/step",
                           json={"version": 0, "action": "skip"})
    revealed = (await reading_api.get("/api/reading/attempts/generated-attempt")).json()
    assert revealed["revealed"] and revealed["questions"][0]["explanation_zh"]


@pytest.mark.asyncio
async def test_invalid_evidence_retried_and_never_saved(reading_api, monkeypatch):
    bad = payload("careful_reading")
    bad["questions"][0]["evidence"] = "A fabricated quote absent from the passage."
    call = configure(monkeypatch, [bad, bad, bad])
    response = await reading_api.post("/api/reading/exercises", json={"level": "cet4", "exercise_type": "careful_reading"})
    assert response.status_code == 502
    assert call.await_count == 3
    assert (await reading_api.get("/api/reading/exercises?source=ai&level=cet4")).json() == []


@pytest.mark.asyncio
async def test_retry_repairs_invalid_output(reading_api, monkeypatch):
    good = payload("careful_reading")
    call = configure(monkeypatch, [{}, good])
    result = await reading_api.post("/api/reading/exercises", json={"level": "cet4", "exercise_type": "careful_reading"})
    assert result.status_code == 200 and call.await_count == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("failure,level,kind,target", [
    ("short", "cet4", "careful_reading", 325),
    ("long", "cet6", "banked_cloze", 275),
    ("duplicate", "cet6", "banked_cloze", 275),
    ("missing", "cet4", "careful_reading", 325),
])
async def test_repair_keeps_complete_json_and_reports_precise_failure(
    monkeypatch, failure, level, kind, target,
):
    good = payload(kind)
    text = good["passages"][0]["text"]
    good["passages"][0]["text"] += " practice" * (target - word_count(text))
    bad = deepcopy(good)
    if failure == "short":
        bad["passages"][0]["text"] = " ".join(bad["passages"][0]["text"].split()[:281])
    elif failure == "long":
        bad["passages"][0]["text"] += " practice" * (382 - target)
    elif failure == "duplicate":
        bad["questions"][1]["answer"] = bad["questions"][0]["answer"]
    else:
        del bad["questions"][-1]["evidence"]
        del bad["questions"][-1]["ability_tags"]
    length_only = failure in {"short", "long"}
    response = {"passages": good["passages"]} if length_only else good
    if failure == "short":
        addition = " ".join(good["passages"][0]["text"].split()[281:])
        response = {"addition": addition}
        good["passages"][0]["text"] = bad["passages"][0]["text"] + "\n\n" + addition
    call = configure(monkeypatch, [bad, response])
    result, _ = await generator.generate_reading_exercise(
        level=level, exercise_type=kind, topic_hint="campus learning",
    )
    assert call.await_count == 2
    prompt = call.await_args_list[1].args[3]
    if length_only:
        marker = "\nPASSAGE ADDITION DATA:\n" if failure == "short" else "\nPASSAGE REPAIR DATA:\n"
        repair = json.loads(prompt.split(marker, 1)[1])
        assert repair["passages"] == bad["passages"]
        assert repair["read_only_questions"] == bad["questions"]
        if failure == "long":
            assert repair["read_only_word_bank"] == bad["word_bank"]
            assert "complete containing sentence" in prompt
        assert "including private answers" not in call.await_args_list[1].args[2]
    else:
        repair = json.loads(prompt.split("\nREPAIR DATA:\n", 1)[1])
        assert repair["previous_output"] == bad
        assert "do not start a fresh exercise" in prompt
        assert "preserve all other content" in prompt
        assert "campus learning" in prompt
    assert repair["target_words"] == target
    assert repair["measured_total_words"] == word_count(bad["passages"][0]["text"])
    if failure == "short":
        assert repair["addition_min_words"] == 19
        assert repair["addition_max_words"] == 69
        assert repair["word_delta_to_target"] == 44
        assert "aim for 44 words" in prompt
    elif failure == "long":
        assert repair["word_delta_to_target"] == -107
        assert "remove about 107 words" in prompt
    elif failure == "duplicate":
        assert "must not reuse a word" in repair["validation_errors"][0]["message"]
    else:
        errors = repair["validation_errors"]
        assert {tuple(e["path"]) for e in errors} == {
            ("questions", 4, "evidence"), ("questions", 4, "ability_tags"),
        }
        assert all(e["q_no"] == 50 for e in errors)
    assert result.model_dump() == good
    generator.validate_evidence(result)


@pytest.mark.asyncio
async def test_second_repair_uses_latest_complete_draft_and_current_errors(monkeypatch):
    good = payload("careful_reading")
    first = deepcopy(good)
    del first["questions"][0]["evidence"]
    second = deepcopy(good)
    del second["questions"][2]["ability_tags"]
    call = configure(monkeypatch, [first, second, good])
    result, _ = await generator.generate_reading_exercise(level="cet4", exercise_type="careful_reading")
    assert call.await_count == 3
    repair = json.loads(call.await_args_list[2].args[3].split("\nREPAIR DATA:\n", 1)[1])
    assert repair["previous_output"] == second
    assert repair["measured_total_words"] == word_count(good["passages"][0]["text"])
    assert repair["validation_errors"] == [{
        "path": ["questions", 2, "ability_tags"], "message": "Field required", "q_no": 48,
    }]
    assert result.model_dump() == good


@pytest.mark.asyncio
@pytest.mark.parametrize("full_repair_first", [False, True])
async def test_matching_length_repair_reaches_transport_and_replaces_text(monkeypatch, full_repair_first):
    bad = payload("paragraph_matching")
    for index, passage in enumerate(bad["passages"]):
        passage["text"] += " practice" * ((88 if index < 14 else 87) - word_count(passage["text"]))
    assert sum(word_count(p["text"]) for p in bad["passages"]) == 1319
    good = deepcopy(bad)
    for passage in good["passages"]:
        passage["text"] = " ".join(passage["text"].split()[:80])
    # Normalization must retain the returned passage text, not the previous draft.
    bad["questions"][0]["passage_index"] = 15
    responses = ([{}] if full_repair_first else []) + [bad, {"passages": good["passages"]}]
    create = AsyncMock(side_effect=[
        SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(item)))])
        for item in responses
    ])
    client = SimpleNamespace(base_url="https://provider.invalid/v1", close=AsyncMock(),
                             chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    route = TextModel(api_key="test-key", base_url=client.base_url, model="route-model")
    monkeypatch.setattr(generator, "settings", SimpleNamespace(text_model=lambda: route))
    monkeypatch.setattr(generator, "AsyncOpenAI", Mock(return_value=client))
    result, model = await generator.generate_reading_exercise(level="cet6", exercise_type="paragraph_matching")
    assert create.await_count == (3 if full_repair_first else 2)
    messages = create.await_args.kwargs["messages"]
    assert "revised passages list" in messages[0]["content"]
    assert "complete requested JSON" not in messages[0]["content"]
    assert "remove about 119 words" in messages[1]["content"]
    repair = json.loads(messages[1]["content"].split("\nPASSAGE REPAIR DATA:\n", 1)[1])
    assert repair["measured_total_words"] == 1319
    assert repair["target_words"] == 1200
    assert repair["passages"] == bad["passages"]
    assert result.model_dump() == good
    assert sum(word_count(p.text) for p in result.passages) == 1200
    assert model == route.model
    generator.validate_evidence(result)
    client.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_short_careful_addition_preserves_source_questions_and_exact_evidence(monkeypatch):
    draft = payload("careful_reading")
    quote = draft["questions"][0]["evidence"]
    draft["passages"][0]["text"] = quote + " practice" * (354 - word_count(quote))
    original = deepcopy(draft)
    addition = (
        "For example, a student preparing for a demanding seminar might first read the assigned chapter alone "
        "and write down several questions. This private preparation gives the student time to identify confusing "
        "ideas without pressure from classmates. A later discussion can then focus on those specific difficulties "
        "instead of repeating the entire chapter. Independent study therefore supports purposeful collaboration: "
        "it helps learners arrive with clearer questions and makes the shared session more productive."
    )
    call = configure(monkeypatch, [draft, {"addition": addition}])
    result, _ = await generator.generate_reading_exercise(level="cet6", exercise_type="careful_reading")
    assert call.await_count == 2
    assert "containing addition" in call.await_args.args[2]
    prompt = call.await_args.args[3]
    repair = json.loads(prompt.split("\nPASSAGE ADDITION DATA:\n", 1)[1])
    assert repair["measured_total_words"] == 354
    assert repair["word_delta_to_target"] == 76
    assert (repair["addition_min_words"], repair["addition_max_words"]) == (46, 106)
    assert "46-106 words; aim for 76 words" in prompt
    expected = deepcopy(original)
    expected["passages"][0]["text"] += "\n\n" + addition
    assert result.model_dump() == expected
    assert draft == original
    assert 400 <= word_count(result.passages[0].text) <= 460
    generator.validate_evidence(result)


@pytest.mark.asyncio
@pytest.mark.parametrize("revision,expected_calls", [
    ({"addition": "A useful explanation.", "questions": []}, 2),
    ({"text": "A useful explanation."}, 2),
    ({"addition": " \n "}, 2),
    ({"addition": ["A useful explanation."]}, 2),
    ({"addition": "12345."}, 2),
    ({"addition": "中文说明。"}, 2),
    ({"addition": "This example clarifies the existing argument."}, 3),
])
async def test_addition_requires_exact_shape_progress_strict_validation_and_three_call_limit(monkeypatch, revision, expected_calls):
    draft = payload("careful_reading")
    quote = draft["questions"][0]["evidence"]
    draft["passages"][0]["text"] = quote + " practice" * (354 - word_count(quote))
    call = configure(monkeypatch, [draft, revision, revision])
    with pytest.raises(ValueError, match="正文长度修复"):
        await generator.generate_reading_exercise(level="cet6", exercise_type="careful_reading")
    assert call.await_count == expected_calls


@pytest.mark.asyncio
@pytest.mark.parametrize("initial,revised", [(292, 370), (600, 572)])
async def test_improving_passage_repair_uses_third_call_with_latest_text_and_delta(monkeypatch, initial, revised):
    drafts = []
    for count in (initial, revised, 430):
        draft = payload("careful_reading")
        quote = draft["questions"][0]["evidence"]
        draft["passages"][0]["text"] = quote + " practice" * (count - word_count(quote))
        drafts.append(draft)
    responses = [drafts[0]]
    for previous, draft in zip(drafts, drafts[1:]):
        if initial < 400:
            addition = " ".join(["practice"] * (word_count(draft["passages"][0]["text"]) - word_count(previous["passages"][0]["text"])))
            draft["passages"][0]["text"] = previous["passages"][0]["text"] + "\n\n" + addition
            responses.append({"addition": addition})
        else:
            responses.append({"passages": draft["passages"]})
    call = configure(monkeypatch, responses)
    result, _ = await generator.generate_reading_exercise(level="cet6", exercise_type="careful_reading")
    assert call.await_count == 3
    marker = "\nPASSAGE ADDITION DATA:\n" if initial < 400 else "\nPASSAGE REPAIR DATA:\n"
    repair = json.loads(call.await_args_list[2].args[3].split(marker, 1)[1])
    assert repair["passages"] == drafts[1]["passages"]
    assert repair["read_only_questions"] == drafts[0]["questions"]
    assert repair["measured_total_words"] == revised
    assert repair["word_delta_to_target"] == 430 - revised
    assert result.model_dump() == drafts[2]
    generator.validate_evidence(result)


@pytest.mark.asyncio
@pytest.mark.parametrize("failure,expected_calls", [("no_improvement", 2), ("evidence", 2), ("limit", 3)])
async def test_passage_retry_requires_improvement_and_evidence_and_never_exceeds_three(monkeypatch, failure, expected_calls):
    first = payload("careful_reading")
    quote = first["questions"][0]["evidence"]
    first["passages"][0]["text"] = quote + " practice" * (600 - word_count(quote))
    second = deepcopy(first)
    second["passages"][0]["text"] = quote + " exercise" * (
        (600 if failure == "no_improvement" else 572) - word_count(quote)
    )
    if failure == "evidence":
        second["passages"][0]["text"] = second["passages"][0]["text"].replace("independent", "collaborative")
    third = deepcopy(first)
    third["passages"][0]["text"] = quote + " practice" * (500 - word_count(quote))
    call = configure(monkeypatch, [first, {"passages": second["passages"]}, {"passages": third["passages"]}])
    with pytest.raises(ValueError, match="正文长度修复"):
        await generator.generate_reading_exercise(level="cet6", exercise_type="careful_reading")
    assert call.await_count == expected_calls


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", [
    "unchanged", "still_long", "evidence", "label", "question", "missing_passage", "bad_text", "bad_json",
])
async def test_bad_passage_repair_fails_immediately_and_is_never_saved(reading_api, monkeypatch, failure):
    bad = payload("careful_reading")
    bad["passages"][0]["text"] += " practice" * (431 - word_count(bad["passages"][0]["text"]))
    revision = {"passages": deepcopy(bad["passages"])}
    revision["passages"][0]["text"] = " ".join(revision["passages"][0]["text"].split()[:325])
    if failure == "unchanged":
        revision["passages"] = deepcopy(bad["passages"])
    elif failure == "still_long":
        revision["passages"][0]["text"] = bad["passages"][0]["text"] + " More."
    elif failure == "evidence":
        revision["passages"][0]["text"] = revision["passages"][0]["text"].replace("independent", "collaborative")
    elif failure == "label":
        revision["passages"][0]["label"] = "Replacement"
    elif failure == "question":
        revision["questions"] = [{"q_no": 46, "answer": "D"}]
    elif failure == "missing_passage":
        revision["passages"] = []
    elif failure == "bad_text":
        revision["passages"][0]["text"] = None
    call = configure(monkeypatch, [bad, revision])
    if failure == "bad_json":
        call.side_effect = [json.dumps(bad), '{"passages":']
    client = SimpleNamespace(close=AsyncMock())
    monkeypatch.setattr(generator, "AsyncOpenAI", Mock(return_value=client))
    response = await reading_api.post("/api/reading/exercises", json={"level": "cet4", "exercise_type": "careful_reading"})
    assert response.status_code == 502, response.text
    assert response.json()["detail"]
    assert call.await_count == 2
    client.close.assert_awaited_once()
    assert (await reading_api.get("/api/reading/exercises?source=ai&level=cet4")).json() == []


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["evidence", "missing_tag"])
async def test_length_with_another_failure_keeps_full_json_repair(monkeypatch, failure):
    good = payload("careful_reading")
    bad = deepcopy(good)
    bad["passages"][0]["text"] += " practice" * 200
    if failure == "evidence":
        bad["questions"][0]["evidence"] = "This quote does not occur in the original passage."
    else:
        del bad["questions"][0]["ability_tags"]
    call = configure(monkeypatch, [bad, good])
    result, _ = await generator.generate_reading_exercise(level="cet4", exercise_type="careful_reading")
    assert "\nREPAIR DATA:\n" in call.await_args_list[1].args[3]
    assert result.model_dump() == good


@pytest.mark.asyncio
async def test_malformed_json_repair_keeps_full_raw_output(monkeypatch):
    raw = '{"exercise_type":"careful_reading","title":"Incomplete"'
    good = payload("careful_reading")
    call = configure(monkeypatch, [])
    call.side_effect = [raw, json.dumps(good)]
    result, _ = await generator.generate_reading_exercise(level="cet4", exercise_type="careful_reading")
    repair = json.loads(call.await_args_list[1].args[3].split("\nREPAIR DATA:\n", 1)[1])
    assert repair["previous_output"] == raw
    assert repair["validation_errors"][0]["message"]
    assert result.model_dump() == good


@pytest.mark.asyncio
async def test_missing_key_has_actionable_message(reading_api, monkeypatch):
    monkeypatch.setattr(generator.settings, "openai_api_key", "")
    response = await reading_api.post("/api/reading/exercises", json={"level": "cet4", "exercise_type": "careful_reading"})
    assert response.status_code == 503 and "主 API 密钥" in response.json()["detail"]


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [None, 401, 402, 403])
@pytest.mark.parametrize("passage_repair", [False, True])
async def test_generator_uses_resolved_route_closes_client_and_never_retries_provider_errors(monkeypatch, status, passage_repair):
    route = TextModel(api_key="route-test-key", base_url="https://provider.invalid/v1", model="route-model")
    resolver = Mock(return_value=route)
    monkeypatch.setattr(generator, "settings", SimpleNamespace(text_model=resolver))
    client = SimpleNamespace(close=AsyncMock())
    constructor = Mock(return_value=client)
    monkeypatch.setattr(generator, "AsyncOpenAI", constructor)
    call = AsyncMock(return_value=json.dumps(payload("careful_reading")))
    monkeypatch.setattr(generator, "_call", call)
    responses = []
    if passage_repair:
        long_draft = payload("careful_reading")
        long_draft["passages"][0]["text"] += " practice" * 200
        responses.append(json.dumps(long_draft))
    if status:
        response = httpx.Response(status, request=httpx.Request("POST", route.base_url))
        error = httpx.HTTPStatusError("provider refused", request=response.request, response=response)
        call.side_effect = responses + [error]
        with pytest.raises(httpx.HTTPStatusError) as caught:
            await generator.generate_reading_exercise(level="cet4", exercise_type="careful_reading")
        assert caught.value is error
    else:
        call.side_effect = responses + [json.dumps(
            {"passages": payload("careful_reading")["passages"]} if passage_repair else payload("careful_reading")
        )]
        result, model = await generator.generate_reading_exercise(level="cet4", exercise_type="careful_reading")
        assert result.title == "Learning habits" and model == route.model
    resolver.assert_called_once_with()
    constructor.assert_called_once_with(api_key=route.api_key, base_url=route.base_url, timeout=90, max_retries=0)
    assert call.await_count == (2 if passage_repair else 1)
    assert call.await_args.args[:2] == (client, route.model)
    client.close.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("content", [None, "", '{"answer": "B"}'])
async def test_reading_call_requests_json_without_thinking_or_reasoning_fallback(content):
    message = SimpleNamespace(content=content, reasoning_content="private reasoning must never become an answer")
    create = AsyncMock(return_value=SimpleNamespace(choices=[SimpleNamespace(message=message)]))
    client = SimpleNamespace(base_url="https://api.deepseek.com/v1", chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    result = await generator._call(client, "deepseek-chat", "Author", "Generate")
    assert result == (content or "")
    assert create.await_args.kwargs["response_format"] == {"type": "json_object"}
    assert create.await_args.kwargs["extra_body"] == {"thinking": {"type": "disabled"}}
    assert create.await_args.kwargs["model"] == "deepseek-chat"


@pytest.mark.parametrize("change", ["duplicate_answer", "two_letters", "duplicate_blank"])
def test_invalid_cloze_contract(change):
    data = payload("banked_cloze")
    if change == "duplicate_answer":
        data["questions"][1]["answer"] = "A"
    elif change == "two_letters":
        data["questions"][0]["answer"] = "AB"
    else:
        data["passages"][0]["text"] += " [26]"
    with pytest.raises(ValidationError):
        GeneratedReadingExercise.model_validate(data, context={"level": "cet4"})
