# English pronunciation assessment implementation review

## Review contract

- Working title: Evidence-bound pronunciation grading and same-speaker resynthesis.
- Review question: Which public skills and primary methods support practical English feedback without letting a text model invent acoustic grades?
- Intended reader: CET-Agent implementers.
- Retrieval cutoff: 2026-10-28 (Asia/Shanghai).
- Unit of analysis: public SKILL.md, official assessment specification, versioned acoustic method.
- Meaning of all: representative relevant skills and methods, not an exhaustive ecosystem catalogue.

## Scope

- Include: English pronunciation coaching skills; phoneme versus prosody assessment; deterministic reference grading; output harnesses; Praat same-speaker resynthesis.
- Exclude: downloading or training datasets; copying credentials or learner audio; medical claims; classroom/videos; a new account system.
- Date range: primary artifacts available by the cutoff.
- Languages: English and Chinese.
- Source types: official repositories, documentation and papers.
- Known access limits: no configured online speech assessment or voice-cloning provider; existing text API is not an acoustic scorer.

## Comparison axes

1. What the skill actually observes: text, acoustic measurements or audio model output.
2. Which dimensions are genuinely supported and which must stay unavailable.
3. Score provenance, version, reference and quality gates.
4. Executable schema/evidence validation, retries and fallbacks.
5. Resynthesis scope: pitch, timing and energy versus phoneme replacement.

## Planned synthesis

Use public coaching patterns for concise actionable feedback, not as a substitute for an acoustic scorer. Local grades describe measured prosody relative to an explicit reference; phoneme accuracy and completeness stay unassessed. A deterministic harness owns grades and rejects unsupported model claims.

## Deliverables

- Project evaluation/coaching SKILL.md files and executable harness tests.
- Source ledger: research/source-ledger.csv.
- Claim matrix: research/claim-evidence-matrix.csv.
- Updated implementation and verification notes in docs/pronunciation.md.

## Scope amendment (2026-10-28)

The user explicitly removed the principle classroom and prioritized server-computed grades, standard listening references, owned-voice resynthesis and a rewritten output harness. Account/teacher migration remains deferred. Already implemented local waveform preview, goals and conversation persistence stay in scope; no classroom UI, video upload route or new account system is included.
