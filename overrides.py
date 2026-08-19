"""Per-project overrides for the Tracker app.

When the scanner misclassifies a project (e.g. you've finished
``rent-and-sell`` but the heuristic only sees 7 signals), the user can
record an override here. Stored as JSON next to ``main.py`` so it's
portable and hand-editable.

Override shape (per project name)::

    {
        "completion": 100.0,            # optional, float 0-100
        "status_label": "Complete",     # optional, free-form short label
        "hidden_signals": ["src"],      # optional, list of signal strings
        "notes": ["Already deployed"]   # optional, list of short notes
    }

Apply order:
    1. Scanner produces a ``Project``.
    2. ``apply_overrides`` mutates a copy: hides signals, appends notes,
       replaces completion/status if the override provides them.
"""

from __future__ import annotations

import json
import threading
from dataclasses import asdict
from pathlib import Path
from typing import Optional

from scanner import Project


# Path next to main.py
_OVERRIDES_PATH = Path(__file__).resolve().parent / "overrides.json"
_lock = threading.Lock()


def overrides_path() -> Path:
    """Return the path to the overrides JSON file."""
    return _OVERRIDES_PATH


def _read() -> dict[str, dict]:
    if not _OVERRIDES_PATH.exists():
        return {}
    try:
        text = _OVERRIDES_PATH.read_text(encoding="utf-8")
        data = json.loads(text)
        if not isinstance(data, dict):
            return {}
        return data
    except (OSError, json.JSONDecodeError):
        return {}


def _write(data: dict[str, dict]) -> None:
    _OVERRIDES_PATH.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def get_override(name: str) -> Optional[dict]:
    """Return the override dict for ``name`` (or ``None``)."""
    with _lock:
        data = _read()
    return data.get(name)


def set_override(name: str, override: dict) -> None:
    """Persist an override for ``name``. Empty override removes the entry."""
    with _lock:
        data = _read()
        # Drop empties so the file stays tidy.
        cleaned = {k: v for k, v in override.items() if _is_meaningful(k, v)}
        if cleaned:
            data[name] = cleaned
        else:
            data.pop(name, None)
        _write(data)


def clear_override(name: str) -> None:
    """Remove the override for ``name``."""
    with _lock:
        data = _read()
        data.pop(name, None)
        _write(data)


def _is_meaningful(key: str, value) -> bool:
    if key == "hidden_signals" and isinstance(value, list):
        return len(value) > 0
    if key == "notes" and isinstance(value, list):
        return any(str(n).strip() for n in value)
    if key == "completion":
        return value is not None
    if key == "status_label":
        return bool(str(value).strip())
    return bool(value)


def apply_overrides(projects: list[Project]) -> list[Project]:
    """Return new ``Project`` objects with any matching overrides applied.

    Originals are not mutated — we return fresh instances so re-scanning
    later doesn't keep stale overrides stuck on.
    """
    with _lock:
        data = _read()

    if not data:
        return list(projects)

    out: list[Project] = []
    for p in projects:
        ov = data.get(p.name)
        if not ov:
            out.append(p)
            continue
        hidden = set(ov.get("hidden_signals", []))
        np = Project(
            name=p.name,
            path=p.path,
            planned_tasks=p.planned_tasks,
            completed_tasks=p.completed_tasks,
            signals=[s for s in p.signals if s not in hidden],
            notes=list(p.notes),
            completion_override=(
                float(ov["completion"])
                if "completion" in ov and ov["completion"] is not None
                else None
            ),
            status_override=(
                str(ov["status_label"]) if ov.get("status_label") else None
            ),
        )
        if ov.get("notes"):
            np.notes.extend(str(n) for n in ov["notes"] if str(n).strip())
        out.append(np)
    return out


def as_dict(name: str) -> dict:
    """Return the raw override dict for a project (for the edit dialog)."""
    return dict(get_override(name) or {})
