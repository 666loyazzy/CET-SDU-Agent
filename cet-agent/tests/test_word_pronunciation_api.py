import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from backend.api import word_pronunciation as api
from speech_service.word_catalog import detail

BASE = "/api/pronunciation"


@pytest.fixture
def clients(tmp_path, monkeypatch):
    monkeypatch.setattr(api.settings, "data_dir", tmp_path)
    for key in ("openai_api_key", "pronunciation_api_key", "writing_api_key", "judge_openai_api_key"):
        monkeypatch.setattr(api.settings, key, "")
    api.initialize()
    app = FastAPI()
    app.include_router(api.router, prefix="/api")
    with TestClient(app) as a, TestClient(app) as b:
        a.get(BASE + "/word-memory")
        b.get(BASE + "/word-memory")
        yield a, b


@pytest.fixture
def measured(monkeypatch):
    state = {"total": 65, "key": "test-same-word-same-reference-v1"}

    async def measure(data, word, on_trace):
        item = detail(word)
        trace = [{"id": "word.score", "status": "completed", "started_at": 1, "finished_at": 2}]
        on_trace(trace)
        return {
            "word": item,
            "reference": {"sha256": item["reference_sha256"]},
            "duration_s": 1,
            "quality": {"warnings": []},
            "chart": {},
            "phonemes": [],
            "score": {
                "version": "test-v1",
                "total": state["total"],
                "status": "scored",
                "label": "单词跟读分",
                "comparison_key": state["key"],
                "components": [
                    {
                        "code": "duration",
                        "label": "整体时长",
                        "value": 60,
                        "weight": 0.2,
                        "detail": "test",
                    }
                ],
            },
            "findings": [
                {
                    "id": "duration-1",
                    "code": "duration",
                    "label": "时长",
                    "evidence": "实测时长较参照长。",
                    "action": "对照节奏跟读。",
                    "start_s": 0.1,
                    "end_s": 0.9,
                    "priority": 50,
                }
            ],
            "trace": trace,
        }

    monkeypatch.setattr(api, "measure", measure)
    return state


def submit(client, **data):
    response = client.post(
        BASE + "/word-analyses",
        data={"word": "challenge", "book": "cet4", "read_confirmed": "true", **data},
        files={"file": ("fixture.wav", b"controlled audio fixture", "audio/wav")},
    )
    assert response.status_code == 202, response.text
    return response.json()["id"]


def test_catalog_pagination_search_and_references(clients):
    a, _ = clients
    book = a.get(BASE + "/words?book=cet4&page_size=7").json()
    assert book["total"] == 4543 and len(book["items"]) == 7
    assert a.get(BASE + "/words?book=cet6").json()["total"] == 3991
    exact = a.get(BASE + "/words?q=challenge").json()["items"][0]
    assert exact["en"] == "challenge" and exact["ipa"] and exact["phones"]
    assert exact["phoneme_tips"] and exact["reference_available"]
    audio = a.get(exact["reference_url"])
    assert audio.status_code == 200 and audio.content.startswith(b"fLaC")
    assert a.get(BASE + "/word-references/unknownwordhere").status_code == 404
    assert a.get(BASE + "/words?page_size=9999").status_code == 422


def test_practice_privacy_advice_and_deletion(clients, measured):
    a, b = clients
    identity = submit(a)
    item = a.get(BASE + "/word-practices/" + identity).json()
    assert item["status"] == "completed", item
    assert item["result"]["coaching"]["evidence_ids"] == ["duration-1"]
    assert item["trace"][-1]["id"] == "memory.update"
    assert a.get(item["audio_url"]).content == b"controlled audio fixture"
    assert b.get(BASE + "/word-practices/" + identity).status_code == 404
    assert b.get(item["audio_url"]).status_code == 404
    assert (
        b.post(
            BASE + f"/word-practices/{identity}/coach", json={"question": "怎么练？"}
        ).status_code
        == 404
    )
    assert b.delete(BASE + "/word-practices/" + identity).status_code == 404
    coached = a.post(
        BASE + f"/word-practices/{identity}/coach", json={"question": "怎么练？"}
    ).json()
    assert coached["source"] == "local" and len(coached["steps"]) >= 2
    memory = a.get(BASE + "/word-memory").json()
    assert memory["facts"][0]["source_id"] == identity
    assert memory["review_words"][0]["word"] == "challenge"
    assert a.get(BASE + "/words?focus=difficult").json()["total"] == 1
    a.delete(BASE + "/word-practices/" + identity)
    assert a.get(BASE + "/word-memory").json()["facts"] == []
    assert a.get(item["audio_url"]).status_code == 404


def test_memory_off_clear_and_comparability(clients, measured):
    a, _ = clients
    first = submit(a)
    measured["total"] = 80
    second = submit(a)
    comparison = a.get(BASE + "/word-practices/" + second).json()["result"]["comparison"]
    assert comparison == {"previous_id": first, "previous_score": 65, "change": 15}
    measured["key"] = "different-reference-or-algorithm"
    third = submit(a)
    assert "comparison" not in a.get(BASE + "/word-practices/" + third).json()["result"]
    a.put(BASE + "/word-memory", json={"enabled": False})
    submit(a)
    a.put(BASE + "/word-memory", json={"enabled": True})
    assert a.get(BASE + "/word-memory").json()["facts"] == []
    submit(a)
    assert len(a.get(BASE + "/word-memory").json()["facts"]) == 1
    a.put(BASE + "/word-memory", json={"clear": True})
    assert a.get(BASE + "/word-memory").json()["facts"] == []
    assert a.get(BASE + "/word-practices").json()["total"] == 5


def test_failed_analysis_keeps_trace_and_no_memory(clients, monkeypatch):
    a, _ = clients

    async def fail(data, word, on_trace):
        on_trace([{"id": "audio.quality", "status": "failed", "message": "录音过轻"}])
        raise HTTPException(422, "录音过轻")

    monkeypatch.setattr(api, "measure", fail)
    identity = submit(a)
    result = a.get(BASE + "/word-practices/" + identity).json()
    assert result["status"] == "failed" and result["error"] == "录音过轻"
    assert result["trace"][0]["status"] == "failed"
    assert a.get(BASE + "/word-memory").json()["facts"] == []


def test_unconfirmed_wrong_book_and_cross_origin_rejected(clients, measured):
    a, _ = clients
    audio = {"file": ("test.wav", b"test", "audio/wav")}
    assert (
        a.post(
            BASE + "/word-analyses", data={"word": "challenge", "book": "cet4"}, files=audio
        ).status_code
        == 422
    )
    assert (
        a.post(
            BASE + "/word-analyses",
            data={"word": "../../secret", "book": "cet4", "read_confirmed": "true"},
            files=audio,
        ).status_code
        == 404
    )
    assert (
        a.put(
            BASE + "/word-memory",
            json={"enabled": False},
            headers={"Origin": "https://elsewhere.example"},
        ).status_code
        == 403
    )


def test_scoped_word_memory_and_comparison_for_shared_word(clients, measured):
    a, _ = clients
    four = BASE + "/word-memory?book=cet4"
    six = BASE + "/word-memory?book=cet6"
    first = submit(a)
    assert a.get(six).json()["facts"] == []
    assert a.get(BASE + "/words?book=cet6&focus=difficult").json()["total"] == 0
    second = submit(a, book="cet6")
    assert "comparison" not in a.get(BASE + "/word-practices/" + second).json()["result"]
    a.put(six, json={"goal": "六级重点"})
    assert a.get(four).json()["goal"] == ""
    a.put(six, json={"clear": True})
    assert a.get(six).json()["facts"] == []
    assert a.get(four).json()["facts"][0]["source_id"] == first
    a.put(four, json={"enabled": False})
    assert a.get(six).json()["enabled"] is True
    a.put(BASE + "/word-memory", json={"enabled": False})
    assert a.get(six).json()["enabled"] is False


def test_word_detail_respects_membership(clients):
    a, _ = clients
    assert a.get(BASE + "/words/wildfire?book=cet6").status_code == 200
    assert a.get(BASE + "/words/wildfire?book=cet4").status_code == 404
