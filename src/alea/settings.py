"""Typed runtime settings and safe built-in defaults."""

from dataclasses import dataclass, field
from enum import StrEnum
from fractions import Fraction
from pathlib import Path


class Language(StrEnum):
    FR = "fr"
    EN = "en"


class OutputFormat(StrEnum):
    TEXT = "text"
    JSON = "json"


class Backend(StrEnum):
    MOCK = "mock"
    LOCAL_LLAMA = "local_llama"
    OLLAMA = "ollama"
    OPENAI_COMPATIBLE = "openai_compatible"


class StructuredOutput(StrEnum):
    TEXT = "text"
    JSON_OBJECT = "json_object"
    JSON_SCHEMA = "json_schema"


class RetrievalMethod(StrEnum):
    BM25 = "bm25"


def _positive(default: int) -> int:
    return field(default=default, metadata={"minimum": 1})


def _color(default: str) -> str:
    return field(default=default, metadata={"pattern": r"#[a-fA-F0-9]{6}"})


@dataclass(frozen=True)
class AppSettings:
    language: Language = Language.FR
    max_question_chars: int = _positive(8000)
    output_format: OutputFormat = OutputFormat.TEXT
    color: bool = True


@dataclass(frozen=True)
class ModelSettings:
    backend: Backend = Backend.MOCK
    id: str = ""
    revision: str = ""
    artifact: str = ""
    quantization: str = ""
    base_url: str = ""
    api_key_env: str = field(
        default="ALEA_API_KEY", metadata={"pattern": r"(?:[A-Za-z_][A-Za-z0-9_]*)?"}
    )
    context_window: int = _positive(4096)
    max_output_tokens: int = _positive(768)
    temperature: float = 0.0
    seed: int = 42
    send_seed: bool = False
    structured_output: StructuredOutput = StructuredOutput.TEXT
    max_prompt_bytes: int = _positive(24000)
    max_http_response_bytes: int = _positive(131072)
    prompt_path: str = ""
    billable: bool = True
    thinking: bool = False
    reasoning_effort: str = ""
    compact_prompt: bool = False
    request_timeout_seconds: int = _positive(90)
    rate_limit_retries: int = field(default=0, metadata={"minimum": 0, "maximum": 2})
    stream_conversation: bool = False
    max_retry_after_seconds: int = field(
        default=15, metadata={"minimum": 0, "maximum": 30}
    )
    threads: int = _positive(4)
    gpu_layers: int = 0


@dataclass(frozen=True)
class RetrievalSettings:
    course_path: Path = Path("knowledge")
    vocabulary_path: Path = Path("config/vocabulary.toml")
    bm25_k1: float = 1.2
    bm25_b: float = field(default=0.75, metadata={"maximum": 1.0})
    min_score: float = 0.0
    title_weight: float = 1.0
    verified_boost: float = 0.15
    method: RetrievalMethod = RetrievalMethod.BM25
    top_k: int = _positive(4)
    max_candidate_tools: int = _positive(6)
    context_token_budget: int = _positive(1600)
    embedding_model: str = ""


@dataclass(frozen=True)
class AgentSettings:
    max_plan_steps: int = _positive(10)
    max_response_chars: int = _positive(16000)
    max_argument_depth: int = _positive(12)
    max_result_bits: int = _positive(4096)
    detailed_trace: bool = True
    max_model_calls: int = _positive(5)
    max_retries: int = 2
    max_tool_calls: int = _positive(10)
    max_runtime_seconds: int = _positive(180)
    allow_standard_assumptions: bool = True
    deterministic_counting: bool = False


@dataclass(frozen=True)
class MathSettings:
    float_abs_tol: float = 1e-10
    float_rel_tol: float = 1e-9
    max_count_input: int = _positive(100000)
    max_enumerated_outcomes: int = _positive(10000)
    max_rational_bits: int = _positive(16384)

    def __post_init__(self) -> None:
        for limit in (
            self.max_count_input,
            self.max_enumerated_outcomes,
            self.max_rational_bits,
        ):
            if type(limit) is not int:
                raise TypeError("Math resource limits must be integers")
            if limit < 1:
                raise ValueError("Math resource limits must be positive")


@dataclass(frozen=True)
class EvaluationSettings:
    seed: int = 42
    dataset_dir: Path = Path("data/evaluation")
    output_dir: Path = Path("runs")
    repetitions: int = _positive(1)


@dataclass(frozen=True)
class RemoteSettings:
    allow_network: bool = False
    allow_paid_requests: bool = False
    kaggle_kernel: str = ""
    kaggle_accelerator: str = ""
    kaggle_timeout_seconds: int = _positive(7200)
    poll_interval_seconds: int = _positive(20)
    max_cost_usd: float = 0.0


@dataclass(frozen=True)
class ThemeSettings:
    primary: str = _color("#14243A")
    accent: str = _color("#087F8C")
    secondary: str = _color("#6D5BD0")
    surface: str = _color("#F6F8FC")
    text: str = _color("#152238")
    success: str = _color("#197548")
    warning: str = _color("#A35A08")
    error: str = _color("#B42318")


@dataclass(frozen=True)
class ReasoningSettings:
    observe: bool = False
    fit_path: str = ""
    ranking_fit_path: str = ""
    correct_loss: str = "0"
    incorrect_loss: str = "4"
    abstain_loss: str = "1"

    def __post_init__(self) -> None:
        try:
            correct, incorrect, abstain = map(
                Fraction, (self.correct_loss, self.incorrect_loss, self.abstain_loss)
            )
        except (ValueError, ZeroDivisionError) as error:
            raise ValueError("Reasoning losses must be rational numbers") from error
        if correct < 0 or incorrect < correct or abstain < 0:
            raise ValueError("Invalid reasoning loss ordering or sign")


@dataclass(frozen=True)
class Settings:
    profile: str = "mock"
    app: AppSettings = AppSettings()
    model: ModelSettings = ModelSettings()
    rag: RetrievalSettings = RetrievalSettings()
    agent: AgentSettings = AgentSettings()
    math: MathSettings = MathSettings()
    evaluation: EvaluationSettings = EvaluationSettings()
    remote: RemoteSettings = RemoteSettings()
    theme: ThemeSettings = ThemeSettings()
    reasoning: ReasoningSettings = ReasoningSettings()
