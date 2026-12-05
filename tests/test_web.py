"""Local graphical API tests without opening a listening network socket."""

import io
import json
from pathlib import Path
from socket import socket
from socketserver import BaseServer
from typing import cast

import pytest

from alea.agent.provider import DEMO_QUESTIONS
from alea.config import load_settings
from alea.web import handler_for

ROOT = Path(__file__).resolve().parents[1]


def exchange(message: bytes) -> tuple[bytes, bytes]:
    class MemoryConnection:
        def __init__(self) -> None:
            self.output = b""

        def settimeout(self, seconds: int) -> None:
            pass

        def makefile(self, mode: str, buffering: int) -> io.BytesIO:
            return io.BytesIO(message)

        def sendall(self, content: bytes) -> None:
            self.output += content

    settings = load_settings(ROOT / "config/default.toml", environ={})
    connection = MemoryConnection()
    request = handler_for(settings, 8765)
    server = BaseServer(("127.0.0.1", 8765), request)
    request(cast(socket, connection), ("127.0.0.1", 1), server)
    headers, body = connection.output.split(b"\r\n\r\n", 1)
    return headers, body


def test_local_shell_and_assets() -> None:
    for route in (b"/", b"/app.js", b"/style.css", b"/api/session", b"/retrieval.json"):
        headers, body = exchange(
            b"GET " + route + b" HTTP/1.1\r\nHost: 127.0.0.1:8765\r\n\r\n"
        )
        assert b"200 OK" in headers and body
        assert b"frame-ancestors 'none'" in headers
    _, body = exchange(b"GET /api/session HTTP/1.1\r\nHost: 127.0.0.1:8765\r\n\r\n")
    session = json.loads(body)
    assert session["reviewed"] is None
    assert session["illustration"]["posterior"] == [9, 3]
    assert session["illustration"]["recommendation"] == "abstain"


def post(
    values: dict[str, object],
    origin: str = "http://127.0.0.1:8765",
    route: str = "/api/solve",
) -> tuple[bytes, bytes]:
    body = json.dumps(values).encode()
    return exchange(
        (
            f"POST {route} HTTP/1.1\r\nHost: 127.0.0.1:8765\r\n"
            f"Origin: {origin}\r\nContent-Type: application/json\r\n"
            f"Content-Length: {len(body)}\r\n\r\n"
        ).encode()
        + body
    )


@pytest.fixture
def exercise() -> dict[str, object]:
    return {
        "question": DEMO_QUESTIONS["win"],
        "language": "fr",
        "knowledge": True,
        "tools": True,
        "graphs": False,
    }


def test_graphical_solver_and_resource_switches(exercise: dict[str, object]) -> None:
    headers, body = post(exercise)
    assert b"200 OK" in headers
    result = json.loads(body)
    assert result["result"] == {"numerator": 1, "denominator": 3}
    assert json.loads(result["solution_json"]) == result["solution"]
    assert result["solution"]["verification"] == "calculation_checked"
    assert result["reasoning"]["estimate"] is None
    assert result["reasoning"]["fallback"] == "no_fit"
    assert result["reasoning"]["actual_action"] == "answer"
    _, body = post({**exercise, "knowledge": False, "tools": False})
    resources = json.loads(body)["solution"]["resources"]
    assert not resources["knowledge_enabled"]
    assert resources["authorized_tools"] == []


def test_host_origin_and_typed_body(exercise: dict[str, object]) -> None:
    assert b"403 Forbidden" in post(exercise, "https://unrelated.example")[0]
    assert b"400 Bad Request" in post({**exercise, "tools": "true"})[0]
    headers, _ = exchange(b"GET / HTTP/1.1\r\nHost: unrelated.example\r\n\r\n")
    assert b"403 Forbidden" in headers


def test_conversation_only_uses_supplied_turns_and_streams_completed_stages() -> None:
    request = {
        "question": "Et la variance du gain ?",
        "language": "fr",
        "knowledge": True,
        "tools": True,
        "graphs": False,
        "history": [{"question": DEMO_QUESTIONS["win"], "summary": "1/3"}],
    }
    headers, body = post(request, route="/api/conversation")
    assert b"application/x-ndjson" in headers
    *stages, final = [json.loads(line) for line in body.splitlines()]
    answer = final["answer"]
    assert [stage["phase"] for stage in stages] == [
        "retrieval",
        "planning",
        "validation",
        "calculation",
    ]
    assert answer["result_text"] == "8/9"
    assert answer["solution"]["question"] == request["question"]
    assert answer["conversation"]["used_turns"] == 1
    _, body = post({**request, "history": []})
    unrelated = json.loads(body)
    assert unrelated["status"] != "solved"
    assert unrelated["conversation"]["used_turns"] == 0
    assert b"400 Bad Request" in post({**request, "history": [None]})[0]
    assert b"400 Bad Request" in post({**request, "profile": "unapproved"})[0]
