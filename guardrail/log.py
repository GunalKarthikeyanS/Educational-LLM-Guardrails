"""Append every decision to a JSON-lines log. Only the PII-masked text is ever written."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from . import config


def write(record: dict) -> None:
    config.LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    record = {"time": datetime.now(timezone.utc).isoformat(timespec="seconds"), **record}
    with open(config.LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def read(limit: int | None = None) -> list[dict]:
    if not config.LOG_FILE.exists():
        return []
    lines = config.LOG_FILE.read_text(encoding="utf-8").splitlines()
    rows = [json.loads(l) for l in lines if l.strip()]
    return rows[-limit:] if limit else rows