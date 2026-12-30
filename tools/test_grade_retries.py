"""Exercise the grading driver without installing Modal or starting cloud jobs."""

import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch


class GradeRetriesTest(unittest.TestCase):
    def run_driver(self, outcomes):
        settings = dict(task_dir=".", build_secret=None, own_image=True, grading_env={},
                        submissions={"demo": "."}, name="test", volume="test", models_volume=None,
                        gpu=None, cpus=1, memory_mb=512, region=None, timeout_sec=60, repeats=1)
        modal = MagicMock()
        modal.App.return_value.function.return_value = lambda fn: fn
        with patch.dict(sys.modules, {"modal": modal}), patch.dict(os.environ, {
            "GRADE_SETTINGS": json.dumps(settings)
        }, clear=True):
            driver = runpy.run_path(str(Path(__file__).with_name("grade_on_modal.py")))["drive"]

        grade = MagicMock()
        calls = []
        for outcome in outcomes:
            call = MagicMock()
            call.get.return_value = outcome
            calls.append(outcome if isinstance(outcome, Exception) else call)
        grade.spawn.side_effect = calls + [MagicMock()]
        with tempfile.TemporaryDirectory() as root, patch.dict(
            driver.__globals__, {"grade": grade, "HOST_TRIES": 3, "Path": lambda _: Path(root)}
        ):
            result, = driver()
        self.assertEqual(grade.spawn.call_count, len(outcomes))
        return result

    def test_exhaustion_does_not_start_an_unused_job(self):
        result = self.run_driver([{"wrong_host": "cpu"}] * 3)
        self.assertEqual(result["hosts_skipped"], 3)
        self.assertIn("harness_error", result)

    def test_success_on_last_attempt(self):
        result = self.run_driver([{"wrong_host": "cpu"}] * 2 + [{"reward": 1}])
        self.assertEqual(result["reward"], 1)
        self.assertEqual(result["hosts_skipped"], 2)

    def test_first_host_works(self):
        self.assertEqual(self.run_driver([{"reward": 1}])["hosts_skipped"], 0)

    def test_retry_launch_error_is_recorded(self):
        result = self.run_driver([{"wrong_host": "cpu"}, RuntimeError("launch failed")])
        self.assertIn("launch failed", result["harness_error"])
        self.assertEqual(result["hosts_skipped"], 1)
