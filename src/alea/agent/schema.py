"""Build decoding constraints from the same tool signatures used by M3."""

from collections.abc import Mapping, Sequence
from fractions import Fraction
from types import UnionType
from typing import get_args, get_origin

from alea.agent.semantics import CONDITIONS
from alea.registry import TOOL_REGISTRY, Tool
from alea.retrieval import RetrievalResult

Schema = dict[str, object]
TEXT: Schema = {"type": "string"}
INTEGER: Schema = {"type": "integer"}
CONVERSION: Schema = {"enum": [None, "binary_fraction"]}


def _record(**properties: Schema) -> Schema:
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


def _enum(*values: str) -> Schema:
    return {"type": "string", "enum": list(values)}


def _array(items: Schema) -> Schema:
    return {"type": "array", "items": items}


def _literal(annotation: object) -> Schema:
    origin, members = get_origin(annotation), get_args(annotation)
    if annotation is bool:
        return {"type": "boolean"}
    if annotation is int:
        return INTEGER
    if annotation is Fraction:
        return _record(numerator=INTEGER, denominator=INTEGER)
    if origin is UnionType:
        return {"anyOf": [_literal(member) for member in members]}
    if origin is Sequence:
        return _array(_argument(members[0]))
    if origin is tuple:
        # Current distribution rows contain two values of the same exact type.
        # The independent parser checks tuple length and individual positions.
        return _array(_argument(members[0]))
    raise ValueError("Unsupported tool argument annotation")


def _argument(annotation: object) -> Schema:
    return {
        "anyOf": [
            _literal(annotation),
            _record(ref=TEXT),
            _record(
                ref=TEXT,
                path=_array(INTEGER),
                **{"as": CONVERSION},
            ),
        ]
    }


def plan_schema(
    context: RetrievalResult, registry: Mapping[str, Tool] = TOOL_REGISTRY
) -> Schema:
    """Wrap the plan union in an object for strict Chat Completions endpoints."""
    steps = [
        _record(
            id=TEXT,
            tool=_enum(candidate.id),
            source=_enum(*candidate.source_ids, ""),
            args=_record(
                **{
                    key: _argument(parameter.annotation)
                    for key, parameter in registry[
                        candidate.id
                    ].parameter_schema.items()
                }
            ),
        )
        for candidate in context.tools
    ]
    outcomes = [
        _record(
            status=_enum(
                "needs_clarification",
                "unsupported",
                "ambiguous",
                "insufficient_information",
                "invalid_premises",
            ),
            message=TEXT,
        ),
        _record(
            status=_enum("direct_answer"),
            message=TEXT,
            sources=_array(TEXT),
        ),
    ]
    if steps:
        ready = dict(
            status=_enum("ready"),
            assumptions=_array(TEXT),
            steps=_array({"anyOf": steps}),
            answer_ref=TEXT,
            outcomes=_array(_record(question=TEXT, answer_ref=TEXT, issue=TEXT)),
            conditions=_array(
                _record(
                    step=TEXT,
                    premise=_enum(*CONDITIONS),
                    value=_enum(
                        *dict.fromkeys(
                            v for values in CONDITIONS.values() for v in values
                        )
                    ),
                )
            ),
        )
        sources = [hit.concept.source_id for hit in context.hits]
        if sources:
            fields = dict(evidence=TEXT, source=_enum(*sources))
            ready["grounding"] = {
                "anyOf": [
                    {"type": "null"},
                    _record(**fields),
                    _record(**fields, target=TEXT, unit=TEXT),
                ]
            }
        outcomes.append(_record(**ready))
    return _record(plan={"anyOf": outcomes})
