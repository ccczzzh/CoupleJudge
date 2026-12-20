import unittest
from authorization import Hold, canonical, digest
from sql_driver_fixture import OfflineCursorRows, activate_live
from sql_session_capture import ReadOnlySessionCapture
from targets import Target
from trusted_helper import phase_command, SESSION_QUERY, REVISION_QUERY


class Cursor:
    def __init__(self, rows):
        self.rows = iter(rows)
        self.calls = []

    def execute(self, sql):
        self.calls.append(sql)

    def fetchmany(self, limit):
        self.calls.append(limit)
        value = next(self.rows)
        if isinstance(value, Exception):
            raise value
        return value


class CursorTests(unittest.TestCase):
    def setUp(self):
        self.target = Target("S", "1", "a"*64, "b"*64, "v", "c"*64, "1:2",
                             "12345678-1234-1234-1234-123456789abc", "m", "i", "d"*64, "hm", "hi")
        self.command = phase_command(self.target, "0009")
        self.ipc = dict(kind="LOCAL_IPC_PROOF_ONLY", helper_pid=5, helper_start=99,
                        helper_namespace="2:3", proof_sha256="e"*64,
                        command_sha256=digest(canonical(self.command)))
        self.row = (42, self.target.server_uuid.encode(), b"btwn_b4_synthetic", b"btwn_b4_test@localhost")

    def test_integrates_with_existing_identity_capture(self):
        cursor = Cursor([[self.row], [], [self.row]])
        rows = OfflineCursorRows(cursor)
        result = ReadOnlySessionCapture().capture(self.target, "0009", self.command, "before", self.ipc, rows)
        self.assertEqual(result["server_uuid"], self.target.server_uuid)
        self.assertEqual(cursor.calls, [SESSION_QUERY, 2, REVISION_QUERY, 2, SESSION_QUERY, 2])
        with self.assertRaises(Hold):
            rows(SESSION_QUERY)
        self.assertEqual(len(cursor.calls), 6)

    def test_sql_outside_sequence_rejected_before_cursor_access(self):
        cursor = Cursor([])
        rows = OfflineCursorRows(cursor)
        for statement in (REVISION_QUERY, SESSION_QUERY):
            with self.assertRaises(Hold):
                rows(statement)
        self.assertEqual(cursor.calls, [])

    def test_multiple_rows_and_invalid_scalar_rejected(self):
        for values in ([self.row, self.row], [(True, *self.row[1:])],
                       [(42, b"\xff", *self.row[2:])]):
            with self.subTest(values=values):
                cursor = Cursor([values])
                rows = OfflineCursorRows(cursor)
                with self.assertRaises(Hold):
                    rows(SESSION_QUERY)
                with self.assertRaises(Hold):
                    rows(REVISION_QUERY)
                self.assertEqual(cursor.calls, [SESSION_QUERY, 2])

    def test_driver_exception_neither_retried_nor_leaked(self):
        cursor = Cursor([RuntimeError("fake private driver text")])
        rows = OfflineCursorRows(cursor)
        for _ in range(2):
            with self.assertRaisesRegex(Hold, "^offline SQL cursor rejected$"):
                rows(SESSION_QUERY)
        self.assertEqual(cursor.calls, [SESSION_QUERY, 2])

    def test_live_entry_rejected(self):
        with self.assertRaises(Hold):
            activate_live()
