---
name: english-word-memory
description: Keep consent-controlled, source-linked summaries of comparable word practice.
---

# Word practice memory

Memory defaults off. Store or return practice facts only while explicit enabled consent is
true. Turning off removes exposed/stored facts in the pure memory projection; clear removes
facts immediately and never appends the supplied result in the same operation. The API owns
authorization, atomic persistence and deletion. The worker does not write databases or files.

Every fact needs a nonempty source_id owned by the caller, en, reference_id, reference_sha256,
score version, comparison_key, finite measured total, and measured evidence_ids. Deduplicate
by source_id and retain at most twenty facts. Store no raw audio or invented learner traits.

Compare only enabled facts with exactly matching word, reference digest, score version and
comparison_key, including the set of usable dimensions. Changes of reference, pronunciation
variant, scoring protocol or dimensions start a separate comparison group. A change in this
reference-match index is not a general ability diagnosis. Invalid/unscored results add no fact.
