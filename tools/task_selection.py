"""Shared task selection for the benchmark command-line tools."""

import sys
from pathlib import Path


def select_tasks(root: Path, selected: list[str]) -> list[Path]:
    """Validate the entire selection before a command can write any files."""
    tasks = sorted(path.parent for path in root.glob("*/*/task.toml"))
    if not selected:
        return tasks

    requested = {name.replace("\\", "/").strip("/").removeprefix("tasks/") for name in selected}
    available = {task.relative_to(root).as_posix(): task for task in tasks}
    missing = requested - available.keys()
    if missing:
        print(f"Unknown task(s): {', '.join(sorted(missing))}", file=sys.stderr)
        raise SystemExit(2)
    return [available[name] for name in sorted(requested)]
