"""Load and save tasks to a JSON file."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

DEFAULT_FILE = Path.home() / ".todo.json"
PRIORITIES = ("high", "normal", "low")


def parse_due(value: str, today: date | None = None) -> str:
    """Turn 'today', 'tomorrow' or 'YYYY-MM-DD' into an ISO date string."""
    today = today or date.today()
    value = value.strip().lower()
    if value == "today":
        return today.isoformat()
    if value == "tomorrow":
        return (today + timedelta(days=1)).isoformat()
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise ValueError(f"Invalid due date '{value}' (use YYYY-MM-DD, 'today' or 'tomorrow')") from None


@dataclass
class Task:
    id: int
    text: str
    done: bool = False
    created: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    priority: str = "normal"
    due: str | None = None  # ISO date, e.g. "2026-12-31"

    def is_overdue(self, today: date | None = None) -> bool:
        if self.done or self.due is None:
            return False
        return date.fromisoformat(self.due) < (today or date.today())


class TaskStore:
    """A list of tasks stored in a JSON file."""

    def __init__(self, path: Path | str = DEFAULT_FILE):
        self.path = Path(path)
        self.tasks: list[Task] = self._load()

    def _load(self) -> list[Task]:
        if not self.path.exists():
            return []
        with self.path.open(encoding="utf-8") as f:
            data = json.load(f)
        return [Task(**item) for item in data]

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as f:
            json.dump([asdict(t) for t in self.tasks], f, indent=2)

    def _next_id(self) -> int:
        return max((t.id for t in self.tasks), default=0) + 1

    def get(self, task_id: int) -> Task:
        for task in self.tasks:
            if task.id == task_id:
                return task
        raise KeyError(f"No task with id {task_id}")

    def add(self, text: str, priority: str = "normal", due: str | None = None) -> Task:
        text = text.strip()
        if not text:
            raise ValueError("Task text cannot be empty")
        if priority not in PRIORITIES:
            raise ValueError(f"Priority must be one of: {', '.join(PRIORITIES)}")
        if due is not None:
            due = parse_due(due)
        task = Task(id=self._next_id(), text=text, priority=priority, due=due)
        self.tasks.append(task)
        self.save()
        return task

    def edit(self, task_id: int, text: str) -> Task:
        text = text.strip()
        if not text:
            raise ValueError("Task text cannot be empty")
        task = self.get(task_id)
        task.text = text
        self.save()
        return task

    def set_done(self, task_id: int, done: bool = True) -> Task:
        task = self.get(task_id)
        task.done = done
        self.save()
        return task

    def delete(self, task_id: int) -> Task:
        task = self.get(task_id)
        self.tasks.remove(task)
        self.save()
        return task

    def search(self, query: str) -> list[Task]:
        query = query.lower()
        return [t for t in self.tasks if query in t.text.lower()]

    def clear_done(self) -> int:
        before = len(self.tasks)
        self.tasks = [t for t in self.tasks if not t.done]
        self.save()
        return before - len(self.tasks)
