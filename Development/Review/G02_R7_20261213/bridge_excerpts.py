def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def without(d, *keys):
    return {k:v for k,v in d.items() if k not in keys}


def default_bridge(snapshot):
    matches=[(k,n) for k,n in snapshot['networks'].items() if n.get('Name')=='bridge']
    require(len(matches)==1,'default bridge identity ambiguous')
    k,n=matches[0]
    require(re.fullmatch('[a-f0-9]{64}',k) and n.get('Id')==k and n.get('Driver')=='bridge' and n.get('Scope')=='local' and n.get('Internal') is False and n.get('Options',{}).get('com.docker.network.bridge.default_bridge')=='true' and 'Containers' in n and not n['Containers'] and isinstance(n.get('Created'),str) and bool(n['Created']), 'default bridge identity/configuration guard')
    return k,n


def compare(now, reference, dedicated, cids=(), members=()):
    x=copy.deepcopy(now); ref=copy.deepcopy(reference)
    n=x['networks'].pop(NET,None)
    require(n is not None, 'dedicated network absent')
    require(without(n,'Containers')==without(dedicated,'Containers'), 'dedicated network configuration drift')
    require('Containers' in n and set((n['Containers'] or {}).keys())==set(members), 'unexpected dedicated network membership')
    for cid in cids:
        require(x['containers'].pop(cid,None) is not None, 'owned container absent')
    old_id,old=default_bridge(ref); new_id,new=default_bridge(x)
    require(without(old,'Id','Created')==without(new,'Id','Created'),'default bridge non-identity configuration drift')
    if old_id==new_id:
        require(old==new,'same bridge ID with changed metadata')
    else:
        require(old_id not in x['networks'] and new_id not in ref['networks'] and old['Created']!=new['Created'],'invalid bridge identity transition')
    del x['networks'][new_id]; del ref['networks'][old_id]
    require(x==ref, 'protected resource drift outside default bridge identity')
    return {'Id':new_id,'Created':new['Created']}


def compare_running(now, ref, active, cids):
    result=compare(now,ref,active,cids,[EXISTING_MAIN])
    require(now['networks'][NET]==active,'pinned active network endpoint or status drift')
    require(now['containers'][EXISTING_MAIN]==MAIN_STATE,'running main lifecycle drift')
    return result


def preflight(root, r2, old):
    require(sys.flags.optimize==0,'optimized Python not allowed')
    for name,digest in HASHES.items():
        require(sha(root/name)==digest,'hash mismatch: '+name)
    require(sha(old/'prepare.py')==PREPARE_HASH,'prepare hash mismatch')
    verify_payload(root)
    require(git(r2,'rev-parse','HEAD')==HEAD and not git(r2,'status','--porcelain'),'R2 identity/status mismatch')
    intent=read(root/'intent.json')
    name='btwn-b4-'+NONCE[:14]; net='btwn-g02-'+NONCE[:14]+'-net'
    require(all(intent.get(k)==v for k,v in dict(nonce=NONCE,name=name,net=net,helper=name+'-netsetup').items()),'intent mismatch')
    require(read(root/'network.json')==NET,'saved network mismatch')
    require(not any((root/n).exists() for n in ('main.json','helper.json','binding.json')),'prior container creation evidence exists; do not retry')
    before=read(root/'before.json'); ref=read(root/'after-network-guard.json')
    historical_transition(before,ref)
    require(len(ref['containers'])==18 and len(ref['networks'])==11 and IMAGE in ref['images'],'prior inventory shape mismatch')
    p=subprocess.run(['docker','context','inspect','desktop-linux','--format','{{.Endpoints.docker.Host}}'],capture_output=True,text=True,timeout=30)
    require(p.returncode==0 and p.stdout.strip()=='npipe:////./pipe/dockerDesktopLinuxEngine','Docker context mismatch')
    require(docker('version','--format','{{.Server.Version}}')=='29.10.1','engine version changed')
    expected_d=failed_attempt(root,ref)
    now=inventory(); d=now['networks'].get(NET)
    require(d is not None and d['Id']==NET and d['Name']==net and d['Driver']=='bridge' and d['Scope']=='local' and not d['Internal'] and not d['EnableIPv6'] and set(d['Containers'])=={EXISTING_MAIN} and d['Labels'].get('btwn.b4.nonce')==NONCE and d['Options'].get('com.docker.network.bridge.enable_icc')=='false','dedicated network guard')
    state,previous=r4_checkpoint(root,ref,expected_d)
    active,last=r5_checkpoint(root,ref,expected_d,state)
    observed=compare_running(now,ref,active,[EXISTING_MAIN])
    require(observed==last,'R5 default bridge identity or creation time drift')
    return ref,active,name,net,observed


def snap(tag,cids=(),members=(),expected_states=()):
    now=inventory(); save(tag+'.json',now)
    require(tuple(members)==(EXISTING_MAIN,),'running dedicated membership expectation mismatch')
    current=compare_running(now,ref,dedicated,cids)
    previous=transitions[-1]
    require(current=={'Id':previous['Id'],'Created':previous['Created']},'pinned default bridge identity or creation time drift')
    transitions.append({'stage':tag,**current})
    save(tag+'-bridge.json',transitions[-1])
    require(len(cids)==len(expected_states),'owned state expectation missing')
    for cid,wanted in zip(cids,expected_states):
        state=now['containers'][cid]
        require(len(state)==5 and state[0]==wanted and state[-2:]==['no','0'],'owned lifecycle drift')
        if cid in states and states[cid][0]==wanted:
            require(state==states[cid],'owned lifecycle timestamps changed')
        states[cid]=state


def configured_caps(values, expected):
    # Docker 29.10.1 returns canonical CAP_* names. Accept only the two
    # exact documented representations, not aliases, case folding or duplicates.
    require(isinstance(values,list) and all(isinstance(v,str) for v in values), 'capability list invalid')
    normalized=[v[4:] if v.startswith('CAP_') else v for v in values]
    require(len(normalized)==len(set(normalized)) and set(normalized)==set(expected), 'configured capability allowlist mismatch')


def verify_existing_command(d):
    gate='set -eu; umask 077; rm -f /dev/shm/g02-start; mkfifo /dev/shm/g02-start; IFS= read -r permit </dev/shm/g02-start; rm -f /dev/shm/g02-start; test "$permit" = "$1"; shift; exec /usr/local/bin/docker-entrypoint.sh "$@"'
    cfg=d['Config']
    require(cfg['Entrypoint']==['/bin/bash'] and cfg['Cmd']==['-c',gate,'g02',NONCE,'mysqld','--character-set-server=utf8mb4','--collation-server=utf8mb4_0900_bin','--skip-log-bin','--mysqlx=0'],'existing main gated command mismatch')
    env=dict(v.split('=',1) for v in cfg['Env'] if '=' in v)
    require(env.get('MYSQL_DATABASE')=='btwn_b4_synthetic' and env.get('MYSQL_USER')=='btwn_b4_test' and all(re.fullmatch('[a-f0-9]{48}',env.get(k,'')) for k in ('MYSQL_PASSWORD','MYSQL_ROOT_PASSWORD')),'existing main synthetic environment mismatch')


def check_caps(actual, mask):
    require(actual=={'CapEff:':mask,'CapBnd:':mask},'runtime capability allowlist mismatch')


def helper_limits(h):
    require(h['Memory']==96*1024**2 and h['NanoCpus']==500000000 and h['PidsLimit']==24,'helper resource limits')


def execute(ref, dedicated, name, net, root, reviewed_main, observed, review_id, confirmation_id):
    # Prepare evidence before the shared retry marker; no Docker mutation yet.
    marker=root/CONTINUATION_MARKER  # new exact checkpoint, both historical markers required
    out=root/('resume-'+uuid.uuid4().hex)
    out.mkdir()
    def save(n,o):
        with (out/n).open('x',encoding='utf-8') as f:
            json.dump(o,f,indent=2)
            f.flush(); os.fsync(f.fileno())
    states={}
    transitions=[{'stage':'preflight',**observed}]
    def snap(tag,cids=(),members=(),expected_states=()):
        now=inventory(); save(tag+'.json',now)
        require(tuple(members)==(EXISTING_MAIN,),'running dedicated membership expectation mismatch')
        current=compare_running(now,ref,dedicated,cids)
        previous=transitions[-1]
        require(current=={'Id':previous['Id'],'Created':previous['Created']},'pinned default bridge identity or creation time drift')
        transitions.append({'stage':tag,**current})
        save(tag+'-bridge.json',transitions[-1])
        require(len(cids)==len(expected_states),'owned state expectation missing')
        for cid,wanted in zip(cids,expected_states):
            state=now['containers'][cid]
            require(len(state)==5 and state[0]==wanted and state[-2:]==['no','0'],'owned lifecycle drift')
            if cid in states and states[cid][0]==wanted:
                require(state==states[cid],'owned lifecycle timestamps changed')
            states[cid]=state

    # Record an intent before every side-effecting Docker call; a missing ID on
    # interruption is not proof that a daemon-side operation did not occur.
    def run(*a,**kw):
        if a[0] in ('create','start','cp'):
            save('command-intent-'+uuid.uuid4().hex+'.json',{'action':a[0],'target_role':('helper' if (a[0]=='create' and name+'-netsetup' in a) else 'main' if a[0]=='create' else a[-1]),'utc':datetime.now(timezone.utc).isoformat()})
        return docker(*a,**kw)
    def inspect(cid): return json.loads(run('inspect',cid))[0]
    def safe_mounts(d, size):
        h=d['HostConfig']
        require(not h['Privileged'] and not h['AutoRemove'] and not h.get('Binds') and not h.get('Mounts') and not h.get('Devices') and h['RestartPolicy']['Name']=='no' and h['Tmpfs']=={'/var/lib/mysql':'rw,size='+size} and all(m['Type']=='tmpfs' and m['Destination']=='/var/lib/mysql' for m in d['Mounts']),'mount/privilege guard')
        require('no-new-privileges' in ' '.join(h.get('SecurityOpt') or []),'no-new-privileges missing')
    def wait_fifo(cid,path):
        for _ in range(15):
            try:
                if run('exec',cid,'bash','-c','test -p '+path+' && cat /proc/1/comm')=='bash': return
            except RuntimeError: pass
            time.sleep(1)
        raise RuntimeError('waiting entrypoint not verified')
    def caps(cid):
        v=run('exec',cid,'bash','-c','grep -E "^(CapEff|CapBnd):" /proc/1/status')
        return {k:int(x,16) for k,x in (line.split() for line in v.splitlines())}
    cid=EXISTING_MAIN; hid=None
    print('EVIDENCE_DIR='+str(out),flush=True)
    try:
        with (out/'stage_resume.py').open('xb') as f:
            f.write(Path(__file__).read_bytes()); f.flush(); os.fsync(f.fileno())
        with marker.open('x',encoding='utf-8') as f:
            json.dump(dict(reused_main=EXISTING_MAIN,policy=POLICY,bridge_at_preflight=observed,network=NET,head=HEAD,reviewed_main=reviewed_main,review_id=review_id,owner_confirmation_id=confirmation_id,source_sha256=sha(Path(__file__)),evidence_dir=out.name,utc=datetime.now(timezone.utc).isoformat()),f)
            f.flush(); os.fsync(f.fileno())
        snap('before-resume',[cid],[cid],['running'])
        save('main.json',cid); print('REUSED_MAIN_ID='+cid,flush=True)
        d=inspect(cid); h=d['HostConfig']; safe_mounts(d,'1024m')
        require(d['Id']==cid and d['Name']=='/'+name and d['Image']==IMAGE and d['State']['Status']=='running' and d['State']['Running'] is True and d['State']['StartedAt']==MAIN_STATE[1] and d['State']['FinishedAt']==MAIN_STATE[2] and d['RestartCount']==0 and d['Config']['Labels']['btwn.b4.nonce']==NONCE and h['CapDrop']==['ALL'],'main identity/capability guard')
        configured_caps(h['CapAdd'],MAIN_CAPS)
        verify_existing_command(d)
        require(h['Memory']==1536*1024**2 and h['NanoCpus']==2000000000 and h['PidsLimit']==256,'main resource limits')
        require(h['NetworkMode'] in (NET,net) and set(d['NetworkSettings']['Networks'])=={net} and h['PortBindings']=={'3306/tcp':[{'HostIp':'127.0.0.1','HostPort':''}]},'main network guard')
        # Main was already started by R5. Never start or recreate it.
        ports={k:v for k,v in d['NetworkSettings']['Ports'].items() if v}
        require(ports==MAIN_PORT,'actual loopback binding changed')
        require(d['State']['Running'] and d['RestartCount']==0 and set(d['NetworkSettings']['Networks'])=={net},'main running identity')
        save('binding.json',ports); wait_fifo(cid,'/dev/shm/g02-start')
        c=caps(cid); check_caps(c,MAIN_MASK)
        save('main-runtime-caps.json',c)
        snap('before-helper-create',[cid],[cid],['running'])
        helper='set -eu; umask 077; mkfifo /dev/shm/g02-finish; read -r done </dev/shm/g02-finish; test "$done" = finish'
        hid=run('create','--pull=never','--name',name+'-netsetup','--label','btwn.g02.setup='+NONCE,'--network','container:'+cid,'--cap-drop','ALL','--cap-add','NET_ADMIN','--security-opt','no-new-privileges=true','--tmpfs','/var/lib/mysql:rw,size=1m','--memory','96m','--cpus',HELPER_CPUS,'--pids-limit','24','--restart=no','--entrypoint','/bin/bash',IMAGE,'-c',helper)
        save('helper.json',hid); print('HELPER_ID='+hid,flush=True)
        require(re.fullmatch('[a-f0-9]{64}',hid),'bad helper ID')
        snap('after-helper-create',[cid,hid],[cid],['running','created']); d=inspect(hid); h=d['HostConfig']; safe_mounts(d,'1m')
        require(d['Id']==hid and d['Name']=='/'+name+'-netsetup' and d['Image']==IMAGE and d['State']['Status']=='created' and d['Config']['Labels']['btwn.g02.setup']==NONCE and h['NetworkMode']=='container:'+cid and h['CapDrop']==['ALL'] and not h['PortBindings'],'helper guard'); configured_caps(h['CapAdd'],{'NET_ADMIN'}); helper_limits(h)
        run('cp','-',hid+':/',data=(root/'offline.tar').read_bytes()); snap('after-tool-copy',[cid,hid],[cid],['running','created'])
        run('start',hid); snap('after-helper-start',[cid,hid],[cid],['running','running']); wait_fifo(hid,'/dev/shm/g02-finish')
        require(inspect(hid)['State']['Running'] and inspect(hid)['RestartCount']==0,'helper running guard')
        hc=caps(hid); check_caps(hc,1<<12)
        mn=run('exec',cid,'readlink','/proc/1/ns/net'); hn=run('exec',hid,'readlink','/proc/1/ns/net')
        require(re.fullmatch(r'net:\[\d+\]',mn) and mn==hn,'namespace identity mismatch')
        wait_fifo(cid,'/dev/shm/g02-start'); check_caps(caps(cid),MAIN_MASK)
        require({k:v for k,v in inspect(cid)['NetworkSettings']['Ports'].items() if v}==MAIN_PORT,'final loopback binding drift')
        snap('final',[cid,hid],[cid],['running','running'])
        save('result.json',dict(status='GATED_CONTAINERS_READY',main=cid,helper=hid,ports=ports,namespace=mn,main_caps=c,helper_caps=hc,bridge_observations=transitions,mysql_gate='NOT_RELEASED',rules='NOT_EXECUTED'))
        print('STAGE_RESULT=GATED_CONTAINERS_READY')
    except BaseException as e:
        # Covers catchable Ctrl+C / SystemExit; hard kill or disk failure may
        # still prevent evidence persistence. Never infer no side effects.
        reason=type(e).__name__ if isinstance(e,(KeyboardInterrupt,SystemExit)) else str(e)
        try:
            save('failure.json',dict(status='FAIL_STOPPED',reason=reason,main=cid,helper=hid,mysql_gate='NOT_RELEASED',docker_outcome='RECHECK_REQUIRED_NO_RETRY'))
        except BaseException:
            print('FAILURE_RECORD=NOT_CONFIRMED; preserve marker and evidence; no retry',flush=True)
        raise
