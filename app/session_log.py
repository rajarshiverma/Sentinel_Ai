"""Append and replay synthetic session events as JSON lines."""

import json
from collections.abc import Iterable, Iterator
from pathlib import Path

from app.domain import Evidence


def append_event(path: Path, event: dict[str, object]) -> None:
    line = json.dumps(event) + "\n"
    with path.open("a", encoding="utf-8", newline="\n") as file:
        file.write(line)


def read_events(path: Path) -> Iterator[dict[str, object]]:
    with path.open(encoding="utf-8") as file:
        for line in file:
            event = json.loads(line)
            if not isinstance(event, dict):
                raise ValueError("session event must be a JSON object")
            yield event


def tool_attempt_status(events: Iterable[dict[str, object]], attempt_id: str) -> str:
    """Reconstruct one tool attempt's status from its ordered events."""
    status = "not_started"
    for event in events:
        if event.get("attempt_id") != attempt_id:
            continue
        kind = event.get("type")
        if kind == "tool_started" and status == "not_started":
            status = "started"
        elif kind in ("tool_finished", "tool_failed") and status == "started":
            status = "finished" if kind == "tool_finished" else "failed"
        else:
            raise ValueError(f"invalid event order for attempt {attempt_id}")
    return status


def replay_tool_result(events: Iterable[dict[str, object]], attempt_id: str) -> list[Evidence]:
    """Return validated evidence only for a recorded completed attempt."""
    attempt_events = [event for event in events if event.get("attempt_id") == attempt_id]
    if tool_attempt_status(attempt_events, attempt_id) != "finished":
        raise ValueError("tool attempt has no recorded result")
    records = attempt_events[-1].get("records")
    if not isinstance(records, list):
        raise ValueError("completed attempt is missing records")
    return [Evidence.model_validate(record) for record in records]
