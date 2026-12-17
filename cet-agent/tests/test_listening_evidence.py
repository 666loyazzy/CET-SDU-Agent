import json
from types import SimpleNamespace
import pytest
from backend.listening.evidence import sentences, existing_evidence, utf16_offset, locate_with_model
from backend.api.listening_evidence import clip_for


def test_offsets_structure_and_ambiguous_quotes():
    text = "M: Dr. Smith paid 3.15.  Again!\nW: Again!\n\n😀 End."
    parts = sentences(text)
    assert [p["text"] for p in parts] == ["Dr. Smith paid 3.15.", "Again!", "Again!", "😀 End."]
    assert all(text[p["start"]:p["end"]] == p["text"] for p in parts)
    assert utf16_offset(text, len(text)) == len(text) + 1
    assert existing_evidence(text, [{"q_no": 1, "evidence": "Again!"}], 1, parts) is None
    assert existing_evidence(text, [{"q_no": 1, "evidence": "Invented quote"}], 1, parts) is None


def test_clip_requires_unique_existing_file(tmp_path):
    folder = tmp_path / "1_segments"
    folder.mkdir()
    (folder / "one.mp3").write_bytes(b"audio")
    clip = {"kind": "transcript", "text": "M: Hello there.", "index": 0, "filename": "one.mp3"}
    passage = SimpleNamespace(id=1, audio_path=str(tmp_path / "full.mp3"), audio_segments_json=json.dumps([clip]))
    assert clip_for(passage, "Hello there.", "ai")["index"] == 0
    assert clip_for(passage, "Hello there.", "exam") is None
    passage.audio_segments_json = json.dumps([clip, clip])
    assert clip_for(passage, "Hello there.", "ai") is None


@pytest.mark.asyncio
@pytest.mark.parametrize("ids", [[9], [], [1, 1], [True]])
async def test_model_cannot_invent_sentence_ids(monkeypatch, ids):
    class Client:
        async def stream(self, *, messages, system):
            yield json.dumps({"sentence_ids": ids, "reason": "A reason"})
    monkeypatch.setattr("backend.listening.evidence.get_llm_client", lambda: Client())
    with pytest.raises(ValueError):
        await locate_with_model("A sentence.", {}, sentences("A sentence."))
