import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from todo.cli import main
from datetime import date

from todo.storage import Task, TaskStore, parse_due


class TempFileTestCase(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.path = Path(self.tmpdir.name) / "tasks.json"

    def tearDown(self):
        self.tmpdir.cleanup()


class TestTaskStore(TempFileTestCase):
    def test_add_and_persist(self):
        store = TaskStore(self.path)
        store.add("Buy milk")
        store.add("Walk dog")
        reloaded = TaskStore(self.path)
        self.assertEqual([t.text for t in reloaded.tasks], ["Buy milk", "Walk dog"])
        self.assertEqual([t.id for t in reloaded.tasks], [1, 2])

    def test_empty_text_rejected(self):
        with self.assertRaises(ValueError):
            TaskStore(self.path).add("   ")

    def test_done_and_undo(self):
        store = TaskStore(self.path)
        task = store.add("Read book")
        store.set_done(task.id)
        self.assertTrue(TaskStore(self.path).get(task.id).done)
        store.set_done(task.id, False)
        self.assertFalse(TaskStore(self.path).get(task.id).done)

    def test_delete_and_ids_not_reused_for_remaining(self):
        store = TaskStore(self.path)
        store.add("a")
        store.add("b")
        store.delete(1)
        self.assertEqual(store.add("c").id, 3)

    def test_invalid_priority(self):
        with self.assertRaises(ValueError):
            TaskStore(self.path).add("x", priority="urgent")

    def test_old_files_without_priority_still_load(self):
        self.path.write_text('[{"id": 1, "text": "old", "done": false, "created": "2026-01-01T00:00:00"}]')
        self.assertEqual(TaskStore(self.path).get(1).priority, "normal")

    def test_parse_due(self):
        today = date(2026, 3, 10)
        self.assertEqual(parse_due("today", today), "2026-03-10")
        self.assertEqual(parse_due("Tomorrow", today), "2026-03-11")
        self.assertEqual(parse_due("2026-12-31", today), "2026-12-31")
        with self.assertRaises(ValueError):
            parse_due("next week", today)

    def test_is_overdue(self):
        today = date(2026, 3, 10)
        self.assertTrue(Task(1, "a", due="2026-03-09").is_overdue(today))
        self.assertFalse(Task(2, "b", due="2026-03-10").is_overdue(today))
        self.assertFalse(Task(3, "c", done=True, due="2026-03-01").is_overdue(today))
        self.assertFalse(Task(4, "d").is_overdue(today))

    def test_missing_id(self):
        with self.assertRaises(KeyError):
            TaskStore(self.path).get(99)

    def test_clear_done(self):
        store = TaskStore(self.path)
        store.add("a")
        store.add("b")
        store.set_done(1)
        self.assertEqual(store.clear_done(), 1)
        self.assertEqual([t.text for t in TaskStore(self.path).tasks], ["b"])


class TestCli(TempFileTestCase):
    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["--file", str(self.path), *args])
        return code, out.getvalue(), err.getvalue()

    def test_add_and_list(self):
        self.run_cli("add", "Buy", "milk")
        code, out, _ = self.run_cli("list")
        self.assertEqual(code, 0)
        self.assertIn("[ ]   Buy milk", out)

    def test_done_and_filters(self):
        self.run_cli("add", "one")
        self.run_cli("add", "two")
        self.run_cli("done", "1")
        _, pending, _ = self.run_cli("list", "--pending")
        _, completed, _ = self.run_cli("list", "--completed")
        self.assertNotIn("one", pending)
        self.assertIn("two", pending)
        self.assertIn("[x]   one", completed)

    def test_priority_marks_and_sort(self):
        self.run_cli("add", "-p", "low", "later")
        self.run_cli("add", "normal", "thing")
        self.run_cli("add", "--priority", "high", "urgent")
        _, out, _ = self.run_cli("list")
        self.assertIn("[ ] ! urgent", out)
        self.assertIn("[ ] - later", out)
        _, out, _ = self.run_cli("list", "--sort", "priority")
        lines = out.splitlines()
        self.assertIn("urgent", lines[0])
        self.assertIn("normal thing", lines[1])
        self.assertIn("later", lines[2])

    def test_error_on_bad_id(self):
        code, _, err = self.run_cli("done", "42")
        self.assertEqual(code, 1)
        self.assertIn("No task with id 42", err)

    def test_edit(self):
        self.run_cli("add", "Buy milk")
        code, out, _ = self.run_cli("edit", "1", "Buy", "oat", "milk")
        self.assertEqual(code, 0)
        self.assertIn("Updated task 1: Buy oat milk", out)
        _, out, _ = self.run_cli("list")
        self.assertIn("Buy oat milk", out)

    def test_edit_empty_text(self):
        self.run_cli("add", "Buy milk")
        code, _, err = self.run_cli("edit", "1", " ")
        self.assertEqual(code, 1)
        self.assertIn("cannot be empty", err)

    def test_due_dates_and_overdue_filter(self):
        self.run_cli("add", "--due", "2000-01-01", "ancient")
        self.run_cli("add", "-d", "2999-01-01", "future")
        _, out, _ = self.run_cli("list")
        self.assertIn("ancient  (due 2000-01-01) OVERDUE", out)
        self.assertIn("future  (due 2999-01-01)", out)
        self.assertNotIn("2999-01-01) OVERDUE", out)
        _, out, _ = self.run_cli("list", "--overdue")
        self.assertIn("ancient", out)
        self.assertNotIn("future", out)

    def test_bad_due_date(self):
        code, _, err = self.run_cli("add", "--due", "someday", "x")
        self.assertEqual(code, 1)
        self.assertIn("Invalid due date", err)

    def test_search(self):
        self.run_cli("add", "Buy milk")
        self.run_cli("add", "Buy bread")
        self.run_cli("add", "Walk dog")
        _, out, _ = self.run_cli("search", "BUY")
        self.assertIn("Buy milk", out)
        self.assertIn("Buy bread", out)
        self.assertNotIn("Walk dog", out)
        _, out, _ = self.run_cli("search", "pizza")
        self.assertIn("No matching tasks.", out)

    def test_empty_list(self):
        _, out, _ = self.run_cli("list")
        self.assertIn("No tasks.", out)


if __name__ == "__main__":
    unittest.main()
