"""Exercise just the newly composed file and SQL adapters, with Engine/DB fixtures."""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import os
import socket

import authorization as a
from engine_lifecycle import Transcript
from integrated_fixture import run_staged_fixture
from source_input import stage_source_at
from sql_driver_fixture import OfflineCursorRows
from test_mutation_recipe import BODY, fixture
from test_offline import GEN
from trusted_helper import REVISION_QUERY, SESSION_QUERY, phase_command


class FixtureCursor:
    def __init__(self, rows):
        self.rows = rows

    def execute(self, statement):
        self.statement = statement

    def fetchmany(self, limit):
        assert limit == 2
        return self.rows(self.statement)


class FollowOnCompositionTests(TestCase):
    def run_adapters(self, case, transcript, *, wrong_identity):
        def query_factory(target, phase, position):
            revision = phase_command(target, phase)[position + "_revision"]

            def rows(statement):
                if statement == SESSION_QUERY:
                    identity = b"wrong_database" if wrong_identity else b"btwn_b4_synthetic"
                    return [(44, target.server_uuid.encode("ascii"), identity, b"btwn_b4_test@localhost")]
                self.assertEqual(statement, REVISION_QUERY)
                return [] if revision is None else [(revision.encode("ascii"),)]

            return OfflineCursorRows(FixtureCursor(rows))

        with TemporaryDirectory() as path:
            Path(path, "fixture-input").write_bytes(BODY)
            directory = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
            try:
                payload = stage_source_at(directory, "fixture-input", expected_sha256=a.digest(BODY),
                                          recipe=transcript.mutation_recipe)
            finally:
                os.close(directory)
            with patch.object(socket.socket, "connect", side_effect=AssertionError("real connect prohibited")) as conn:
                try:
                    return run_staged_fixture(source=BytesIO(payload), expected_source_sha256=a.digest(BODY),
                        transcript=transcript, generation=GEN, pins=case.pins, env=case.env,
                        probe=lambda role: case.h.details[role]["probe"], grant_bytes=a.canonical(case.grant),
                        api=case.api, review_pr=999, phase_receipt=case.h.receipt, restore_receipt=case.h.restore,
                        query_factory=query_factory, now=lambda: case.h.time, clock=case.clock)
                finally:
                    conn.assert_not_called()

    def test_bounded_file_and_cursor_compose_with_existing_controller(self):
        case, recipe = fixture()
        transcript = Transcript(GEN, case.rows, case.clock, 2000, recipe)
        outcome = self.run_adapters(case, transcript, wrong_identity=False)
        self.assertEqual(case.h.calls, ["0009", "restore", "0010"])
        self.assertEqual(outcome["runtime_authorization"], "HOLD")

    def test_wrong_cursor_identity_prevents_following_phases(self):
        case, recipe = fixture()
        transcript = Transcript(GEN, case.rows, case.clock, 2000, recipe)
        with self.assertRaises(a.Hold):
            self.run_adapters(case, transcript, wrong_identity=True)
        self.assertEqual(case.h.calls, ["0009"])
        self.assertTrue(transcript.closed)
        self.assertFalse(any(name.startswith(("delete-", "stop-")) for name in transcript.log))
