"""New raw-evidence binding tests; all install transcripts here are synthetic."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from authorization import Hold, canonical, digest, json_object
import aws_install_no_start as n
import aws_install_evidence_handoff as handoff
import aws_guest_readback as g
from test_aws_install_no_start import preflight_fixture, guard_fixture, post_fixture


class InstallOriginalsTests(unittest.TestCase):
    def setUp(self):
        pre = preflight_fixture()
        raw_inventory = ("\n".join("\t".join(row) for row in pre["inventory"])+"\n").encode()
        receipts = []
        for i,(label,argv) in enumerate(g.COMMANDS):
            output = raw_inventory if label=="inventory" else (
                b"LoadState=not-found\nActiveState=inactive\n" if label in n.UNITS else b"")
            receipts.append(g._receipt(label,argv,20+i*2,21+i*2,0,
                                      {"stdout":output,"stderr":b""},"COMPLETE_READBACK"))
        observations = {**{p:{"kind":"absent-lstat"} for p in pre["paths"]},
                        **{p:dict(v,nlink=1) for p,v in pre["helpers"].items()},
                        **{p:{"kind":"regular","uid":0,"gid":0,"mode":0o644,"nlink":1,"sha256":v}
                           for p,v in pre["trigger_hashes"].items()}}
        # Exercise the actual #203 byte-producing entry, mocking only the
        # external Guest I/O/time; no real Guest, command or system mutation.
        with patch.object(g,"_identity_guard"),patch.object(g,"_collect_fixed",side_effect=receipts), \
             patch.object(g,"_path_observation",side_effect=lambda p,**kw: observations[p]), \
             patch.object(g.time,"monotonic_ns",side_effect=[15,49,50]):
            self.capture_raw = g.collect_guest_preflight(expected_boot_sha256="b"*64,
                                window_binding_sha256=pre["window_binding_sha256"], deadline_ns=1000)
        self.capture = json_object(self.capture_raw)
        pre["capture_sha256"]=digest(self.capture_raw)
        self.plan = n.prepare_installation(pre)
        self.pre = canonical(pre)
        self.guard = canonical(guard_fixture(self.plan))
        self.post = canonical(post_fixture(self.plan))
        self.trace = {k: ("synthetic fixture "+k).encode() for k in handoff.TRACE_NAMES}
        self.pairs = tuple((b"fixture stdout",b"") for _ in handoff._expected())
        rows = []
        for i,((phase,cmd), (o,e)) in enumerate(zip(handoff._expected(),self.pairs)):
            start = 100 + i*10
            rows.append({"seq":i,"phase":phase,"argv":list(cmd.argv),
                         "environment":[list(x) for x in cmd.environment],
                         "started_ns":start,"ended_ns":start+5,"exit":cmd.expected_exit,
                         "stdout_sha256":digest(o),"stderr_sha256":digest(e),
                         "stdout_bytes":len(o),"stderr_bytes":len(e)})
        self.m = {"schema":handoff.DOMAIN,"plan_sha256":self.plan.plan_sha256,
                  "window_binding_sha256":self.plan.window_binding_sha256,
                  "boot_id_sha256":"b"*64,"supervisor_sha256":"c"*64,
                  "window_start_ns":10,"deadline_ns":1000,"interval_start_ns":90,"interval_end_ns":900,
                  "preflight_sha256":digest(self.pre),"guest_capture_sha256":digest(self.capture_raw),"guard_sha256":digest(self.guard),
                  "post_sha256":digest(self.post),"trace_sha256":{k:digest(v) for k,v in self.trace.items()},
                  "commands":rows}

    def verify(self, m=None, **kw):
        raw = canonical(self.m if m is None else m)
        args = dict(plan=self.plan,manifest_raw=raw,expected_manifest_sha256=digest(raw),
                    expected_window_start_ns=10,expected_deadline_ns=1000,expected_boot_sha256="b"*64,
                    expected_supervisor_sha256="c"*64,guest_capture_raw=self.capture_raw,
                    expected_guest_capture_sha256=digest(self.capture_raw),preflight_raw=self.pre,guard_raw=self.guard,
                    post_raw=self.post,stdout_stderr=self.pairs,trace_originals=self.trace)
        args.update(kw)
        return handoff.verify_originals(**args)

    def test_exact_originals_validate_but_no_start_remains_hold(self):
        out = json_object(self.verify())
        self.assertEqual(out["command_count"], 65)
        self.assertEqual(out["installation_acceptance"], "HOLD")
        self.assertEqual(out["continuous_no_start"], "NOT_ESTABLISHED")
        self.assertFalse(out["grant_consumed"])

    def test_missing_output_or_trace_rejected(self):
        for args in ({"stdout_stderr":self.pairs[:-1]},
                     {"trace_originals":{k:v for k,v in self.trace.items() if k != "process_socket_trace_original"}}):
            with self.subTest(args=args.keys()),self.assertRaises(Hold):
                self.verify(**args)

    def test_raw_byte_tamper_and_manifest_pin(self):
        for kw in ({"stdout_stderr":((b"modified",b""),)+self.pairs[1:]},
                   {"expected_manifest_sha256":"0"*64}, {"post_raw":self.post+b"\n"}):
            with self.subTest(kw=kw.keys()),self.assertRaises(Hold):
                self.verify(**kw)

    def test_reordered_or_unexpected_command_or_exit(self):
        for key,value in (("phase","install"),("argv",["/usr/bin/systemctl","start","docker"]),
                          ("exit",1),("seq",4)):
            m = deepcopy(self.m)
            m["commands"][0][key]=value
            with self.subTest(key=key),self.assertRaises(Hold):
                self.verify(m)

    def test_deadline_does_not_reset_and_no_overlap(self):
        for field,value in (("deadline_ns",2000),("interval_end_ns",1001)):
            m=deepcopy(self.m)
            m[field]=value
            with self.subTest(field=field),self.assertRaises(Hold):
                self.verify(m)
        m=deepcopy(self.m)
        m["commands"][1]["started_ns"]=102
        with self.assertRaises(Hold):
            self.verify(m)

    def test_changed_boot_and_supervisor_are_rejected(self):
        for kw in ({"expected_boot_sha256":"0"*64},{"expected_supervisor_sha256":"0"*64}):
            with self.subTest(kw=kw),self.assertRaises(Hold):
                self.verify(**kw)

    def test_guest_capture_pin_mismatch_or_absent(self):
        for kw in ({"guest_capture_raw":b""},{"guest_capture_raw":self.capture_raw+b" "},
                   {"expected_guest_capture_sha256":"0"*64}):
            with self.subTest(kw=kw.keys()),self.assertRaises(Hold):
                self.verify(**kw)

    def _verify_rebound_capture(self, cap):
        # Attacker changes every caller-side pin and recomputes the plan.
        raw = canonical(cap)
        pre = json_object(self.pre)
        pre["capture_sha256"] = digest(raw)
        plan = n.prepare_installation(pre)
        guard, post = canonical(guard_fixture(plan)), canonical(post_fixture(plan))
        m = deepcopy(self.m)
        m.update(plan_sha256=plan.plan_sha256,guest_capture_sha256=digest(raw),
                 preflight_sha256=digest(canonical(pre)),guard_sha256=digest(guard),post_sha256=digest(post))
        return self.verify(m,plan=plan,guest_capture_raw=raw,expected_guest_capture_sha256=digest(raw),
                           preflight_raw=canonical(pre),guard_raw=guard,post_raw=post)

    def test_capture_schema_status_window_and_deadline_fail_closed(self):
        for k,v in (("schema","foreign"),("status","UNKNOWN_NO_RETRY"),("boot_id_sha256","f"*64),
                    ("window_binding_sha256","f"*64),("deadline_ns",1001),("capture_ended_ns",91),
                    ("capture_started_ns",9)):
            cap=deepcopy(self.capture)
            cap[k]=v
            with self.subTest(k=k),self.assertRaises(Hold):
                self._verify_rebound_capture(cap)

    def test_capture_inventory_paths_helpers_triggers_and_raw_splicing(self):
        for kind in ("inventory","raw_inventory","path","helper","trigger","unit","partial"):
            cap=deepcopy(self.capture)
            if kind=="inventory":
                cap["inventory"][0][2]="0.1"
            elif kind=="raw_inventory":
                cap["command_results"][0]["stdout"]="YQ=="
            elif kind=="path":
                cap["paths"][n.ABSENT_PATHS[0]]={"kind":"symlink"}
            elif kind=="helper":
                cap["helpers_and_triggers"][n.HELPERS[0][0]]["sha256"]="0"*64
            elif kind=="trigger":
                cap["helpers_and_triggers"][n.TRIGGER_PINS[0][0]]["sha256"]="0"*64
            elif kind=="unit":
                cap["command_results"][3]["stdout"]="YQ=="
            else:
                cap["command_results"].pop()
            with self.subTest(kind=kind),self.assertRaises(Hold):
                self._verify_rebound_capture(cap)

    def test_live_unchanged(self):
        with self.assertRaises(Hold):
            handoff.activate_live()
        import aws_install_executor
        with self.assertRaises(Hold):
            aws_install_executor.execute_installation(None,None)


if __name__ == "__main__":
    unittest.main()
