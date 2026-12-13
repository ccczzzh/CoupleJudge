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
        commit="1"*40
        binding=f"G02_EGRESS {commit} {mod.sha(source)} {mod.RULE_HASH}"
        review="PASS_SCOPED "+binding
        owner=f"AUTHORIZE_INSTALL_ONLY {binding} 7 99 {mod.sha(review.encode())} INDEPENDENT_SESSION_CONFIRMED NO_FIFO"
        def comment(i,body,user):
            return dict(id=i,body=body,user=user,created_at=str(i),updated_at=str(i),
                        issue_url="https://api.github.com/repos/ccczzzh/CoupleJudge/issues/111",author_association="OWNER")
        def blob(data):
            return dict(encoding="base64",content=base64.b64encode(data))
        for i in range(6):
            replies=[dict(sha=mod.MAIN),blob(source),blob(policy),comment(7,review,dict(id=99)),
                     comment(8,owner,dict(login="ccczzzh",id=28344912))]
            if i:
                replies[i-1].update(sha="bad",content=b"",body="HOLD")
            with patch.object(mod,"api",side_effect=replies):
                if i:
                    with self.assertRaises(RuntimeError):
                        mod.authorize(commit,"7","8",source,policy)
                else:
                    mod.authorize(commit,"7","8",source,policy)


if __name__=="__main__":
    unittest.main(verbosity=2)
