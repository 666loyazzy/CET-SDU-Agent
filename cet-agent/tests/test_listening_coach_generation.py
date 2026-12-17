import json
import pytest
from pydantic import ValidationError
from backend.listening import coach
from test_listening_practice import training_pack

def test_training_contract_rejects_false_evidence_and_repeated_transfer():
    pack = training_pack()
    pack["training"]["evidence"] = "Not in the supplied transcript."
    with pytest.raises(ValidationError):
        coach.TrainingPack.model_validate(pack)
    pack = training_pack()
    pack["transfer"] = pack["training"].copy()
    with pytest.raises(ValidationError):
        coach.TrainingPack.model_validate(pack)

@pytest.mark.asyncio
async def test_generator_uses_real_client_signature_and_retries_invalid_json(monkeypatch):
    class FakeClient:
        calls = 0
        async def stream(self, messages, system):
            self.calls += 1
            assert "reported_unknown_words" in messages[0]["content"]
            yield "invalid" if self.calls == 1 else json.dumps(training_pack(), ensure_ascii=False)
    client = FakeClient()
    monkeypatch.setattr(coach, "get_llm_client", lambda: client)
    result = await coach.generate_training({
        "cause": "vocabulary", "unknown_words": ["research"], "question": {},
        "transcript": "Research helps people.",
    }, "cet4")
    assert result["transfer"]["answer"] == "C"
    assert client.calls == 2
