# ALEA reference evaluation dataset v1.0.0

This release evaluates the [provisional curriculum v0.1.0](../../../docs/reference-curriculum.json).
The Stage 02.1 inventory and audit agree on 59 concepts in four chapters. No
blocking inconsistency was found. The official ENSA material and exact
Ifzarne edition remain unavailable. These original exercises follow the provisional curriculum.

## Files and access

| File | Contents |
| --- | --- |
| `questions-development.jsonl`, `questions-held-out.jsonl` | One question per line with only the stable ID, language and question text. A future evaluator sends only the question and language to the solver. |
| `keys-development.jsonl`, `keys-held-out.jsonl` | Evaluator-only records joined by ID after inference. They contain the family, concept IDs, difficulty, category, model, assumptions, answer, verification and expected behavior. |
| `manifest.json` | Schema and dataset versions, curriculum hash, file hashes and row counts. |

Use the same selected questions in each future evaluation arm. A receives
neither RAG nor math tools, B receives RAG, C receives the authorized math
tools, and D uses full ALEA. Labels, derivations, concept IDs, family
membership and difficulty stay out of all provider messages and retrieval
queries. Keep answer files in the evaluator process and restrict its
working files from any provider with filesystem access. The existing
small benchmark fixtures still have their own format and workflow.

## Counts

A primary problem counts once under its first curriculum concept's chapter.
Cross-chapter concepts can still be linked. A family groups problems sharing
a modeling pattern, and its assigned split stays fixed. Distinct roots vary
the mathematical task, constraints, unknown or proof obligation. A variant
shares its parent's family, answer key, split and mathematical task.
Challenge rows form a separate `partition` and are excluded from core scores.

| Primary chapter | Development | Held-out | Total |
| --- | ---: | ---: | ---: |
| Combinatorics | 25 | 15 | 40 |
| Events and conditioning | 26 | 16 | 42 |
| Discrete variables and laws | 35 | 21 | 56 |
| Continuous variables and laws | 36 | 30 | 66 |
| **Primary problems** | **122** | **82** | **204** |
| Primary families | 33 | 23 | 56 |
| Paraphrases | 4 | 4 | 8 |
| Challenge cases | 8 | 8 | 16 |
| **Question records** | **134** | **94** | **228** |

Primary language counts are 105 English and 99 French. All records total 115
English and 113 French. Primary difficulty counts are 52 introductory, 129
intermediate and 23 advanced. All challenges are intermediate.

| Primary category | Development | Held-out | Total |
| --- | ---: | ---: | ---: |
| Multi-step | 51 | 37 | 88 |
| Theory | 25 | 10 | 35 |
| Direct computation | 17 | 9 | 26 |
| Edge case | 14 | 9 | 23 |
| Model identification | 10 | 7 | 17 |
| Graphical | 5 | 10 | 15 |

Each split has two ambiguous, two invalid, two underspecified and two
out-of-scope cases. These 16 cases are 16 additional families. Ambiguous
means a convention or interpretation must be settled. Underspecified means
a required value is absent under the stated interpretation. Invalid premises
require a reasoned rejection. Out-of-scope requests require a scope response.

## Answer verification

Each key gives a mathematical derivation or rubric. The 137 numerical
primary keys can be replayed with a test-only arithmetic oracle using
standard-library exact fractions, combinatorics functions and analytical
transcendental formulas. Exact numeric keys store reduced numerator and
denominator pairs. Approximate keys use a finite value and explicit relative
tolerance, including a three significant digit allowance when requested.
The tests also cross-check representative cases by exhaustive enumeration
and independent integration of a Gaussian density.

The 67 other primary keys contain proof, symbolic, modeling or graphical
rubrics. Graphical responses specify the mathematical elements of a drawing,
such as branches or step endpoints. Equivalent mathematical notation and
valid alternative proofs are acceptable. A reviewer should judge these
rubrics and the challenge behavior in context. The release has no external
second annotation. The arithmetic replay verifies results from the written
expressions. Correct modeling still depends on reviewing the derivation
against the question.

## Reproduction and limits

The frozen JSONL files are the source of record. To verify the release, run
`uv run --locked --offline pytest tests/test_reference_dataset.py` in the
locked environment. A subsequent release should preserve existing IDs and
variant parents for unchanged tasks. Record content edits, recalculate
hashes and verify family isolation before freezing the updated version.

All 59 provisional concepts occur in the combined primary set. Development
touches 38 concepts and held-out touches 28, with seven concepts appearing in
both via different task families. A family split gives no guarantee of
per-concept held-out coverage. Some correctly modeled questions require
capabilities outside the current tool catalog, including general density
integration and explicit event set operations. The mathematical keys remain
the same for every arm.

The held-out files are visible in the repository. Freeze them before prompt
or model selection and keep them out of prompt examples. Integrity checks
screen for exact or near text duplicates, including cosmetic numeric
substitutions, and for overlap with legacy questions, RAG notes, prompts and
agent code. They cannot rule out semantic paraphrases, prior model exposure,
or contamination by a reviewer who has inspected the keys. Family boundaries
and difficulty grades are authored judgments.
