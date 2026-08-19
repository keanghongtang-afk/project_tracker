"""Scan the Web Project folder and compute completion percentages.

The scanner walks every direct subfolder of a given root (default: the user's
"Web Project" directory). For each one it:

  1. Looks for planning-style markdown/text files (``README.md``,
     ``PLANNING.txt``, ``Plannig.txt``, ``PROJECT.md``, ``SYSTEMDESIGN.md``,
     ``Shcemas.md``, ``BACKEND_FIXES_REQUIRED.md``, ``note.txt``,
     ``brainstorm.txt``) and counts checkbox-style ``[ ]`` / ``[x]`` tasks.
     That gives us the **planned tasks** total.
  2. Looks for implemented signals — frontend files (``src/``, ``pages/``,
     ``components/``, ``public/``, ``assets/``, ``index.html``),
     backend files (``app/``, ``src/``, ``main.py``), infrastructure
     (``dockerfile``, ``docker-compose.yaml``, ``package.json``,
     ``pyproject.toml``, ``requirements.txt``, ``vite.config.js``).
  3. Computes a percentage combining the two sources, clamped to 0-100.

The output is a list of ``Project`` dataclasses that the Tk UI consumes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path


# ---- defaults ---------------------------------------------------------

# Default root: the user's "Web Project" folder.
# Override by passing ``root=`` to ``scan_projects``.
DEFAULT_ROOT = Path(r"C:\Users\hackg\OneDrive\Desktop\Web Project")


# Names we skip entirely — not projects.
SKIP_NAMES = {
    ".git",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "dist",
    "build",
    ".next",
    ".cache",
    ".idea",
    ".vscode",
    "uploads",
}

# Files we treat as planning / spec / design docs. We scan them for tasks.
PLANNING_DOC_NAMES = {
    "readme.md",
    "planning.txt",
    "plannig.txt",     # the user's common typo
    "project.md",
    "systemdesign.md",
    "shcemas.md",
    "backend_fixes_required.md",
    "note.txt",
    "brainstorm.txt",
}

# Frontend-ish signals: dirs that count as implemented frontend work.
FRONTEND_DIRS = {"src", "pages", "components", "public", "assets", "photos"}

# Backend-ish signals.
BACKEND_DIRS = {"app", "src"}

# Standalone files that signal implemented code.
CODE_FILES = {
    "main.py",
    "app.py",
    "index.html",
    "package.json",
    "pyproject.toml",
    "requirements.txt",
    "vite.config.js",
    "tailwind.config.js",
    "dockerfile",
    "docker-compose.yaml",
    "compose.yaml",
    "uv.lock",
    "package-lock.json",
    "eslint.config.js",
}


# ---- data -------------------------------------------------------------


@dataclass
class Project:
    """One project under the Web Project root."""

    name: str
    path: Path
    planned_tasks: int = 0
    completed_tasks: int = 0
    signals: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    # When set, overrides the computed completion percentage.
    completion_override: float | None = None
    # When set, overrides the computed status label.
    status_override: str | None = None

    @property
    def completion(self) -> float:
        """Return a 0-100 completion percentage.

        Order of precedence:
          1. ``completion_override`` if set (manual edit).
          2. Computed blend of checkbox ratio + signal score.
        """
        if self.completion_override is not None:
            return round(min(100.0, max(0.0, self.completion_override)), 1)

        # Signal-based score
        signal_score = min(85.0, len(self.signals) * 12.0)

        # Checkbox-based score
        if self.planned_tasks > 0:
            checkbox_score = (self.completed_tasks / self.planned_tasks) * 100.0
        else:
            checkbox_score = 0.0

        return round(min(100.0, max(signal_score, checkbox_score)), 1)

    @property
    def status_label(self) -> str:
        if self.status_override:
            return self.status_override
        pct = self.completion
        if pct >= 90:
            return "Complete"
        if pct >= 60:
            return "Nearly there"
        if pct >= 30:
            return "In progress"
        if pct > 0:
            return "Started"
        return "Not started"


# ---- helpers ----------------------------------------------------------


_CHECKED = re.compile(r"^\s*-\s*\[x\]\s+", re.IGNORECASE | re.MULTILINE)
_UNCHECKED = re.compile(r"^\s*-\s*\[\s\]\s+", re.IGNORECASE | re.MULTILINE)
_SECTION_TASK = re.compile(r"^\s*\d+\.\s+\*\*", re.MULTILINE)


def _count_tasks_in_text(text: str) -> tuple[int, int]:
    """Return ``(completed, total)`` checkbox-style tasks found in ``text``.

    Falls back to numbered ``N. **Task**`` sections if no checkboxes exist.
    """
    checked = len(_CHECKED.findall(text))
    unchecked = len(_UNCHECKED.findall(text))
    if checked or unchecked:
        return checked, checked + unchecked

    # No checkboxes — count numbered top-level tasks in planning docs.
    sections = len(_SECTION_TASK.findall(text))
    if sections:
        # Heuristic: assume none are checked if no explicit marker.
        return 0, sections
    return 0, 0


def _list_immediate(path: Path) -> list[Path]:
    try:
        return [p for p in path.iterdir()]
    except (PermissionError, FileNotFoundError, OSError):
        return []


def _walk_for_signals(
    root: Path, max_depth: int = 3,
) -> list[str]:
    """Walk ``root`` up to ``max_depth`` levels deep, collecting signals.

    Skips noisy / irrelevant directories (``SKIP_NAMES``). Counts each
    signal once per project.
    """
    found: list[str] = []
    seen: set[str] = set()

    def visit(p: Path, depth: int) -> None:
        if depth > max_depth:
            return
        for entry in _list_immediate(p):
            if entry.name in SKIP_NAMES:
                continue
            if entry.is_dir():
                name = entry.name.lower()
                if name in FRONTEND_DIRS and name not in seen:
                    seen.add(name)
                    found.append(f"frontend/{name}")
                elif name in BACKEND_DIRS and name not in seen:
                    if name == "src" and "frontend/src" in found:
                        # already counted as frontend; don't double-credit
                        pass
                    else:
                        seen.add(name)
                        found.append(f"backend/{name}" if name != "src" else "src")
                else:
                    visit(entry, depth + 1)
            elif entry.is_file():
                name = entry.name.lower()
                if name in CODE_FILES and name not in seen:
                    seen.add(name)
                    found.append(name)

    visit(root, 0)

    # full-stack bonus
    has_frontend = any(s.startswith("frontend") for s in found)
    has_backend = any(s.startswith("backend") for s in found)
    if has_frontend and has_backend:
        found.append("full-stack")
    return found


def _scan_signals(path: Path) -> list[str]:
    """Collect human-readable implementation signals under ``path``."""
    return _walk_for_signals(path)


def _scan_planning(path: Path) -> tuple[int, int, list[str]]:
    """Read planning docs and return ``(completed, total, doc_names)``."""
    completed = 0
    total = 0
    docs: list[str] = []
    for entry in _list_immediate(path):
        if entry.is_file() and entry.name.lower() in PLANNING_DOC_NAMES:
            docs.append(entry.name)
            try:
                text = entry.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            c, t = _count_tasks_in_text(text)
            completed += c
            total += t
    return completed, total, docs


def _scan_one(path: Path) -> Project:
    name = path.name
    project = Project(name=name, path=path)

    project.completed_tasks, project.planned_tasks, docs = _scan_planning(path)
    project.signals = _scan_signals(path)
    if docs:
        project.notes.append(f"Planning docs: {', '.join(sorted(docs))}")
    return project


# ---- public -----------------------------------------------------------


def scan_projects(root: Path | str | None = None) -> list[Project]:
    """Scan ``root`` and return one ``Project`` per direct subfolder.

    Folders listed in ``SKIP_NAMES`` are excluded. Projects are sorted by
    name (case-insensitive).
    """
    base = Path(root) if root else DEFAULT_ROOT
    if not base.exists():
        return []

    projects: list[Project] = []
    for entry in sorted(base.iterdir(), key=lambda p: p.name.lower()):
        if not entry.is_dir():
            continue
        if entry.name in SKIP_NAMES:
            continue
        projects.append(_scan_one(entry))
    return projects


def is_project_folder(path: Path) -> bool:
    """Quick check — does ``path`` look like a project (has code or docs)?"""
    if not path.is_dir():
        return False
    for entry in _list_immediate(path):
        name = entry.name.lower()
        if entry.is_dir() and name in FRONTEND_DIRS | BACKEND_DIRS:
            return True
        if entry.is_file() and (name in CODE_FILES or name in PLANNING_DOC_NAMES):
            return True
    return False
