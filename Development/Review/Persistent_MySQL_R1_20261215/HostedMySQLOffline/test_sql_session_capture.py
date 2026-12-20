import unittest
from authorization import Hold, canonical, digest
from sql_session_capture import ReadOnlySessionCapture, activate_live
from targets import Target
from trusted_helper import phase_command, SESSION_QUERY, REVISION_QUERY

class CaptureTests(unittest.TestCase):
    def setUp(self):
        self.target=Target("S","1","a"*64,"b"*64,"v","c"*64,"1:2",
                           "12345678-1234-1234-1234-123456789abc","m","i","d"*64,"hm","hi")
        self.command=phase_command(self.target,"0009")
        self.ipc=dict(kind="LOCAL_IPC_PROOF_ONLY",helper_pid=5,helper_start="99",helper_namespace="2:3",
                      proof_sha256="e"*64,command_sha256=digest(canonical(self.command)))
        self.row=[42,self.target.server_uuid,"btwn_b4_synthetic","btwn_b4_test@localhost"]
        self.calls=[]
        self.cap=ReadOnlySessionCapture()

    def run_capture(self,replies,position="before"):
        it=iter(replies)
        def query(statement):
            self.calls.append(statement)
            row=next(it)
            if isinstance(row,Exception):
                raise row
            return row
        return self.cap.capture(self.target,"0009",self.command,position,self.ipc,query)

    def test_fixed_queries_and_same_session(self):
        a=self.run_capture([[self.row],[],[self.row]])
        self.cap=ReadOnlySessionCapture()
        b=self.run_capture([[self.row],[[self.command["after_revision"]]],[self.row]],"after")
        self.assertEqual(a["session"],b["session"])
        self.assertEqual(self.calls,[SESSION_QUERY,REVISION_QUERY,SESSION_QUERY]*2)

    def test_wrong_account_stops_and_cannot_retry(self):
        with self.assertRaises(Hold):
            self.run_capture([[self.row[:-1]+["root@localhost"]]])
        with self.assertRaises(Hold):
            self.run_capture([[self.row]])
        self.assertEqual(self.calls,[SESSION_QUERY])

    def test_wrong_revision(self):
        with self.assertRaises(Hold):
            self.run_capture([[self.row],[["wrong"],["extra"]]],"after")
        self.assertEqual(self.calls,[SESSION_QUERY,REVISION_QUERY])

    def test_reconnect_rejected(self):
        with self.assertRaises(Hold):
            self.run_capture([[self.row],[],[[43]+self.row[1:]]])

    def test_wrong_command_precedes_all_queries(self):
        self.ipc["command_sha256"]="0"*64
        with self.assertRaises(Hold):
            self.run_capture([])
        self.assertEqual(self.calls,[])
        with self.assertRaises(Hold):
            activate_live()

    def test_driver_error_redacted(self):
        with self.assertRaisesRegex(Hold,"^offline SQL capture rejected$"):
            self.run_capture([[self.row],RuntimeError("fixture dsn")])
