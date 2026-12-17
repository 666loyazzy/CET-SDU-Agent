---
name: vocabulary-assessment
description: Estimate recognition within the current CET word list using auditable stratified sampling and owner-private evidence.
---

# Current-list vocabulary check

The server samples eighteen distinct words without replacement across three equal catalogue
position bands crossed with the current owner's verified/unverified groups. Position bands
are sampling partitions, not calibrated frequency or difficulty levels. Every nonempty group
is sampled, including verified words. Group population and sample sizes determine weights;
never treat an untested verified group as perfectly known. Up to six additional reverse-choice
checks can confirm sampled words; these checks never enter the size estimator.

Use four dictionary-derived choices and an explicit unknown response. Keep answer keys,
future questions and random seeds on the server. No correctness feedback is released before
completion. A repeated answer is immutable and returns its recorded response; it does not
create another observation. Different owners cannot access each other's sessions or memory.

For each sampling group compute population_size * (correct - wrong/3) / sample_size.
Unknown responses contribute zero. Sum and bound the estimate to the current eligible
catalogue. This correction assumes random four-way guessing among attempted unknown items;
it is a recognition index, not a calibrated latent vocabulary or general English ability.
Compute finite-population hypergeometric intervals separately for correct and wrong counts.
Bonferroni across both counts and all groups gives simultaneous 95% sampling coverage;
combine their extrema for the corrected total. This interval covers sampling uncertainty,
not item ambiguity, partial knowledge, practice effects or departures from the guessing model.

Only two consecutive correct objective checks on a specific word can enable skipping that
word. One success, a high estimate, or a legacy DEFAULT_USER_ID flag cannot bulk-mark words.
Incorrect/unknown audit responses revoke that word's verified status. Confirmation checks
are repeated retrieval evidence; do not advertise independent guessing probabilities.

Owner-private memory keeps estimate and verified words separately with source IDs. Respect
enabled and skip_verified settings, and clear generations: a test begun before clear/disable
cannot repopulate memory afterward. Disabling memory deletes verified records and hides old
estimates; re-enabling starts fresh. Disabling only skipping preserves evidence and restores
the filtered words. Clear permanently removes the memory projection. Never
write assessment results to the shared legacy Review table or expose them to another owner.

New sessions are limited to six per owner per hour and one active session per owner/book.
Idempotent retries do not consume quota. Active sessions expire after twenty-four hours;
results and verification observations expire after thirty days. Retain at most twenty
sessions per owner, with global caps of two thousand sessions and one thousand stored owners.
Anonymous reads do not create preference records. Capacity errors reject new writes without
revealing another owner's state. API responses containing private data disable caching.

All chat modes receive the current owner's enabled summary in runtime context. For vocabulary
selection, use only the explicit verified skip set, never expand it to the estimated count.
Explain estimates as current CET catalogue word entries, with their interval and actual
sample size. This is not the official syllabus count, word-family size or a VST/LexTALE score.

Research context (format inspiration, not calibration or reused questions):
- Nation/Beglar, Vocabulary Size Test specifications:
  https://www.wgtn.ac.nz/lals/resources/paul-nations-resources/vocabulary-tests/the-vocabulary-size-test/Vocabulary-Size-Test-information-and-specifications.pdf
- LexTALE overview: https://lextale.com/whatislextale.html

The code computes estimates, intervals and memory facts. A language model may explain those
facts and suggest practice; it cannot supply scores, fill missing observations or change filters.
