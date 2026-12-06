"""Exercise the public launcher and scripted interfaces without provider traffic."""

import http.client
import json
import os
import re
import signal
import socket
import subprocess
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from time import monotonic, sleep
from typing import Any
from urllib.parse import unquote, urlsplit

ENV = {
    key: value
    for key, value in os.environ.items()
    if not key.startswith("ALEA_")
    and key
    not in {"GROQ_API_KEY", "VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT", "PYTHONPATH"}
}


def request(
    port: int,
    route: str,
    payload: dict[str, object] | None = None,
    *,
    timeout: float = 10,
) -> Any:
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        connection.request(
            "GET" if payload is None else "POST",
            route,
            None if payload is None else json.dumps(payload),
            {"Origin": f"http://127.0.0.1:{port}", "Content-Type": "application/json"},
        )
        response = connection.getresponse()
        raw = response.read()
        if response.status not in (200, 202):
            raise RuntimeError(f"{route} returned HTTP {response.status}")
        if response.getheader("Content-Type", "").startswith("application/x-ndjson"):
            return [json.loads(line) for line in raw.splitlines()]
        return json.loads(raw)
    finally:
        connection.close()


@contextmanager
def workspace(flags: str) -> Iterator[tuple[int, Any]]:
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    # Disable the remote provider even if the release URL has been configured.
    args = f"ARGS=--port {port} --set remote.allow_network false {flags}"
    with (
        tempfile.TemporaryFile(mode="w+") as log,
        subprocess.Popen(
            ("make", "run", args),
            env=ENV,
            stdout=log,
            stderr=log,
            start_new_session=True,
        ) as server,
    ):
        try:
            deadline = monotonic() + 180
            while monotonic() < deadline:
                try:
                    session = request(port, "/api/session")
                except OSError:
                    if server.poll() is not None:
                        raise RuntimeError(
                            "make run exited before serving ALEA"
                        ) from None
                    sleep(0.2)
                else:
                    yield port, session
                    return
            raise RuntimeError("Timed out waiting for make run")
        except Exception:
            log.seek(0)
            print(log.read()[-4000:])
            raise
        finally:
            if server.poll() is None:
                os.killpg(server.pid, signal.SIGTERM)


def main() -> None:
    for guide in (Path("README.md"), Path("README.fr.md")):
        for target in re.findall(r"\]\(([^)\s]+)\)", guide.read_text()):
            link = urlsplit(target)
            if not link.scheme and link.path:
                assert (guide.parent / unquote(link.path)).exists(), (guide, target)
    if Path(".alea/profile.toml").exists():
        raise SystemExit("Run the release smoke test in a clean source checkout.")
    with workspace("") as (port, session):
        assert session["current_profile"] == "gateway"
        result = request(
            port,
            "/api/solve",
            {
                "question": "How many combinations of 3 from 8?",
                "language": "en",
                "knowledge": True,
                "tools": True,
                "graphs": False,
            },
        )
        assert result["status"] == "backend_unavailable"
        print("PASS make run selected the gateway with remote access disabled.")

    with workspace("--profile mock") as (port, session):
        demos = session["demos"]
        options = {"language": "en", "knowledge": True, "tools": True, "graphs": True}
        events = request(
            port, "/api/conversation", {**options, "question": demos["moments"]}
        )
        result = events[-1]["answer"]
        assert result["exercise_status"] == "solved"
        assert result["context_summary"] == "1: -1/3 · 2: 8/9"
        # Matplotlib can take longer on the first font scan of a clean install.
        normal = request(
            port, "/api/solve", {**options, "question": demos["normal"]}, timeout=60
        )
        assert len(normal["images"]) == 2
        print("PASS offline web multi-question solution and both normal plot images.")
        request(port, "/api/lab", {"action": "verification", "group": "math"})
        for _ in range(150):
            snapshot = request(port, "/api/lab")
            if snapshot["state"] not in ("running", "stopping"):
                break
            sleep(0.2)
        assert snapshot["state"] == "finished" and snapshot["exit_code"] == 0
        passed = snapshot["summary"]["counts"]["passed"]
        assert passed > 0
        print(f"PASS structured pytest laboratory with {passed} passing tests.")

    terminal = subprocess.run(
        ("make", "cli", "ARGS=--profile mock --format json"),
        env=ENV,
        input=f"{demos['win']}\n/quit\n",
        text=True,
        stdout=subprocess.PIPE,
        check=True,
    )
    packet = json.loads(terminal.stdout.splitlines()[-1])
    assert packet["result"] == {"numerator": 1, "denominator": 3}
    with tempfile.TemporaryDirectory(prefix="alea-graphs-") as directory:
        subprocess.run(
            ("make", "graphs", f"ARGS=--graph-dir {directory}"), env=ENV, check=True
        )
        exported = {path.suffix for path in Path(directory).iterdir()}
        assert exported == {".png", ".svg"}
    print("PASS terminal JSON and PNG/SVG export.")


if __name__ == "__main__":
    main()
