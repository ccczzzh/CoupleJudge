"""Development-side static policy checks only; no IAM simulator/network."""
import unittest
from hashlib import sha256
import json
from cap_policy import render_bundle

FAKE = dict(account="123456789012",
            management_role_arn="arn:aws:iam::123456789012:role/managed/AccountFullAccessRole",
            management_role_id="AROA"+"A"*17,exercise_id="test-exercise",
            authority_epoch_sha256="b"*64,t0_epoch=1800000000)


def stmts(bundle, role):
    return bundle["role_policies"][role]["Statement"]


def bysid(sts, sid):
    return next(s for s in sts if s["Sid"] == sid)


class PolicyMaterialTest(unittest.TestCase):
    def setUp(self):
        self.b = render_bundle(**FAKE)

    def test_deterministic_fixed_distinct_slot_keys_and_times(self):
        b = self.b
        self.assertEqual(b, render_bundle(**FAKE))
        self.assertEqual(b["status"], "HOLD")
        self.assertEqual(set(b["slots"]), {"A", "B", "C", "P"})
        self.assertEqual(len({k for s in b["slots"].values() for k in s.values()}), 8)
        want = {"domain":"CJ_P026_S3_CAPABILITY_WITNESS_V1","exercise":"test-exercise",
                "authority_epoch":"b"*64,"stage":"S3-A","synthetic_target":"P"}
        digest = sha256(json.dumps(want,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        self.assertEqual(b["slots"]["P"]["reservation"],"capability/test-exercise/reservation/"+digest)
        for key,hours in (("review_cutoff",24),("active_cutoff",36),("retention_cutoff",40),("exit_cutoff",48)):
            self.assertEqual(b[key], FAKE["t0_epoch"]+hours*3600)
        self.assertEqual(b["max_session_duration"],3600)

    def test_rejects_unknown_or_unsafe_inputs(self):
        for key,val in (("account","*"),("management_role_arn","arn:aws:iam::123456789012:root"),
                        ("management_role_arn","arn:aws:sts::123456789012:assumed-role/AccountFullAccessRole/fake"),
                        ("management_role_id","AROA*"),("exercise_id","../x"),("exercise_id","a"*33),
                        ("authority_epoch_sha256","b"*63),("t0_epoch",True),("t0_epoch",0)):
            with self.subTest(key=key,val=val):
                with self.assertRaises(ValueError):
                    render_bundle(**{**FAKE,key:val})

    def test_exact_single_hop_and_source_time_guards(self):
        for role, trust in self.b["trust_policies"].items():
            [s] = trust["Statement"]
            self.assertEqual(s["Principal"], {"AWS":FAKE["management_role_arn"]})
            self.assertEqual(s["Action"],["sts:AssumeRole","sts:SetSourceIdentity"])
            self.assertEqual(s["Condition"]["StringLike"],{"aws:userid":FAKE["management_role_id"]+":*"})
            self.assertEqual(s["Condition"]["StringEquals"],{"sts:SourceIdentity":self.b["source_identity"],
                                                              "sts:RoleSessionName":self.b["role_session_names"][role]})
            role_stmts=stmts(self.b,role)
            guard=bysid(role_stmts,"NoChainOrIAM")
            self.assertEqual(guard["Resource"],"*")
            self.assertEqual(guard["Effect"],"Deny")
            self.assertIn("iam:*",guard["Action"])
            self.assertIn("sts:AssumeRole",guard["Action"])
            for sid in ("WrongSource","AtOrAfterWindow","BeforeWindow","MissingTime","WrongPrincipal"):
                self.assertEqual(bysid(role_stmts,sid)["Effect"],"Deny")
                self.assertEqual(bysid(self.b["bucket_policy"]["Statement"],role.title()+sid)["Effect"],"Deny") if sid!="WrongPrincipal" else None

    def test_write_role_exact_keys_and_deletion_denial(self):
        b=self.b
        for role,k in (("coordinator","reservation"),("supervisor","consumption")):
            s=stmts(b,role)
            keys=["arn:aws:s3:::"+b["bucket"]+"/"+slot[k] for slot in b["slots"].values()]
            self.assertEqual(bysid(s,"CreateOnly")["Resource"],keys)
            self.assertEqual(bysid(s,"NoWriteOutsideKeys")["NotResource"],keys)
            delete=bysid(s,"NoDeleteAnyResource")
            self.assertEqual(delete["Resource"],"*")
            self.assertEqual(delete["Effect"],"Deny")
            self.assertEqual(set(delete["Action"]),{"s3:DeleteObject","s3:DeleteObjectVersion"})
        bucket=bysid(b["bucket_policy"]["Statement"],"ActiveActorsCannotDelete")
        self.assertEqual(set(bucket["Condition"]["ArnEquals"]["aws:PrincipalArn"]),
                         set(b["role_arns"][r] for r in ("coordinator","supervisor")))

    def test_fixed_lock_date_conditions_no_multipart_exemption(self):
        s=self.b["bucket_policy"]["Statement"]
        self.assertEqual(bysid(s,"WrongIfNoneMatch")["Condition"],{"StringNotEqualsIfExists":{"s3:if-none-match":"*"}})
        self.assertEqual(bysid(s,"WrongLockDate")["Condition"],{"DateNotEqualsIfExists":
            {"s3:object-lock-retain-until-date":self.b["retain_until"]}})
        self.assertEqual(bysid(s,"WrongLockMode")["Condition"],{"StringNotEqualsIfExists":{"s3:object-lock-mode":"COMPLIANCE"}})
        self.assertEqual(bysid(s,"ForbiddenCopy")["Condition"],{"Null":{"s3:x-amz-copy-source":"false"}})
        self.assertNotIn("s3:ObjectCreationOperation",json.dumps(s))
        self.assertTrue(all(v["Effect"]=="Deny" for v in s))

    def test_exit_no_simple_delete_no_writes_and_explicit_hold(self):
        s=stmts(self.b,"exit")
        self.assertEqual(bysid(s,"NoSimpleDelete")["Action"],["s3:DeleteObject"])
        self.assertEqual(bysid(s,"DeleteKnownVersionAfterExpiry")["Condition"],{"Null":{"s3:versionid":"false"}})
        for allow in (x for x in s if x["Effect"]=="Allow"):
            self.assertNotIn("Put",str(allow["Action"]))
            self.assertNotEqual(allow["Action"],"s3:DeleteObject")
        self.assertTrue(any("manifest" in v and "version-id session-policy" in v for v in self.b["unverified"]))

    def test_policy_sizes_at_worst_valid_exercise(self):
        b=render_bundle(**{**FAKE,"exercise_id":"e"*32})
        size=lambda p:len(json.dumps(p,sort_keys=True,separators=(",",":")).encode())
        self.assertTrue(all(size(p)<=10240 for p in b["role_policies"].values()))
        self.assertTrue(all(size(p)<=2048 for p in b["trust_policies"].values()))
        self.assertLessEqual(size(b["bucket_policy"]),20480)

if __name__=="__main__":
    unittest.main()
