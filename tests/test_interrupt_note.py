"""The log line of a pause or stop request tells whether a running job is dropped or none was started."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bench.core import sweep  # noqa: E402


class InterruptNoteTest(unittest.TestCase):
    def test_between_two_jobs_nothing_is_measured_again(self):
        note = sweep.interrupt_note(sweep.Interrupted("pause", "web"), 4, started=False)
        self.assertEqual(note, "pause requested (web); job 4 will start after the resume")

    def test_a_dropped_job_is_measured_again(self):
        note = sweep.interrupt_note(sweep.Interrupted("pause", "cli"), 4, started=True)
        self.assertEqual(note, "pause requested (cli); job 4 will be measured again")

    def test_unknown_source(self):
        self.assertIn("(unknown source)", sweep.interrupt_note(sweep.Interrupted("stop"), 1, started=False))


if __name__ == "__main__":
    unittest.main()
