"""Independent invented input fixtures and targeted cross-module faults."""
import dataclasses
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import transport as t
import projection as p
import fault_evidence as e
import integrated_pipeline as f


def lines(items):
    return b''.join(json.dumps(x).encode('ascii') + b'\n' for x in items)

def endpoint():
    # Separate lists and snapshot representations, not extracted from parser output.
    replies = {
        t.Op.CONTEXT_SHOW: b'desktop-linux\n', t.Op.CONTEXT_NAME: b'"desktop-linux"',
        t.Op.CONTAINER_IDS: lines(list(p.IDS)), t.Op.IMAGE_IDS: lines(list(p.IMAGES)),
        t.Op.VOLUME_NAMES: lines([p.VOL]),
        t.Op.NETWORK_IDENTITIES: lines([{'id': a, 'name': b} for a, b in zip(p.NETWORKS, p.NET_NAMES)]),
    }
    return f.Endpoint({k: e.SyntheticReply(t.Reply(stdout=v)) for k, v in replies.items()}, p.canonical(p.fixture()))

class Integration(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).absolute()
        self.a, self.b = endpoint(), endpoint()
    def run_pair(self, *hist):
        return f.run(self.root, self.a, self.b, *hist)
    def blocked(self, *hist):
        result = self.run_pair(*hist)
        self.assertEqual(result['status'], 'BLOCKED')
        self.assertFalse(result['baseline_approved'])
        self.assertFalse(result['execution_authorized'])
        self.assertEqual(result['release'], 'V1_NO_GO')
        return result
    def mutate(self, op, raw=None, **kwargs):
        item = self.b.replies[op]
        if raw is not None: kwargs['stdout'] = raw
        self.b.replies[op] = e.SyntheticReply(dataclasses.replace(item.reply, **kwargs))
    def snapshot(self, fn, both=False):
        for k in ('a', 'b') if both else ('b',):
            old = getattr(self, k); v = json.loads(old.snapshot); fn(v)
            setattr(self, k, f.Endpoint(old.replies, p.canonical(v)))
    def test_complete(self):
        r = self.run_pair(); self.assertEqual(r['status'], f.SUCCESS)
        self.assertEqual(r['endpoint_operations'], [6, 6]); self.assertEqual(len(r['evidence_chain']), 12)
        self.assertEqual(r['comparison']['endpoint_comparison'], 'MATCH')
        self.assertEqual(r['comparison']['containers'],17)
        self.assertEqual(r['final_evidence'],'VERIFIED')
        self.assertEqual(r['historical_semantics_resolved'],0)
        self.assertEqual(r['unverified_gates'],list(t.GATES))
        self.assertEqual(r['capture_independence'],'NOT_VERIFIED')
        self.assertEqual(r['intervening_activity'],'NOT_VERIFIED')
        self.assertFalse(r['baseline_approved']); self.assertEqual(r['release'],'V1_NO_GO')
    def test_order_independence(self):
        self.mutate(t.Op.CONTAINER_IDS, lines(list(reversed(p.IDS))))
        self.snapshot(lambda v: v['containers'].reverse()); self.assertEqual(self.run_pair()['status'],f.SUCCESS)
    def test_two_unique_runs(self):
        a,b=self.run_pair(),self.run_pair(); self.assertNotEqual(a['run_id'],b['run_id'])
    def test_missing_fixture(self):
        del self.a.replies[t.Op.CONTEXT_NAME]; self.assertEqual(self.blocked()['endpoint_operations'],[0,0])
    def test_extra_fixture(self):
        self.b.replies['extra']=None; self.assertEqual(self.blocked()['endpoint_operations'],[6,0])
    def test_context_wrong(self):
        self.mutate(t.Op.CONTEXT_SHOW,b'wrong'); self.assertEqual(self.blocked()['endpoint_operations'],[6,1])
    def test_timeout(self):
        self.mutate(t.Op.CONTEXT_NAME,timed_out=True); self.assertEqual(self.blocked()['primary_error'],'TRANSPORT_TIMEOUT')
    def test_nonzero(self):
        self.mutate(t.Op.CONTEXT_NAME,exit_code=1); self.assertEqual(self.blocked()['primary_error'],'TRANSPORT_EXIT_NONZERO_OR_MISSING')
    def test_stderr(self):
        self.mutate(t.Op.CONTEXT_NAME,stderr=b'SECRET_MARKER'); r=self.blocked(); self.assertNotIn('SECRET_MARKER',json.dumps(r))
    def test_partial(self):
        op=t.Op.CONTEXT_NAME; self.b.replies[op]=dataclasses.replace(self.b.replies[op],complete=False); self.assertEqual(self.blocked()['primary_error'],'PARTIAL_OUTPUT')
    def test_oversized(self):
        self.mutate(t.Op.CONTEXT_NAME,b'x'*(t.MAX_BYTES+1)); self.assertEqual(self.blocked()['primary_error'],'OUTPUT_BYTE_LIMIT_OR_TYPE')
    def test_malformed(self):
        self.mutate(t.Op.CONTAINER_IDS,b'['); self.blocked()
    def test_duplicate(self):
        self.mutate(t.Op.CONTAINER_IDS,lines([*p.IDS,p.IDS[0]])); self.assertEqual(self.blocked()['primary_error'],'DUPLICATE_ROW')
    def test_container_binding(self):
        self.mutate(t.Op.CONTAINER_IDS,lines(list(p.IDS[:-1]))); self.assertEqual(self.blocked()['primary_error'],'CONTAINER_BINDING')
    def test_image_binding(self):
        self.mutate(t.Op.IMAGE_IDS,lines(list(p.IMAGES[:-1]))); self.assertEqual(self.blocked()['primary_error'],'IMAGE_BINDING')
    def test_volume_binding(self):
        self.mutate(t.Op.VOLUME_NAMES,lines(['other'])); self.assertEqual(self.blocked()['primary_error'],'VOLUME_BINDING')
    def test_network_binding(self):
        names=list(p.NET_NAMES);names[0],names[1]=names[1],names[0]
        self.mutate(t.Op.NETWORK_IDENTITIES,lines([{'id':a,'name':b} for a,b in zip(p.NETWORKS,names)]));self.assertEqual(self.blocked()['primary_error'],'NETWORK_BINDING')
    def test_projection_invalid(self):
        self.snapshot(lambda v:v['containers'][0]['State'].update(Running=True));self.assertEqual(self.blocked()['stage'],'ENDPOINT_2_PROJECTION')
    def test_source_mount_invalid(self):
        self.snapshot(lambda v:v['containers'][0]['Mounts'][0].update(RW=False)); self.blocked()
    def test_dependency_script_invalid(self):
        self.snapshot(lambda v:v['containers'][2].update(DependencyScript='SECRET_MARKER'));self.assertNotIn('SECRET_MARKER',json.dumps(self.blocked()))
    def test_endpoint_drift(self):
        self.snapshot(lambda v:v['containers'][3]['State'].update(ExitCode=1));self.assertEqual(self.blocked()['primary_error'],'STATE_DRIFT')
    def test_old_review_not_approval(self):
        self.snapshot(lambda v:v['containers'][3]['State'].update(OOMKilled=True),both=True);r=self.run_pair();self.assertEqual(r['comparison']['old_state_review_count'],1);self.assertFalse(r['baseline_approved'])
    def test_history_unknown(self):
        def hist(s):return p.canonical({'scope':p.SCOPE,'observation':'fixture-observation-'+s,'fields':{'state':'running'}})
        r=self.run_pair(hist('A'),hist('B'));self.assertEqual(r['comparison']['history']['historical_comparison'],'UNKNOWN_HISTORICAL');self.assertEqual(r['historical_semantics_resolved'],0)
    def test_history_missing_pair(self):
        r=self.blocked(p.canonical({'scope':p.SCOPE,'observation':'fixture-observation-A','fields':{}}),None);self.assertEqual(r['primary_error'],'HISTORY_PAIR_REQUIRED')
    def test_evidence_permission(self):
        original=e.EvidenceStore.save
        def fail(store,name,record):
            if name=='CONTEXT_SHOW.json':raise PermissionError()
            return original(store,name,record)
        with patch.object(e.EvidenceStore,'save',fail):r=self.blocked()
        self.assertEqual(r['evidence_error'],'EVIDENCE_IO_PermissionError');self.assertEqual(r['endpoint_operations'],[1,0])
    def test_primary_and_secondary(self):
        original=e.EvidenceStore.save
        self.a.replies[t.Op.CONTEXT_SHOW]=e.SyntheticReply(t.Reply(timed_out=True))
        def fail(store,name,record):
            if name=='CONTEXT_SHOW.json':raise OSError()
            return original(store,name,record)
        with patch.object(e.EvidenceStore,'save',fail):r=self.blocked()
        self.assertEqual(r['primary_error'],'TRANSPORT_TIMEOUT');self.assertEqual(r['evidence_error'],'EVIDENCE_IO_OSError')
    def test_final_save_failure(self):
        original=e.EvidenceStore.save
        def fail(store,name,record):
            if name=='SUMMARY.json':raise OSError()
            return original(store,name,record)
        with patch.object(e.EvidenceStore,'save',fail):r=self.blocked()
        self.assertEqual(r['endpoint_operations'],[6,6]);self.assertEqual(r['final_evidence'],'NOT_VERIFIED')
    def test_chain_tamper(self):
        original=e.EvidenceStore.save
        def bad(store,name,record):
            pin=original(store,name,record)
            if name=='CONTEXT_SHOW.json':(store.root/name).write_bytes(b'{}')
            return pin
        with patch.object(e.EvidenceStore,'save',bad):self.assertEqual(self.blocked()['primary_error'],'EVIDENCE_CHAIN_MISMATCH')
    def test_parent_missing(self):
        r=f.run(self.root/'missing',self.a,self.b);self.assertEqual(r['status'],'BLOCKED');self.assertIsNotNone(r['evidence_error'])
    def test_final_record_pending_not_pass(self):
        r=self.run_pair();root=self.root/('CJ_E_'+r['run_id']);raw=(root/'SUMMARY.json').read_bytes();self.assertEqual(f.digest(raw),r['summary_sha256']);self.assertEqual(json.loads(raw)['status'],'PENDING_FINAL_READBACK')
    def test_redaction(self):
        r=self.run_pair();s=json.dumps(r);self.assertNotIn(p.IDS[0],s);self.assertNotIn(p.SCRIPT,s)
    def test_no_live_adapter(self):
        self.a=object();self.assertEqual(self.blocked()['primary_error'],'ENDPOINT_TYPE')
