# M2 course knowledge and retrieval

M0 configuration and the M1 math library remain the foundation. M2 adds the
offline retrieval API, CLI diagnostics, generated coverage map and a development
evaluation. All 15 indexed notes are provisional project explanations.
Fourteen map to the 14 registered M1 tools. The remaining note,
`RV-NET-GAIN-001`, describes how to model the payout and stake. It has no
dedicated implementation. Run `alea coverage --format json` to inspect each
mapping as the corpus changes. Full syllabus coverage awaits the authorized course.

## Development measurements

Using the repository configuration, 16 bilingual questions and its 1,600-unit
context budget, mean source recall was 87.50% at k=1 and 93.75% at k=4.
Both betting questions retrieved equiprobability and net gain at k=4.
The English repeated-letter exercise about BANANA missed the multiset concept
at both cutoffs. Recognizing implicit repetition from the letters in a word
requires more than matching the vocabulary currently indexed.

Reproduce from the repository root after installing the locked environment:

```sh
ALEA_RAG__TOP_K=1 uv run --locked --offline python -m alea.retrieval.evaluate
uv run --locked --offline python -m alea.retrieval.evaluate
```

These figures measure source recall on authored development queries. Weak
matches can still enter the context. The evaluation does not measure tool-plan
validity, exercise-solving accuracy or performance on held-out families.

## M3 handoff

A mock planner can consume the typed hits and candidate schemas, examine
conditions and verification status, and handle empty or budget-limited contexts.
Semantic validation, execution and answer rendering remain M3 work.

## M3 controlled pipeline

The mock provider, strict JSON plan parser, registry executor and deterministic
renderer are implemented in `src/alea/agent/`. The `solve` CLI accepts a quoted
question or stdin. Integration tests cover invalid plans, bounded correction,
attempt isolation, nested references, source authorization, terminal outcomes
and resource limits. The M1 registry and M2 retrieval API are unchanged.

| Scripted target | Computed result | Executed calls |
| --- | --- | --- |
| Win $1 net | 1/3 | Uniform probability |
| Lose the stake | 2/3 | Uniform probability, complement |
| Expected net gain | −1/3 dollar | Two uniform probabilities, expectation |
| Variance of net gain | 8/9 dollar² | Two uniform probabilities, variance |

The biased-die fixture requests face probabilities. The README contains exact
demo commands. Scripted results demonstrate orchestration and exact arithmetic.
Course notes remain provisional. M4 can implement the provider protocol and
measure local inference, grounding, schema compliance and latency. No inference
performance or natural-language accuracy has been measured in M3.
