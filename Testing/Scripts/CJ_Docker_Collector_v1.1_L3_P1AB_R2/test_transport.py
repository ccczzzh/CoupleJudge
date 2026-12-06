"""All fixtures generated locally; no historical input or live resource data."""
import json
import unittest
from unittest import mock
import transport as t

ID='a'*64
ID2='b'*64
IMAGE='sha256:'+'c'*64

def row(v): return (json.dumps(v)+'\n').encode()
def fixture(op,raw=None,**kw):
    if raw is None: raw=row(ID)
    return t.FakeTransport({op:t.Reply(stdout=raw,**kw)})

class TransportTests(unittest.TestCase):
    def blocked(self,code,fn):
        with self.assertRaises(t.Blocked) as e: fn()
        self.assertEqual(str(e.exception),code)
    def parsed(self,op,raw): return t.collect(fixture(op,raw),op)
    def test_all_fixed_plans(self):
        expected={t.Op.CONTEXT_SHOW:('docker','context','show'),
                  t.Op.CONTEXT_NAME:('docker','context','inspect','desktop-linux','--format','{{json .Name}}'),
                  t.Op.CONTAINER_IDS:('docker','--context','desktop-linux','container','ls','--all','--no-trunc','--format','{{json .ID}}'),
                  t.Op.IMAGE_IDS:('docker','--context','desktop-linux','image','ls','--all','--no-trunc','--format','{{json .ID}}'),
                  t.Op.VOLUME_NAMES:('docker','--context','desktop-linux','volume','ls','--format','{{json .Name}}'),
                  t.Op.NETWORK_IDENTITIES:('docker','--context','desktop-linux','network','ls','--no-trunc','--format','{"id":{{json .ID}},"name":{{json .Name}}}')}
        self.assertEqual(dict(t.PLANS),expected)
        for op,args in expected.items(): self.assertEqual(t.validate_argv(op,args),args)
    def test_immutable_catalogue(self):
        with self.assertRaises(TypeError): t.PLANS[t.Op.CONTEXT_SHOW]=('docker','run')
    def test_string_op_rejected(self): self.blocked('UNSUPPORTED_OPERATION',lambda:t.plan('CONTEXT_SHOW'))
    def test_mutating_argv_rejected(self): self.blocked('ARGV_NOT_ALLOWLISTED',lambda:t.validate_argv(t.Op.CONTEXT_SHOW,('docker','run')))
    def test_shell_argv_rejected(self): self.blocked('ARGV_NOT_ALLOWLISTED',lambda:t.validate_argv(t.Op.CONTEXT_SHOW,('sh','-c','docker context show')))
    def test_custom_format_rejected(self): self.blocked('ARGV_NOT_ALLOWLISTED',lambda:t.validate_argv(t.Op.CONTEXT_NAME,t.plan(t.Op.CONTEXT_NAME)[:-1]+('{{json .Config.Env}}',)))
    def test_list_argv_rejected(self): self.blocked('ARGV_TYPE',lambda:t.validate_argv(t.Op.CONTEXT_SHOW,list(t.plan(t.Op.CONTEXT_SHOW))))
    def test_custom_backend_rejected(self): self.blocked('LIVE_OR_CUSTOM_TRANSPORT_FORBIDDEN',lambda:t.collect(object(),t.Op.CONTEXT_SHOW))
    def test_subclass_backend_rejected(self):
        class Other(t.FakeTransport): pass
        self.blocked('LIVE_OR_CUSTOM_TRANSPORT_FORBIDDEN',lambda:t.collect(Other({}),t.Op.CONTEXT_SHOW))
    def test_fixture_key_rejected(self): self.blocked('FIXTURE_ENTRY',lambda:t.FakeTransport({'CONTEXT_SHOW':t.Reply()}))
    def test_missing_fixture(self): self.blocked('FIXTURE_MISSING',lambda:t.collect(t.FakeTransport({}),t.Op.CONTEXT_SHOW))
    def test_context_plain(self): self.assertEqual(self.parsed(t.Op.CONTEXT_SHOW,b'desktop-linux\n'),'desktop-linux')
    def test_context_crlf(self): self.assertEqual(self.parsed(t.Op.CONTEXT_SHOW,b'desktop-linux\r\n'),'desktop-linux')
    def test_context_wrong(self): self.blocked('CONTEXT_MISMATCH',lambda:self.parsed(t.Op.CONTEXT_SHOW,b'default\n'))
    def test_context_multiple(self): self.blocked('CONTEXT_MISMATCH',lambda:self.parsed(t.Op.CONTEXT_SHOW,b'desktop-linux\nother\n'))
    def test_context_json(self): self.assertEqual(self.parsed(t.Op.CONTEXT_NAME,row('desktop-linux')),'desktop-linux')
    def test_context_extra_field(self): self.blocked('CONTEXT_MISMATCH',lambda:self.parsed(t.Op.CONTEXT_NAME,row({'name':'desktop-linux','extra':'x'})))
    def test_container_ids(self): self.assertEqual(self.parsed(t.Op.CONTAINER_IDS,row(ID)+row(ID2)),[ID,ID2])
    def test_image_ids(self): self.assertEqual(self.parsed(t.Op.IMAGE_IDS,row(IMAGE)),[IMAGE])
    def test_volume_names(self): self.assertEqual(self.parsed(t.Op.VOLUME_NAMES,row('fixture-volume_1')),['fixture-volume_1'])
    def test_network_id_name(self): self.assertEqual(self.parsed(t.Op.NETWORK_IDENTITIES,row({'id':ID,'name':'bridge'})),[{'id':ID,'name':'bridge'}])
    def test_empty_distinct_from_missing(self): self.assertEqual(self.parsed(t.Op.CONTAINER_IDS,b''),[])
    def test_crlf_jsonl(self): self.assertEqual(self.parsed(t.Op.CONTAINER_IDS,row(ID).replace(b'\n',b'\r\n')),[ID])
    def test_no_final_lf(self): self.assertEqual(self.parsed(t.Op.CONTAINER_IDS,row(ID).rstrip(b'\n')),[ID])
    def test_blank_line(self): self.blocked('BLANK_OR_INVALID_LINE',lambda:self.parsed(t.Op.CONTAINER_IDS,row(ID)+b'\n'))
    def test_lone_cr(self): self.blocked('BLANK_OR_INVALID_LINE',lambda:self.parsed(t.Op.CONTAINER_IDS,row(ID).rstrip(b'\n')+b'\r'))
    def test_malformed_json(self): self.blocked('MALFORMED_JSON',lambda:self.parsed(t.Op.CONTAINER_IDS,b'"incomplete'))
    def test_duplicate_key(self): self.blocked('DUPLICATE_JSON_KEY',lambda:self.parsed(t.Op.NETWORK_IDENTITIES,b'{"id":"x","id":"y","name":"bridge"}'))
    def test_nested_duplicate_key(self): self.blocked('DUPLICATE_JSON_KEY',lambda:self.parsed(t.Op.NETWORK_IDENTITIES,b'{"id":{"x":"a","x":"b"},"name":"bridge"}'))
    def test_nan(self): self.blocked('NUMBER_NOT_ALLOWED_IN_PROJECTION',lambda:self.parsed(t.Op.CONTAINER_IDS,b'NaN'))
    def test_integer(self): self.blocked('NUMBER_NOT_ALLOWED_IN_PROJECTION',lambda:self.parsed(t.Op.CONTAINER_IDS,b'1'))
    def test_float(self): self.blocked('NUMBER_NOT_ALLOWED_IN_PROJECTION',lambda:self.parsed(t.Op.CONTAINER_IDS,b'1.0'))
    def test_infinity(self): self.blocked('NUMBER_NOT_ALLOWED_IN_PROJECTION',lambda:self.parsed(t.Op.CONTAINER_IDS,b'Infinity'))
    def test_null(self): self.blocked('CONTAINER_ID_SHAPE',lambda:self.parsed(t.Op.CONTAINER_IDS,b'null'))
    def test_bool(self): self.blocked('CONTAINER_ID_SHAPE',lambda:self.parsed(t.Op.CONTAINER_IDS,b'true'))
    def test_array(self): self.blocked('CONTAINER_ID_SHAPE',lambda:self.parsed(t.Op.CONTAINER_IDS,row([ID])))
    def test_short_id(self): self.blocked('CONTAINER_ID_SHAPE',lambda:self.parsed(t.Op.CONTAINER_IDS,row(ID[:12])))
    def test_uppercase_id(self): self.blocked('CONTAINER_ID_SHAPE',lambda:self.parsed(t.Op.CONTAINER_IDS,row(ID.upper())))
    def test_missing_image_prefix(self): self.blocked('IMAGE_ID_SHAPE',lambda:self.parsed(t.Op.IMAGE_IDS,row(ID)))
    def test_bad_volume_name(self): self.blocked('VOLUME_NAME_SHAPE',lambda:self.parsed(t.Op.VOLUME_NAMES,row('/host/private')))
    def test_empty_name(self): self.blocked('VOLUME_NAME_SHAPE',lambda:self.parsed(t.Op.VOLUME_NAMES,row('')))
    def test_surrogate(self): self.blocked('VOLUME_NAME_SHAPE',lambda:self.parsed(t.Op.VOLUME_NAMES,b'"\\ud800"'))
    def test_unknown_id(self): self.blocked('CONTAINER_ID_SHAPE',lambda:self.parsed(t.Op.CONTAINER_IDS,row('UNKNOWN')))
    def test_duplicate_id(self): self.blocked('DUPLICATE_ROW',lambda:self.parsed(t.Op.CONTAINER_IDS,row(ID)*2))
    def test_duplicate_image(self): self.blocked('DUPLICATE_ROW',lambda:self.parsed(t.Op.IMAGE_IDS,row(IMAGE)*2))
    def test_duplicate_volume(self): self.blocked('DUPLICATE_ROW',lambda:self.parsed(t.Op.VOLUME_NAMES,row('fixture')*2))
    def test_duplicate_network_id(self): self.blocked('DUPLICATE_NETWORK_ID',lambda:self.parsed(t.Op.NETWORK_IDENTITIES,row({'id':ID,'name':'a'})+row({'id':ID,'name':'b'})))
    def test_duplicate_network_name(self): self.blocked('DUPLICATE_NETWORK_NAME',lambda:self.parsed(t.Op.NETWORK_IDENTITIES,row({'id':ID,'name':'a'})+row({'id':ID2,'name':'a'})))
    def test_network_missing_key(self): self.blocked('NETWORK_ROW_SHAPE',lambda:self.parsed(t.Op.NETWORK_IDENTITIES,row({'id':ID})))
    def test_network_extra_secret_key(self): self.blocked('NETWORK_ROW_SHAPE',lambda:self.parsed(t.Op.NETWORK_IDENTITIES,row({'id':ID,'name':'bridge','Env':'SYNTHETIC_SECRET'})))
    def test_invalid_utf8(self): self.blocked('INVALID_UTF8',lambda:self.parsed(t.Op.CONTAINER_IDS,b'\xff'))
    def test_bom_rejected(self): self.blocked('MALFORMED_JSON',lambda:self.parsed(t.Op.CONTAINER_IDS,b'\xef\xbb\xbf'+row(ID)))
    def test_max_bytes(self): self.blocked('OUTPUT_BYTE_LIMIT_OR_TYPE',lambda:self.parsed(t.Op.CONTAINER_IDS,b'x'*(t.MAX_BYTES+1)))
    def test_max_line(self): self.blocked('JSON_LINE_LIMIT',lambda:self.parsed(t.Op.CONTAINER_IDS,b'x'*(t.MAX_LINE+1)))
    def test_row_limit(self): self.blocked('ROW_LIMIT',lambda:self.parsed(t.Op.VOLUME_NAMES,row('a')*(t.MAX_ROWS+1)))
    def test_deep_json(self): self.blocked('JSON_DEPTH_LIMIT',lambda:self.parsed(t.Op.CONTAINER_IDS,b'['*1500+b'null'+b']'*1500))
    def test_nonzero_exit(self): self.blocked('TRANSPORT_EXIT_NONZERO_OR_MISSING',lambda:t.collect(fixture(t.Op.CONTAINER_IDS,exit_code=1),t.Op.CONTAINER_IDS))
    def test_missing_exit(self): self.blocked('TRANSPORT_EXIT_NONZERO_OR_MISSING',lambda:t.collect(fixture(t.Op.CONTAINER_IDS,exit_code=None),t.Op.CONTAINER_IDS))
    def test_bool_exit(self): self.blocked('EXIT_CODE_TYPE',lambda:t.collect(fixture(t.Op.CONTAINER_IDS,exit_code=False),t.Op.CONTAINER_IDS))
    def test_timeout(self): self.blocked('TRANSPORT_TIMEOUT',lambda:t.collect(fixture(t.Op.CONTAINER_IDS,timed_out=True,exit_code=None),t.Op.CONTAINER_IDS))
    def test_timeout_boundary(self): self.assertEqual(t.collect(fixture(t.Op.CONTAINER_IDS,elapsed_ms=t.TIMEOUT_MS),t.Op.CONTAINER_IDS),[ID])
    def test_timeout_overrun(self): self.blocked('TRANSPORT_TIMEOUT',lambda:t.collect(fixture(t.Op.CONTAINER_IDS,elapsed_ms=t.TIMEOUT_MS+1),t.Op.CONTAINER_IDS))
    def test_negative_elapsed(self): self.blocked('REPLY_TIMING_TYPE',lambda:t.collect(fixture(t.Op.CONTAINER_IDS,elapsed_ms=-1),t.Op.CONTAINER_IDS))
    def test_stderr(self): self.blocked('STDERR_REVIEW_REQUIRED',lambda:t.collect(fixture(t.Op.CONTAINER_IDS,stderr=b'warning'),t.Op.CONTAINER_IDS))
    def test_invalid_reply_bytes(self): self.blocked('REPLY_BYTE_TYPE',lambda:t.collect(fixture(t.Op.CONTAINER_IDS,'not bytes'),t.Op.CONTAINER_IDS))
    def test_no_retry_after_success(self):
        f=fixture(t.Op.CONTAINER_IDS);t.collect(f,t.Op.CONTAINER_IDS)
        self.blocked('RETRY_FORBIDDEN',lambda:t.collect(f,t.Op.CONTAINER_IDS));self.assertEqual(len(f.events),1)
    def test_no_retry_after_error(self):
        f=fixture(t.Op.CONTAINER_IDS,b'bad');self.blocked('MALFORMED_JSON',lambda:t.collect(f,t.Op.CONTAINER_IDS))
        self.blocked('RETRY_FORBIDDEN',lambda:t.collect(f,t.Op.CONTAINER_IDS));self.assertEqual(len(f.events),1)
    def test_evidence_redaction(self):
        f=fixture(t.Op.CONTAINER_IDS,b'"SYNTHETIC_SECRET"');self.blocked('CONTAINER_ID_SHAPE',lambda:t.collect(f,t.Op.CONTAINER_IDS))
        ev=f.events[0];self.assertEqual(ev['status'],'BLOCKED');self.assertEqual(len(ev['stdout_sha256']),64)
        self.assertNotIn('SYNTHETIC_SECRET',json.dumps(ev));self.assertNotIn('stdout',ev);self.assertNotIn('stderr',ev)
    def test_evidence_copy(self):
        f=fixture(t.Op.CONTAINER_IDS);t.collect(f,t.Op.CONTAINER_IDS);f.events[0]['status']='MUTATED';self.assertEqual(f.events[0]['status'],'PARSED_SYNTHETIC')
    def test_no_gate_promotion(self):
        s=t.scope();self.assertEqual(len(s['unverified_gates']),6);self.assertIs(s['baseline_approved'],False);self.assertIs(s['execution_authorized'],False);self.assertEqual(s['historical_semantics_resolved'],0);self.assertEqual(s['release'],'V1_NO_GO')


class DepthTests(unittest.TestCase):
    def blocked(self, code, fn):
        with self.assertRaises(t.Blocked) as e: fn()
        self.assertEqual(str(e.exception), code)
    def array(self, depth): return '['*depth + 'null' + ']'*depth
    def obj(self, depth): return '{"x":'*depth + 'null' + '}'*depth
    def test_depth_contract_fixed(self): self.assertEqual(t.MAX_JSON_DEPTH,16)
    def test_depth_zero(self): self.assertEqual(t.strict_json('"value"'),'value')
    def test_depth_15_array(self): self.assertEqual(t.strict_json(self.array(15)),json.loads(self.array(15)))
    def test_depth_16_array(self): self.assertEqual(t.strict_json(self.array(16)),json.loads(self.array(16)))
    def test_depth_17_array(self): self.blocked('JSON_DEPTH_LIMIT',lambda:t.strict_json(self.array(17)))
    def test_depth_16_object(self): self.assertEqual(t.strict_json(self.obj(16)),json.loads(self.obj(16)))
    def test_depth_17_object(self): self.blocked('JSON_DEPTH_LIMIT',lambda:t.strict_json(self.obj(17)))
    def test_mixed_depth_16(self):
        raw='[{"x":'*8+'null'+'}]'*8
        self.assertEqual(t.strict_json(raw),json.loads(raw))
    def test_mixed_depth_17(self): self.blocked('JSON_DEPTH_LIMIT',lambda:t.strict_json('[{"x":'*8+'[null]'+ '}]'*8))
    def test_brackets_in_string(self):
        value='[{'*100+'}]'*100; self.assertEqual(t.strict_json(json.dumps(value)),value)
    def test_escaped_quote_and_backslashes(self):
        for n in (1,2,3,4,15,16):
            value=chr(92)*n+'"'+'[{'*50
            self.assertEqual(t.strict_json(json.dumps(value)),value)
    def test_escaped_unicode_bracket(self): self.assertEqual(t.strict_json('"' + chr(92)+'u005b"'),'[')
    def test_mismatched_brackets(self): self.blocked('MALFORMED_JSON',lambda:t.strict_json('[}'))
    def test_unterminated_string(self): self.blocked('MALFORMED_JSON',lambda:t.strict_json('"abc'+chr(92)))
    def test_excess_depth_before_decoder(self):
        with mock.patch.object(t.json,'loads',side_effect=AssertionError('decoder must not run')) as loads:
            self.blocked('JSON_DEPTH_LIMIT',lambda:t.strict_json(self.array(17)))
            loads.assert_not_called()
    def test_depth_limit_at_projection_boundary(self):
        self.blocked('CONTAINER_ID_SHAPE',lambda:t.parse_projection(t.Op.CONTAINER_IDS,self.array(16).encode()))
    def test_depth_over_limit_in_jsonl_second_row(self):
        raw=row(ID)+self.array(17).encode()+b'\n'
        self.blocked('JSON_DEPTH_LIMIT',lambda:t.parse_projection(t.Op.CONTAINER_IDS,raw))
    def test_depth_failure_event_redacted_and_no_retry(self):
        op=t.Op.CONTAINER_IDS; raw=('['*17+'"SYNTHETIC_DEPTH_SECRET"'+']'*17).encode()
        f=fixture(op,raw);self.blocked('JSON_DEPTH_LIMIT',lambda:t.collect(f,op))
        self.assertEqual(f.events[0]['error'],'JSON_DEPTH_LIMIT');self.assertEqual(f.events[0]['status'],'BLOCKED')
        self.assertNotIn('SYNTHETIC_DEPTH_SECRET',json.dumps(f.events));self.blocked('RETRY_FORBIDDEN',lambda:t.collect(f,op))
