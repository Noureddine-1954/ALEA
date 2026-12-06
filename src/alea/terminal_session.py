"""Interactive conversations backed by the same checked solver as the browser."""

import json
import re
import sys
from collections.abc import Mapping
from dataclasses import asdict, replace
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

from alea.agent.explain import answer_summary
from alea.agent.provider import DEMO_QUESTIONS
from alea.agent.render import render
from alea.conversation import Turn, followup_history
from alea.reasoning.artifact import observe_configured
from alea.registry import TOOL_REGISTRY, ToolRegistry
from alea.settings import Language, Settings
from alea.solution import ExerciseSolution, Solution
from alea.solution_adapter import exercise_from_answer
from alea.terminal import banner, prompt
from alea.tutor import tutor_reply, wants_graph
from alea.visualization import export

COMMANDS = {
    "/help": "Show commands",
    "/new": "Start a conversation",
    "/clear": "Clear the terminal",
    "/history": "List saved conversations",
    "/resume": "Open a saved conversation by ID",
    "/model": "List or select an authorized profile",
    "/rag": "Toggle course knowledge",
    "/tools": "Toggle mathematical tools",
    "/reasoning": "Toggle observation of reliability",
    "/trace": "Toggle calculation trace",
    "/graphs": "Render graphs for the last solution",
    "/config": "Show active settings",
    "/export": "Save the last canonical solution as JSON",
    "/multiline": "Enter several lines and finish with a line containing only '.'",
    "/demo": "Solve an offline scripted example by name",
    "/quit": "Exit ALEA",
}

PHASES = {
    "retrieval": ("Recherche des concepts", "Retrieving concepts"),
    "planning": ("Construction du plan", "Planning"),
    "receiving": ("Réception du plan", "Receiving the plan"),
    "correction": ("Correction du plan", "Revising the plan"),
    "validation": ("Validation du plan", "Validating the plan"),
    "calculation": ("Calcul déterministe", "Running deterministic tools"),
}


def _safe(text: str) -> str:
    return "".join(c for c in text if c.isprintable() or c in "\n\t")


def _readline_setup() -> None:
    if sys.stdin is not sys.__stdin__:
        return
    try:
        import readline
    except ImportError:
        return

    def complete(text: str, index: int) -> str | None:
        matches = [command for command in COMMANDS if command.startswith(text)]
        return matches[index] + " " if index < len(matches) else None

    readline.set_completer_delims(" \t")
    readline.set_completer(complete)
    readline.parse_and_bind(
        "bind ^I rl_complete"
        if "libedit" in (readline.__doc__ or "")
        else "tab: complete"
    )


def _save(
    path: Path, turns: list[Turn], solution: Solution | ExerciseSolution | None
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        mode="w", dir=path.parent, encoding="utf-8", delete=False
    ) as temp:
        staging = Path(temp.name)
    try:
        staging.write_text(
            json.dumps(
                {
                    "turns": [asdict(turn) for turn in turns],
                    "solution": solution.dumps() if solution else None,
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        staging.replace(path)
    finally:
        staging.unlink(missing_ok=True)


def _read_saved(path: Path) -> tuple[list[Turn], Solution | ExerciseSolution | None]:
    data = json.loads(path.read_text(encoding="utf-8"))
    turns = [Turn(**row) for row in data["turns"]]
    raw = data["solution"]
    last = (
        None
        if raw is None
        else ExerciseSolution.loads(raw)
        if json.loads(raw)["schema_version"] == "exercise-1.0"
        else Solution.loads(raw)
    )
    return turns, last


def _input(label: str, limit: int) -> str:
    if sys.stdin is sys.__stdin__:
        return input(label)
    print(label, end="", file=sys.stderr, flush=True)
    line = sys.stdin.readline(limit + 2)
    if not line:
        raise EOFError
    return line.rstrip("\r\n")


def run_terminal(
    settings: Settings,
    profiles: Mapping[str, Settings],
    *,
    trace: bool,
    no_rag: bool,
    no_tools: bool,
    excluded_tools: tuple[str, ...],
    excluded_sources: tuple[str, ...],
    policy: str,
) -> int:
    _readline_setup()
    print(banner(settings), file=sys.stderr)
    store = settings.evaluation.output_dir / "terminal"
    identifier = uuid4().hex[:12]
    turns: list[Turn] = []
    last = None
    reasoning = settings.reasoning.observe
    while True:
        try:
            line = _input(prompt(settings), settings.app.max_question_chars)
        except EOFError:
            return 0
        if not line.strip():
            continue
        command_parts = line.split(maxsplit=1)
        command = command_parts[0]
        argument = command_parts[1].strip() if len(command_parts) == 2 else ""
        if command.startswith("/"):
            try:
                if command == "/quit":
                    return 0
                if command == "/help":
                    print(
                        "\n".join(
                            f"{key:<12} {meaning}" for key, meaning in COMMANDS.items()
                        )
                    )
                elif command == "/new":
                    identifier, turns, last = uuid4().hex[:12], [], None
                    print(f"ALEA · {identifier}")
                elif command == "/clear":
                    print("\033[2J\033[H", end="", flush=True)
                elif command == "/history":
                    for path in sorted(store.glob("*.json"), reverse=True):
                        if not re.fullmatch(r"[a-f0-9]{12}", path.stem):
                            continue
                        saved, _ = _read_saved(path)
                        if saved:
                            title = _safe(saved[0].question.splitlines()[0][:72])
                            print(f"{path.stem}  {title}")
                elif command == "/resume":
                    if not re.fullmatch(r"[a-f0-9]{12}", argument):
                        raise ValueError(
                            "/resume requires a conversation ID from /history"
                        )
                    turns, last = _read_saved(store / f"{argument}.json")
                    identifier = argument
                    for turn in turns[-6:]:
                        print(f"› {_safe(turn.question)}\n  {_safe(turn.summary)}")
                elif command == "/model":
                    if argument:
                        if argument not in profiles:
                            raise ValueError("Profile is outside the authorized list")
                        settings = profiles[argument]
                    for name, profile in profiles.items():
                        current = "*" if name == settings.profile else " "
                        model_name = _safe(
                            profile.model.id or str(profile.model.backend)
                        )
                        print(f"{current} {name}  {model_name}")
                elif command == "/rag":
                    no_rag = not no_rag
                    print(f"RAG: {'off' if no_rag else 'on'}")
                elif command == "/tools":
                    no_tools = not no_tools
                    print(f"Tools: {'off' if no_tools else 'on'}")
                elif command == "/trace":
                    trace = not trace
                    print(f"Trace: {'on' if trace else 'off'}")
                elif command == "/reasoning":
                    reasoning = not reasoning
                    print(f"Reliability observation: {'on' if reasoning else 'off'}")
                elif command == "/config":
                    print(
                        f"Profile: {settings.profile} · "
                        f"{settings.app.language} · {policy}"
                    )
                    print(
                        f"Knowledge: {not no_rag} · Tools: {not no_tools} · "
                        f"Trace: {trace} · Reliability: {reasoning}"
                    )
                    print(
                        f"Notes: {settings.rag.top_k} · "
                        f"Candidate tools: {settings.rag.max_candidate_tools}"
                    )
                elif command in {"/graphs", "/export"}:
                    if last is None:
                        raise ValueError(
                            "Solve an exercise or resume a conversation first"
                        )
                    if command == "/graphs":
                        base = (
                            last.solution
                            if isinstance(last, ExerciseSolution)
                            else last
                        )
                        items = export(base, store / "graphs" / identifier, sample=True)
                        print(
                            "\n".join(str(item.path) for item in items)
                            or "No renderable graph."
                        )
                    else:
                        target = store / f"solution-{identifier}-{uuid4().hex[:6]}.json"
                        with target.open("x", encoding="utf-8") as stream:
                            stream.write(last.dumps())
                        print(target)
                elif command == "/demo":
                    if settings.model.backend != "mock":
                        raise ValueError("Scripted examples require the mock profile")
                    if argument not in DEMO_QUESTIONS:
                        print(" · ".join(DEMO_QUESTIONS))
                        continue
                    line = DEMO_QUESTIONS[argument]
                elif command == "/multiline":
                    parts: list[str] = []
                    remaining = settings.app.max_question_chars
                    while remaining > 0:
                        part = _input("  … ", remaining)
                        if part == ".":
                            break
                        parts.append(part)
                        remaining -= len(part) + 1
                    line = "\n".join(parts)
                else:
                    raise ValueError("Unknown command. Use /help.")
            except KeyboardInterrupt:
                print("\nCancelled", file=sys.stderr)
                continue
            except (
                EOFError,
                OSError,
                ValueError,
                KeyError,
                TypeError,
                RuntimeError,
            ) as error:
                print(_safe(str(error)), file=sys.stderr)
                continue
            if command not in {"/multiline", "/demo"}:
                continue
        if not line.strip():
            continue
        if len(line) > settings.app.max_question_chars:
            print("Question exceeds the configured character limit.", file=sys.stderr)
            continue

        def progress(
            phase: str, english: bool = settings.app.language == Language.EN
        ) -> None:
            print(
                "  · " + PHASES[phase][english],
                file=sys.stderr,
            )

        try:
            registry = (
                ToolRegistry({})
                if no_tools
                else TOOL_REGISTRY.excluding(excluded_tools)
            )
            context = followup_history(line, turns)
            active_settings = replace(
                settings, reasoning=replace(settings.reasoning, observe=reasoning)
            )
            answer = tutor_reply(
                line,
                active_settings,
                tuple(turns[-6:]),
                registry=registry,
                include_knowledge=not no_rag,
                excluded_sources=excluded_sources,
                policy=policy,
                progress=progress,
            )
            print(
                _safe(
                    render(
                        answer,
                        structured=False,
                        language=settings.app.language,
                        trace=trace,
                    )
                )
            )
            if reasoning and answer.provider != "tutor":
                record = observe_configured(
                    answer,
                    active_settings,
                    full_resources=not (
                        no_rag
                        or no_tools
                        or excluded_tools
                        or excluded_sources
                        or context
                        or policy != "verified"
                    ),
                )
                if record.estimate is not None and record.decision is not None:
                    estimate, decision = record.estimate, record.decision
                    print(
                        f"Beta({estimate.posterior.alpha}, {estimate.posterior.beta})"
                        f" · {estimate.successes}/{estimate.observations}"
                        f" · p = {estimate.posterior.mean}"
                        f" · loss {decision.answer_loss} / {decision.abstain_loss}"
                        f" · {decision.recommended} (observation)"
                    )
                else:
                    print(f"Reliability estimate unavailable ({record.fallback}).")
            if answer.provider != "tutor":
                base = answer.solution()
                last = exercise_from_answer(answer, base) or base
                if wants_graph(line) and answer.trace:
                    try:
                        plots = export(base, store / "graphs" / identifier, sample=True)
                        print(
                            "\n".join(str(item.path) for item in plots)
                            or "No renderable graph."
                        )
                    except (OSError, ValueError, RuntimeError) as error:
                        print(_safe(str(error)), file=sys.stderr)
            turns.append(Turn(line, answer_summary(answer), answer.tutor_state))
            try:
                _save(store / f"{identifier}.json", turns, last)
            except OSError as error:
                print(_safe(str(error)), file=sys.stderr)
        except KeyboardInterrupt:
            print("\nCancelled", file=sys.stderr)
    return 0
