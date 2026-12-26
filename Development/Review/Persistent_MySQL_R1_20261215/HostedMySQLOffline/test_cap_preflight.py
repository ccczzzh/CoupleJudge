import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
from authorization import canonical, digest, Hold
from cap_preflight import compare_management, request_material, duration_seconds, activate_live, prepare_offline_material, setup_request_material, assume_role_material, main

ACCOUNT="123456789012"
ROLE="AROA"+"A"*17
SESSION="fixed-test-session"
ROLEARN=f"arn:aws:iam::{ACCOUNT}:role/managed/AccountFullAccessRole"
RAWROLE=canonical({"Arn":ROLEARN,"RoleId":ROLE,"Boundary":None})
CALLER={"Account":ACCOUNT,"Arn":f"arn:aws:sts::{ACCOUNT}:assumed-role/AccountFullAccessRole/{SESSION}",
        "UserId":ROLE+":"+SESSION}

class Preflight(unittest.TestCase):
    def compare(self, role=RAWROLE, caller=CALLER, **kw):
        cr=canonical(caller)
        return compare_management(account=ACCOUNT,role_raw=role,role_sha256=digest(role),
                                  caller_raw=cr,caller_sha256=digest(cr),**kw)
    def event(self, src=None):
        ctx={"sessionIssuer":{"arn":ROLEARN,"principalId":ROLE}}
        if src is not None: ctx["sourceIdentity"]=src
        return canonical({"requestID":"exact-id","eventSource":"sts.amazonaws.com",
            "eventName":"GetCallerIdentity","userIdentity":{"type":"AssumedRole",
            "accountId":ACCOUNT,"arn":CALLER["Arn"],"principalId":CALLER["UserId"],"sessionContext":ctx}})
    def test_readback_comparison_never_authenticates(self):
        r=self.compare()
        self.assertEqual(r["runtime_authorization"],"HOLD")
        self.assertEqual(r["source_identity_status"],"UNVERIFIED")
        self.assertFalse(r["actual_identity_verified"])
    def test_missing_boundary_wrong_account_and_roleid(self):
        from json import loads
        role=loads(RAWROLE)
        role.pop("Boundary")
        with self.assertRaises(Hold): self.compare(canonical(role))
        with self.assertRaises(Hold): self.compare(caller={**CALLER,"Account":"123456789013"})
        with self.assertRaises(Hold): self.compare(caller={**CALLER,"UserId":"AROAWRONG:test"})
    def test_same_request_missing_source_is_not_proof(self):
        ev=self.event()
        r=self.compare(event_raw=ev,event_sha256=digest(ev),request_id="exact-id")
        self.assertEqual(r["source_identity_status"],"NOT_REPORTED_NOT_PROOF_OF_ABSENCE")
        with self.assertRaises(Hold): self.compare(event_raw=ev,event_sha256=digest(ev),request_id="other")
    def test_different_inherited_source_holds(self):
        ev=self.event("external-other")
        with self.assertRaises(Hold): self.compare(event_raw=ev,event_sha256=digest(ev),request_id="exact-id")
    def test_pinned_source_is_shape_only(self):
        ev=self.event("cj-p026-s3cap-20261226-owner")
        r=self.compare(event_raw=ev,event_sha256=digest(ev),request_id="exact-id")
        self.assertEqual(r["source_identity_status"],"PIN_MATCH_BYTES_ONLY")
        self.assertEqual(r["runtime_authorization"],"HOLD")
    def test_duration_bounds(self):
        self.assertEqual(duration_seconds(now_epoch=1,stage_deadline=8000,exit_deadline=9000),3600)
        self.assertEqual(duration_seconds(now_epoch=1,stage_deadline=931,exit_deadline=931),900)
        with self.assertRaises(Hold): duration_seconds(now_epoch=1,stage_deadline=930,exit_deadline=930)
    def test_preflight_only_read_descriptions(self):
        v=request_material(account=ACCOUNT)
        self.assertEqual(v["max_attempts"],1)
        self.assertTrue(all(a.startswith(("Get","List","Head","Simulate")) for q in v["requests"] for a in (q["operation"],)))
        self.assertEqual(len([1 for q in v["requests"] for a in (q["operation"],) if a=="SimulatePrincipalPolicy"]),3)
        with self.assertRaises(Hold): activate_live()


    def test_assume_session_requires_source_attestation_and_bounds(self):
        from cap_policy import render_bundle
        b=render_bundle(account=ACCOUNT,management_role_arn=ROLEARN,management_role_id=ROLE,
                        exercise_id="synthetic-test",authority_epoch_sha256="c"*64,t0_epoch=1000000)
        req=assume_role_material(b,actor="coordinator",now_epoch=1000000,
              source_expiry=1002000,source_identity_state="ATTESTED_SAME")
        self.assertNotIn("SourceIdentity",req["params"])
        self.assertEqual(req["params"]["DurationSeconds"],1880)
        req=assume_role_material(b,actor="supervisor",now_epoch=1000000,
              source_expiry=1002000,source_identity_state="ATTESTED_UNSET")
        self.assertEqual(req["params"]["SourceIdentity"],"cj-p026-s3cap-20261226-owner")
        with self.assertRaises(Hold):
            assume_role_material(b,actor="supervisor",now_epoch=1000000,
               source_expiry=1002000,source_identity_state="UNVERIFIED")
    def test_offline_cli_private_output_no_overwrite(self):
        private=canonical({"account":ACCOUNT,"management_role_arn":ROLEARN,
             "management_role_id":ROLE,"exercise_id":"synthetic-test",
             "authority_epoch_sha256":"c"*64,"t0_epoch":1000000})
        with TemporaryDirectory() as tmp:
            src,out=Path(tmp)/"input.json",Path(tmp)/"output.json"
            src.write_bytes(private)
            args=["--render-offline","--input",str(src),"--sha256",digest(private),"--output",str(out)]
            with redirect_stdout(StringIO()) as view:
                self.assertEqual(main(args),0)
            self.assertNotIn(ACCOUNT,view.getvalue())
            original=out.read_bytes()
            self.assertEqual(out.stat().st_mode & 0o777,0o600)
            with redirect_stdout(StringIO()):
                self.assertEqual(main(args),1)
            self.assertEqual(out.read_bytes(),original)
    def test_offline_setup_and_policies(self):
        private=canonical({"account":ACCOUNT,"management_role_arn":ROLEARN,
             "management_role_id":ROLE,"exercise_id":"synthetic-test",
             "authority_epoch_sha256":"c"*64,"t0_epoch":1000000})
        result=prepare_offline_material(private,digest(private))
        self.assertTrue(result["proposed_t0_not_actual"])
        self.assertEqual(result["runtime_authorization"],"HOLD")
        calls=result["setup_plan"]["requests"]
        self.assertEqual([op for _,op,_ in calls].count("CreateBucket"),1)
        self.assertEqual([op for _,op,_ in calls].count("CreateRole"),3)
        self.assertTrue(all(q["PolicyName"]=="P026S3CapabilityOnly"
                            for _,op,q in calls if op=="PutRolePolicy"))
        bundle=result["policy_bundle"]
        bundle["bucket_policy"]["Statement"].clear()
        with self.assertRaises(Hold): setup_request_material(bundle)

if __name__ == "__main__": unittest.main()

