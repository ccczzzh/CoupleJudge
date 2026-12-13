"""Offline fixtures only. Never invoke Docker, gh, or nft."""
import base64
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import install as mod

policy = (mod.HERE/"g02-egress.nft").read_bytes()
source = (mod.HERE/"install.py").read_bytes()
before = [{"metainfo":{"json_schema_version":1}},{"table":{"family":"ip","name":"docker","handle":4}}]


def encode(items):
    return json.dumps({"nftables":items}).encode()


def fixture():
    base = dict(family="inet",table="btwn_g02")
    items = before + [{"table":dict(family="inet",name="btwn_g02",handle=10)}]
    for i,(name,hook) in enumerate([("outbound","output"),("transit","forward")]):
        items.append({"chain":dict(base,name=name,handle=i+1,type="filter",hook=hook,prio=0,policy="drop")})
    def eq(kind,key,value):
        return {"match":{"left":{kind:{"key":key}},"op":"==","right":value}}
    ipv4 = eq("meta","nfproto","ipv4")
    sport = {"match":{"left":{"payload":{"protocol":"tcp","field":"sport"}},"op":"==","right":3306}}
    reply = [ipv4,sport,eq("ct","direction","reply"),eq("ct","state","established")]
    for i,expr in enumerate([reply,[ipv4],[eq("meta","nfproto","ipv6")],[]]):
        expressions = expr+[{"counter":{"packets":3,"bytes":120}},{"drop" if i else "accept":None}]
        items.append({"rule":dict(base,chain="transit" if i==3 else "outbound",handle=i+3,expr=expressions)})
    return items


class Offline(unittest.TestCase):
    def test_policy(self):
        self.assertEqual(mod.sha(policy),mod.RULE_HASH)
        self.assertIn(b"hook forward priority filter; policy drop;",policy)
        self.assertIn(b"transit counter drop",policy)
        self.assertEqual(policy.count(b" accept"),1)
        mod.verify(encode(before),encode(fixture()))

    def test_corruption(self):
        for mutate in [
            lambda a:a.pop(4),lambda a:a.pop(),lambda a:a.append(a[-1]),
            lambda a:a[4]["chain"].update(policy="accept"),lambda a:a[4]["chain"].update(hook="input"),
            lambda a:a[3]["chain"].update(prio=1),lambda a:a[3]["chain"].update(policy="accept"),
            lambda a:a[8]["rule"]["expr"].__setitem__(-1,{"accept":None}),
            lambda a:a[5]["rule"]["expr"][1]["match"].update(right=3307),
            lambda a:a[5]["rule"]["expr"][2]["match"].update(right="original"),
            lambda a:a[5]["rule"]["expr"][3]["match"].update(right="new"),
            lambda a:a[5]["rule"]["expr"][3]["match"].update(right="related"),
            lambda a:a[5]["rule"]["expr"][0]["match"].update(right="ipv6"),
            lambda a:a[6]["rule"]["expr"][1]["counter"].update(bytes=-1),
            lambda a:a.reverse(), lambda a:a.__setitem__(slice(6,8),a[6:8][::-1]),
            lambda a:a.__setitem__(1,{"table":{"family":"ip","name":"changed","handle":4}})]:
            with self.subTest(line=mutate.__code__.co_firstlineno):
                data=fixture()
                mutate(data)
                with self.assertRaises((RuntimeError,ValueError,KeyError)):
                    mod.verify(encode(before),encode(data))

    def test_flow(self):
        for fault in ("ok","guard","recheck","exists","drift","check","transaction","readback","post","hash"):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as tmp:
                folder=Path(tmp)/"attempt"
                calls=[]
                def run(args,data=None):
                    if data is not None:
                        self.assertEqual(data,policy)
                        op="check" if "--check" in args else "transaction"
                        calls.append(op)
                        if fault==op:
                            raise RuntimeError(op)
                        return b""
                    if "transaction" in calls:
                        return encode(before if fault=="readback" else fixture())
                    if fault=="exists" or (fault=="drift" and calls):
                        return encode(fixture())
                    return encode(before)
                guards=[RuntimeError(x) if x==fault else {} for x in ("guard","recheck","post")]
                with patch.object(mod,"nft",run),patch.object(mod,"live_guard",side_effect=guards):
                    if fault=="ok":
                        mod.install(folder,policy,{})
                        self.assertTrue((folder/"verified").exists())
                        with self.assertRaises(FileExistsError):
                            mod.install(folder,policy,{})
                    else:
                        with self.assertRaises(RuntimeError):
                            mod.install(folder,policy+b"x" if fault=="hash" else policy,{})
                        self.assertFalse((folder/"verified").exists())
                    self.assertEqual(calls.count("transaction"),int(fault in ("ok","transaction","readback","post")))

    def test_authorization(self):
        commit, head, merge = "1"*40, "2"*40, "3"*40
        binding = f"G02_EGRESS {commit} {mod.sha(source)} {mod.RULE_HASH} PR113 {mod.BASE} {head}"
        review = "PASS_SCOPED "+binding
        owner = (f"AUTHORIZE_INSTALL_ONLY {binding} {merge} 7 99 {mod.sha(review.encode())} "
                 "INDEPENDENT_SESSION_CONFIRMED NO_FIFO")
        def comment(i, body, user, number):
            return dict(id=i, body=body, user=user, created_at=str(i), updated_at=str(i),
                        issue_url=f"https://api.github.com/repos/ccczzzh/CoupleJudge/issues/{number}",
                        author_association="OWNER")

        def blob(data):
            return dict(encoding="base64", content=base64.b64encode(data))

        repo = dict(full_name="ccczzzh/CoupleJudge")
        files = [dict(filename=p, status="modified") for p in sorted(mod.DOCS)]
        parents = [dict(sha=mod.BASE), dict(sha=head)]
        tree = dict(tree=dict(sha="4"*40))
        cases = {
            "exact": (0, {}),
            "reviewer is Owner": (4, dict(user=dict(id=28344912))),
            "reviewer is PR author": (4, dict(user=dict(id=98))),
            "reviewer zero": (4, dict(user=dict(id=0))),
            "reviewer bool": (4, dict(user=dict(id=True))),
            "author zero": (0, dict(user=dict(id=0))),
            "author bool": (0, dict(user=dict(id=True))),
            "Owner-authored PR, distinct reviewer": (0, dict(user=dict(id=28344912))),
            "same Owner account, explicit attestation": (0, dict(user=dict(id=28344912))),
            "same Owner account, missing specific attestation": (0, dict(user=dict(id=28344912))),
            "same Owner account, missing session confirmation": (0, dict(user=dict(id=28344912))),
            "same Owner account, wrong review digest": (0, dict(user=dict(id=28344912))),
            "same Owner account, HOLD": (0, dict(user=dict(id=28344912))),
            "same comment ID": (0, {}),
            "unmerged": (0, dict(merged=False)),
            "prior PR112": (0, dict(number=112)),
            "prior PR112 parent": (1, dict(parents=[dict(sha="37f4475c085894aafec4b4d69200ac38b391d775"),dict(sha=head)])),
            "prior review thread": (4, dict(issue_url="https://api.github.com/repos/ccczzzh/CoupleJudge/issues/112")),
            "prior review binding": (4, dict(body=review.replace("PR113", "PR112"))),
            "prior Owner binding": (7, dict(body=owner.replace("PR113", "PR112"))),
            "wrong branch": (0, dict(base=dict(ref="other",repo=repo))),
            "old main": (1, dict(sha=mod.BASE)),
            "wrong parents": (1, dict(parents=parents[::-1])),
            "extra parent": (1, dict(parents=parents+[dict(sha=commit)])),
            "unreviewed tree": (2, dict(commit=dict(tree=dict(sha="9"*40)))),
            "unrelated base": (3, dict(merge_base_commit=dict(sha=merge))),
            "code change": (3, dict(files=files+[dict(filename="backend/app.py",status="modified")])),
            "rename": (3, dict(files=files[:-1]+[dict(files[-1],status="renamed")])),
            "wrong thread": (4, dict(issue_url="https://api.github.com/repos/ccczzzh/CoupleJudge/issues/111")),
            "edited review": (4, dict(updated_at="8")),
            "late review": (4, dict(created_at="9", updated_at="9")),
            "stale review": (4, dict(body=review.replace(head,commit))),
            "HOLD": (4, dict(body="HOLD")),
            "installer bytes": (5, blob(b"wrong")),
            "rule bytes": (6, blob(b"wrong")),
            "wrong merge": (7, dict(body=owner.replace(merge,head))),
            "wrong owner": (7, dict(user=dict(login="other",id=1))),
            "edited owner": (7, dict(updated_at="9")),
            "early owner": (7, dict(created_at="7", updated_at="7")),
            "review digest": (7, dict(body=owner.replace(mod.sha(review.encode()),"0"*64))),
            "late main drift": (8, dict(sha=head)),
        }
        for name, (index, change) in cases.items():
            replies = [
                dict(number=113, state="closed", merged=True, merged_at="7.5", merge_commit_sha=merge,
                     base=dict(ref="main",repo=repo), head=dict(sha=head,repo=repo), user=dict(id=98)),
                dict(sha=merge,parents=parents,commit=tree), dict(sha=head,commit=tree),
                dict(merge_base_commit=dict(sha=mod.BASE),status="ahead",files=files),
                comment(7,review,dict(id=99),113), blob(source), blob(policy),
                comment(8,owner,dict(login="ccczzzh",id=28344912),111), dict(sha=merge)]
            replies[index].update(change)
            identity_cases = {"reviewer is Owner", "reviewer is PR author", "reviewer zero", "reviewer bool",
                              "author zero", "author bool"}
            if name in identity_cases:
                # Keep the Owner attestation coherent with the actual reviewer ID.
                replies[7]["body"] = owner.replace(" 7 99 ", f" 7 {replies[4]['user']['id']} ")
            if name.startswith("same Owner account,"):
                replies[4]["user"]["id"] = 28344912
                if name.endswith("HOLD"):
                    replies[4]["body"] = "HOLD"
                replies[7]["body"] = owner.replace(" 7 99 ", " 7 28344912 ").replace(
                    mod.sha(review.encode()), mod.sha(replies[4]["body"].encode()))
                if not name.endswith("missing specific attestation"):
                    replies[7]["body"] = replies[7]["body"].replace(
                        " NO_FIFO", " SAME_ACCOUNT_REVIEW_NO_DEVELOPMENT_ATTESTED NO_FIFO")
                if name.endswith("missing session confirmation"):
                    replies[7]["body"] = replies[7]["body"].replace("INDEPENDENT_SESSION_CONFIRMED ", "")
                if name.endswith("wrong review digest"):
                    replies[7]["body"] = replies[7]["body"].replace(mod.sha(review.encode()), "0"*64)
            with self.subTest(case=name), patch.object(mod,"api",side_effect=replies) as mocked_api:
                if name in identity_cases:
                    with self.assertRaisesRegex(RuntimeError, "^independent reviewer identity$"):
                        mod.authorize(commit,"7","8",source,policy)
                    self.assertEqual(mocked_api.call_count,5)
                elif name == "same comment ID":
                    with self.assertRaisesRegex(RuntimeError, "^invalid binding$"):
                        mod.authorize(commit,"7","7",source,policy)
                    self.assertEqual(mocked_api.call_count,0)
                elif name.startswith("same Owner account,") and name.endswith("HOLD"):
                    with self.assertRaisesRegex(RuntimeError, "^independent review missing$"):
                        mod.authorize(commit,"7","8",source,policy)
                elif name.startswith("same Owner account,") and not name.endswith("explicit attestation"):
                    with self.assertRaisesRegex(RuntimeError, "^Owner authorization missing$"):
                        mod.authorize(commit,"7","8",source,policy)
                elif name in ("exact", "Owner-authored PR, distinct reviewer", "same Owner account, explicit attestation"):
                    self.assertEqual(mod.authorize(commit,"7","8",source,policy),
                                     dict(base=mod.BASE,head=head,merge=merge))
                else:
                    with self.assertRaises(RuntimeError):
                        mod.authorize(commit,"7","8",source,policy)
        print(f"Authorization cases passed: {len(cases)}")


if __name__=="__main__":
    unittest.main(verbosity=2)
