"""Temporary: fails on purpose to check that a failing test fails the CI run (requirement CI-09). Not to be merged."""
import unittest


class FailingOnPurpose(unittest.TestCase):
    def test_fails(self):
        self.fail("deliberate failure for the CI check")
