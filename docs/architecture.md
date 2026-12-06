# ALEA architecture

ALEA is a local probability system with a replaceable language-model planner.
The public web launcher and the terminal share the Python solver. The web
server binds to loopback and accepts requests from its own local origin.

## Question to checked solution

```mermaid
flowchart LR
  subgraph Local["Local ALEA process"]
    Q["Web or terminal question"] --> H["Relevant conversation context"]
    H --> R["BM25 retrieval"]
    C["Authorized course notes"] --> R
    T["Tool registry and applicability"] --> R
    R --> P["Plan request"]
    V["Decode and validate plan"] --> E["Execute typed mathematical steps"]
    V -->|Recoverable within budget| P
    E -->|Recoverable within budget| P
    E --> S["Checked solution and mathematical derivation"]
    S --> G["LaTeX, graph export, exact JSON"]
  end
  subgraph Hosted["Optional hosted inference"]
    W["Cloudflare Worker and quota"] --> M["Groq language model"]
  end
  P --> W
  M -->|Structured plan through gateway| V
```

- **Retrieval.** The corpus indexes locally authorized Markdown. The registry
  independently defines which operations can execute. Notes and tools can be
  disabled separately. Retrieved context and relevant prior turns reach the
  selected provider as part of the planning request.
- **Planning and verification.** The provider proposes bounded JSON steps and
  links to earlier results. Local validators enforce structure, available
  tool signatures, resource limits and compatible mathematical conditions.
  The engine executes exact arithmetic where supported and labels numerical
  approximations. It checks computation invariants and exposes independently
  identified subquestion results. The correctness of the interpretation still
  needs mathematical review.
- **Provider boundary.** The solver depends on a provider interface.
  The Chat Completions adapter supports the anonymous gateway, direct
  authorized providers and local llama.cpp. The explicit mock backend
  supplies scripted plans for offline demonstrations. The Worker forwards
  to one allowlisted model, keeps the key server-side and reserves quota in
  a Durable Object. It has no access to the mathematical executor.

[Deployment and quotas](gateway.md) ·
[Solution contract](solution-contract.md) · [Curriculum mapping](curriculum-audit.md)

## Conversational tutor

The web and terminal call the same tutor entry point. Short social
messages, authored course explanations and bounded practice use local
handling. Lesson citations come from the configured course corpus.
Practice uses public template parameters and exact checked calculations.
The compact practice marker identifies the exercise topic. Answers remain
in the calculation path and appear only when the learner requests correction
or submits an answer. Conversation reset discards the active exercise.

Other questions use the shared solver with a short teaching instruction.
Explicit follow-ups carry a bounded recent context. Graph requests use
the existing typed solution and plotting functions. Scientific A–D
campaigns call the solver without the tutor entry point, and their
question labels and answer keys remain scorer-side.
[Conversation verification](moulinette.md#conversational-pilot)

## Scientific evaluation and reliability

### Moulinette corpus and reference boundary

```mermaid
flowchart LR
  T[Authorized tool registry] --> G[Typed generators for 75 scalar task families]
  C[Course concept taxonomy] --> G
  X[16 authored multi-step compositions] --> G
  G --> I[Independent formula and enumeration oracles]
  I --> J[Seeded, chapter-balanced development JSONL]
  J --> A[Existing paired A–D evaluator]
  H[Frozen curated held-out dataset] -->|separate protocol only| V[Independent review and release evaluation]
  A --> V
```

The catalog has 91 task families across COMB (13), PROB (24), DISCRETE (24)
and CONTINUOUS (30), mapped to 58 distinct course concepts. Scalar task
families are generated from the authorized registry; the multi-step cases are
separately specified compositions, not paraphrases or parameter variants.
Before a case enters a dataset, its answer is checked with an independent
reference implementation that does not import ALEA's registry or mathematics
engine. The five supported stages (8, 100, 500, 1,000 and 5,000 cases) use
fixed seeds and equal chapter allocations. See the complete
[family-to-tool-to-oracle matrix](moulinette-coverage.csv) and the
[reproduction and campaign commands](moulinette.md).

Generated corpora feed the existing A–D paired runner and are development
evidence only. Evaluator keys remain scorer-side. The frozen curated held-out
dataset is not copied into Moulinette and must be run through its separate
predeclared protocol. Numerical agreement is not independently reviewed
mathematical correctness; no model-accuracy claim follows from offline
generation or generator tests.

```mermaid
flowchart TD
  D["Frozen reference questions and family split"] --> P["Paired A–E scheduler"]
  P --> I["Provider or local ALEA solver"]
  I --> C["Trial checkpoints and operational metrics"]
  K["Evaluator-only keys"] --> N["Automatic numerical agreement"]
  C --> N
  C --> H["Independent review of modeling and mathematics"]
  K --> H
  N --> A["Live numerical agreement view"]
  H --> F["Reviewed correctness, coverage and family contrasts"]
  H -->|Reviewed development families only| B["Beta–Bernoulli and calibration"]
  B --> X["Expected answer and abstention losses"]
```

The same runner uses identical scheduled questions across its resource
arms. It records status, latency and reported token use, and flushes
completed trials before publishing their progress. Evaluator keys remain
outside provider requests. Automatic scoring and independent review use
separate denominators. Family grouping accounts for repeated mathematical
patterns, and held-out questions stay outside development calibration.
An illustrative Beta–Bernoulli view is available without an empirical
fit. Runtime reliability observation preserves the solver’s decision.

[Reference protocol](benchmark.md) · [Probability analysis](probabilistic-reasoning.md) ·
[Historical architecture audit](architecture-audit.md)
