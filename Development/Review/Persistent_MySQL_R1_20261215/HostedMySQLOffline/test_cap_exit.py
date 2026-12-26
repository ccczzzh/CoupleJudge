import base64
import copy
import json
import unittest
from cap_policy import render_bundle
from cap_exit import (activate_live, canonical, exit_session_policy, exit_session_request,
                      Hold, next_material, sha, iso, valid_version_id, assess_exit_feasibility,
                      require_prewrite_exit_feasible, _exit_session_candidate, _compare_exit_prefix_only,
                      verify_exit_session_evidence)
from test_cap_preflight import source_fixture, original, auth_fixture
from cap_preflight import verify_source_evidence


class ExitMaterial(unittest.TestCase):
    def setUp(self):
        self.b = render_bundle(account="123456789012",
             management_role_arn="arn:aws:iam::123456789012:role/managed/AccountFullAccessRole",
             management_role_id="AROA" + "M"*17, exercise_id="synthetic",
             authority_epoch_sha256="1"*64, t0_epoch=1800000000)
        self.now = self.b["retention_cutoff"] + 300
        self.approved = {"schema":"CJ_P026_S3_CAPABILITY_EXIT_V1",
             "bundle_sha256":sha(canonical(self.b)), "owner_exit_decision_sha256":"2"*64,
             "role_ids":dict(zip(("coordinator","supervisor","exit"),["AROA"+"X"*17,"AROA"+"Y"*17,"AROA"+"Z"*17])),
             "policy_names":{r:"P026S3CapabilityOnly" for r in ("coordinator","supervisor","exit")},
             "versions":[{"key":self.b["slots"]["A"]["reservation"],"version_id":"v-one",
                          "kind":"version","retention_epoch":self.b["retention_cutoff"]}],
             "exit_usage_before":{"s3":1,"iam_sts":5},"activation_usage":{"s3":140,"iam_sts":50}}
        req_at=self.now-60
        self.src, self.src_pin = source_fixture(self.b,req_at)
        self.auth, self.auth_pin = auth_fixture(self.b,self.src,self.src_pin)
        src=verify_source_evidence(self.b,now_epoch=req_at,evidence_raw=self.src,evidence_sha256=self.src_pin)
        request = _exit_session_candidate(self.b,now=req_at,stage_deadline=self.b["exit_cutoff"],
                    source_evidence_raw=self.src,source_evidence_sha256=self.src_pin,
                    approved_versions=self.approved["versions"])
        target="arn:aws:sts::123456789012:assumed-role/cj-p026-s3cap-exit-20261226/cj-p026-cap-exit"
        target_id="AROA"+"Z"*17+":cj-p026-cap-exit"
        issued=req_at+1; expiry=issued+request["params"]["DurationSeconds"]
        ev={"schema":"CJ_P026_EXIT_SESSION_ORIGINALS_V1","source_evidence_sha256":self.src_pin,
            "request_epoch":req_at,"stage_deadline":self.b["exit_cutoff"],"reserve":120,
            "assume_request":original(request),
            "assume_response":original({"request_sha256":sha(canonical(request)),"request_id":"synthetic-exit-issue",
                "status":200,"issued_at":issued,"expiration":expiry,"assumed_role_arn":target,
                "assumed_role_id":target_id,"source_identity":self.b["source_identity"],"packed_policy_size":10,
                "attempts":1,"access_key_id_sha256":"b"*64}),
            "assume_cloudtrail":original({"event_id":"synthetic-exit-event","request_id":"synthetic-exit-issue",
                "event_epoch":req_at,"event_source":"sts.amazonaws.com","event_name":"AssumeRole",
                "region":self.b["region"],"recipient_account":self.b["account"],
                "actor_arn":src["management_arn"],"actor_user_id":src["management_user_id"],
                "issuer_role_arn":self.b["management_role_arn"],"request_params":request["params"],
                "response_arn":target,"response_id":target_id,"response_expiration":expiry,
                "response_source_identity":self.b["source_identity"],"response_access_key_id_sha256":"b"*64,
                "error":None}),
            "role":original({"Arn":self.b["role_arns"]["exit"],"RoleId":self.approved["role_ids"]["exit"],
                "Path":"/cj-p026-s3cap/","MaxSessionDuration":3600,
                "AssumeRolePolicyDocument":self.b["trust_policies"]["exit"]}),
            "caller":original({"request_id":"synthetic-exit-caller","status":200,"at":issued+4,
                "Account":self.b["account"],"Arn":target,"UserId":target_id,"attempts":1}),
            "caller_cloudtrail":original({"event_id":"synthetic-exit-caller-event","request_id":"synthetic-exit-caller",
                "event_epoch":issued+3,"event_source":"sts.amazonaws.com","event_name":"GetCallerIdentity",
                "region":self.b["region"],"recipient_account":self.b["account"],
                "actor_arn":target,"actor_user_id":target_id,"issuer_role_arn":self.b["role_arns"]["exit"],
                "source_identity":self.b["source_identity"],"issued_at":issued,"access_key_id_sha256":"b"*64,
                "error":None})}
        self.ev = canonical(ev); self.ev_pin=sha(self.ev)
        self.approved["exit_session"]={"arn":target,"user_id":target_id,"issued_at":issued,"expiration":expiry,
                "identity_original_sha256":self.ev_pin,
                "session_policy_sha256":sha(request["params"]["Policy"].encode("ascii"))}
        self.approved["management_session"]={"arn":src["management_arn"],"user_id":src["management_user_id"],
                "issued_at":src["source_issued_at"],"expiration":src["source_expiry"],
                "identity_original_sha256":self.src_pin,"session_policy_sha256":src["source_session_policy_sha256"]}
        self.receipts=[]
    def n(self):
        a,r=canonical(self.approved),canonical(self.receipts)
        return _compare_exit_prefix_only(self.b,a,sha(a),r,sha(r),self.now,
          source_evidence_raw=self.src,source_evidence_sha256=self.src_pin,
          session_evidence_raw=self.ev,session_evidence_sha256=self.ev_pin)
    def add(self, action, body, status=200):
        req=self.n()["next_request"]
        self.assertEqual(req["action"],action)
        self.receipts.append({"request":req,"at":self.now,"status":status,"request_id":"synthetic-"+str(len(self.receipts)),
                              "body":body,"body_original_b64":base64.b64encode(canonical(body)).decode("ascii"),
                              "body_original_sha256":sha(canonical(body)),"actor_arn":self.approved[req["actor"]+"_session"]["arn"],
                              "actor_user_id":self.approved[req["actor"]+"_session"]["user_id"],
                              "actor_session_original_sha256":self.approved[req["actor"]+"_session"]["identity_original_sha256"],
                              "attempts":1})
    def identity(self, who):
        s=self.approved[who+"_session"]
        return {"Account":self.b["account"],"Arn":s["arn"],"UserId":s["user_id"]}
    def baseline(self):
        self.add("GetCallerIdentity",self.identity("exit"))
        self.add("GetBucketLocation",{"LocationConstraint":self.b["region"]})
        self.add("GetBucketVersioning",{"Status":"Enabled"})
        self.add("GetObjectLockConfiguration",{"ObjectLockConfiguration":{"ObjectLockEnabled":"Enabled"}})
        self.add("GetBucketPolicy",{"Policy":canonical(self.b["bucket_policy"]).decode("ascii")})
        self.add("GetBucketOwnershipControls",{"OwnershipControls":{"Rules":[{"ObjectOwnership":"BucketOwnerEnforced"}]}})
        self.add("GetPublicAccessBlock",{"PublicAccessBlockConfiguration":{k:True for k in
              ("BlockPublicAcls","IgnorePublicAcls","BlockPublicPolicy","RestrictPublicBuckets")}})
        self.add("ListMultipartUploads",{"Bucket":self.b["bucket"],"IsTruncated":False})
    def page(self, items=(), **kwargs):
        return dict(Name=self.b["bucket"],Versions=[{"Key":v["key"],"VersionId":v["version_id"]} for v in items],
             IsTruncated=False, **kwargs)
    def locked(self):
        self.baseline()
        self.add("ListObjectVersions", self.page(self.approved["versions"]))
        self.add("HeadObject",{"VersionId":"v-one","ObjectLockMode":"COMPLIANCE",
                              "ObjectLockRetainUntilDate":iso(self.b["retention_cutoff"]),
                              "ObjectLockLegalHoldStatus":"OFF","ContentLength":10})
    def test_exact_session(self):
        args=dict(now=self.now-60,stage_deadline=self.b["exit_cutoff"],
            source_evidence_raw=self.src,source_evidence_sha256=self.src_pin,approved_versions=self.approved["versions"])
        p=_exit_session_candidate(self.b,**args)
        self.assertEqual(p["params"]["DurationSeconds"],1880)
        self.assertIn('"s3:VersionId":["v-one"]',p["params"]["Policy"])
        self.assertEqual(p["params"]["SourceIdentity"],self.b["source_identity"])
        with self.assertRaisesRegex(Hold,"HOLD BEFORE ANY WRITE"):
            exit_session_request(self.b,**args,authorization_evidence_raw=self.auth,authorization_evidence_sha256=self.auth_pin)
        args["stage_deadline"]=self.now+840
        with self.assertRaises(Hold):_exit_session_candidate(self.b,**args)

    def test_prewrite_fixed_contract_fails_independent_of_typical_ids(self):
        x=assess_exit_feasibility(self.b)
        self.assertEqual(x["status"],"HOLD")
        self.assertFalse(x["prewrite_feasible"])
        self.assertEqual(x["s3_worst"]["total"],78)
        self.assertEqual(x["s3_worst"]["over_by"],18)
        self.assertEqual(x["per_version_split"]["per_version_partition_iam_sts_floor"],74)
        self.assertFalse(x["per_version_split"]["time_feasibility_guaranteed"])
        self.assertGreater(x["version_policy"]["hypothetical_unicode_stress_full_single_chars"],2048)
        self.assertEqual(x["version_policy"]["hypothetical_unicode_stress_utf8_bytes"],1024)
        with self.assertRaises(Hold):require_prewrite_exit_feasible(self.b)
        a,r=canonical(self.approved),canonical([])
        with self.assertRaisesRegex(Hold,"HOLD BEFORE ANY WRITE"):next_material(self.b,a,sha(a),r,sha(r),self.now,
            source_evidence_raw=self.src,source_evidence_sha256=self.src_pin,
            session_evidence_raw=self.ev,session_evidence_sha256=self.ev_pin,
            authorization_evidence_raw=self.auth,authorization_evidence_sha256=self.auth_pin)

    def test_opaque_utf8_literal_policy_bounds(self):
        self.assertTrue(valid_version_id(chr(256)*512))
        self.assertFalse(valid_version_id(chr(256)*513))
        self.assertFalse(valid_version_id(chr(0xD800)))
        for vid in (chr(256)*512,chr(256)*513,"${aws:username}"):
            with self.assertRaises(Hold):
                exit_session_policy(self.b,[{"key":self.b["slots"]["A"]["reservation"],"version_id":vid}])

    def test_exit_issuance_cloudtrail_and_actual_role_bound(self):
        def verify(raw,pin):
            return verify_exit_session_evidence(self.b,versions=self.approved["versions"],
                expected_role_id=self.approved["role_ids"]["exit"],now=self.now,
                source_evidence_raw=self.src,source_evidence_sha256=self.src_pin,
                session_evidence_raw=raw,session_evidence_sha256=pin)
        result=verify(self.ev,self.ev_pin)
        self.assertFalse(result["actual_identity_verified"])
        self.assertFalse(result["actual_management_authorization_chain_verified"])
        self.assertEqual(result["session"],self.approved["exit_session"])
        for name,field,value in (("assume_cloudtrail","request_id","wrong"),
                ("assume_response","expiration",self.b["exit_cutoff"]+1),
                ("assume_cloudtrail","response_access_key_id_sha256","f"*64),
                ("caller_cloudtrail","access_key_id_sha256","f"*64),
                ("role","RoleId","AROA"+"K"*17)):
            obj=json.loads(self.ev); component=json.loads(base64.b64decode(obj[name]["raw_b64"]))
            component[field]=value; obj[name]=original(component); raw=canonical(obj)
            with self.assertRaises(Hold):verify(raw,sha(raw))
        obj=json.loads(self.ev); obj["caller"]["custody"]=""; raw=canonical(obj)
        with self.assertRaises(Hold):verify(raw,sha(raw))
        with self.assertRaises(Hold):verify(self.ev,"0"*64)
    def test_no_writes_before_full_approved_list(self):
        self.baseline()
        self.add("ListObjectVersions", self.page())
        with self.assertRaises(Hold): self.n()
    def test_exact_version_and_ack(self):
        self.locked()
        p=self.n()["next_request"]
        self.assertEqual(p["params"]["VersionId"],"v-one")
        self.assertEqual(p["params"]["ExpectedBucketOwner"],self.b["account"])
        self.add("DeleteObject",{"VersionId":"wrong"},204)
        with self.assertRaises(Hold): self.n()
    def test_partial_list_and_wrong_token(self):
        self.baseline()
        p=self.page(self.approved["versions"])
        p.update(IsTruncated=True,NextKeyMarker="k",NextVersionIdMarker="vid")
        self.add("ListObjectVersions",p)
        self.assertEqual(self.n()["next_request"]["params"]["VersionIdMarker"],"vid")
        self.add("ListObjectVersions",self.page())
        with self.assertRaises(Hold): self.n()
    def test_lock_legalhold_and_unknown_status_stop(self):
        self.locked()
        self.receipts[-1]["body"]["ObjectLockLegalHoldStatus"]="ON"
        self.receipts[-1]["body_original_b64"]=base64.b64encode(canonical(self.receipts[-1]["body"])).decode("ascii")
        self.receipts[-1]["body_original_sha256"]=sha(canonical(self.receipts[-1]["body"]))
        with self.assertRaises(Hold): self.n()
        self.receipts[-1]["body"]["ObjectLockLegalHoldStatus"]="OFF"
        self.receipts[-1]["body_original_b64"]=base64.b64encode(canonical(self.receipts[-1]["body"])).decode("ascii")
        self.receipts[-1]["body_original_sha256"]=sha(canonical(self.receipts[-1]["body"]))
        self.receipts[-1]["status"]=0
        with self.assertRaises(Hold): self.n()
    def test_missing_head_hold_requires_explicit_readback(self):
        self.baseline()
        self.add("ListObjectVersions", self.page(self.approved["versions"]))
        self.add("HeadObject", {"VersionId":"v-one","ObjectLockMode":"COMPLIANCE",
                  "ObjectLockRetainUntilDate":iso(self.b["retention_cutoff"]),"ContentLength":10})
        self.assertEqual(self.n()["next_request"]["action"],"GetObjectLegalHold")
        self.add("GetObjectLegalHold",{"LegalHold":{"Status":"OFF"}})
        self.assertEqual(self.n()["next_request"]["action"],"DeleteObject")
    def test_typical_six_versions_fit_exact_policy_and_long_holds(self):
        keys=[self.b["slots"][s][w] for s,w in (("A","reservation"),("A","consumption"),
              ("B","reservation"),("B","consumption"),("C","reservation"),("P","reservation"))]
        versions=[{"key":k,"version_id":"v"+str(i)+"x"*30} for i,k in enumerate(keys)]
        self.assertLessEqual(len(exit_session_policy(self.b,versions)),2048)
        versions[0]["version_id"]="v"*1024
        with self.assertRaises(Hold):exit_session_policy(self.b,versions)
    def test_exit_reserved_budget(self):
        self.approved["exit_usage_before"]["s3"]=60
        with self.assertRaises(Hold): self.n()
    def test_staged_bucket_then_role_cleanup(self):
        self.locked()
        self.add("DeleteObject",{"VersionId":"v-one"},204)
        self.add("ListObjectVersions",self.page())
        self.add("DeleteBucket",{},204)
        self.add("HeadBucket",{},404)
        self.add("GetCallerIdentity",self.identity("management"))
        self.add("GetRole",{"Role":{"Arn":self.b["management_role_arn"],"RoleId":self.b["management_role_id"]}})
        self.add("ListBuckets",{"Owner":{"ID":"opaque"},"Buckets":[]})
        # Full role verification and only exact policy/role deletes.
        for r in ("coordinator","supervisor","exit"):
            rn=self.b["role_arns"][r].rsplit("/",1)[1]
            rb={"Role":{"Arn":self.b["role_arns"][r],"RoleId":self.approved["role_ids"][r],
                 "Path":"/cj-p026-s3cap/","MaxSessionDuration":3600,
                 "AssumeRolePolicyDocument":self.b["trust_policies"][r]}}
            self.add("GetRole",rb)
            self.add("ListRolePolicies",{"PolicyNames":["P026S3CapabilityOnly"],"IsTruncated":False})
            self.add("ListAttachedRolePolicies",{"AttachedPolicies":[],"IsTruncated":False})
            self.add("ListInstanceProfilesForRole",{"InstanceProfiles":[],"IsTruncated":False})
            self.add("GetRolePolicy",{"RoleName":rn,"PolicyName":"P026S3CapabilityOnly","PolicyDocument":self.b["role_policies"][r]})
            self.add("DeleteRolePolicy",{})
            self.add("ListRolePolicies",{"PolicyNames":[],"IsTruncated":False})
            self.add("GetRole",rb)
            self.add("DeleteRole",{})
            self.add("GetRole",{"Code":"NoSuchEntity"},404)
        self.assertEqual(self.n()["review_status"],"OFFLINE_EXIT_READBACK_MATCH_ONLY")
        self.assertIsNone(self.n()["next_request"])
        self.assertEqual(self.n()["runtime_authorization"],"HOLD")
    def test_inert_and_digest_mismatch(self):
        with self.assertRaises(Hold): activate_live()
        with self.assertRaises(Hold): next_material(self.b,canonical(self.approved),"0"*64,canonical([]),sha(canonical([])),self.now,
                source_evidence_raw=self.src,source_evidence_sha256=self.src_pin,
                session_evidence_raw=self.ev,session_evidence_sha256=self.ev_pin,
                authorization_evidence_raw=self.auth,authorization_evidence_sha256=self.auth_pin)


if __name__=="__main__": unittest.main()
