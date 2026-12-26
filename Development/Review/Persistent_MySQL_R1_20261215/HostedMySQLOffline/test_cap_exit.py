import base64
import copy
import json
import unittest
from cap_policy import render_bundle
from cap_exit import (activate_live, canonical, exit_session_policy, exit_session_request,
                      Hold, next_material, sha, iso)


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
             "exit_usage_before":{"s3":1,"iam_sts":1},"activation_usage":{"s3":140,"iam_sts":50}}
        policy=exit_session_policy(self.b,self.approved["versions"])
        self.approved["exit_session"]={"arn":"arn:aws:sts::123456789012:assumed-role/cj-p026-s3cap-exit-20261226/cj-p026-cap-exit",
                    "user_id":"AROA"+"Z"*17+":cj-p026-cap-exit", "issued_at":self.now-60,
                    "expiration":self.now+2700,"identity_original_sha256":"3"*64,
                    "session_policy_sha256":sha(policy.encode("ascii"))}
        self.approved["management_session"]={"arn":"arn:aws:sts::123456789012:assumed-role/AccountFullAccessRole/session",
                    "user_id":"AROA"+"M"*17+":session", "issued_at":self.now-60,
                    "expiration":self.now+2700,"identity_original_sha256":"4"*64,
                    "session_policy_sha256":"ATTESTED_NONE"}
        self.receipts=[]
    def n(self):
        a,r=canonical(self.approved),canonical(self.receipts)
        return next_material(self.b,a,sha(a),r,sha(r),self.now)
    def add(self, action, body, status=200):
        req=self.n()["next_request"]
        self.assertEqual(req["action"],action)
        self.receipts.append({"request":req,"at":self.now,"status":status,"request_id":"synthetic-"+str(len(self.receipts)),
                              "body":body,"body_original_b64":base64.b64encode(canonical(body)).decode("ascii"),
                              "body_original_sha256":sha(canonical(body)),"actor_arn":self.approved[req["actor"]+"_session"]["arn"],"attempts":1})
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
        p=exit_session_request(self.b,self.now,self.b["exit_cutoff"],self.now+2000,
          source_identity_state="ATTESTED_UNSET",approved_versions=self.approved["versions"])
        self.assertEqual(p["request"]["params"]["DurationSeconds"],1880)
        self.assertIn('"s3:VersionId":["v-one"]',p["request"]["params"]["Policy"])
        with self.assertRaises(Hold):
            exit_session_request(self.b,self.now,self.now+1000,self.now+2000,
                source_identity_state="ATTESTED_SAME",approved_versions=self.approved["versions"])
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
        with self.assertRaises(Hold): next_material(self.b,canonical(self.approved),"0"*64,canonical([]),sha(canonical([])),self.now)


if __name__=="__main__": unittest.main()
