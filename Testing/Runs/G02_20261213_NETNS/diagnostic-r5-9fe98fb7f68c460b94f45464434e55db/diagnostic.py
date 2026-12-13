"""Read-only G02 R5 failure diagnosis. No container exec/start/stop or DB calls."""
import hashlib
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

ROOT = Path(r'E:\Code\Unity Hub\Code\CoupleJudge\Testing\Runs\G02_20261213_NETNS')
RUN = 'resume-753312439ace453c84ccfdfa8f449479'
CID = '5638e6ef9c0e9b0448a95b2c0b20b4a509c7295b192cf8359ccb6f0f95dc9651'
NET = 'a16f1513e6afda797f263e55882e8a7d982936d93df90c9fdd24b00be67e2f8c'
SOURCE = 'a9ce050ae3e5a8a0587c89e89d0d3d03902e879dc609b8647afef9728579697c'
MAIN = '755bd1ee9bd0ae4a930507dd14093860a78fdc57'
R1 = 'resume-413b0ab8d7b940dda88a0bd4fae5211a'
R1_HASH = '6f9db0788f0ce0c7b36c57fe857822294416e6abf8e297b9bc0d93434f375b96'


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def digest(v):
    return hashlib.sha256(json.dumps(v, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')).hexdigest()


def write(p, text):
    with p.open('x', encoding='utf-8', newline='\n') as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())


def diff(a, b):
    return sorted(k for k in set(a) | set(b) if k not in a or k not in b or a[k] != b[k])


def net_delta(a, b):
    fields = diff(a, b)
    result = {'changed_fields': fields, 'config_changed_fields': [k for k in fields if k != 'Containers'],
              'before_members': sorted((a.get('Containers') or {}).keys()), 'after_members': sorted((b.get('Containers') or {}).keys()),
              'changes': {}}
    for k in fields:
        x, y = a.get(k), b.get(k)
        detail = {'before_present': k in a, 'after_present': k in b, 'before_sha256': digest(x), 'after_sha256': digest(y)}
        if k in ('Status', 'IPAM', 'EnableIPv4', 'EnableIPv6', 'Internal', 'Driver', 'Scope', 'Id', 'Created'):
            detail.update(before=x, after=y)
        if isinstance(x, dict) and isinstance(y, dict):
            detail['changed_subkeys'] = diff(x, y)
        result['changes'][k] = detail
    return result


def inventory_delta(a, b):
    return {'changed_container_ids': diff(a['containers'], b['containers']),
            'added_container_ids': sorted(set(b['containers'])-set(a['containers'])),
            'removed_container_ids': sorted(set(a['containers'])-set(b['containers'])),
            'changed_network_ids': diff(a['networks'], b['networks']),
            'images_match': a['images'] == b['images'], 'volumes_match': a['volumes'] == b['volumes'],
            'main_before': a['containers'].get(CID), 'main_after': b['containers'].get(CID),
            'other_containers_match': {k:v for k,v in a['containers'].items() if k!=CID} == {k:v for k,v in b['containers'].items() if k!=CID},
            'other_nondefault_networks_match': {k:v for k,v in a['networks'].items() if k!=NET and v.get('Name')!='bridge'} == {k:v for k,v in b['networks'].items() if k!=NET and v.get('Name')!='bridge'},
            'default_bridge_before': [k for k,v in a['networks'].items() if v.get('Name')=='bridge'],
            'default_bridge_after': [k for k,v in b['networks'].items() if v.get('Name')=='bridge'],
            'default_bridge_config_match': [{k:v for k,v in n.items() if k not in ('Id','Created')} for n in a['networks'].values() if n.get('Name')=='bridge'] == [{k:v for k,v in n.items() if k not in ('Id','Created')} for n in b['networks'].values() if n.get('Name')=='bridge']}


def main():
    require(ROOT.is_dir(), 'root missing')
    out = ROOT / ('diagnostic-r5-' + uuid.uuid4().hex)
    out.mkdir()
    write(out/'diagnostic.py', Path(__file__).read_text(encoding='utf-8'))
    report = {'status': 'FAIL_STOPPED', 'commands': [], 'read_only': True}
    def docker(*args):
        p = subprocess.run(['docker','--context','desktop-linux',*args], capture_output=True, timeout=45)
        report['commands'].append({'command': args[0], 'exit': p.returncode, 'stderr_bytes': len(p.stderr), 'stdout_sha256': hashlib.sha256(p.stdout).hexdigest()})
        require(p.returncode == 0, 'read-only Docker command failed: '+args[0])
        return p.stdout.decode('utf-8').strip()
    try:
        d = ROOT / RUN
        require(sha(d/'stage_resume.py') == SOURCE, 'R5 archived source mismatch')
        marker = read(ROOT/'resume-execution-after-main.json')
        require(all(marker.get(k)==v for k,v in {'source_sha256':SOURCE,'evidence_dir':RUN,'reused_main':CID,'reviewed_main':MAIN,'review_id':6320528761,'owner_confirmation_id':7674777167}.items()), 'R5 marker mismatch')
        f = read(d/'failure.json')
        require(f == dict(status='FAIL_STOPPED',reason='dedicated network configuration drift',main=CID,helper=None,mysql_gate='NOT_RELEASED',docker_outcome='RECHECK_REQUIRED_NO_RETRY'), 'failure record mismatch')
        require(read(d/'main.json') == CID, 'main record mismatch')
        require(sha(ROOT/R1/'before-resume.json')==R1_HASH,'original dedicated network reference hash mismatch')
        report['evidence'] = {p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(d.iterdir()) if p.is_file()}
        report['markers'] = {n:sha(ROOT/n) for n in ('resume-execution.json','resume-execution-r2.json','resume-execution-after-main.json')}
        intents = [read(p) for p in sorted(d.glob('command-intent-*.json'))]
        report['intents'] = intents
        require(len(intents)==1 and intents[0].get('action')=='start' and intents[0].get('target_role')==CID,'unexpected side-effect intents')
        before = read(d/'before-resume.json'); after = read(d/'after-main-start.json')
        ref = read(ROOT/R1/'before-resume.json')['networks'][NET]
        report['saved_reference_to_before'] = net_delta(ref,before['networks'][NET])
        report['saved_before_to_after'] = net_delta(before['networks'][NET],after['networks'][NET])
        report['saved_inventory_delta'] = inventory_delta(before,after)
        # Same read-only inventory projection as reviewed R5; no import or execution of R5.
        ids = docker('ps','-aq','--no-trunc').splitlines()
        require(CID in ids and len(ids)==len(set(ids)), 'main absent or ambiguous container inventory')
        states = docker('container','inspect','--format','{{.Id}} {{.State.Status}} {{.State.StartedAt}} {{.State.FinishedAt}} {{.HostConfig.RestartPolicy.Name}} {{.RestartCount}}',*ids).splitlines()
        ns = docker('network','ls','-q','--no-trunc').splitlines()
        nets = json.loads(docker('network','inspect',*ns))
        require(len(states)==len(ids) and {s.split()[0] for s in states}==set(ids), 'incomplete state inventory')
        require(len(ns)==len(set(ns))==len(nets) and {n['Id'] for n in nets}==set(ns), 'incomplete network inventory')
        current = dict(containers={s.split()[0]:s.split()[1:] for s in states},networks={n['Id']:n for n in nets},images=sorted(docker('image','ls','-aq','--no-trunc').splitlines()),volumes=sorted(docker('volume','ls','-q').splitlines()))
        require(NET in current['networks'],'dedicated network missing')
        report['saved_after_to_live'] = net_delta(after['networks'][NET],current['networks'][NET])
        report['live_inventory_delta'] = inventory_delta(after,current)
        m = json.loads(docker('inspect', CID))[0]
        require(m['Id']==CID,'main inspect identity mismatch')
        state = m['State']; h=m['HostConfig']; cfg=m['Config']
        report['live_main'] = {'id':m['Id'],'name':m['Name'],'image':m['Image'],'status':state['Status'],'running':state['Running'],'started_at':state['StartedAt'],'finished_at':state['FinishedAt'],'exit_code':state['ExitCode'],'oom_killed':state['OOMKilled'],'restart_count':m['RestartCount'],'cap_add':h['CapAdd'],'cap_drop':h['CapDrop'],'network_mode':h['NetworkMode'],'network_names':sorted(m['NetworkSettings']['Networks']),'ports':m['NetworkSettings']['Ports'],'entrypoint':cfg['Entrypoint'],'gate_command_sha256':digest(cfg['Cmd'])}
        if state['Running']:
            # docker top is read-only; request process names only, never args/env.
            report['process_names_observed'] = docker('top',CID,'-eo','comm').splitlines()
        report['helper_ids'] = docker('ps','-aq','--no-trunc','--filter','name=^/btwn-b4-ccc34a7a34ea4d-netsetup$').splitlines()
        report['status']='DIAGNOSIS_COMPLETE'
    except Exception as e:
        report['reason']=str(e)
    finally:
        report.update(docker_mutation='NOT_EXECUTED',database_operation='NOT_EXECUTED',automatic_retry='PROHIBITED',g02_acceptance='BLOCKED')
        write(out/'report.json',json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(report,ensure_ascii=False,indent=2))
        print('EVIDENCE_DIR='+str(out)); print('REPORT_SHA256='+sha(out/'report.json'))
        print('DIAGNOSIS='+report['status'])
    return 0 if report['status']=='DIAGNOSIS_COMPLETE' else 1

if __name__=='__main__':
    sys.exit(main())
