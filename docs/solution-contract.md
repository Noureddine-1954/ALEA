# Mathematical solution contract 1.0

The solver exposes its application-owned record through `solve(...).solution()`.
Serialize with `solution.dumps()` and read with `Solution.loads(raw)`.
Serialization sorts object keys, preserves step order and emits UTF-8-compatible
JSON. Read a CLI response's `solution` member to get the same record.
The schema defines wire shapes. The Python codec also checks numeric domains,
tree and distribution normalization, citations, authorization, backward
dependencies and final-result consistency. The decoder rejects unknown fields,
duplicate members and unknown versions. Structural validity alone cannot
authenticate a file's author. [Schema](solution-v1.schema.json) ·
[Complete mock solution](solution-v1-example.json)

```sh
alea solve --demo win --format json
alea solve --demo win --format json --no-rag
alea solve --no-tools --no-rag --policy experimental --format json 'Explain an event.'
alea solve --demo win
```

## Fields and semantics

| Fields | Meaning |
| --- | --- |
| question, language, concepts, assumptions | Original input, configured response language, linked IDs from reference curriculum v0.1.0, and stated modeling assumptions. Language detection and syllabus classification are outside this projection. |
| mathematical_model | Recorded target, unit, evidence, modeling citation, final formula and resolved named parameters. Each preceding step retains its own formula and parameters. An absent grounding leaves its text fields empty. |
| steps, answer_ref | Dispatches in execution order, including failed attempts, identified by attempt and step ID. Each records tool ID and version, parameters, backward dependencies, notation, citation, result, error and check outcome. A disabled detailed trace leaves parameters null. |
| result, origin, verification, interpretation | Final mathematical object, its source, application check outcome and interpretation status. A direct response has model provenance, including when grounded in retrieved sources. Only an actual checked tool step supplies a checked final calculation. |
| retrieved, citations | Retrieved bibliographic records and actually used citation IDs. A source-free calculation can still be checked. |
| status, issue, warnings, limitations | Overall disposition, clarification or failure message, repair feedback and interpretation limits. |
| resources, provider, model_id, attempts, execution_status | Selected tool catalog, candidates, retrieval setting, available concept count, corpus fingerprint, answer policy, provider identity, configured model, attempt count and legacy outcome. A null concept count means inventory was not measured. Zero means no usable concepts. An inventory with zero selected hits or calls can still have available resources. |
| graphs, extensions | Ordered declarative graph requests and an empty reserved extension array. Future uncertainty payloads require a schema revision and defined producer. |

| Solution status | When produced |
| --- | --- |
| solved | A checked result or a direct answer admitted by the selected policy. |
| partially_solved | A checked intermediate from the last attempt survives a resource or validation failure. The final result is absent. |
| ambiguous | An explicit provider stop identifies competing interpretations. |
| insufficient_information | An explicit or legacy clarification requests information or confirmation. |
| invalid_premises | An explicit provider stop identifies a conflict. Interpretation remains unverified. |
| out_of_scope | The solver reports unsupported scope. |
| execution_failure | Backend failure, policy rejection, failed invariant or an unresolved resource/validation failure. |

The verified policy accepts cited theoretical prose subject to the existing
numeric-claim screen. The experimental policy permits uncited direct responses.
Both carry unverified interpretation. The allowed verification labels are
`calculation_checked`, `unverified`, `incomplete` and `failed`. Repair attempts
have separate step namespaces.

## Values and graphics

Exact integers use JSON integers. Consumers must preserve integer precision.
Reduced rationals have a signed numerator and positive denominator. Approximate
values have a finite decimal string, rounding convention and optional absolute
tolerance. Executed floats use their shortest round-trip decimal representation.
Tolerance is null unless supplied. The codec bounds decimal magnitude exponents
to 10,000. Symbolic math and LaTeX are inert text. Undefined values and signed
infinities have explicit tags. Null interval bounds mean unbounded ends.

The result union includes probabilities, counts, moments, densities, scalars,
intervals, sets, ordered sequences, tables, finite discrete distributions,
decisions and theoretical statements. Inline graph data can specify normalized
PMF bars, ordered PDF/CDF samples, rooted probability trees with conditional
masses, histogram bins, convergence observations, density shading and labeled
curve comparisons. Curve checks validate samples locally. Full function
normalization or convergence cannot be established from an arbitrary finite
sample. Stage 03 emits empty graph lists unless an application consumer
constructs specifications.

The saved example uses the mock die demonstration. Text rendering, CLI exit
codes and the existing JSON envelope retain their prior interfaces. Trace
display flags affect the legacy view. The canonical member retains the
recorded mathematical steps. Provider schemas accept plans, direct responses
and stop reasons. The application alone assigns resource, execution and
verification fields.

## Stage 04.5 provider plans

References keep the existing form `{"ref":"prior"}`. A zero-based
`path` projects fields of a tuple or rows of a finite law. For example,
`{"ref":"law","path":[0,1]}` selects the first row's mass. Tuple shapes
and declared types are checked before execution. Lengths of variable
results are checked when resolving the reference. All references point
to earlier steps within the same attempt, including shared results.

A consumer of rational inputs can explicitly use
`{"ref":"quantile","path":[],"as":"binary_fraction"}`. This represents
the binary64 value as its exact dyadic fraction for the next tool.
Approximation provenance propagates to dependent steps. A rational
scalar derived from such input serializes as a decimal approximation in
the canonical solution. Structured results retain their exact dyadic
representation and carry an approximation limitation. The legacy trace
retains its dependency IDs and includes detailed projections and conversions.
The canonical v1.0 record keeps step dependency IDs and records the details
in its existing limitations. Legacy scalar JSON still carries the fraction
as evaluated, with `result_precision` indicating approximation.

A ready plan can declare typed conditions by step, such as
`{"step":"draw","premise":"sampling","value":"without_replacement"}`.
The checks compare the declaration with the mathematical meaning of the
chosen operation. They cover sampling, independence and identical trial
probabilities, geometric counting convention, rate versus scale, normal
spread, selected event boundaries and result kind. Direct scalar references
also reject known mismatches such as density into a probability parameter,
variance into sigma or exponential scale into rate. Parameter bounds and
probability axioms remain enforced by the tool domains. Stating a condition
does not establish its truth in the original question. A failed check is
repairable feedback and no result is assigned to that attempt.

The structured provider schema uses one ready-plan shape with an empty
conditions array when no typed premises apply and nullable grounding when
available. The parser accepts older plans that omit these members. Legacy
clarification, unsupported and execution error statuses remain available.
A final exhausted invalid plan yields validation failure. A failed step
after checked steps may yield a partial solution under the existing rules.
