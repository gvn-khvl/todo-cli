"""Load and save tasks to a JSON file."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

DEFAULT_FILE = Path.home() / ".todo.json"
PRIORITIES = ("high", "normal", "low")


@dataclass
class Task:
    id: int
    text: str
    done: bool = False
    created: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    priority: str = "normal"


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

    def add(self, text: str, priority: str = "normal") -> Task:
        text = text.strip()
        if not text:
            raise ValueError("Task text cannot be empty")
        if priority not in PRIORITIES:
            raise ValueError(f"Priority must be one of: {', '.join(PRIORITIES)}")
        task = Task(id=self._next_id(), text=text, priority=priority)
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

    def clear_done(self) -> int:
        before = len(self.tasks)
        self.tasks = [t for t in self.tasks if not t.done]
        self.save()
        return before - len(self.tasks)
