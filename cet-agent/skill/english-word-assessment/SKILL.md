---
name: english-word-assessment
description: Measure an isolated English word against its fixed audio reference and expose bounded acoustic evidence.
---

# Word reference comparison

Run the code-enforced sequence: word.validate, audio.decode, audio.quality, reference.decode,
reference.quality, praat.extract, text.align, word.compare, word.score, chart.validate.
Record actual start/end timestamps and the SHA-256 of this document. A failed stage stops
execution; skipped measurements stay skipped. Never manufacture a completion event.

Keep CMU vowel stress digits in expected metadata. Strip them only for the installed
PocketSphinx alignment dictionary. Forced alignment estimates boundaries under the supplied
text; it does not establish which word was spoken or supply phone posterior accuracy.

Measure word duration, relative vowel-nucleus timing and energy, median-centered semitone
contours, and normalized MFCC/DTW distance. Include only available dimensions and normalize
their weights. A single vowel has no between-syllable timing/energy score. Do not interpolate
pitch across unvoiced gaps. Waveform extrema, F0 and energy must come from decoded samples.

Withhold total for unusable reference, silence, substantial clipping, narrowband tone,
noise-only concern, incomplete phone alignment, or large acoustic mismatch. A mismatch
suggests checking the selected word; it is not a recognized wrong word or an identified
phoneme substitution. Missing pitch excludes that dimension rather than inventing a value.

The label is 单词跟读分. It is a versioned engineering reference-match index, not a
calibrated human grade, exam score, intelligibility measure, or pronunciation probability.
The comparison_key includes word, stressed phones, reference audio digest, extraction
parameters, score version, available dimension codes and this skill's actual text digest.

Findings have stable evidence_ids, measured intervals and practical replay actions. Explain
segment differences without inventing tongue placement, substitutions, omissions or disease.
Owned-voice resynthesis adjusts prosody only, using learner audio and measured reference
timing/pitch. Label it 原声韵律练习 and reject a recording that does not match its analysis.
