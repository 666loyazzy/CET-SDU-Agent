"""Material identities for whole-section legacy and independent passage attempts."""
import json


def attempt_units(attempt):
    def decode(raw):
        try:
            value = json.loads(raw)
            return value if isinstance(value, dict) else {}
        except (ValueError, TypeError):
            return {}
    result, payload = decode(attempt.result_json), decode(attempt.payload_json)
    passage = result.get("passage_index") or payload.get("passage_index")
    if passage in (1, 2):
        return {(attempt.exercise_id, passage)}
    if result.get("exercise_type") == "careful_reading":
        # Legacy full submissions cover both passages; missing details are conservative.
        return {(attempt.exercise_id, 1), (attempt.exercise_id, 2)}
    return {(attempt.exercise_id, 0)}
