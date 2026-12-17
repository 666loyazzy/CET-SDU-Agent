# Pronunciation skill entrypoint

The executable harness now loads the versioned skills directly:

- `english-pronunciation-evaluation/SKILL.md`: measured grades, evidence IDs and uncertainty.
- `english-pronunciation-coach/SKILL.md`: schema-bound actionable feedback and conversation scope.
- `english-pronunciation-resynthesis/SKILL.md`: owned-voice pitch/timing/energy constraints.

`backend/pronunciation_harness.py` enforces JSON schema, evidence references and unsupported-claim rejection. `backend/pronunciation_score.py` owns immutable reference-prosody grades. The text model cannot assign or modify grades.
