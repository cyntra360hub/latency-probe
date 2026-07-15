"""Persists a rolling window of recent latency samples per endpoint, so
each run can compute a real trend baseline instead of comparing against
nothing.

Stored as plain JSON: `{"<url>": [<latency_ms>, ...]}`, oldest first,
capped at `Config.history_size` entries. In CI this file is expected to
be restored/saved across scheduled runs via `actions/cache` (see
`.github/workflows/scheduled.yml`) -- GitHub Actions runners are
otherwise stateless between runs.
"""

from __future__ import annotations

import json
from pathlib import Path

History = dict[str, list[float]]


def load_state(path: Path) -> History:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def save_state(path: Path, state: History) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2, sort_keys=True), encoding="utf-8")
