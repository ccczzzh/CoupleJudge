"""Read-only data parsing/path tests; no execution on an AWS Guest."""
import os
from pathlib import Path
import tempfile
import time
import unittest
from authorization import Hold, json_object
from unittest.mock import patch
import aws_install_no_start as n
import aws_guest_readback as g


def rows():
    return [[p, "all" if p == "init-system-helpers" else "amd64", v, "install ok installed"]
            for p,v in n.EXISTING]

def encode(r):
    return ("\n".join("\t".join(x) for x in r)+"\n").encode()


class GuestReadbackTests(unittest.TestCase):
    def test_complete_exact_inventory_sorted_from_raw(self):
        self.assertEqual(g._inventory(encode(list(reversed(rows())))), sorted(rows()))

    def test_abi_and_conflict_drift_rejected(self):
        for bad in (rows()[:-1], rows()+[["docker.io","amd64","1","install ok installed"]],
                    rows()+[rows()[0]]):
            with self.subTest(bad=bad[-1]), self.assertRaises(Hold):
                g._inventory(encode(bad))

    def test_wrong_arch_or_malformed_row(self):
        r = rows()
        r[0][1] = "arm64"
        with self.assertRaises(Hold):
            g._inventory(encode(r))
        with self.assertRaises(Hold):
            g._inventory(b"a\tb\n")

    def test_dangling_symlink_is_not_absent(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"path"
            self.assertEqual(g._path_observation(str(p)),{"kind":"absent-lstat"})
            p.symlink_to("missing")
            self.assertEqual(g._path_observation(str(p))["kind"],"symlink")

    def test_commands_are_exact_readonly_and_no_fallback(self):
        with self.assertRaises(Hold):
            g._collect_fixed("foreign", ("/usr/bin/systemctl","start","docker.service"), time.monotonic_ns()+10**9)
        self.assertTrue(all(argv[0] in ("/usr/bin/systemctl","/usr/bin/dpkg-query","/usr/bin/dpkg")
                            for _,argv in g.COMMANDS))

    def test_expired_window_denied_before_environment(self):
        with self.assertRaises(Hold):
            g.collect_guest_preflight(expected_boot_sha256="a"*64, window_binding_sha256="b"*64,
                                      deadline_ns=time.monotonic_ns()-1)

    def test_partial_receipt_does_not_claim_exit_or_complete(self):
        import base64
        r = g._receipt("inventory",g.COMMANDS[0][1],1,2,None,
                       {"stdout":bytearray(b"prefix"),"stderr":bytearray()},
                       "UNKNOWN_NO_RETRY_PREFIX_ONLY")
        self.assertIsNone(r["exit"])
        self.assertEqual(base64.b64decode(r["stdout"]),b"prefix")
        self.assertEqual(r["status"],"UNKNOWN_NO_RETRY_PREFIX_ONLY")

    def test_capture_retains_invalid_inventory_and_stops(self):
        import base64
        variants = [(b"invalid inventory", 0, b""), (encode(rows()), 2, b"error"),
                    (encode(rows()), 0, b"unexpected stderr")]
        for raw, code, err in variants:
            with self.subTest(code=code, err=err):
                receipt = g._receipt("inventory",g.COMMANDS[0][1],1,2,code,
                                     {"stdout":raw,"stderr":err},"COMPLETE_READBACK")
                with patch.object(g, "_identity_guard"), patch.object(g,"_collect_fixed", return_value=receipt) as collect:
                    out = json_object(g.collect_guest_preflight(expected_boot_sha256="a"*64,
                                      window_binding_sha256="b"*64,deadline_ns=time.monotonic_ns()+10**9))
                self.assertEqual(out["status"],"UNKNOWN_NO_RETRY")
                self.assertIsNone(out["inventory"])
                self.assertEqual(out["command_results"],[receipt])
                self.assertEqual(base64.b64decode(out["command_results"][0]["stdout"]),raw)
                self.assertEqual(collect.call_count,1)

    def test_capture_preserves_malformed_base64_and_non_inventory_exit(self):
        good = g._receipt("inventory",g.COMMANDS[0][1],1,2,0,
                          {"stdout":encode(rows()),"stderr":b""},"COMPLETE_READBACK")
        malformed = dict(good,stdout="!!")
        bad_audit = g._receipt("audit",g.COMMANDS[1][1],3,4,1,
                               {"stdout":b"audit output","stderr":b"failure"},"COMPLETE_READBACK")
        for receipts in ([malformed],[good,bad_audit]):
            with patch.object(g,"_identity_guard"),patch.object(g,"_collect_fixed",side_effect=receipts):
                out = json_object(g.collect_guest_preflight(expected_boot_sha256="a"*64,
                                  window_binding_sha256="b"*64,deadline_ns=time.monotonic_ns()+10**9))
            self.assertEqual(out["status"],"UNKNOWN_NO_RETRY")
            self.assertIsNone(out["inventory"])
            self.assertEqual(out["command_results"],receipts)

    def test_late_path_failure_retains_all_command_originals(self):
        receipts = [g._receipt(label,argv,1,2,0,
                    {"stdout":encode(rows()) if label=="inventory" else b"","stderr":b""},
                    "COMPLETE_READBACK") for label,argv in g.COMMANDS]
        with patch.object(g,"_identity_guard"),patch.object(g,"_collect_fixed",side_effect=receipts),patch.object(g,"_path_observation",side_effect=Hold("path drift")):
            out = json_object(g.collect_guest_preflight(expected_boot_sha256="a"*64,
                              window_binding_sha256="b"*64,deadline_ns=time.monotonic_ns()+10**9))
        self.assertEqual(out["status"],"UNKNOWN_NO_RETRY")
        self.assertEqual(out["command_results"],receipts)
        self.assertIsNone(out["inventory"])

    def test_live_ingress_still_denied(self):
        with self.assertRaises(Hold):
            g.activate_live()


if __name__ == "__main__":
    unittest.main()
