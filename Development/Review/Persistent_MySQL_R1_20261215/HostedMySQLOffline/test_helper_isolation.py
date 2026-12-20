import os
import unittest
from dataclasses import replace
from unittest.mock import patch
import helper_isolation as gate
from authorization import Hold
from trusted_helper import process_start

C=gate.ProcessEvidence(1,2,(1000,)*4,(1000,)*4,(),(0,)*5,1,((1,1),(1,2),(1,3)))
H=gate.ProcessEvidence(3,4,(2000,)*4,(2000,)*4,(2000,),(0,)*5,1,((1,4),(1,5),(1,6)))

class IsolationTests(unittest.TestCase):
    def check(self, records):
        with patch.object(gate,"observe",side_effect=records):
            return gate.verify_isolation((1,2),(3,4),2000,2000,H.namespaces)

    def test_exact_evidence(self):
        self.assertEqual(self.check([C,H,C,H]), H)

    def test_uid_groups_capabilities_no_new_privs(self):
        for v in (replace(H,uid=(2000,2000,0,2000)),replace(H,groups=(0,)),
                  replace(H,caps=(0,0,1,0,0)),replace(H,no_new_privs=0)):
            with self.subTest(v=v), self.assertRaises(Hold):
                self.check([C,v])

    def test_namespace_alias_and_wrong_pin(self):
        for v in (replace(H,namespaces=((1,1),(1,5),(1,6))),
                  replace(H,namespaces=((1,7),(1,5),(1,6)))):
            with self.subTest(v=v), self.assertRaises(Hold):
                self.check([C,v])

    def test_generation_recheck(self):
        with self.assertRaises(Hold):
            self.check([C,H,C,replace(H,start=5)])

    def test_readonly_self_proc(self):
        pid=os.getpid()
        start=process_start(pid)
        self.assertEqual(gate.observe(pid,start).pid,pid)
        with self.assertRaises(Hold):
            gate.observe(pid,start+1)
