"""Structured reporting plugin for the local verification laboratory."""

import json
from typing import Any

import pytest

PREFIX = "ALEA_TEST_EVENT:"


def emit(**event: object) -> None:
    print(PREFIX + json.dumps(event, ensure_ascii=True), flush=True)


def pytest_collection_finish(session: pytest.Session) -> None:
    emit(kind="collection", collected=session.testscollected or len(session.items))


def pytest_collectreport(report: pytest.CollectReport) -> None:
    if report.failed:
        emit(kind="collection_failure", test=report.nodeid, details=report.longreprtext)


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    subtest = type(report).__name__ == "SubtestReport"
    if subtest or report.when == "call" or not report.passed:
        emit(
            kind="subtest" if subtest else "test",
            test=report.nodeid,
            outcome=report.outcome,
            seconds=report.duration,
            details=report.longreprtext[-12000:] if report.failed else "",
        )


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    terminal: Any = session.config.pluginmanager.get_plugin("terminalreporter")
    stats = terminal.stats if terminal is not None else {}
    emit(
        kind="summary",
        collected=session.testscollected,
        counts={
            name: len(stats.get(name, ()))
            for name in ("passed", "failed", "skipped", "error", "xfailed", "xpassed")
        },
    )
