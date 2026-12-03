"""Skip rule of the tests that start the agent harness.

On a machine without Node.js or the harness packages these tests are skipped with the reason. When the environment
variable BENCH_REQUIRE_HARNESS is 1 (set in CI), they are never skipped, so a harness that cannot start makes them fail
instead of hiding them behind a skip (requirement CI-08).
"""
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bench.core import agent  # noqa: E402

REQUIRE_ENV = "BENCH_REQUIRE_HARNESS"


def needs_harness():
    """Decorator for a test or test class that starts the harness."""
    if os.environ.get(REQUIRE_ENV) == "1":
        return lambda obj: obj
    problem = agent.harness_problem()
    return unittest.skipIf(problem, f"agent harness: {problem}")
