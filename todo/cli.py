"""Command-line interface for the to-do app."""

from __future__ import annotations

import argparse
import sys

from todo import __version__
from todo.storage import DEFAULT_FILE, PRIORITIES, Task, TaskStore

PRIORITY_MARKS = {"high": "!", "normal": " ", "low": "-"}


def format_task(t: Task) -> str:
    line = f"{t.id:>3}. [{'x' if t.done else ' '}] {PRIORITY_MARKS[t.priority]} {t.text}"
    if t.due:
        line += f"  (due {t.due})"
        if t.is_overdue():
            line += " OVERDUE"
    return line


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="todo", description="A simple command-line to-do list.")
    parser.add_argument("--file", default=str(DEFAULT_FILE), help=f"task file (default: {DEFAULT_FILE})")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("add", help="add a new task")
    p.add_argument("text", nargs="+", help="task description")
    p.add_argument("-p", "--priority", choices=PRIORITIES, default="normal", help="task priority")
    p.add_argument("-d", "--due", help="due date: YYYY-MM-DD, 'today' or 'tomorrow'")

    p = sub.add_parser("list", help="list tasks")
    p.add_argument("--sort", choices=["id", "priority"], default="id", help="sort order (default: id)")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--all", action="store_true", help="show all tasks (default)")
    group.add_argument("--pending", action="store_true", help="show only unfinished tasks")
    group.add_argument("--completed", action="store_true", help="show only finished tasks")
    group.add_argument("--overdue", action="store_true", help="show only overdue tasks")

    for name, help_text in [
        ("done", "mark a task as finished"),
        ("undo", "mark a task as not finished"),
        ("delete", "delete a task"),
    ]:
        p = sub.add_parser(name, help=help_text)
        p.add_argument("id", type=int, help="task id")

    p = sub.add_parser("edit", help="change a task's text")
    p.add_argument("id", type=int, help="task id")
    p.add_argument("text", nargs="+", help="new task description")

    p = sub.add_parser("search", help="find tasks containing some text")
    p.add_argument("query", nargs="+", help="text to look for (case-insensitive)")

    sub.add_parser("clear", help="remove all finished tasks")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    store = TaskStore(args.file)

    try:
        if args.command == "add":
            task = store.add(" ".join(args.text), args.priority, args.due)
            print(f"Added task {task.id}: {task.text}" + (f" (due {task.due})" if task.due else ""))

        elif args.command == "list":
            tasks = store.tasks
            if args.pending:
                tasks = [t for t in tasks if not t.done]
            elif args.completed:
                tasks = [t for t in tasks if t.done]
            elif args.overdue:
                tasks = [t for t in tasks if t.is_overdue()]
            if args.sort == "priority":
                tasks = sorted(tasks, key=lambda t: PRIORITIES.index(t.priority))
            if not tasks:
                print("No tasks.")
            for t in tasks:
                print(format_task(t))

        elif args.command == "done":
            task = store.set_done(args.id, True)
            print(f"Completed task {task.id}: {task.text}")

        elif args.command == "undo":
            task = store.set_done(args.id, False)
            print(f"Reopened task {task.id}: {task.text}")

        elif args.command == "delete":
            task = store.delete(args.id)
            print(f"Deleted task {task.id}: {task.text}")

        elif args.command == "edit":
            task = store.edit(args.id, " ".join(args.text))
            print(f"Updated task {task.id}: {task.text}")

        elif args.command == "search":
            matches = store.search(" ".join(args.query))
            if not matches:
                print("No matching tasks.")
            for t in matches:
                print(format_task(t))

        elif args.command == "clear":
            count = store.clear_done()
            print(f"Removed {count} finished task(s).")

    except (KeyError, ValueError) as e:
        print(f"Error: {e.args[0]}", file=sys.stderr)
        return 1
    return 0
