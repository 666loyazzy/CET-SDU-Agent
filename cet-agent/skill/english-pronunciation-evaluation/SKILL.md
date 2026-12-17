---
name: english-pronunciation-evaluation
description: Explain server-measured English prosody grades and their evidence; use for fixed-script word stress, sentence stress, intonation and rhythm feedback, not text-only phoneme scoring or exam grading.
---

# Evidence-bound evaluation

The Python harness, not the model, computes the total and component grades. Never add or change a score, fill missing dimensions, infer word omissions from forced alignment, or claim phoneme correctness without an acoustic assessment model.

Read `exercise`, `alignment`, `quality`, immutable `score`, and `facts`. Bind every measured observation to existing `evidence_ids`. Stay within the current exercise context. An unavailable alignment requires focus `alignment`; do not judge stress or pauses. An uncertain fact stays uncertain. Missing F0 at unvoiced consonants is normal.

Return only the harness JSON schema. Do not put numeric measurements, grades, accuracy percentages, or exam labels in narrative fields; the server renders actual values beside the selected evidence. No additional fields or fabricated evidence IDs. Do not claim to have heard raw audio: the text model receives structured evidence only.

Compare only matching exercise, extraction parameters, score version and reference. Separate measured changes from ability claims. A synthesized example and a learner-selected reference are not certified human gold labels.

Method references: Microsoft pronunciation assessment distinguishes phoneme accuracy, completeness, fluency and prosody; SpeechOcean762 uses separate human labels at phone, word and utterance levels. The present local score evaluates reference prosody and explicit engineering target rules only, not those unavailable labels. See `research/source-ledger.csv` for audited sources.
