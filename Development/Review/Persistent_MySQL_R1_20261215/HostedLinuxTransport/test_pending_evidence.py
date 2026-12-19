"""Offline tests only: PR130 Environment evidence delta. No network, Docker, Grant issuance or fixture execution."""
import base64
import copy
import datetime
import hashlib
import json
from pathlib import Path
import textwrap
import time
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).with_name("p026-hosted-transport.review.yml").read_text(encoding="utf-8")
BLOCK = SOURCE.split("<<'CJ_P026_PY'\n", 1)[1].split("\n          CJ_P026_PY\n", 1)[0]
M = {"__name__": "cj_offline_test"}
exec(compile(textwrap.dedent(BLOCK), "inert-reviewed-source", "exec"), M)
HOLD = M["Hold"]
CAN, DIG = M["canonical"], M["digest"]
REPO, PATH, REF, OWNER, OID, ENV = (M[k] for k in
    ("REPO", "WORKFLOW_PATH", "REF", "OWNER", "OWNER_ID", "ENVIRONMENT"))
RID, EXEC, WF, EID = "1234567", "b"*40, "a"*40, 123456
RUN = "/actions/runs/" + RID
STAMP = lambda n: datetime.datetime.fromtimestamp(n, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class EvidenceTest(unittest.TestCase):
    def setUp(self):
        self.now = int(time.time())
        self.env = dict(GITHUB_REPOSITORY=REPO, GITHUB_EVENT_NAME="workflow_dispatch",
            GITHUB_ACTOR=OWNER, GITHUB_TRIGGERING_ACTOR=OWNER, GITHUB_REF=REF,
            GITHUB_RUN_ATTEMPT="1", GITHUB_WORKFLOW_REF=f"{REPO}/{PATH}@{REF}",
            GITHUB_WORKFLOW_SHA=WF, GITHUB_SHA=EXEC, GITHUB_RUN_ID=RID)
        self.environment = dict(id=EID, name=ENV)
        self.pending = [dict(environment=self.environment, reviewers=[
            dict(type="User", reviewer=dict(id=OID, login=OWNER))])]
        self.run = dict(id=int(RID), run_attempt=1, repository=dict(full_name=REPO),
            head_repository=dict(full_name=REPO), path=PATH, event="workflow_dispatch",
            head_branch="main", head_sha=EXEC, actor=dict(id=OID), triggering_actor=dict(id=OID),
            status="waiting", created_at=STAMP(self.now-90))
        raw = b"mock workflow only"
        self.data = {RUN: self.run, RUN+"/pending_deployments": self.pending, RUN+"/approvals": [],
            "/contents/"+PATH+"?ref="+WF: dict(type="file", path=PATH, encoding="base64",
            size=len(raw), content=base64.b64encode(raw).decode(),
            sha=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest())}
        self.calls = []
        self.evidence = M["pending_evidence"](RID, EXEC, self.api)

    def api(self, path):
        self.calls.append(path)
        return copy.deepcopy(self.data[path])

    def comment(self, i, t, body):
        return dict(id=i, created_at=STAMP(t), updated_at=STAMP(t),
            issue_url=f"https://api.github.com/repos/{REPO}/issues/130",
            author_association="OWNER", user=dict(id=OID, login=OWNER), body=body)

    def released(self, evidence=None):
        self.run["status"] = "in_progress"
        self.data[RUN+"/pending_deployments"] = []
        pins = M["runtime_pins"](self.env, self.api)
        review = ("PASS_SCOPED CJ_P026_HOSTED_TRANSPORT INDEPENDENT_SESSION_CONFIRMED "
                  "SAME_ACCOUNT_REVIEW_NO_DEVELOPMENT_ATTESTED " + CAN(pins).decode())
        self.data["/issues/comments/1001"] = self.comment(1001, self.now-100, review)
        p = dict(pins=pins, run_id=RID, run_attempt=1, review_id=1001,
            review_hash=DIG(review.encode()), review_time=self.now-100,
            pending_run_url=f"https://github.com/{REPO}/actions/runs/{RID}/workflow",
            pending_file_url=f"https://github.com/{REPO}/blob/{WF}/{PATH}",
            pending_attestation="OWNER_VERIFIED_WAITING_WORKFLOW_IDENTITY_PROTECTION_AND_ZERO_COST",
            pending_evidence=copy.deepcopy(self.evidence if evidence is None else evidence),
            nonce="c"*64, expires=self.now+1000)
        h = DIG(CAN(p))
        self.data["/issues/comments/1002"] = self.comment(1002, int(time.time()),
            "AUTHORIZE_CJ_P026_HOSTED_TRANSPORT ONCE "+h)
        self.data[RUN+"/approvals"] = [dict(state="approved", environments=[self.environment],
            user=dict(id=OID, login=OWNER), comment=f"CJ_P026_APPROVE_GRANT 1002 {h}")]
        self.calls.clear()
        return CAN(dict(grant_id=1002, payload=p))

    def test_pending_success(self):
        self.assertEqual(self.evidence["deployments"], self.pending)
        self.assertEqual(self.calls, [RUN, RUN+"/pending_deployments", RUN+"/approvals", RUN])

    def test_pending_reject(self):
        variants = [[], {}, [None], [{}], [dict(environment=dict(id=EID, name="other"),
            reviewers=self.pending[0]["reviewers"])], self.pending*2,
            [dict(environment=self.environment, reviewers=[])],
            [dict(environment=self.environment, reviewers=[dict(type="User", reviewer=dict(id=1, login="wrong"))])]]
        for rows in variants:
            with self.subTest(rows=rows):
                self.data[RUN+"/pending_deployments"] = rows
                with self.assertRaises(HOLD):
                    M["pending_evidence"](RID, EXEC, self.api)

    def test_pending_api_failure(self):
        def bad(path):
            if path.endswith("/pending_deployments"):
                raise HOLD("mock API failure")
            return self.api(path)
        with self.assertRaises(HOLD):
            M["pending_evidence"](RID, EXEC, bad)

    def test_pending_run_drift(self):
        self.run["run_attempt"] = 2
        with self.assertRaises(HOLD):
            M["pending_evidence"](RID, EXEC, self.api)

    def test_prior_approval(self):
        self.data[RUN+"/approvals"] = [{"state": "approved"}]
        with self.assertRaises(HOLD):
            M["pending_evidence"](RID, EXEC, self.api)

    def test_after_release_success_without_pending(self):
        result = M["authorize"](self.released(), self.env, self.api)
        self.assertEqual(result["run_id"], RID)
        self.assertIn(RUN+"/approvals", self.calls)
        self.assertNotIn(RUN+"/pending_deployments", self.calls)

    def test_bound_pending_evidence_reject(self):
        variants = [("run_id","987"),("run_attempt",2),("execution_sha",WF),
            ("observed_at",self.now-1000),("observed_at",self.now+1000),("deployments",[])]
        for key,value in variants:
            with self.subTest(key=key,value=value):
                evidence=copy.deepcopy(self.evidence); evidence[key]=value
                with self.assertRaises(HOLD):
                    M["authorize"](self.released(evidence), self.env, self.api)

    def test_approval_reject(self):
        raw=self.released()
        good=copy.deepcopy(self.data[RUN+"/approvals"])
        variants=[[], {}, [None], [{}], good*2]
        for key,value in [("state","rejected"),("comment","wrong"),("user",dict(id=1,login=OWNER)),
                          ("environments",[]),("environments",[dict(id=EID+1,name=ENV)]),
                          ("environments",[dict(id=EID,name="other")]),
                          ("environments",[self.environment,self.environment])]:
            row=copy.deepcopy(good[0]);row[key]=value;variants.append([row])
        for rows in variants:
            with self.subTest(rows=rows):
                self.data[RUN+"/approvals"]=rows
                with self.assertRaises(HOLD):
                    M["authorize"](raw,self.env,self.api)

    def test_approval_api_failure(self):
        raw=self.released()
        def bad(path):
            if path.endswith("/approvals"):
                raise HOLD("mock API failure")
            return self.api(path)
        with self.assertRaises(HOLD):
            M["authorize"](raw,self.env,bad)

    def test_api_array_parsing(self):
        # Mock urllib transport. No HTTP requests; verify strict list handling and malformed JSON.
        class Reply:
            status=200
            def __init__(self,url,raw): self.url,self.raw=url,raw
            def __enter__(self): return self
            def __exit__(self,*args): pass
            def geturl(self): return self.url
            def read(self,n): return self.raw
        class Opener:
            def __init__(self,raw): self.raw=raw
            def open(self,req,timeout): return Reply(req.full_url,self.raw)
        for suffix in ("/pending_deployments","/approvals"):
            for raw in (b'{}',b'broken',b'[{"x":1,"x":2}]'):
                with self.subTest(suffix=suffix,raw=raw):
                    with patch.object(M["urllib"].request,"build_opener",return_value=Opener(raw)):
                        with self.assertRaises(HOLD):
                            M["api_json"](RUN+suffix)
            with patch.object(M["urllib"].request,"build_opener",return_value=Opener(b"[]")):
                self.assertEqual(M["api_json"](RUN+suffix),[])


if __name__ == "__main__":
    unittest.main(verbosity=2)
