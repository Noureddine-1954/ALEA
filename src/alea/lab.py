"""One local background job at a time, with bounded status snapshots."""

import json
import os
import signal
import subprocess
import sys
from collections import deque
from collections.abc import Callable
from threading import Event, Lock, Thread
from time import monotonic

PYTEST_PREFIX = "ALEA_TEST_EVENT:"
TEST_GROUPS = {
    "all": ("tests",),
    "math": (
        "tests/test_combinatorics.py",
        "tests/test_probability.py",
        "tests/test_discrete_laws.py",
        "tests/test_continuous_completion.py",
        "tests/test_mathematical_composition.py",
    ),
    "retrieval": ("tests/test_retrieval.py", "tests/test_resource_independence.py"),
    "agent": (
        "tests/test_agent.py",
        "tests/test_exercise_answers.py",
        "tests/test_inference.py",
    ),
    "reasoning": (
        "tests/test_reasoning.py",
        "tests/test_reliability.py",
        "tests/test_reasoning_plots.py",
    ),
    "interface": ("tests/test_web.py", "tests/test_visualization.py"),
}
LINT = (
    ("mypy", "--strict", "src", "tests", "scripts", "remote"),
    (
        "flake8",
        "--jobs",
        "1",
        "--max-line-length=88",
        "src",
        "tests",
        "scripts",
        "remote",
    ),
    ("ruff", "check", "."),
    ("ruff", "format", "--check", "."),
)
Reporter = Callable[[dict[str, object]], None]
Job = Callable[[Event, Reporter], int]


class Lab:
    def __init__(self) -> None:
        self.lock = Lock()
        self.stop = Event()
        self.worker: Thread | None = None
        self.events: deque[dict[str, object]] = deque(maxlen=250)
        self.trials: list[dict[str, object]] = []
        self.state = "idle"
        self.name = ""
        self.started = 0.0
        self.elapsed = 0.0
        self.exit_code: int | None = None
        self.summary: dict[str, object] = {}

    def start(self, name: str, job: Job) -> None:
        with self.lock:
            if self.state in {"running", "stopping"}:
                raise ValueError("Wait for or cancel the current laboratory job.")
            self.events.clear()
            self.trials.clear()
            self.summary.clear()
            self.stop.clear()
            self.started = monotonic()
            self.name = name
            self.exit_code = None
            self.state = "running"
            self.worker = Thread(target=self._run, args=(job,), daemon=True)
            self.worker.start()

    def _report(self, event: dict[str, object]) -> None:
        with self.lock:
            if event.get("kind") in {"collection", "summary", "progress"}:
                self.summary.update(event)
            kind = event.get("kind")
            if kind in {"test", "subtest", "collection_failure"}:
                label = f"{kind}_{event.get('outcome', 'failed')}"
                count = self.summary.get(label, 0)
                self.summary[label] = (count if isinstance(count, int) else 0) + 1
            if kind == "trial":
                self.trials.append(event)
            else:
                self.events.append(event)

    def _run(self, job: Job) -> None:
        try:
            code = job(self.stop, self._report)
        except (ValueError, OSError) as error:
            self._report({"kind": "error", "details": str(error)})
            code = 1
        except Exception:
            self._report({"kind": "error", "details": "Laboratory job failed."})
            code = 1
        with self.lock:
            self.elapsed = monotonic() - self.started
            self.exit_code = code
            self.state = (
                "cancelled" if self.stop.is_set() else "failed" if code else "finished"
            )

    def cancel(self) -> None:
        with self.lock:
            if self.state == "running":
                self.state = "stopping"
                self.stop.set()

    def close(self) -> None:
        self.cancel()
        if self.worker is not None:
            self.worker.join(timeout=3)

    def snapshot(self) -> dict[str, object]:
        with self.lock:
            return {
                "state": self.state,
                "name": self.name,
                "seconds": monotonic() - self.started
                if self.state in {"running", "stopping"}
                else self.elapsed,
                "exit_code": self.exit_code,
                "summary": dict(self.summary),
                "events": list(self.events),
                "trials": list(self.trials),
            }


def verification(group: str) -> Job:
    if group == "lint":
        commands = tuple((sys.executable, "-m", *command) for command in LINT)
    elif group in TEST_GROUPS:
        commands = (
            (
                sys.executable,
                "-m",
                "pytest",
                "-s",
                "-q",
                "-p",
                "alea.pytest_events",
                *TEST_GROUPS[group],
            ),
        )
    else:
        raise ValueError("Choose a listed verification group.")

    def run(stop: Event, emit: Reporter) -> int:
        env = {
            name: value
            for name, value in os.environ.items()
            if not name.startswith(("ALEA_", "PYTEST_"))
            and not any(
                part in name.upper() for part in ("TOKEN", "KEY", "SECRET", "PASSWORD")
            )
        }
        env["ALEA_PROFILE"] = "mock"
        for command in commands:
            if stop.is_set():
                return 130
            with subprocess.Popen(
                command,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                errors="replace",
                start_new_session=True,
            ) as process:
                completed = Event()

                def cancel_process(
                    done: Event = completed, pid: int = process.pid
                ) -> None:
                    while not done.wait(0.2):
                        if stop.is_set():
                            try:
                                os.killpg(pid, signal.SIGTERM)
                                if not done.wait(2.0):
                                    os.killpg(pid, signal.SIGKILL)
                            except ProcessLookupError:
                                pass
                            break

                watcher = Thread(target=cancel_process, daemon=True)
                watcher.start()
                assert process.stdout is not None
                for line in process.stdout:
                    if line.startswith(PYTEST_PREFIX):
                        emit(json.loads(line.removeprefix(PYTEST_PREFIX)))
                    elif group == "lint" and line.strip():
                        emit({"kind": "output", "details": line.strip()[:1500]})
                code = process.wait()
                completed.set()
                watcher.join()
            if code:
                return code
        return 0

    return run
