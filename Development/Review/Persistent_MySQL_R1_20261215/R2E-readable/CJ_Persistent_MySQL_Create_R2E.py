"""R2E OFFLINE ONLY. Dispatch, grant preparation and consumption blocked pending transport proof.
Windows Python 3.13 stdlib only. New synthetic DB bootstrap, not migration or persistence acceptance.
"""
import argparse
import base64
import io
import zipfile
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import shlex
import subprocess
import sys
import time
import uuid

ROOT = Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
PRIOR_MAIN = 'bba25393c68d2e105fe1032b90cda017c3719878'
BASE_MAIN = '1dcc7ec5ffce212ecf8c76a7b78def65addc493f'
DOC_HEAD = 'ba37d78d0a9ad533b5744d4fa0deefa50a3d2778'
DOC_TREE = '1fddfd623be5b22292eca61641184569ac08b36e'
DOC_BLOBS = {
    'TODOLIST.md':'aad92a3c4defc4433bb527060e51bd4d46fa056d',
    'docs/BASELINE_REGISTRY.json':'4b9236229344c9172848660233111dc9c8035a98',
    'docs/LESSONS_LEARNED.md':'83bc312fe30b1ea85543fb487fef755617254a9b',
    'docs/BTWN_V1_0_Daily_Handover_2026-12-14_EOD.md':'645a7e4a8c49f349988c2d5535e093949108fa4e',
    'RELEASE_EFFORT_ESTIMATE.md':'6a05a2c8a948237a34d4ab2b145fa8ef8b1bf671',
}
REGISTRY_VERSION = '2.27'
LESSONS_VERSION = '4.34'
# #7783036470 permits this one-operation semantic contract, never a permanent pin.
OLD_BRIDGE = 'a9e3e95eb99a59f0437ed638ea5c573458b4ff27c9185ff2ab3469cc7561bf2e'
BRIDGE_POLICY = 'CJ_LL015_ACTIVE_DAEMON_FREEZE_V1'
BRIDGE_CONFIG = 'a6f0d68a3e605d9f6843e4b7254a6b88a4c893e346c48d06394636e73b8546f0'
HISTORIC_CONFIG = 'e47725e243a1f0781bade4a0dbf01d089ee06ce54ecec09dbdb68aecc2322a01'
VALIDATOR = 'Testing/Scripts/CJ_Network_Validator_v1.0/network_validator.py'
VALIDATOR_SHA = '862eed1e1981ed9e197695638a9cfe3b643b41545014aa0d7f2d5ef3af0b965a'
ENGINE = '7ff31960-75c4-492a-9f93-a6e61dcdf2c4'
ENDPOINT = 'npipe:////./pipe/dockerDesktopLinuxEngine'
EPOCH = '52b923c1cd9d'
PREFIX = 'btwn-r1-' + EPOCH
DB, VOL, NET = (PREFIX + s for s in ('-db', '-db-data', '-db-net'))
SCHEMA = 'cj_r1_' + EPOCH
LABEL = 'com.couplejudge.epoch=' + EPOCH
SECRET_TARGET = '/run/secrets/mysql-root-password'
PRIOR = 'Testing/Runs/CJ_Docker_Preflight_f18583ace8b444c7911673a38a00c9e8/report.json'
PRIOR_HASH = 'b603bfbed791c8a5bbfdf973895a6a7b2fb217b542e12aa300293f3e8fe451fd'
MIN_BYTES = 10 * 1024**3  # proposed minimum on each relevant filesystem; not a historical pin
REPO = 'ccczzzh/CoupleJudge'
OWNER_ID = 28344912
CANDIDATE_PARENT = '22dbee1e5c4824a2630f39b7d7e9377d79d0a875'
REVIEW_FLOOR = 7800375409
ARCHIVE_PATH = 'Development/Review/Persistent_MySQL_R1_20261215/CJ_Persistent_MySQL_Create_R2E_Review.zip'
RUNNER_NAME = 'CJ_Persistent_MySQL_Create_R2E.py'
UPSTREAM_SHA = 'deb978cfaf04f14f3afce6a6cf835f8a5c611fd90108c796e11d9d080a29d2ca'
MEMORY = 2 * 1024**3
NANO_CPUS = 2 * 10**9

SQL = ("SELECT VERSION(),DATABASE(),@@GLOBAL.transaction_isolation,@@SESSION.transaction_isolation,"
       "@@GLOBAL.sql_mode,@@GLOBAL.foreign_key_checks,@@SESSION.foreign_key_checks,"
       "@@GLOBAL.character_set_server,@@GLOBAL.collation_server,"
       "(SELECT DEFAULT_CHARACTER_SET_NAME FROM information_schema.SCHEMATA WHERE SCHEMA_NAME=DATABASE()),"
       "(SELECT DEFAULT_COLLATION_NAME FROM information_schema.SCHEMATA WHERE SCHEMA_NAME=DATABASE()),"
       "(SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE()),"
       "(SELECT COUNT(*) FROM mysql.user WHERE User='root' AND Host<>'localhost');")
ACL = r'''$ErrorActionPreference='Stop'; $p=$env:CJ_R1_ACL_PATH
$me=[Security.Principal.WindowsIdentity]::GetCurrent().User
$system=[Security.Principal.SecurityIdentifier]::new('S-1-5-18')
if($env:CJ_R1_ACL_MODE -eq 'set'){
 $a=[Security.AccessControl.DirectorySecurity]::new()
 $a.SetOwner($me); $a.SetAccessRuleProtection($true,$false)
 foreach($sid in @($me,$system)){
  $rule=[Security.AccessControl.FileSystemAccessRule]::new($sid,'FullControl','ContainerInherit,ObjectInherit','None','Allow')
  $a.AddAccessRule($rule)
 }; Set-Acl -LiteralPath $p -AclObject $a
}
$a=Get-Acl -LiteralPath $p
if($a.GetOwner([Security.Principal.SecurityIdentifier]).Value -ne $me.Value){throw 'ACL owner mismatch'}
if($env:CJ_R1_ACL_MODE -eq 'set' -and -not $a.AreAccessRulesProtected){throw 'ACL inheritance not blocked'}
$seen=@(); foreach($r in $a.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])){
 if($r.IdentityReference.Value -notin @($me.Value,$system.Value) -or $r.AccessControlType -ne 'Allow'){throw 'Unexpected ACL'}
 if(($r.FileSystemRights -band [Security.AccessControl.FileSystemRights]::FullControl) -ne [Security.AccessControl.FileSystemRights]::FullControl){throw 'ACL rights mismatch'}
 $seen+=$r.IdentityReference.Value
}; if($me.Value -notin $seen -or $system.Value -notin $seen){throw 'ACL principal missing'}
'''
# Read metadata through the actual dockerd process root, not a guessed WSL mount.
DF = 'set -eu; set -- $(pidof dockerd); [ "$#" -eq 1 ]; p=/proc/$1/root/var/lib/docker; test -d "$p"; df -Pk "$p"'
# Passive process/socket identity plus native local CLI. No Desktop proxy cache for protected reads.
# The standard daemon Unix socket must be a listener owned by the actual dockerd PID.
# Never install a CLI, start a distro/engine, change a setting, or fall back to cached metadata.
LIVE_SH = r"""set -eu
probe() {
 set -- $(pidof dockerd)
 [ "$#" -eq 1 ] || exit 81
 pid=$1
 [ "$(cat /proc/$pid/comm)" = dockerd ] || exit 81
 statline=$(cat /proc/$pid/stat)
 rest=${statline##*) }
 set -f
 set -- $rest
 set +f
 [ "$#" -ge 20 ] || exit 81
 case "$1" in R|S|I) ;; *) exit 81 ;; esac
 start=${20}
 boot=$(cat /proc/sys/kernel/random/boot_id)
 # Select one unambiguous local docker.sock stream listener owned by this dockerd, not a proxy.
 rows=$(awk '$4=="00010000" && $5=="0001" && $6=="01" && NF==8 && $8 ~ /^\/(var\/)?run\/([A-Za-z0-9_.-]+\/)*docker\.sock$/ {print $7 "|" $8}' /proc/$pid/net/unix)
 links=$(LC_ALL=C ls -l /proc/$pid/fd)
 count=0; inode=''; sockpath=''
 while IFS='|' read -r ident candidate; do
  [ -n "$ident" ] || continue
  case "$ident" in *[!0-9]*) exit 82 ;; esac
  case "$candidate" in */../*|*/./*) exit 82 ;; esac
  if printf '%s\n' "$links" | awk -v target="socket:[$ident]" '$NF==target && $(NF-1)=="->" {found=1} END{exit !found}'; then
   count=$((count+1)); inode=$ident; sockpath=$candidate
  fi
 done <<EOF
$rows
EOF
 [ "$count" -eq 1 ] || exit 82
 # Ambiguous duplicate literal listeners are not a usable endpoint.
 [ "$(printf '%s\n' "$rows" | awk -F'|' -v p="$sockpath" '$2==p {n++} END{print n+0}')" -eq 1 ] || exit 82
 sock=/proc/$pid/root$sockpath
 [ -S "$sock" ] || exit 82
 token="$boot|$pid|$start|$inode"
}
probe
before=$token
cli=''
for candidate in /mnt/wsl/docker-desktop/cli-tools/usr/bin/docker /usr/bin/docker /usr/local/bin/docker; do
 if [ -x "$candidate" ] && [ "$(od -An -tx1 -N4 "$candidate" | tr -d ' \n')" = 7f454c46 ]; then cli=$candidate; break; fi
done
[ -n "$cli" ] || exit 83
unset DOCKER_HOST DOCKER_CONTEXT DOCKER_CONFIG DOCKER_TLS_VERIFY DOCKER_CERT_PATH DOCKER_API_VERSION
printf 'CJ_LIVE=%s\n' "$before"
"$cli" --host "unix://$sock" "$@"
probe
[ "$token" = "$before" ] || exit 84
printf '\nCJ_LIVE=%s\n' "$token"
"""
LIVE_INFO = '{{.ID}}|{{.OSType}}|{{.Architecture}}|{{.DockerRootDir}}|{{.SystemTime}}'
# Local root socket, no password in CLI args, Docker config, or output. Option file is temporary tmpfs.
CLIENT = r'''set -eu
pid1=$(cat /proc/1/comm)
case "$pid1" in
 bash)
   argv=$(tr '\000' '\n' < /proc/1/cmdline)
   printf '%s\n' "$argv" | awk 'NR==1 && $0=="bash"{a=1}
     NR==2 && /^\/tmp\/cj-mysql-entry\.[[:alnum:]]+\/docker-entrypoint\.sh$/{b=1}
     NR==3 && $0=="mysqld"{c=1} END{exit !(a && b && c)}' || exit 75
   printf '%s\n' CJ_BOOTSTRAP_PENDING; exit 0 ;;
 mysqld) ;;
 *) exit 75 ;;
esac
umask 077
f=$(mktemp /dev/shm/cj-root.XXXXXXXX)
trap 'rm -f -- "$f"' EXIT
printf '[client]\nuser=root\npassword=%s\n' "$(cat /run/secrets/mysql-root-password)" > "$f"
mysql --defaults-extra-file="$f" --protocol=socket --batch --skip-column-names --database="$1" --execute="$2"
'''

# docker-library/mysql@7cf11d5360282effadb347353d5f82339506b106, exact SHA256 above.
# Preserve upstream bootstrap; adapt only file_env and final exec in a root-owned temporary copy.
# On root pass retain FILE reference for gosu; on mysql pass keep password shell-local.
ENTRY_PATCH = r'''$0 == "\tlocal val=\"$def\"" {
 print "\tif [ \"$var\" = MYSQL_ROOT_PASSWORD ] && [ \"$(id -u)\" = 0 ]; then return; fi"
 c++
}
$0 == "\texport \"$var\"=\"$val\"" {
 print "\tif [ \"$var\" = MYSQL_ROOT_PASSWORD ]; then"
 print "\t\tprintf -v \"$var\" \"%s\" \"$val\""
 print "\t\texport -n \"$var\""
 print "\telse"
 print "\t\texport \"$var\"=\"$val\""
 print "\tfi"
 a++; next
}
$0 == "\texec \"$@\"" {
 print "\tunset MYSQL_ROOT_PASSWORD MYSQL_PASSWORD MYSQL_PWD"
 b++
}
{ print }
END { if (a != 1 || b != 1 || c != 1) exit 78 }
'''
ENTRYPOINT = r'''set -eu
[ "$(id -u)" = 0 ]
original=$(command -v docker-entrypoint.sh)
[ "$original" = /usr/local/bin/docker-entrypoint.sh ]
[ -f "$original" ] && [ ! -L "$original" ]
actual=$(sha256sum "$original"); [ "${actual%% *}" = "''' + UPSTREAM_SHA + r'''" ]
d=$(mktemp -d /tmp/cj-mysql-entry.XXXXXXXX)
chmod 0755 "$d"
p="$d/docker-entrypoint.sh"
awk ''' + shlex.quote(ENTRY_PATCH) + r''' "$original" > "$p"
chmod 0555 "$p"
bash -n "$p"
exec bash "$p" "$@"
'''
# Never print /proc values; unreadable environment is a HOLD, not absence.
ENV_PROBE = r'''set -eu
[ "$(cat /proc/1/comm)" = mysqld ]
[ -r /proc/1/environ ]
if LC_ALL=C grep -zq -E '^(MYSQL_ROOT_PASSWORD|MYSQL_PASSWORD|MYSQL_PWD)=' /proc/1/environ; then
 exit 77
else
 rc=$?; [ "$rc" -eq 1 ] || exit 76
fi
printf '%s\n' CREDENTIAL_ENV_KEYS_ABSENT
'''
MYSQL_ARGS = ('mysqld','--character-set-server=utf8mb4','--collation-server=utf8mb4_0900_bin','--transaction-isolation=READ-COMMITTED')

class Hold(RuntimeError): pass

def need(condition, message):
    if not condition: raise Hold(message)

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def decode(raw):
    if raw.startswith((b'\xff\xfe', b'\xfe\xff')): return raw.decode('utf-16').strip('\x00\r\n ')
    if b'\x00' in raw: return raw.decode('utf-16-le').strip('\x00\r\n ')
    return raw.decode('utf-8-sig', errors='strict').strip()

def check_path(path):
    for p in (path, *path.parents):
        if p.exists() or p.is_symlink():
            st = p.lstat()
            need(not p.is_symlink() and not (getattr(st, 'st_file_attributes', 0) & 0x400), 'Unexpected reparse point')

def check_prior(raw):
    need(raw['status']=='INVENTORY_COLLECTED_NOT_RUNTIME_ACCEPTANCE' and raw['expected_main']==PRIOR_MAIN, 'Prior report identity')
    need(raw['endpoint']==ENDPOINT and not raw['historical_missing'] and not raw['new_container_ids'], 'Prior inventory incomplete')
    cs=raw['containers']; need(len(cs)==20 and len({x['id'] for x in cs})==20, 'Prior container count')
    need(all(x['state']=='exited' and x['restart_policy']=='no' and str(x['restart_count'])=='0' for x in cs), 'Prior state unsafe')
    return {x['id']: (x['state'],x['started_at'],x['restart_policy'],str(x['restart_count'])) for x in cs}

def check_inventory(actual, prior, expected_new=None):
    wanted=set(prior) | ({expected_new} if expected_new else set())
    need(set(actual)==wanted, 'Unexpected container inventory delta')
    need(all(actual[k]==v for k,v in prior.items()), 'Historical container state changed')

def check_mounts(c, secret_path, pin, network_id):
    h=c['HostConfig']; config=c['Config']; mounts=c['Mounts']; ns=c['NetworkSettings']['Networks']
    need(c['Name']=='/'+DB and c['Image']==pin and config['Labels'].get('com.couplejudge.epoch')==EPOCH, 'New container identity')
    need(h.get('Memory')==MEMORY and h.get('NanoCpus')==NANO_CPUS, 'Resource limit mismatch')
    need(config.get('Entrypoint')==['/bin/bash'] and config.get('Cmd')==['-c',ENTRYPOINT,'cj-entry',*MYSQL_ARGS], 'Credential-safe entrypoint mismatch')
    need(h['RestartPolicy']['Name']=='no' and not h['AutoRemove'] and not h['Privileged'], 'Unsafe lifecycle/privilege')
    need(not h.get('PortBindings') and not h.get('PublishAllPorts') and not h.get('Tmpfs') and not h.get('Devices'), 'Unexpected ports/tmpfs/devices')
    need(h['NetworkMode']==NET and set(ns)=={NET}, 'Network mismatch')
    if c['State']['Status']=='created':
        need(ns[NET]['NetworkID'] in ('',network_id) and not ns[NET].get('EndpointID'), 'Unexpected prestart attachment')
    else:
        need(ns[NET]['NetworkID']==network_id, 'Runtime network ID mismatch')
    need(not h.get('CapAdd') and bool({'no-new-privileges','no-new-privileges=true'} & set(h.get('SecurityOpt') or [])), 'Security options mismatch')
    need(len(mounts)==2, 'Unexpected mounts')
    m={x['Destination']:x for x in mounts}; need(set(m)=={'/var/lib/mysql',SECRET_TARGET}, 'Mount destinations')
    d=m['/var/lib/mysql']; s=m[SECRET_TARGET]
    need(d['Type']=='volume' and d['Name']==VOL and d['RW'] and d['Driver']=='local', 'Named volume mismatch')
    win=str(secret_path).replace('\\','/').lower(); linux=win[0]+win[2:]
    accepted={win,'/run/desktop/mnt/host/'+linux,'/host_mnt/'+linux,'/mnt/host/'+linux}
    need(s['Type']=='bind' and not s['RW'] and s['Source'].replace('\\','/').lower() in accepted, 'Secret bind source mismatch')
    env={v.split('=',1)[0]:v.split('=',1)[1] for v in config['Env'] if '=' in v}
    need(env.get('MYSQL_ROOT_PASSWORD_FILE')==SECRET_TARGET and env.get('MYSQL_DATABASE')==SCHEMA and env.get('MYSQL_ROOT_HOST')=='localhost', 'Init config mismatch')
    need(not any(k in env for k in ('MYSQL_ROOT_PASSWORD','MYSQL_PASSWORD','MYSQL_PWD','MYSQL_ALLOW_EMPTY_PASSWORD','MYSQL_RANDOM_ROOT_PASSWORD','MYSQL_USER')), 'Unexpected credential environment')

def check_sql(out):
    f=out.split('\t'); need(len(f)==13, 'Unexpected SQL projection')
    need(f[0]=='8.0.46' and f[1]==SCHEMA, 'MySQL version/schema')
    need(f[2:4]==['READ-COMMITTED']*2, 'Isolation mismatch')
    need(bool({'STRICT_TRANS_TABLES','STRICT_ALL_TABLES'} & set(f[4].split(','))), 'SQL strict mode absent')
    need(f[5:]==['1','1','utf8mb4','utf8mb4_0900_bin','utf8mb4','utf8mb4_0900_bin','0','0'], 'FK/charset/empty schema/root scope mismatch')
    return {'version':f[0],'schema':f[1],'isolation':f[2],'strict_mode':True,'foreign_keys':True,'charset':f[7],'collation':f[8],'table_count':0,'remote_root_count':0}

def df_available(out):
    rows=out.splitlines(); need(len(rows)==2,'Unexpected filesystem projection')
    cols=rows[1].split(); need(len(cols)>=6 and cols[3].isdigit(),'Invalid filesystem availability')
    return int(cols[3])*1024

def digest_bytes(raw): return hashlib.sha256(raw).hexdigest()

def require_bound_transport():
    # No available R2D route proves same-generation dispatch. No runtime override.
    raise Hold('R2E OFFLINE ONLY: daemon binding and no-wake proof missing')

def activity_window(expiry, issued, now, monotonic):
    # The verified, single-use operation scope covers already-active access only.
    need(issued<=now<expiry<=issued+1800,'Invalid activity window')
    limit=monotonic+expiry-now
    def clock(reserve=0):
        wall=time.time()
        need(reserve>=0 and issued<=wall and wall+reserve<expiry and
             time.monotonic()+reserve<limit,'Activity window closed or insufficient')
    return clock

def readiness(code, out):
    need(type(code) is int and code==0,'Readiness command failed; no retry')
    if out=='CJ_BOOTSTRAP_PENDING':
        return None
    return check_sql(out)

def pins(commit, archive_sha, source_sha, image, main):
    return ' '.join((commit,archive_sha,source_sha,main,ENGINE,image,EPOCH,DB,VOL,NET,SCHEMA,
                     'ACTIVITY=ALREADY_ACTIVE_ONLY_NO_WAKE_UNTIL_GRANT_EXPIRY','PR124_HEAD='+DOC_HEAD,'BRIDGE_POLICY='+BRIDGE_POLICY,'CONFIG='+BRIDGE_CONFIG,
                     'CPU=2','MEMORY='+str(MEMORY),'MIN_BYTES='+str(MIN_BYTES),
                     'REGISTRY_BLOB='+DOC_BLOBS['docs/BASELINE_REGISTRY.json'],
                     'LL_BLOB='+DOC_BLOBS['docs/LESSONS_LEARNED.md']))

def comment(api, number):
    need(type(number) is int and number>REVIEW_FLOOR,'Invalid comment ID')
    row=api('issues/comments/'+str(number))
    need(row['id']==number and row['created_at']==row['updated_at'] and
         row['issue_url']==f'https://api.github.com/repos/{REPO}/issues/111' and
         type(row['user']['id']) is int and row['user']['id']>0,'Comment identity or edit mismatch')
    return row

def timestamp(text):
    return dt.datetime.strptime(text,'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=dt.timezone.utc).timestamp()

def review_prefix(api, review_id, fixed_pins):
    review=comment(api,review_id)
    need(review['author_association'] in ('OWNER','MEMBER','COLLABORATOR') and
         review['body'].splitlines()[0]=='PASS_SCOPED CJ_PERSISTENT_MYSQL_R2E '+fixed_pins,'Exact independent review required')
    ref=f"{review_id}:{review['user']['id']}:{digest_bytes(review['body'].encode('utf-8'))}"
    attestation='INDEPENDENT_SESSION_CONFIRMED'
    if review['user']['id']==OWNER_ID: attestation+=' SAME_ACCOUNT_REVIEW_NO_DEVELOPMENT_ATTESTED'
    prefix=f'AUTHORIZE_CJ_PERSISTENT_MYSQL_R2E {fixed_pins} REVIEW={ref} {attestation} OPERATOR={OWNER_ID} CREATE_NETWORK_VOLUME_CONTAINER_START_BOOTSTRAP_READONLY ONCE EXPIRES='
    return review,ref,prefix

def authorize(api, review_id, grant_id, fixed_pins, now):
    need(grant_id>review_id>REVIEW_FLOOR,'Review/grant chronology')
    review,ref,prefix=review_prefix(api,review_id,fixed_pins)
    grant=comment(api,grant_id)
    need(grant['author_association']=='OWNER' and grant['user']['id']==OWNER_ID and grant['user']['login']=='ccczzzh', 'Not Owner grant')
    need(timestamp(review['created_at'])<timestamp(grant['created_at']),'Grant must follow review')
    match=re.fullmatch(re.escape(prefix)+r'([0-9]{10})',grant['body'])
    need(match is not None,'Exact scoped Owner grant required')
    expires=int(match[1]); issued=timestamp(grant['created_at'])
    need(issued<=now<expires<=issued+1800,'Grant expired or invalid time window')
    return expires,ref,digest_bytes(grant['body'].encode('utf-8')),issued

def verify_transition(api, git, main):
    # CJ-LL-101: bind the actual merged PR, ordered parents, tree and exact local document blobs.
    p=api('pulls/124'); c=api('git/commits/'+main)
    need(p['number']==124 and p['merged'] is True and p['merge_commit_sha']==main and
         p['head']['sha']==DOC_HEAD and p['base']['ref']=='main','PR124 transition mismatch')
    need(c['sha']==main and c['tree']['sha']==DOC_TREE and
         [x['sha'] for x in c['parents']]==[BASE_MAIN,DOC_HEAD],'Main transition graph mismatch')
    need(git('rev-parse',main+'^{tree}')==DOC_TREE,'Local Main tree mismatch')
    for path,blob in DOC_BLOBS.items():
        need(git('rev-parse',main+':'+path)==blob,'Local document blob mismatch: '+path)
    headers=[line for line in git('show',main+':docs/LESSONS_LEARNED.md').splitlines()
             if line.startswith('**Version:**')]
    need(headers==['**Version:** '+LESSONS_VERSION],'Lessons scope mismatch')

def prompt_grant(api, review_id, fixed_pins):
    require_bound_transport()
    # Uses Runner.api's byte-captured stdout and UTF-8 decode, never PowerShell text capture.
    _,_,prefix=review_prefix(api,review_id,fixed_pins)
    expiry=int(time.time())+1500
    print('OWNER AUTHORIZATION REQUIRED - confirm independent session and exact one-time scope.',flush=True)
    print('Post this exact single line at https://github.com/ccczzzh/CoupleJudge/pull/111',flush=True)
    print(prefix+str(expiry),flush=True)
    print('Before entering the grant ID, the engine must already be active. If asleep, obtain separate Owner wake permission and complete the wake outside this runner; no automatic wake.',flush=True)
    try: value=input('New Owner comment numeric ID (blank cancels): ').strip()
    except EOFError: raise Hold('Owner authorization not provided') from None
    need(bool(re.fullmatch('[1-9][0-9]{0,18}',value)),'Owner authorization not provided or invalid ID')
    return int(value)

def verify_candidate(api, commit, archive_sha, source_sha):
    c=api('git/commits/'+commit)
    need(c['sha']==commit and [x['sha'] for x in c['parents']]==[CANDIDATE_PARENT],'Candidate parent mismatch')
    row=api('contents/'+ARCHIVE_PATH+'?ref='+commit)
    need(row['type']=='file' and row['encoding']=='base64' and row['size']<=1024*1024,'Candidate ZIP metadata')
    raw=base64.b64decode(''.join(row['content'].split()),validate=True)
    need(len(raw)==row['size'] and digest_bytes(raw)==archive_sha,'Candidate ZIP mismatch')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.namelist().count(RUNNER_NAME)==1 and z.getinfo(RUNNER_NAME).file_size<=128*1024,'Candidate runner membership')
        need(digest_bytes(z.read(RUNNER_NAME))==source_sha,'Remote source mismatch')

def consume_once(path, record):
    require_bound_transport()
    check_path(path)
    try:
        path.mkdir(exist_ok=False)
    except FileExistsError:
        raise Hold('Epoch already consumed; preserve, no retry') from None
    with (path/'consumed.json').open('x',encoding='utf-8') as f:
        json.dump(record,f,indent=2); f.flush(); os.fsync(f.fileno())

def live_payload(out, previous=None):
    rows=out.splitlines()
    need(len(rows)>=2 and rows[0]==rows[-1] and rows[0].startswith('CJ_LIVE='), 'Unproved live daemon response')
    token=rows[0][8:]
    need(bool(re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\|[1-9][0-9]*\|[0-9]+\|[1-9][0-9]*',token)), 'Invalid daemon generation')
    need(previous is None or token==previous,'Daemon slept or generation changed; no rebind')
    need(not any(x.startswith('CJ_LIVE=') for x in rows[1:-1]), 'Ambiguous daemon response')
    return token,'\n'.join(rows[1:-1]).strip()


def info_ns(out):
    fields=out.split('|')
    need(len(fields)==5 and fields[:4]==[ENGINE,'linux','x86_64','/var/lib/docker'],'Docker engine mismatch')
    m=re.fullmatch(r'(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.(\d{1,9}))?(Z|[+-]\d\d:\d\d)',fields[4])
    need(m is not None,'Daemon SystemTime unavailable')
    try: seconds=int(dt.datetime.fromisoformat(m[1]+m[3]).timestamp())
    except ValueError: raise Hold('Invalid daemon SystemTime') from None
    return seconds*10**9+int((m[2] or '').ljust(9,'0'))


def readonly_args(args):
    return bool(args) and (args[0] in ('info','ps','inspect') or args[:2] in (
        ('network','ls'),('network','inspect'),('volume','ls'),('volume','inspect'),('image','ls'),('image','inspect')))


class Runner:
    def __init__(self, report):
        self.r=report; self.generation=None; self.last_stamp=None; self.dispatch_clock=None
    def call(self, exe, *args, timeout=30, env=None):
        if exe in ('wsl.exe','docker.exe'):
            require_bound_transport()
            need(self.dispatch_clock is not None,'Activity window missing')
            self.dispatch_clock(timeout)
        path=shutil.which(exe); need(path is not None, 'Required executable missing: '+exe)
        record={'exe':exe,'args':list(args),'path':path}; self.r['commands'].append(record)
        try:
            p=subprocess.run([path,*args],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,env=env,check=False)
        except subprocess.TimeoutExpired:
            record['status']='TIMEOUT'; raise Hold('Command timeout: '+exe) from None
        record.update(exit_code=p.returncode,stderr_present=bool(p.stderr.strip()))
        # Raw outputs deliberately not persisted: may contain sensitive container diagnostics.
        if p.returncode: raise Hold('Command failed: '+exe+' '+args[0]+' exit '+str(p.returncode))
        if exe=='docker.exe' and p.stderr.strip():
            raise Hold('Unexpected Docker diagnostics; preserve, no retry')
        return 0, decode(p.stdout)
    def api(self,path): return json.loads(self.call('gh.exe','api','--hostname','github.com','--method','GET',f'repos/{REPO}/'+path)[1])
    def git(self,*args): return self.call('git.exe','--no-optional-locks','-C',str(ROOT),*args)[1]
    def live_read(self,*args,timeout=30):
        require_bound_transport()
        need(readonly_args(args),'Direct daemon transport is read-only')
        need('docker-desktop' in self.call('wsl.exe','--list','--running','--quiet')[1].splitlines(),'Docker distro not running; separate wake permission required')
        # Fixed script + shell-quoted arguments; do not route through a Desktop proxy or remote context.
        script='set -- '+shlex.join(args)+'\n'+LIVE_SH
        # probe() uses local positional parameters; the outer argv is preserved for the native CLI.
        _,out=self.call('wsl.exe','-d','docker-desktop','--user','root','--exec','sh','-c',script,timeout=timeout)
        token,payload=live_payload(out,self.generation)
        if self.generation is None: self.generation=token
        self.r['daemon_generation_sha256']=digest_bytes(token.encode())
        return payload
    def direct_info(self):
        a=time.time_ns(); stamp=info_ns(self.live_read('info','--format',LIVE_INFO)); b=time.time_ns()
        need(a<=b and b-a<=30*10**9 and a-2*10**9<=stamp<=b+2*10**9,'Daemon clock freshness not established')
        need(self.last_stamp is None or stamp>self.last_stamp,'Daemon SystemTime did not advance')
        self.last_stamp=stamp
        return stamp
    def freshness(self,phase):
        require_bound_transport()
        # Direct daemon timestamps bracket the exact Windows endpoint response. A cached info response
        # from before wake cannot pass. ALL protected inventories/inspect use the direct socket too.
        a=self.direct_info()
        proxy=info_ns(self.call('docker.exe','--context','desktop-linux','info','--format',LIVE_INFO,timeout=15)[1])
        b=self.direct_info()
        need(a<proxy<b,'Desktop proxy cache transition or freshness unproved')
        self.r.setdefault('freshness',[]).append({'phase':phase,'before_ns':a,'proxy_ns':proxy,'after_ns':b,'generation_sha256':self.r['daemon_generation_sha256']})
    def proxy_mutation(self,*args,**kw):
        require_bound_transport()
        need(self.r.get('grant_consumed') is True and 'frozen' in self.r and self.dispatch_clock is not None,'Mutation before authorized freeze/consumption')
        need(bool(args) and (args[:2] in (('network','create'),('volume','create')) or args[0] in ('create','start','exec')),'Unexpected Docker mutation')
        self.freshness('dispatch-'+args[0]); self.dispatch_clock(15 if args[0]=='exec' else (240 if args[0]=='start' else 60))
        # Preserve reviewed Windows mutation transport. Caller records returned owned IDs before post-check.
        self.r['dispatch_outcome']='UNKNOWN_NO_RETRY'
        result=self.call('docker.exe','--context','desktop-linux',*args,**kw)
        self.r['dispatch_outcome']='RESPONSE_RECEIVED_UNVERIFIED'
        return result
    def docker(self,*args,**kw):
        if readonly_args(args): return self.live_read(*args,**kw)
        return self.proxy_mutation(*args,**kw)[1]
    def inventory(self):
        ids=self.docker('ps','-aq','--no-trunc').splitlines()
        need(len(ids)==len(set(ids)) and all(re.fullmatch('[a-f0-9]{64}',x) for x in ids),'Invalid ID inventory')
        # Only known historical IDs: no inspection of unrelated/new resources unless this run created them.
        return set(ids)
    def historic(self, prior, expected_new=None):
        ids=self.inventory(); need(ids==set(prior)|({expected_new} if expected_new else set()),'Container set changed')
        fmt='{{.Id}}|{{.State.Status}}|{{.State.StartedAt}}|{{.HostConfig.RestartPolicy.Name}}|{{.RestartCount}}'
        lines=self.docker('inspect','--type','container','--format',fmt,*sorted(prior)).splitlines()
        actual={}
        for l in lines:
            x=l.split('|'); need(len(x)==5 and x[0] not in actual,'Invalid historic projection'); actual[x[0]]=tuple(x[1:])
        check_inventory({**actual, **({expected_new: None} if expected_new else {})},prior,expected_new)
    def historic_config(self,prior):
        # Read only non-secret fields; compare digest of scoped projection, never print raw mounts/paths.
        fmt='{{.Id}}|{{.Image}}|{{json .Mounts}}|{{json .NetworkSettings.Networks}}|{{.HostConfig.NetworkMode}}'
        rows=self.docker('inspect','--type','container','--format',fmt,*sorted(prior)).splitlines()
        need(len(rows)==len(prior) and {x.split('|',1)[0] for x in rows}==set(prior),'Historical configuration projection invalid')
        return digest_bytes('\n'.join(sorted(rows)).encode('utf-8'))
    def lists(self):
        images=set(self.docker('image','ls','-aq','--no-trunc').splitlines())
        volumes=self.docker('volume','ls','-q').splitlines()
        rows=self.docker('network','ls','--no-trunc','--format','{{.ID}}|{{.Name}}').splitlines()
        need(len(volumes)==len(set(volumes)), 'Duplicate volume row')
        need(len(rows)==len({x.split('|')[0] for x in rows}), 'Duplicate network ID')
        return set(volumes),set(rows),images
    def acl(self,path,mode):
        env=dict(os.environ,CJ_R1_ACL_PATH=str(path),CJ_R1_ACL_MODE=mode)
        self.call('pwsh.exe','-NoProfile','-NonInteractive','-Command',ACL,env=env)

def validator():
    path=ROOT/VALIDATOR
    check_path(path)
    source=path.read_bytes()
    need(digest_bytes(source)==VALIDATOR_SHA, 'Network validator hash mismatch')
    ns={'__name__':'cj_net_validator','__file__':str(path)}
    exec(compile(source,str(path),'exec'),ns)
    need((ns['VERSION'],ns['METHOD'])==('1.0','CJ-NET-CANON-1'), 'Network method mismatch')
    return ns

def expected_resources(raw, actual):
    # The only learnable identity is the one default bridge; every other pair remains SHA-pinned.
    old=OLD_BRIDGE+'|bridge'
    pairs=frozenset(raw['networks'])
    def valid(rows):
        return all(re.fullmatch(r'[0-9a-f]{64}\|[^|\r\n]+',x) for x in rows) and len({x.split('|')[0] for x in rows})==len(rows)
    need(len(raw['networks'])==len(pairs)==12 and old in pairs and valid(pairs) and
         sum(row.endswith('|bridge') for row in pairs)==1, 'Prior bridge identity mismatch')
    rows=actual[1]
    bridge=[x for x in rows if x.endswith('|bridge')]
    need(len(bridge)==1 and valid(rows),'Unique live default bridge required')
    return (frozenset(raw['volumes']),(pairs-{old})|{bridge[0]},frozenset(raw['images'])),bridge[0].split('|')[0]


def check_resources(report, expected, actual):
    # Do not persist raw names, labels, inspect output or unexpected strings.
    delta={}
    for key,want,seen in zip(('volumes','networks','images'),expected,actual,strict=True):
        if seen!=want:
            delta[key]={'expected_count':len(want),'actual_count':len(seen),
                        'added_sha256':sorted(digest_bytes(x.encode()) for x in seen-want),
                        'removed_sha256':sorted(digest_bytes(x.encode()) for x in want-seen)}
    if delta:
        report['resource_delta']=delta
        raise Hold('Unexpected inventory: '+','.join(delta))

def guard(r, val, expected, bridge, phase, frozen=None, first=None):
    r.r['guard_phase']=phase
    r.r.pop('bridge_check',None)
    check_resources(r.r,expected,r.lists() if first is None else first)
    try:
        obj=val['parse'](r.docker('network','inspect',bridge,'--format','{{json .}}'))
        hashes=val['validate_snapshot'](
            {'ids':[bridge],'named':[{'id':bridge,'name':'bridge'}],'inspect':[obj]},
            {bridge:'bridge'},bridge)[bridge]
    except (KeyError,ValueError,TypeError,IndexError) as exc:
        # Only validator-defined error codes are safe to report.
        code=str(exc) if isinstance(exc,val['Invalid']) else type(exc).__name__
        raise Hold('Bridge validation failed: '+code) from None
    r.r['bridge_check']=hashes
    need(hashes['config_sha256']==BRIDGE_CONFIG,'Default bridge configuration mismatch')
    if frozen is not None:
        need(hashes['full_sha256']==frozen,'Default bridge changed during operation')
    check_resources(r.r,expected,r.lists())
    return hashes['full_sha256']

def check_image(r,pin):
    meta=json.loads(r.docker('image','inspect',pin,'--format','{{json .}}'))
    need(meta['Id']==pin and meta['Os']=='linux' and meta['Architecture']=='amd64' and set(meta['Config']['Volumes'])=={'/var/lib/mysql'} and meta['Config']['Entrypoint']==['docker-entrypoint.sh'],'Image mismatch')


def frozen_inventory(r,val,raw,prior,pin):
    need('frozen' not in r.r,'No automatic rebind')
    expected=bridge=full=None
    for phase in ('sample-1','sample-2'):
        r.freshness(phase+'-before')
        check_image(r,pin); r.historic(prior)
        current=r.historic_config(prior)
        r.r['historic_config_before_sha256']=current
        need(current==HISTORIC_CONFIG,'Historical configuration differs from R2B observation')
        actual=r.lists()
        if expected is None: expected,bridge=expected_resources(raw,actual)
        full=guard(r,val,expected,bridge,phase,full,actual)
        r.freshness(phase+'-after')
    r.r['frozen']={'policy':BRIDGE_POLICY,'bridge_id':bridge,'bridge_full_sha256':full,
                   'bridge_config_sha256':BRIDGE_CONFIG,'daemon_generation_sha256':r.r['daemon_generation_sha256'],
                   'inventory_sha256':digest_bytes(json.dumps([sorted(x) for x in expected],separators=(',',':')).encode()),
                   'historical_state_sha256':digest_bytes(json.dumps(sorted(prior.items()),separators=(',',':')).encode()),
                   'historical_config_sha256':HISTORIC_CONFIG,'prior_report_sha256':PRIOR_HASH}
    return expected,bridge,full


def check_platform():
    need(os.name=='nt' and sys.version_info[:2]==(3,13),'Windows Python 3.13 required')

def run(args):
    require_bound_transport()
    check_platform()
    # The actual post-merge SHA must match GitHub, local Git, review and grant.
    main=args.approved_main
    need(bool(re.fullmatch('[0-9a-f]{40}', main or '')), 'Exact approved merge SHA required')
    source=Path(__file__).absolute(); check_path(source); check_path(ROOT)
    digest=sha(source); need(args.approved_sha256==digest,'Exact reviewed source hash required')
    need(args.execute and type(args.review_id) is int and args.review_id>REVIEW_FLOOR and
         ((args.prepare_grant and args.grant_id is None) or
          (not args.prepare_grant and type(args.grant_id) is int and args.grant_id>args.review_id)),
         'Exact review/grant IDs or interactive grant preparation required')
    need(bool(re.fullmatch('[a-f0-9]{40}',args.candidate or '')) and bool(re.fullmatch('[a-f0-9]{64}',args.archive_sha256 or '')),'Exact commit and ZIP SHA256 required')
    for key in ('DOCKER_HOST','DOCKER_CONTEXT','DOCKER_TLS_VERIFY','DOCKER_CERT_PATH','DOCKER_CONFIG','DOCKER_API_VERSION','GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GH_HOST','GH_TOKEN','GITHUB_TOKEN','GH_ENTERPRISE_TOKEN','GITHUB_ENTERPRISE_TOKEN'):
        need(not os.environ.get(key),'Unexpected environment override: '+key)
    need(source.parent==ROOT/'Testing'/'Scripts','Save exact source under Testing/Scripts')
    report={'status':'HOLD','utc':dt.datetime.now(dt.timezone.utc).isoformat(),'source_sha256':digest,'source_size':source.stat().st_size,'main':main,'registry':REGISTRY_VERSION,'lessons':LESSONS_VERSION,'registry_blob':DOC_BLOBS['docs/BASELINE_REGISTRY.json'],'lessons_blob':DOC_BLOBS['docs/LESSONS_LEARNED.md'],'python':sys.version,'review_id':args.review_id,'grant_id':args.grant_id,'candidate':args.candidate,'archive_sha256':args.archive_sha256,'epoch':EPOCH,'commands':[],'created':{},'persistence':'NOT_EXECUTED','backup_restore':'NOT_EXECUTED','migration':'NOT_EXECUTED','production':'NOT_EXECUTED','historical_final_verification':'NOT_ESTABLISHED'}
    r=Runner(report); run_dir=ROOT/'Testing'/'Runs'/('CJ_Persistent_MySQL_R2E_'+dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]); check_path(run_dir)
    need((ROOT/'AGENTS.md').is_file(),'Project root missing')
    run_dir.mkdir(parents=False,exist_ok=False); result=run_dir/'result.json'
    def save():
        # Preserve one immutable progress record per call, and final result separately.
        path=run_dir/('progress_'+str(len(list(run_dir.glob('progress_*.json')))).zfill(3)+'.json')
        with path.open('x',encoding='utf-8') as f: json.dump(report,f,indent=2)
    try:
        need(Path(r.git('rev-parse','--show-toplevel')).resolve()==ROOT.resolve(),'Git root mismatch')
        need(r.git('rev-parse','HEAD')==main and r.git('rev-parse','refs/remotes/origin/main')==main and r.git('branch','--show-current')=='main','Git baseline mismatch')
        need(not r.git('status','--porcelain=v1','--untracked-files=no'),'Tracked/staged changes')
        registry=json.loads(r.git('show',main+':docs/BASELINE_REGISTRY.json')); entry=registry['records']['MYSQL_IMAGE']; pin=entry['value']
        need(registry['version']==REGISTRY_VERSION and entry['type']=='IMAGE_ID' and entry['status']=='REFERENCE_CURRENT_RECHECK_REQUIRED','Registry scope mismatch')
        need(r.git('remote','get-url','origin') in ('https://github.com/ccczzzh/CoupleJudge.git','https://github.com/ccczzzh/CoupleJudge','git@github.com:ccczzzh/CoupleJudge.git','ssh://git@github.com/ccczzzh/CoupleJudge.git'),'Git origin mismatch')
        need(r.api('git/ref/heads/main')['object']['sha']==main,'Remote Main drift')
        verify_transition(r.api,r.git,main)
        actor=json.loads(r.call('gh.exe','api','--hostname','github.com','--method','GET','user')[1]); need(actor['id']==OWNER_ID and actor['login']=='ccczzzh','Operator identity mismatch')
        verify_candidate(r.api,args.candidate,args.archive_sha256,digest)
        fixed=pins(args.candidate,args.archive_sha256,digest,pin,main)
        if args.prepare_grant:
            marker=ROOT/'Testing'/'Runs'/('CJ_Persistent_MySQL_consumed_'+EPOCH)
            check_path(marker); need(not marker.exists(),'Epoch already consumed; preserve, no retry')
            args.grant_id=prompt_grant(r.api,args.review_id,fixed)
            report['grant_id']=args.grant_id
        expiry,review_ref,grant_hash,issued=authorize(r.api,args.review_id,args.grant_id,fixed,time.time())
        report.update(review_ref=review_ref,grant_sha256=grant_hash,expires=expiry)
        start=time.monotonic()
        clock=activity_window(expiry,issued,time.time(),start)
        r.dispatch_clock=clock
        clock()
        prior_file=ROOT/PRIOR; check_path(prior_file); need(sha(prior_file)==PRIOR_HASH,'Prior report hash mismatch'); raw=json.loads(prior_file.read_text(encoding='utf-8-sig')); prior=check_prior(raw)
        need(r.call('docker.exe','context','inspect','desktop-linux','--format','{{.Endpoints.docker.Host}}')[1]==ENDPOINT,'Docker endpoint mismatch')
        val=validator()
        expected,bridge,frozen=frozen_inventory(r,val,raw,prior,pin)
        old_vol,old_net,old_img=expected
        old_config=HISTORIC_CONFIG
        report['bridge_full_before_sha256']=frozen
        def recheck(phase, network=None, volume=False, container=None):
            report['guard_phase']=phase
            r.freshness(phase+'-before')
            r.historic(prior,container)
            current=r.historic_config(prior)
            if current!=old_config:
                report['historic_config_changed_sha256']=current
                raise Hold('Historical configuration changed')
            networks=old_net
            if network is not None:
                networks=old_net|{network+'|'+NET}
            guard(r,val,(old_vol|{VOL} if volume else old_vol,networks,old_img),bridge,phase,frozen)
            r.freshness(phase+'-after')
        need(VOL not in old_vol and not any(x.endswith('|'+NET) for x in old_net),'Target already exists')
        # Refuse to wake a stopped distro merely to query capacity.
        need('docker-desktop' in r.call('wsl.exe','--list','--running','--quiet')[1].splitlines(),'Docker distro not running')
        available=df_available(r.call('wsl.exe','-d','docker-desktop','--user','root','--exec','sh','-c',DF)[1])
        report['capacity_bytes']={'docker_actual':available,'C':shutil.disk_usage('C:\\').free,'E':shutil.disk_usage('E:\\').free}
        need(min(report['capacity_bytes'].values())>=MIN_BYTES,'Insufficient actual storage')
        # New secret directory is ignored by the existing .env.* rule; not a Git artifact.
        secret_dir=ROOT/'Backups'/('.env.'+PREFIX); secret_file=secret_dir/'root-password'
        check_path(secret_dir); need(not secret_dir.exists(),'Secret directory exists; no reuse')
        rel=secret_file.relative_to(ROOT).as_posix(); need(not r.git('ls-files','--',rel),'Secret path tracked')
        need(r.git('check-ignore','--',rel)==rel,'Secret path not ignored')
        report['phase']='PRECREATE_GUARDS_PASS'; save()
        recheck('before-consumption')
        # Re-read grant/review and remote Main immediately before one-use consumption.
        need(r.api('git/ref/heads/main')['object']['sha']==main,'Remote Main drift before execution')
        need(authorize(r.api,args.review_id,args.grant_id,fixed,time.time())==(expiry,review_ref,grant_hash,issued),'Grant/review drift')
        r.freshness('immediately-before-consumption'); clock(240)
        consume_once(ROOT/'Testing'/'Runs'/('CJ_Persistent_MySQL_consumed_'+EPOCH),
                     {'source_sha256':digest,'grant_id':args.grant_id,'grant_sha256':grant_hash,'run':run_dir.name,'epoch':EPOCH,'frozen':report['frozen']})
        report['grant_consumed']=True; save()
        secret_dir.parent.mkdir(exist_ok=True); secret_dir.mkdir(exist_ok=False); r.acl(secret_dir,'set')
        with secret_file.open('x',encoding='ascii',newline='') as f: f.write(secrets.token_hex(32))
        r.acl(secret_file,'verify'); report['secret_file_acl']='VERIFIED_LOCAL_USER_SYSTEM_ONLY'
        recheck('before-create'); clock(60)
        report['phase']='CREATE_NETWORK'; save(); nid=r.docker('network','create','--driver','bridge','--internal','--label',LABEL,NET)
        need(bool(re.fullmatch('[a-f0-9]{64}',nid)) and nid!=OLD_BRIDGE and
             not any(row.startswith(nid+'|') for row in old_net),'New network ID mismatch')
        report['created']['network_id']=nid; save()
        n=json.loads(r.docker('network','inspect',nid,'--format','{{json .}}')); need(n['Id']==nid and n['Name']==NET and n['Driver']=='bridge' and n['Internal'] and not n['Containers'] and n['Labels'].get('com.couplejudge.epoch')==EPOCH,'New network verification')
        recheck('after-network',nid)
        clock(60); report['phase']='CREATE_VOLUME'; save(); need(r.docker('volume','create','--driver','local','--label',LABEL,VOL)==VOL,'Volume name mismatch'); report['created']['volume']=VOL; save()
        v=json.loads(r.docker('volume','inspect',VOL,'--format','{{json .}}')); need(v['Name']==VOL and v['Driver']=='local' and not v.get('Options') and v['Labels'].get('com.couplejudge.epoch')==EPOCH,'New volume verification')
        recheck('after-volume',nid,True)
        clock(60); report['phase']='CREATE_CONTAINER'; save()
        cid=r.docker('create','--pull=never','--name',DB,'--label',LABEL,'--network',NET,'--restart=no','--security-opt','no-new-privileges','--memory','2g','--cpus','2','--entrypoint','/bin/bash','--mount','type=volume,source='+VOL+',target=/var/lib/mysql','--mount','type=bind,source='+str(secret_file)+',target='+SECRET_TARGET+',readonly','--env','MYSQL_ROOT_PASSWORD_FILE='+SECRET_TARGET,'--env','MYSQL_DATABASE='+SCHEMA,'--env','MYSQL_ROOT_HOST=localhost',pin,'-c',ENTRYPOINT,'cj-entry',*MYSQL_ARGS,timeout=60)
        need(bool(re.fullmatch('[a-f0-9]{64}',cid)),'Invalid new container ID'); report['created']['container_id']=cid; save()
        def inspect():
            row=json.loads(r.docker('inspect','--type','container','--format','{{json .}}',cid))
            need(row['Id']==cid,'New container ID mismatch')
            return row
        c=inspect(); need(c['Id']==cid and c['State']['Status']=='created','New container not unstarted'); check_mounts(c,secret_file,pin,nid)
        recheck('before-start',nid,True,cid); clock(240)
        report['phase']='START_NEW_CONTAINER'; save(); need(r.docker('start',cid,timeout=60)==cid,'Start response mismatch')
        report['start_confirmed']=True; save(); recheck('after-start',nid,True,cid)
        until=time.monotonic()+180
        while True:
            need(time.monotonic()<until,'Readiness deadline reached')
            clock(15); c=inspect(); need(c['State']['Status']=='running','New container not running; preserve')
            need(time.monotonic()+15<until,'Readiness budget exhausted')
            code,out=r.proxy_mutation('exec','--user','0:0',cid,'sh','-c',CLIENT,'cj-client',SCHEMA,SQL,timeout=15)
            r.freshness('after-readiness-query')
            ready=readiness(code,out)
            if ready is not None:
                report['mysql']=ready; break
            need(time.monotonic()<until,'MySQL authenticated readiness timeout')
            clock(5)
            print('Waiting for new MySQL final server readiness...',flush=True); time.sleep(5)
        clock(15); c=inspect(); need(c['State']['Status']=='running','New DB stopped after readiness'); check_mounts(c,secret_file,pin,nid)
        clock(15); need(r.docker('exec','--user','mysql',cid,'/bin/bash','-c',ENV_PROBE,timeout=15)=='CREDENTIAL_ENV_KEYS_ABSENT','Process environment verification failed')
        report['mysql_process_credential_env']='KEYS_ABSENT_SCOPED'
        n=json.loads(r.docker('network','inspect',nid,'--format','{{json .}}')); need(n['Internal'] and set(n['Containers'])=={cid},'Unexpected runtime network membership')
        recheck('final',nid,True,cid); clock()
        report['historic_config_after_sha256']=old_config
        report['historical_final_verification']='PASS_SCOPED'; report['status']='BOOTSTRAP_PASS_SCOPED'; report['phase']='COMPLETE'
    except (Hold,OSError,ValueError,KeyError,TypeError,IndexError,zipfile.BadZipFile) as e:
        report['failure']=str(e) if isinstance(e,Hold) else type(e).__name__; report['status']='HOLD_PRESERVE_NO_RETRY'
    finally:
        report['finished_utc']=dt.datetime.now(dt.timezone.utc).isoformat(); report['exit_code']=0 if report['status']=='BOOTSTRAP_PASS_SCOPED' else 1
        with result.open('x',encoding='utf-8') as f: json.dump(report,f,indent=2)
        print(json.dumps(report,indent=2)); print('REPORT='+str(result)); print('REPORT_SHA256='+sha(result))
    return report['exit_code']

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--execute',action='store_true'); p.add_argument('--approved-sha256'); p.add_argument('--approved-main',required=True); p.add_argument('--candidate'); p.add_argument('--archive-sha256'); p.add_argument('--review-id',type=int); p.add_argument('--grant-id',type=int); p.add_argument('--prepare-grant',action='store_true'); args=p.parse_args()
    print('\033[38;2;0;160;210m===== COUPLEJUDGE PERSISTENT MYSQL R2E OFFLINE HOLD =====\033[0m',flush=True)
    try: sys.exit(run(args))
    except Hold as e: print('HOLD: '+str(e)); sys.exit(1)
