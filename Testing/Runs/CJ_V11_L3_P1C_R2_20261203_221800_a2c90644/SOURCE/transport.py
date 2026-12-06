"""CJ-DOCKER-L3-TRANSPORT 1.1-P1AB-R2. Pure synthetic-only transport.
No process, filesystem, network, Docker or database execution capability.
The argv tuples are proposed read-only descriptions, not live CLI acceptance.
"""
import hashlib
import json
import re
from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType

VERSION = '1.1-L3-P1AB-R2'
MAX_BYTES = 65536
MAX_ROWS = 256
MAX_LINE = 4096
MAX_JSON_DEPTH = 16  # root array/object counts as one; scalars count as zero
TIMEOUT_MS = 10000  # synthetic contract only, no real process or timer
GATES = ('SOURCE_FULL_CONFIG','DEPENDENCY_HELPER_FULL_CONFIG',
         'FAILED_HELPER_FULL_CONFIG','HISTORICAL_ATTRIBUTE_MAPPING',
         'NORMALIZED_PROJECTION_TRANSPORT','HELPER_CAPADD_TMPFS_CMD_ARGV_PROVENANCE')

class Blocked(ValueError):
    """Fixed non-secret error code only."""

class Op(Enum):
    CONTEXT_SHOW = 'CONTEXT_SHOW'
    CONTEXT_NAME = 'CONTEXT_NAME'
    CONTAINER_IDS = 'CONTAINER_IDS'
    IMAGE_IDS = 'IMAGE_IDS'
    VOLUME_NAMES = 'VOLUME_NAMES'
    NETWORK_IDENTITIES = 'NETWORK_IDENTITIES'

_CTX = ('docker','--context','desktop-linux')
PLANS = MappingProxyType({
    Op.CONTEXT_SHOW: ('docker','context','show'),
    Op.CONTEXT_NAME: ('docker','context','inspect','desktop-linux','--format','{{json .Name}}'),
    Op.CONTAINER_IDS: _CTX+('container','ls','--all','--no-trunc','--format','{{json .ID}}'),
    Op.IMAGE_IDS: _CTX+('image','ls','--all','--no-trunc','--format','{{json .ID}}'),
    Op.VOLUME_NAMES: _CTX+('volume','ls','--format','{{json .Name}}'),
    Op.NETWORK_IDENTITIES: _CTX+('network','ls','--no-trunc','--format','{"id":{{json .ID}},"name":{{json .Name}}}'),
})
HEX64 = re.compile(r'[0-9a-f]{64}\Z')
IMAGE = re.compile(r'sha256:[0-9a-f]{64}\Z')
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z')

def need(ok, code):
    if not ok: raise Blocked(code)

def plan(op):
    need(type(op) is Op, 'UNSUPPORTED_OPERATION')
    return PLANS[op]

def validate_argv(op, argv):
    need(type(argv) is tuple and all(type(v) is str for v in argv), 'ARGV_TYPE')
    need(argv == plan(op), 'ARGV_NOT_ALLOWLISTED')
    return argv

def _pairs(pairs):
    out = {}
    for key,value in pairs:
        need(key not in out,'DUPLICATE_JSON_KEY')
        out[key]=value
    return out

def _number(_):
    raise Blocked('NUMBER_NOT_ALLOWED_IN_PROJECTION')

def _check_json_depth(text):
    """Bound structural nesting before decoder invocation; strings are opaque.
    This scan does not replace json.loads syntax or projection validation.
    O(n) work, at most MAX_JSON_DEPTH stack entries, after line-size guard.
    """
    stack = []
    quoted = escaped = False
    for ch in text:
        if quoted:
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == '"':
                quoted = False
        elif ch == '"':
            quoted = True
        elif ch in '[{':
            need(len(stack) < MAX_JSON_DEPTH, 'JSON_DEPTH_LIMIT')
            stack.append(']' if ch == '[' else '}')
        elif ch in ']}':
            need(bool(stack) and stack[-1] == ch, 'MALFORMED_JSON')
            stack.pop()
    need(not quoted and not stack, 'MALFORMED_JSON')

def strict_json(text):
    need(type(text) is str and len(text)<=MAX_LINE,'JSON_LINE_LIMIT')
    _check_json_depth(text)
    try:
        return json.loads(text,object_pairs_hook=_pairs,parse_int=_number,
                          parse_float=_number,parse_constant=_number)
    except Blocked:
        raise
    except (ValueError,RecursionError,OverflowError):
        raise Blocked('MALFORMED_JSON') from None

def _decode(raw):
    need(type(raw) is bytes and len(raw)<=MAX_BYTES,'OUTPUT_BYTE_LIMIT_OR_TYPE')
    try: return raw.decode('utf-8','strict')
    except UnicodeError: raise Blocked('INVALID_UTF8') from None

def _name(value):
    return type(value) is str and NAME.fullmatch(value) is not None

def _rows(text):
    # Docker line projection candidate: accept LF and CRLF, optional terminal LF;
    # no blanks, no other newline delimiters, no silent stripping of content.
    if text=='': return []
    lines=text.split('\n')
    if lines[-1]=='': lines.pop()
    need(len(lines)<=MAX_ROWS,'ROW_LIMIT')
    out=[]
    for i,line in enumerate(lines):
        if line.endswith('\r') and (i<len(lines)-1 or text.endswith('\n')):
            line=line[:-1]
        need(bool(line) and bool(line.strip(' \t')) and '\r' not in line,'BLANK_OR_INVALID_LINE')
        out.append(strict_json(line))
    return out

def parse_projection(op, raw):
    plan(op)
    text=_decode(raw)
    if op is Op.CONTEXT_SHOW:
        need(text in ('desktop-linux','desktop-linux\n','desktop-linux\r\n'),'CONTEXT_MISMATCH')
        return 'desktop-linux'
    if op is Op.CONTEXT_NAME:
        value=strict_json(text)
        need(type(value) is str and value=='desktop-linux','CONTEXT_MISMATCH')
        return value
    rows=_rows(text)
    if op is Op.CONTAINER_IDS:
        need(all(type(v) is str and HEX64.fullmatch(v) for v in rows),'CONTAINER_ID_SHAPE')
    elif op is Op.IMAGE_IDS:
        need(all(type(v) is str and IMAGE.fullmatch(v) for v in rows),'IMAGE_ID_SHAPE')
    elif op is Op.VOLUME_NAMES:
        need(all(_name(v) for v in rows),'VOLUME_NAME_SHAPE')
    else:
        need(all(type(v) is dict and set(v)=={'id','name'} and
                 type(v['id']) is str and HEX64.fullmatch(v['id']) and _name(v['name'])
                 for v in rows),'NETWORK_ROW_SHAPE')
        # Uniqueness is checked without discarding duplicates.
        need(len({v['id'] for v in rows})==len(rows),'DUPLICATE_NETWORK_ID')
        need(len({v['name'] for v in rows})==len(rows),'DUPLICATE_NETWORK_NAME')
        return rows
    need(len(set(rows))==len(rows),'DUPLICATE_ROW')
    return rows

@dataclass(frozen=True)
class Reply:
    stdout: bytes = b''
    stderr: bytes = b''
    exit_code: int | None = 0
    timed_out: bool = False
    elapsed_ms: int = 0

class FakeTransport:
    """One request per Op. No callback, subprocess, shell, executable override or retry."""
    def __init__(self,replies):
        need(type(replies) is dict,'FIXTURE_TYPE')
        need(all(type(k) is Op and type(v) is Reply for k,v in replies.items()),'FIXTURE_ENTRY')
        self._replies=MappingProxyType(dict(replies))
        self._seen=set()
        self._events=[]

    @property
    def events(self):
        # Return independent copies; no raw stdout/stderr or parsed values.
        return tuple(dict(x,argv=tuple(x['argv'])) for x in self._events)

    def collect(self,op):
        argv=plan(op)
        validate_argv(op,argv)
        need(op not in self._seen,'RETRY_FORBIDDEN')
        self._seen.add(op)
        event={'operation':op.value,'argv':argv,'timeout_ms':TIMEOUT_MS,
               'scope':'SYNTHETIC_ONLY','status':'BLOCKED'}
        self._events.append(event)
        try:
            need(op in self._replies,'FIXTURE_MISSING')
            r=self._replies[op]
            need(type(r.stdout) is bytes and type(r.stderr) is bytes,'REPLY_BYTE_TYPE')
            # Evidence is bounded and never echoes bytes, even for rejected input.
            event.update(stdout_bytes=len(r.stdout),stderr_bytes=len(r.stderr))
            need(len(r.stdout)<=MAX_BYTES and len(r.stderr)<=MAX_BYTES,'OUTPUT_BYTE_LIMIT_OR_TYPE')
            event.update(stdout_sha256=hashlib.sha256(r.stdout).hexdigest(),
                         stderr_sha256=hashlib.sha256(r.stderr).hexdigest())
            need(type(r.timed_out) is bool and type(r.elapsed_ms) is int and r.elapsed_ms>=0,
                 'REPLY_TIMING_TYPE')
            need(r.exit_code is None or type(r.exit_code) is int,'EXIT_CODE_TYPE')
            event.update(exit_code=r.exit_code,timed_out=r.timed_out,elapsed_ms=r.elapsed_ms)
            need(not r.timed_out and r.elapsed_ms<=TIMEOUT_MS,'TRANSPORT_TIMEOUT')
            need(r.exit_code==0,'TRANSPORT_EXIT_NONZERO_OR_MISSING')
            need(r.stderr==b'','STDERR_REVIEW_REQUIRED')
            value=parse_projection(op,r.stdout)
            event['status']='PARSED_SYNTHETIC';event['row_count']=len(value) if type(value) is list else 1
            return value
        except Blocked as e:
            event['error']=str(e)
            raise


def collect(transport,op):
    need(type(transport) is FakeTransport,'LIVE_OR_CUSTOM_TRANSPORT_FORBIDDEN')
    return transport.collect(op)


def scope():
    return {'version':VERSION,'scope':'SYNTHETIC_TRANSPORT_AND_PARSER_ONLY',
            'unverified_gates':list(GATES),'historical_semantics_resolved':0,
            'live_capture':'NOT_EXECUTED','execution_authorized':False,
            'baseline_approved':False,'release':'V1_NO_GO',
            'full_resource_identity_comparison':'NOT_IMPLEMENTED_IN_AB',
            'endpoint_and_full_configuration':'NOT_IMPLEMENTED_IN_AB',
            'actual_cli_compatibility':'NOT_TESTED','max_json_depth':MAX_JSON_DEPTH}
