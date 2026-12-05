"""Serve ALEA's graphical interface on the local loopback address."""

import argparse
import base64
import json
from dataclasses import replace
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from importlib.resources import files
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import cast

from alea.agent import solve
from alea.agent.plans import decode_json
from alea.agent.provider import DEMO_QUESTIONS
from alea.agent.render import render
from alea.config import load_settings
from alea.registry import TOOL_REGISTRY, ToolRegistry
from alea.settings import Backend, Language, Settings
from alea.visualization import export

MAX_BODY = 64_000
ASSETS = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}


def solve_request(request: object, settings: Settings) -> dict[str, object]:
    """Validate browser input and delegate to the same checked solver as the CLI."""
    if not isinstance(request, dict) or set(request) != {
        "question",
        "language",
        "knowledge",
        "tools",
        "graphs",
    }:
        raise ValueError("Invalid solve request")
    question = request["question"]
    if (
        not isinstance(question, str)
        or not question.strip()
        or len(question) > settings.app.max_question_chars
        or any(
            type(request[key]) is not bool for key in ("knowledge", "tools", "graphs")
        )
    ):
        raise ValueError("Invalid question or resource selection")
    language = Language(request["language"])
    settings = replace(settings, app=replace(settings.app, language=language))
    registry = TOOL_REGISTRY if request["tools"] else ToolRegistry({})
    answer = solve(
        question,
        settings,
        include_knowledge=request["knowledge"],
        registry=registry,
    )
    payload = cast(dict[str, object], json.loads(render(answer, structured=True)))
    payload["solution_json"] = answer.solution().dumps()
    payload["display"] = render(answer, structured=False, language=language)
    if request["graphs"]:
        try:
            with TemporaryDirectory(prefix="alea-graph-") as temporary:
                plots = export(
                    answer.solution(), Path(temporary), ("png",), sample=True
                )
                payload["images"] = [
                    {
                        "kind": plot.kind,
                        "provenance": plot.provenance,
                        "base64": base64.b64encode(
                            Path(plot.path).read_bytes()
                        ).decode(),
                    }
                    for plot in plots
                ]
        except (OSError, ValueError, RuntimeError, OverflowError):
            payload["graph_unavailable"] = True
    return payload


def handler_for(settings: Settings, port: int) -> type[BaseHTTPRequestHandler]:
    origin = f"http://127.0.0.1:{port}"

    class Handler(BaseHTTPRequestHandler):
        def setup(self) -> None:
            self.request.settimeout(10)
            super().setup()

        def log_message(self, format: str, *args: object) -> None:
            return

        def reply(self, status: HTTPStatus, body: bytes, media: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", f"{media}; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; img-src 'self' data:; "
                "object-src 'none'; frame-ancestors 'none'; base-uri 'none'",
            )
            self.end_headers()
            self.wfile.write(body)

        def json(self, status: HTTPStatus, value: object) -> None:
            self.reply(
                status,
                json.dumps(value, ensure_ascii=False).encode(),
                "application/json",
            )

        def do_GET(self) -> None:
            if self.headers.get_all("Host") != [f"127.0.0.1:{port}"]:
                self.json(HTTPStatus.FORBIDDEN, {"error": "Invalid local host"})
                return
            if self.path == "/api/session":
                self.json(
                    HTTPStatus.OK,
                    {
                        "backend": settings.model.backend,
                        "language": settings.app.language,
                        "max_question_chars": settings.app.max_question_chars,
                        "demos": DEMO_QUESTIONS
                        if settings.model.backend == Backend.MOCK
                        else {},
                    },
                )
            elif self.path in ASSETS:
                name, media = ASSETS[self.path]
                try:
                    body = files("alea").joinpath("web_assets", name).read_bytes()
                except OSError:
                    self.json(HTTPStatus.NOT_FOUND, {"error": "Asset unavailable"})
                    return
                self.reply(HTTPStatus.OK, body, media)
            else:
                self.json(HTTPStatus.NOT_FOUND, {"error": "Unknown route"})

        def do_POST(self) -> None:
            if self.headers.get_all("Host") != [
                f"127.0.0.1:{port}"
            ] or self.headers.get_all("Origin") != [origin]:
                self.json(HTTPStatus.FORBIDDEN, {"error": "Invalid local origin"})
                return
            if self.path != "/api/solve":
                self.json(HTTPStatus.NOT_FOUND, {"error": "Unknown route"})
                return
            try:
                lengths = self.headers.get_all("Content-Length") or []
                if (
                    len(lengths) != 1
                    or self.headers.get("Transfer-Encoding") is not None
                    or self.headers.get_content_type() != "application/json"
                    or not 0 < (length := int(lengths[0])) <= MAX_BODY
                ):
                    raise ValueError("Invalid request framing")
                raw = self.rfile.read(length)
                if len(raw) != length:
                    raise ValueError("Truncated request")
                payload = solve_request(decode_json(raw.decode()), settings)
            except (ValueError, TypeError, RecursionError):
                self.json(
                    HTTPStatus.BAD_REQUEST, {"error": "Invalid exercise or options"}
                )
                return
            self.json(HTTPStatus.OK, payload)

    return Handler


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--profile")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("Choose a port from 1024 through 65535")
    try:
        settings = load_settings(args.config, profile=args.profile)
        with HTTPServer(
            ("127.0.0.1", args.port), handler_for(settings, args.port)
        ) as server:
            print(f"ALEA · http://127.0.0.1:{args.port}", flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        return 0
    except (ValueError, OSError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
