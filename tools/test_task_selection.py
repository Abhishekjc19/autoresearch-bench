import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from task_selection import select_tasks


class TaskSelectionTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.tasks = [self.root / "group" / name for name in ("a", "b")]
        for task in self.tasks:
            task.mkdir(parents=True)
            (task / "task.toml").touch()

    def test_no_arguments_selects_every_task(self):
        self.assertEqual(select_tasks(self.root, []), self.tasks)

    def test_paths_are_normalized_and_deduplicated(self):
        names = ["tasks/group/b/", "group/b", r"tasks\group\b"]
        self.assertEqual(select_tasks(self.root, names), self.tasks[1:])

    def test_unknown_names_abort_even_with_valid_tasks(self):
        for names in (["z", "x"], ["group/a", "z", "x"]):
            with self.subTest(names=names), redirect_stderr(StringIO()) as errors:
                with self.assertRaises(SystemExit) as caught:
                    select_tasks(self.root, names)
                self.assertEqual(caught.exception.code, 2)
                self.assertEqual(errors.getvalue(), "Unknown task(s): x, z\n")
