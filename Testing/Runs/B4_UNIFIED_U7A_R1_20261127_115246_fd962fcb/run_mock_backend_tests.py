
import importlib.util
import json
import socket
import sqlite3
import sys
import unittest

from pathlib import Path

work = Path(sys.argv[1]).resolve()
run = Path(sys.argv[2]).resolve()

sys.path.insert(0, str(work))

blocked_attempts = []

def deny(*args, **kwargs):
    blocked_attempts.append("blocked")
    raise RuntimeError(
        "Real network/database connection prohibited"
    )

socket.socket.connect = deny
socket.socket.connect_ex = deny
socket.create_connection = deny

sqlite3.connect = deny
sqlite3.dbapi2.connect = deny

import sqlalchemy

sqlalchemy.engine.Engine.connect = deny
sqlalchemy.engine.Engine.raw_connection = deny

progress_file = run / "TEST_PROGRESS.txt"

completed = 0
summaries = {}

class ProgressResult(unittest.TextTestResult):
    def stopTest(self, test):
        global completed

        super().stopTest(test)
        completed += 1

        with progress_file.open(
            "a", encoding="ascii"
        ) as f:
            f.write(str(completed) + "\n")

def load_suite(name):
    filename = work / "tests" / name

    spec = importlib.util.spec_from_file_location(
        filename.stem, filename
    )

    module = importlib.util.module_from_spec(spec)

    spec.loader.exec_module(module)

    return unittest.defaultTestLoader.loadTestsFromModule(
        module
    )

suites = [
    (
        "STRUCTURED_RANDOM",
        "test_structured_random_advice.py",
        8
    ),
    (
        "RECOMMENDATION_SAFETY",
        "test_decision_recommendations_safety.py",
        23
    )
]

ok = True

for label, filename, expected in suites:
    suite = load_suite(filename)

    if suite.countTestCases() != expected:
        raise RuntimeError("Unexpected test count")

    result = unittest.TextTestRunner(
        verbosity=2,
        resultclass=ProgressResult
    ).run(suite)

    passed = (
        result.testsRun
        - len(result.failures)
        - len(result.errors)
        - len(result.skipped)
        - len(result.expectedFailures)
        - len(result.unexpectedSuccesses)
    )

    success = (
        result.wasSuccessful()
        and passed == expected
        and result.testsRun == expected
    )

    summaries[label] = {
        "expected": expected,
        "passed": passed,
        "success": success
    }

    ok = ok and success

from app.services import decision_recommendations
from app.services import decision_recommendations_v2

for mod in (
    decision_recommendations,
    decision_recommendations_v2
):
    if not Path(mod.__file__).resolve().is_relative_to(work):
        raise RuntimeError("Unexpected service source")

summaries["blocked_connection_attempts"] = len(
    blocked_attempts
)

summaries["candidate_imports_verified"] = True

(run / "MOCK_TEST_RESULTS.json").write_text(
    json.dumps(summaries, indent=2),
    encoding="utf-8"
)

raise SystemExit(
    0 if ok and not blocked_attempts else 1
)
