import math
import re
from fractions import Fraction
from inspect import Parameter, signature
from pathlib import Path

import pytest

from alea import tools
from alea.config import ConfigError, load_settings
from alea.settings import MathSettings

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("name", sorted(tools.TOOL_REGISTRY))
def test_catalog_contract(name: str) -> None:
    tool = tools.TOOL_REGISTRY[name]
    assert name == tool.id and name in tools.__all__
    assert tool.function is getattr(tools, name)
    assert (
        tool.version == 1 and tool.description and tool.formula and tool.applicability
    )
    assert tool.source_status == "provisional"
    assert tool.bounds and all(hasattr(MathSettings, bound) for bound in tool.bounds)
    assert tool.return_type == signature(tool.function).return_annotation
    assert tool.return_type is not Parameter.empty
    parameters = tool.parameter_schema
    assert all(p.annotation is not Parameter.empty for p in parameters.values())
    assert "limits" not in parameters
    notes = (ROOT / "knowledge/cours.md").read_text(encoding="utf-8")
    for source in tool.source_ids:
        assert len(re.findall(rf"^## {re.escape(source)} — ", notes, re.M)) == 1
    assert tool.source_ids and tool.examples
    for example in tool.examples:
        assert parameters.keys() == example.arguments.keys()
        actual = tool.call(example.arguments)
        assert type(actual) is type(example.result)
        if isinstance(actual, float) and isinstance(example.result, float):
            assert math.isclose(actual, example.result, rel_tol=1e-12)
        else:
            assert actual == example.result


def test_registry_uses_configured_limits_and_validates_arguments() -> None:
    settings = load_settings(
        ROOT / "config/default.toml", environ={"ALEA_MATH__MAX_COUNT_INPUT": "4"}
    )
    uniform = tools.TOOL_REGISTRY["uniform_probability"]
    assert uniform.call({"favorable": 2, "total": 4}, limits=settings.math) == (
        Fraction(1, 2)
    )
    with pytest.raises(tools.MathLimitError):
        uniform.call({"favorable": 1, "total": 5}, limits=settings.math)
    for bad in (
        {"total": 4},
        {"favorable": 1, "total": 4, "extra": 0},
        {"favorable": 1, "total": 4, "limits": None},
    ):
        with pytest.raises(TypeError):
            uniform.call(bad)
    with pytest.raises(KeyError):
        _ = tools.TOOL_REGISTRY["unknown"]


def test_rational_limit_from_configuration() -> None:
    config = ROOT / "config/default.toml"
    with pytest.raises(ConfigError, match="math.max_rational_bits"):
        load_settings(config, environ={"ALEA_MATH__MAX_RATIONAL_BITS": "0"})
    settings = load_settings(config, environ={"ALEA_MATH__MAX_RATIONAL_BITS": "3"})
    with pytest.raises(tools.MathLimitError):
        tools.uniform_probability(1, 8, limits=settings.math)
