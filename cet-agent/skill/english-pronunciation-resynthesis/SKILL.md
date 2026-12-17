---
name: english-pronunciation-resynthesis
description: Produce an authorized learner's own-voice reference-prosody listening example using validated aligned pitch and duration evidence; not phoneme replacement, unrestricted voice cloning or a substitute for a standard recording.
---

# Same-speaker reference prosody

Use only the current browser's owned recording and selected same-text reference. Reject missing or mismatched word boundaries, octave jumps, and excessive local time stretching. A `pitch` mode preserves original timing; a `prosody` mode also changes durations and bounded relative energy toward the reference.

Keep speaker-relative pitch centered in their measured range. Never invent voiced frames over unvoiced reference gaps. Validate finite, increasing time maps, safe duration ratios, finite output samples and peak amplitude before returning WAV.

The result is a prosody listening example in the learner's voice. Original articulation is retained: an incorrect consonant or vowel is not repaired by PSOLA. Provide the independently playable reference recording alongside the original and resynthesis. Do not send recordings to a text model or write them into source control.

Record algorithm/mode, selected reference and this skill's SHA-256 version. Constraints run in code; this file documents the contract, not a promise that a text instruction can enforce it.
