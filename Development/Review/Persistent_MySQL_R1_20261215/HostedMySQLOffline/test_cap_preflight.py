import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
from authorization import canonical, digest, Hold
from datetime import datetime, timezone
from base64 import b64encode, b64decode
import json
from cap_preflight import compare_management, request_material, duration_seconds, activate_live, prepare_offline_material, setup_request_material, assume_role_material, main, verify_source_evidence, compare_authorization_chain

ACCOUNT="123456789012"
ROLE="AROA"+"A"*17
SESSION="fixed-test-session"
ROLEARN=f"arn:aws:iam::{ACCOUNT}:role/managed/AccountFullAccessRole"
RAWROLE=canonical({"Arn":ROLEARN,"RoleId":ROLE,"Boundary":None})
CALLER={"Account":ACCOUNT,"Arn":f"arn:aws:sts::{ACCOUNT}:assumed-role/AccountFullAccessRole/{SESSION}",
        "UserId":ROLE+":"+SESSION}

def original(value):
    raw=canonical(value)
    return {"raw_b64":b64encode(raw).decode(),"sha256":digest(raw),"origin_sha256":digest(raw),"custody":"synthetic-test-only"}

def utc(epoch):
    return datetime.fromtimestamp(epoch,timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def source_fixture(bundle, now_epoch, state="UNSET"):
    account=bundle["account"]; role=bundle["management_role_arn"]; rid=bundle["management_role_id"]
    arn=f"arn:aws:sts::{account}:assumed-role/AccountFullAccessRole/fixed-test-session"
    userid=rid+":fixed-test-session"; expiry=now_epoch+2000; issued=now_epoch-50
    source=bundle["source_identity"]
    management={"Arn":role,"RoleId":rid,"Boundary":None}
    caller={"Account":account,"Arn":arn,"UserId":userid}
    ctx={"sessionIssuer":{"arn":role,"principalId":rid}}
    params={"roleArn":role,"roleSessionName":"fixed-test-session"}
    present=state=="SAME"
    if present: ctx["sourceIdentity"]=source; params["sourceIdentity"]=source
    identity={"type":"AssumedRole","accountId":account,"arn":arn,"principalId":userid,
              "sessionContext":ctx,"accessKeyIdSha256":"a"*64}
    event={"requestID":"gci-request","eventID":"gci-event","eventSource":"sts.amazonaws.com",
           "eventName":"GetCallerIdentity","eventTime":utc(now_epoch-5),"userIdentity":identity}
    issuance={"requestID":"issue-request","eventID":"issue-event","eventSource":"sts.amazonaws.com",
            "eventName":"AssumeRole","eventTime":utc(issued),"requestParameters":params,
            "userIdentity":{"type":"IAMUser","accountId":account},
            "responseElements":{"assumedRoleUser":{"arn":arn,"assumedRoleId":userid},
                                  "credentials":{"expiration":utc(expiry),"accessKeyIdSha256":"a"*64}}}
    assertion={"schema":"CJ_P026_CAP_UPSTREAM_ISSUANCE_V2","account":account,
        "management_role_arn":role,"management_role_id":rid,"caller_arn":arn,"caller_user_id":userid,
        "caller_request_id":"gci-request","caller_event_sha256":digest(canonical(event)),
        "issuance_request_id":"issue-request","issuance_event_sha256":digest(canonical(issuance)),
        "authority_epoch_sha256":bundle["authority_epoch_sha256"],
        "source_identity_present":present,"source_identity":source if present else None,
        "issued_at":issued,"expiration":expiry,"source_identity_chain_complete":True}
    row={"schema":"CJ_P026_CAP_SOURCE_EVIDENCE_V2","role":original(management),"caller":original(caller),
        "caller_event":original(event),"caller_request_id":"gci-request","issuance_event":original(issuance),
        "issuance_request_id":"issue-request","upstream_assertion":original(assertion)}
    raw=canonical(row)
    return raw,digest(raw)

def auth_fixture(bundle, src_raw, src_pin):
    account=bundle["account"]
    caller=json.loads(b64decode(json.loads(src_raw)["caller"]["raw_b64"]))
    req={"RoleName":"AccountFullAccessRole"}; doc={"Version":"2012-10-17","Statement":[]}
    managed_arn=f"arn:aws:iam::{account}:policy/FakePolicy"
    managed={"arn":managed_arn,"policy":original({"Policy":{"Arn":managed_arn,"PolicyId":"FAKEID","DefaultVersionId":"v2"}}),
        "version_pages":[{"request":{"PolicyArn":managed_arn},"response":original({"Versions":[{"VersionId":"v1","IsDefaultVersion":False}],"IsTruncated":True,"Marker":"next-version"})},
                         {"request":{"PolicyArn":managed_arn,"Marker":"next-version"},"response":original({"Versions":[{"VersionId":"v2","IsDefaultVersion":True}],"IsTruncated":False})}],
        "versions":[{"request":{"PolicyArn":managed_arn,"VersionId":v},"response":original({"PolicyVersion":{"VersionId":v,"IsDefaultVersion":v=="v2","Document":doc}})} for v in ("v1","v2")]}
    session={"schema":"CJ_P026_CAP_SESSION_POLICY_V2","caller_arn":caller["Arn"],"caller_user_id":caller["UserId"],
        "source_evidence_sha256":src_pin,"issuance_request_id":"issue-request","complete":True,
        "inline_policy":None,"managed_policy_arns":[]}
    org={"schema":"CJ_P026_CAP_ORG_APPLICABILITY_V2","account":account,
        "role_arn":bundle["management_role_arn"],"complete":True,"targets":[account,"r-test"],
        "hierarchy_pages":[{"child":account,"pages":[{"request":{"ChildId":account},
             "response":original({"Parents":[{"Id":"r-test","Type":"ROOT"}]})}]}]}
    for label,kind in (("scp","SERVICE_CONTROL_POLICY"),("rcp","RESOURCE_CONTROL_POLICY")):
        org[label]={"status":"EVIDENCE_SUPPLIED","per_target":[]}
        for t in (account,"r-test"):
            pid="p-"+label+"-"+t
            org[label]["per_target"].append({"target":t,
                "policy_pages":[{"request":{"TargetId":t,"Filter":kind},"response":original({"Policies":[{"Id":pid,"Type":kind}]})}],
                "originals":[{"request":{"PolicyId":pid},"response":original({"PolicyId":pid,"Type":kind,"Document":doc})}]})
    simulations=[]
    # Synthetic fixture observation is exactly now-5 as built above.
    src_event=json.loads(b64decode(json.loads(src_raw)["caller_event"]["raw_b64"]))
    epoch=int(datetime.strptime(src_event["eventTime"],"%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp())+5
    verified=verify_source_evidence(bundle,now_epoch=epoch,evidence_raw=src_raw,evidence_sha256=src_pin)
    for q in request_material(account=account, verified_source=verified, now_epoch=epoch)["requests"]:
        if q["operation"]=="SimulatePrincipalPolicy":
            params=q["params"]; target=params["ResourceArns"][0]
            simulations.append({"request":params,"response":original({"EvaluationResults":[
                {"EvalResourceName":target,"EvalActionName":act,"EvalDecision":"allowed","MissingContextValues":[]}
                for act in params["ActionNames"]],"IsTruncated":False})})
    x={"schema":"CJ_P026_CAP_AUTHORIZATION_CHAIN_V2","source_evidence_sha256":src_pin,
        "inline_pages":[{"request":req,"response":original({"PolicyNames":["TestInline"],"IsTruncated":False})}],
        "attached_pages":[{"request":req,"response":original({"AttachedPolicies":[{"PolicyArn":managed_arn}],"IsTruncated":False})}],
        "inline_documents":[{"request":{**req,"PolicyName":"TestInline"},"response":original({"RoleName":req["RoleName"],"PolicyName":"TestInline","PolicyDocument":doc})}],
        "managed":[managed],"session":original(session),"organization":original(org),"simulations":simulations}
    raw=canonical(x)
    return raw,digest(raw)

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


    def bundle(self):
        from cap_policy import render_bundle
        return render_bundle(account=ACCOUNT,management_role_arn=ROLEARN,management_role_id=ROLE,
            exercise_id="synthetic-test",authority_epoch_sha256="c"*64,t0_epoch=1000000)
    def test_assume_session_requires_source_attestation_and_bounds(self):
        b=self.bundle()
        for state in ("SAME","UNSET"):
            raw,pin=source_fixture(b,1000000,state)
            r=verify_source_evidence(b,now_epoch=1000000,evidence_raw=raw,evidence_sha256=pin)
            self.assertEqual(r["source_identity_status"],"ATTESTED_"+state+"_BYTES_ONLY")
            self.assertEqual(r["source_expiry"],1002000)
            self.assertFalse(r["actual_identity_verified"])
            auth,authpin=auth_fixture(b,raw,pin)
            with self.assertRaises(Hold):
                assume_role_material(b,actor="coordinator",now_epoch=1000000,
                   source_evidence_raw=raw,source_evidence_sha256=pin,
                   authorization_evidence_raw=auth,authorization_evidence_sha256=authpin)
        with self.assertRaises(TypeError):
            assume_role_material(b,actor="supervisor",now_epoch=1000000,
               source_expiry=1002000,source_identity_state="ATTESTED_UNSET")
    def test_source_evidence_outer_pin_and_bound_origins(self):
        b=self.bundle(); raw,pin=source_fixture(b,1000000,"UNSET")
        row=json.loads(raw)
        with self.assertRaises(Hold):
            verify_source_evidence(b,now_epoch=1000000,evidence_raw=raw,evidence_sha256="0"*64)
        for field in ("upstream_assertion","issuance_event","caller_event"):
            bad=dict(row); bad.pop(field); badraw=canonical(bad)
            with self.assertRaises(Hold):
                verify_source_evidence(b,now_epoch=1000000,evidence_raw=badraw,evidence_sha256=digest(badraw))
        for field,new in (("source_identity_chain_complete",False),("source_identity_present",True),
                          ("caller_request_id","other"),("authority_epoch_sha256","a"*64)):
            bad=json.loads(raw); assertion=json.loads(b64decode(bad["upstream_assertion"]["raw_b64"]))
            assertion[field]=new; bad["upstream_assertion"]=original(assertion); badraw=canonical(bad)
            with self.assertRaises(Hold):
                verify_source_evidence(b,now_epoch=1000000,evidence_raw=badraw,evidence_sha256=digest(badraw))
        with self.assertRaises(Hold):
            verify_source_evidence(b,now_epoch=1002000,evidence_raw=raw,evidence_sha256=pin)
        # Recomputed outer/assertion digests must not repair semantic mismatch.
        for field,new in (("accessKeyIdSha256","b"*64),("sessionToken","synthetic-forbidden-value")):
            bad=json.loads(raw)
            issuance=json.loads(b64decode(bad["issuance_event"]["raw_b64"]))
            issuance["responseElements"]["credentials"][field]=new
            bad["issuance_event"]=original(issuance)
            assertion=json.loads(b64decode(bad["upstream_assertion"]["raw_b64"]))
            assertion["issuance_event_sha256"]=bad["issuance_event"]["sha256"]
            bad["upstream_assertion"]=original(assertion); badraw=canonical(bad)
            with self.assertRaises(Hold):
                verify_source_evidence(b,now_epoch=1000000,evidence_raw=badraw,evidence_sha256=digest(badraw))
    def test_auth_chain_complete_and_negative_context(self):
        b=self.bundle(); src,pin=source_fixture(b,1000000); raw,authpin=auth_fixture(b,src,pin)
        def compare(raw,p):
            return compare_authorization_chain(b,now_epoch=1000000,source_evidence_raw=src,
                source_evidence_sha256=pin,evidence_raw=raw,evidence_sha256=p)
        r=compare(raw,authpin); self.assertFalse(r["actual_permissions_verified"])
        self.assertEqual(r["runtime_authorization"],"HOLD")
        for mutant in ("missing-version","missing-page","wrong-default","unknown-org","missing-simulation",
                       "session-unbound","org-missing-parent","org-policy-page","secret-bearing-policy","simulation-context"):
            row=json.loads(raw)
            if mutant=="missing-version": row["managed"][0]["versions"].pop()
            elif mutant=="missing-page": row["managed"][0]["version_pages"].pop()
            elif mutant=="wrong-default":
                v=json.loads(b64decode(row["managed"][0]["policy"]["raw_b64"])); v["Policy"]["DefaultVersionId"]="v1"
                row["managed"][0]["policy"]=original(v)
            elif mutant=="unknown-org":
                org=json.loads(b64decode(row["organization"]["raw_b64"])); org["rcp"]["status"]="UNKNOWN"
                row["organization"]=original(org)
            elif mutant=="missing-simulation": row["simulations"].pop()
            elif mutant=="simulation-context":row["simulations"][0]["request"]["ContextEntries"].pop()
            elif mutant=="secret-bearing-policy":
                doc=json.loads(b64decode(row["inline_documents"][0]["response"]["raw_b64"]))
                doc["PolicyDocument"]["sessionToken"]="synthetic-forbidden-value"
                row["inline_documents"][0]["response"]=original(doc)
            elif mutant in ("org-missing-parent","org-policy-page","secret-bearing-policy","simulation-context"):
                org=json.loads(b64decode(row["organization"]["raw_b64"]))
                if mutant=="org-missing-parent":org["hierarchy_pages"].clear()
                else:org["scp"]["per_target"][0]["policy_pages"].clear()
                row["organization"]=original(org)
            else:
                ses=json.loads(b64decode(row["session"]["raw_b64"])); ses["source_evidence_sha256"]="a"*64
                row["session"]=original(ses)
            bad=canonical(row)
            with self.subTest(mutant=mutant),self.assertRaises(Hold):compare(bad,digest(bad))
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
        calls=result["setup_plan"]["proposed_requests"]
        self.assertEqual(result["setup_plan"]["prewrite_feasibility"]["status"],"HOLD")
        self.assertEqual([op for _,op,_ in calls].count("CreateBucket"),1)
        self.assertEqual([op for _,op,_ in calls].count("CreateRole"),3)
        self.assertTrue(all(q["PolicyName"]=="P026S3CapabilityOnly"
                            for _,op,q in calls if op=="PutRolePolicy"))
        bundle=result["policy_bundle"]
        bundle["bucket_policy"]["Statement"].clear()
        with self.assertRaises(Hold): setup_request_material(bundle)

if __name__ == "__main__": unittest.main()

