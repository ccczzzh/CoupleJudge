"""Isolated B4.3C2B CLI candidate and test. Never connects to production."""
import hashlib, importlib.util, json, os, shutil, subprocess, sys, traceback
from pathlib import Path
from datetime import datetime
from uuid import uuid4, UUID
OLD='0008_wechat_auth_sessions'; HEAD='0009_g01_unlink_lifecycle'
HASHES={'baseline.json':'50552933acaee90d4d683fdec636efec044c5129ce13554ecde71fda0fdfda95','changes.json':'5633e2ee0e8aaa64f1ef90cf1a465937a82d4eb20d944a784c03d3d3686ea5ba','migration.py':'b85b007cfba2dd76b119402f46ea29a2683966affb1f8a6ece6635b1a905c261','migration_mysql.py':'5e7cb4eee0e7f62e3916272ac58413288cc74738e9c398286b15f3b65a6d7ca1','run_mysql.py':'9abb933311ecd8f9641b9efe4bb2d548f53a26c90a9f629682b52c30b48c4be0'}
CONFIG={'alembic.ini':'b227a906f8222b9b1247a7ca31f603b0bab51fac','migrations/env.py':'1af2bcd60f25571cb9d56c7f7e4c5015e1cc3cf5','migrations/script.py.mako':'5cf995a76cf1e11e10abd7d44089490af0f833c0','Dockerfile':'26439fee5287575a7aa1c8e896fc91a6b0b0f596','.dockerignore':'c4820479037ea4b0e9f2be2e653fec7dfd19c156','requirements.txt':'92f1f57f6ecf7a0d0ce5208ebd255a4dc1946ddf','requirements-mysql.txt':'5ba94c724b30908b485fe466ca0030c3c2181d23','app/database.py':'78f270b07d3e45aa616aeab1d1771ee4f6def4fd'}
BLOCK=('DATABASE_URL','COUPLEJUDGE_DATABASE_URL','SQLALCHEMY_DATABASE_URL','COUPLEJUDGE_MIGRATION_SQLITE_PATH','CJ_B4_CLI_URL','CJ_B4_CLI_RUN','CJ_B4_CLI_NONCE')
def need(ok,msg):
    if not ok: raise RuntimeError('STOP: '+msg)
def say(s): print(s,flush=True)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def manifest(p):return {f.relative_to(p).as_posix():digest(f) for f in p.rglob('*') if f.is_file()}
def blob(b):return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def load(p):
    s=importlib.util.spec_from_file_location('cj_'+p.stem,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
ENV=r'''import os,json,re,subprocess
from pathlib import Path
from alembic import context
from sqlalchemy import create_engine,event,pool
from sqlalchemy.engine import make_url
from app.models import Base
if any(os.getenv(k) for k in ('DATABASE_URL','COUPLEJUDGE_DATABASE_URL','SQLALCHEMY_DATABASE_URL','COUPLEJUDGE_MIGRATION_SQLITE_PATH')) or context.is_offline_mode():
    raise RuntimeError('STOP: ambient config or offline mode')
if not all(os.getenv(k) for k in ('CJ_B4_CLI_RUN','CJ_B4_CLI_NONCE','CJ_B4_CLI_URL')):raise RuntimeError('STOP: missing test authorization')
run=Path(os.environ['CJ_B4_CLI_RUN']).resolve(strict=True)
proof=json.loads((run/'cli_test_proof.json').read_text())
nonce=os.environ['CJ_B4_CLI_NONCE']
if not re.fullmatch(r'[a-f0-9]{32}',nonce) or proof['nonce']!=nonce or proof['backend']!=str(Path(__file__).resolve().parents[1]):raise RuntimeError('STOP: missing test authorization')
u=make_url(os.environ['CJ_B4_CLI_URL'])
if u.drivername=='sqlite+pysqlite':
    target=run/'cli_synthetic.sqlite3'
    if u.database!=str(target) or target.is_symlink() or u.host or u.query:raise RuntimeError('STOP: not owned SQLite file')
    e=create_engine(u,poolclass=pool.NullPool,hide_parameters=True)
    @event.listens_for(e,'connect')
    def fk(dbapi,record):dbapi.execute('PRAGMA foreign_keys=ON')
    marker='b4_3b1_synthetic'
elif u.drivername=='mysql+pymysql':
    p=json.loads((run/'owned_container.json').read_text())
    if not re.fullmatch(r'[a-f0-9]{64}',p['id']) or not re.fullmatch(r'btwn-b4-[a-f0-9]{14}',p['name']) or not re.fullmatch(r'btwn\.b4\.nonce=[a-f0-9]{32}',p['label']):raise RuntimeError('STOP: invalid proof')
    d=json.loads(subprocess.check_output(['docker','inspect',p['id']],timeout=30))[0];ports=d['NetworkSettings']['Ports']['3306/tcp']
    if not (d['Id']==p['id'] and d['Name']=='/'+p['name'] and d['Image']=='sha256:7dcddc01f13bab2f15cde676d44d01f61fc9f99fe7785e86196dfc07d358ae2b' and d['Config']['Labels'].get('btwn.b4.nonce')==p['label'].split('=',1)[1] and len(ports)==1 and ports[0]['HostIp']=='127.0.0.1' and u.port==int(ports[0]['HostPort']) and u.host=='127.0.0.1' and u.database=='btwn_b4_synthetic' and u.username=='btwn_b4_test' and dict(u.query)=={'charset':'utf8mb4'}):raise RuntimeError('STOP: not owned MySQL')
    e=create_engine(u,poolclass=pool.NullPool,hide_parameters=True,isolation_level='READ COMMITTED',connect_args={'connect_timeout':3,'read_timeout':20,'write_timeout':20})
    marker='b4_3b2_synthetic'
else:raise RuntimeError('STOP: unsupported dialect')
try:
    with e.connect() as c:
        if marker=='b4_3b2_synthetic':
            v,db,coll,mode,fk=c.exec_driver_sql('SELECT VERSION(),DATABASE(),@@collation_database,@@sql_mode,@@foreign_key_checks').one()
            m=re.match(r'8\.0\.(\d+)',v)
            if not (m and int(m.group(1))>=16 and db==u.database and coll=='utf8mb4_0900_bin' and 'STRICT_TRANS_TABLES' in mode.split(',') and fk==1):raise RuntimeError('STOP: MySQL settings')
            c.rollback()
        c.info[marker]=True
        if marker=='b4_3b1_synthetic':c.info['b4_cli_sqlite_file']=u.database
        context.configure(connection=c,target_metadata=Base.metadata,compare_type=True,render_as_batch=marker=='b4_3b1_synthetic',transactional_ddl=False)
        with context.begin_transaction():context.run_migrations()
finally:e.dispose()
'''
DISPATCH='''from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
from alembic import op
revision="0009_g01_unlink_lifecycle"
down_revision="0008_wechat_auth_sessions"
branch_labels=None
depends_on=None
def upgrade():
    kind=op.get_bind().dialect.name
    if kind not in ('sqlite','mysql'):raise RuntimeError('STOP: unsupported dialect')
    p=Path(__file__).resolve().parents[1]/('g01_'+kind+'_implementation.py')
    s=spec_from_file_location('g01_impl_'+kind,p);m=module_from_spec(s);s.loader.exec_module(m);m.upgrade()
def downgrade():raise RuntimeError('STOP: destructive downgrade prohibited')
'''
BOOT='''import sys,traceback
sys.path[:0]=sys.argv[1:4]
from alembic.config import main
try:main(argv=sys.argv[4:])
except Exception as exc:
    for f in traceback.extract_tb(exc.__traceback__):print(f'TRACE_LOCATION: {f.name}:{f.lineno}',file=sys.stderr)
    allowed=('STOP: missing test authorization','STOP: ambient config or offline mode','STOP: not owned SQLite file','STOP: not owned MySQL','STOP: destructive downgrade prohibited')
    print(str(exc) if str(exc) in allowed else 'STOP: '+type(exc).__name__,file=sys.stderr);sys.exit(2)
'''
def assemble(source,local,target):
    for k,h in HASHES.items():need(digest(source/k)==h,'component hash '+k)
    expected={**json.loads((source/'baseline.json').read_text()),**json.loads((source/'changes.json').read_text())}
    need(len(expected)==62 and manifest(source/'backend')==expected,'62 file baseline mismatch')
    for k,h in CONFIG.items():
        b=(local/k).read_bytes();need(blob(b)==h or blob(b.replace(b'\r\n',b'\n'))==h,'config hash '+k)
    shutil.copytree(source/'backend',target/'backend');b=target/'backend';m=b/'migrations'
    for k in ['alembic.ini','migrations/script.py.mako','requirements-mysql.txt','Dockerfile','.dockerignore']:shutil.copy2(local/k,b/k)
    (m/'env.py').write_bytes(ENV.encode())
    sql=(source/'migration.py').read_text();old='connection.engine.url.database != ":memory:"';need(sql.count(old)==2,'SQLite guard changed')
    sql=sql.replace(old,'(connection.engine.url.database != ":memory:" and connection.info.get("b4_cli_sqlite_file") != connection.engine.url.database)')
    (m/'g01_sqlite_implementation.py').write_bytes(sql.encode());shutil.copy2(source/'migration_mysql.py',m/'g01_mysql_implementation.py');(m/'versions/0009_g01_unlink_lifecycle.py').write_bytes(DISPATCH.encode())
    for p in b.rglob('*.py'):compile(p.read_bytes(),str(p),'exec')
    need(all(digest(b/k)==h for k,h in expected.items()),'baseline changed')
    (target/'cli_manifest.json').write_text(json.dumps(manifest(b),indent=2));say('PASS: CLI_CANDIDATE_BUILT_FROM_62_VERIFIED_FILES');return b

def exercise(engine,b,run,site,vendor,nonce):
    import sqlalchemy as sa
    from alembic.migration import MigrationContext
    kind=engine.dialect.name.upper();env=os.environ.copy();env.update(CJ_B4_CLI_RUN=str(run),CJ_B4_CLI_NONCE=nonce,CJ_B4_CLI_URL=engine.url.render_as_string(hide_password=False))
    def cli(name,*args,ok=True,override=None,reason=None):
        p=subprocess.run([sys.executable,'-I','-B','-u','-c',BOOT,str(site),str(vendor),str(b),'-c',str(b/'alembic.ini'),*args],cwd=b,env=env if override is None else override,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=120)
        safe=p.stdout if p.returncode==0 else '\n'.join(x for x in p.stderr.splitlines() if x.startswith(('TRACE_LOCATION:','STOP:')))
        (run/f'{kind.lower()}_{name}.txt').write_text(f'exit={p.returncode}\n'+safe,encoding='utf-8')
        if (p.returncode==0)!=ok:say('CLI_UNEXPECTED: '+kind+' '+name+' '+str(p.returncode)+' '+safe);raise RuntimeError('STOP: CLI result mismatch')
        if reason:need(reason in safe.splitlines(),'unexpected rejection reason: '+name)
        return p.stdout
    cli('missing_authorization','upgrade',OLD,ok=False,override=os.environ.copy(),reason='STOP: missing test authorization');bad=env.copy();bad['COUPLEJUDGE_DATABASE_URL']='forbidden';cli('ambient_rejected','upgrade',OLD,ok=False,override=bad,reason='STOP: ambient config or offline mode')
    cli('offline_rejected','upgrade',OLD,'--sql',ok=False,reason='STOP: ambient config or offline mode')
    bad=env.copy();bad['CJ_B4_CLI_URL']=engine.url.set(database=str(run/'not_owned.sqlite3') if kind=='SQLITE' else 'not_owned').render_as_string(hide_password=False)
    cli('wrong_target_rejected','upgrade',OLD,ok=False,override=bad,reason='STOP: not owned SQLite file' if kind=='SQLITE' else 'STOP: not owned MySQL')
    need(not (run/'not_owned.sqlite3').exists(),'wrong target created')
    with engine.connect() as c:need(not sa.inspect(c).get_table_names(),'refused CLI changed schema')
    say('PASS: '+kind+'_CLI_UNAUTHORIZED_AND_AMBIENT_REJECTED')
    heads=cli('heads','heads');need(HEAD in heads and heads.count('(head)')==1,'unexpected head');cli('upgrade_0008','upgrade',OLD)
    def uid(i):return UUID(int=i).hex
    def current(c):return MigrationContext.configure(c).get_current_heads()
    def snapshot(c,cols):
        q=engine.dialect.identifier_preparer.quote;return {t:sorted([tuple(r) for r in c.exec_driver_sql('SELECT '+','.join(q(x) for x in v)+' FROM '+q(t))],key=repr) for t,v in cols.items()}
    with engine.begin() as c:
        need(current(c)==(OLD,),'0008 not persisted')
        for i in range(1,5):c.execute(sa.text("INSERT INTO users(user_id,user_name,role,is_couple_linked,long_distance) VALUES(:id,'synthetic','user',:linked,0)"),dict(id=uid(i),linked=int(i<=2)))
        for i,a,z,status in [(11,1,2,'active'),(12,3,4,'unlinked')]:c.execute(sa.text('INSERT INTO couples(couple_id,partner_a_id,partner_b_id,status) VALUES(:id,:a,:z,:status)'),dict(id=uid(i),a=uid(a),z=uid(z),status=status))
        c.execute(sa.text("INSERT INTO decisions(case_id,created_by,couple_id,title,outcome_submitted,status) VALUES(:id,:a,:p,'synthetic',0,'created')"),dict(id=uid(21),a=uid(1),p=uid(11)))
        cols={t:[x['name'] for x in sa.inspect(c).get_columns(t)] for t in sa.inspect(c).get_table_names() if t!='alembic_version'};original=snapshot(c,cols)
    need(OLD in cli('current_0008','current'),'CLI current 0008');say('PASS: '+kind+'_CLI_0008_PERSISTED');cli('upgrade_head','upgrade','head');need(HEAD in cli('current_0009','current'),'CLI current 0009')
    with engine.connect() as c:
        need(current(c)==(HEAD,) and snapshot(c,cols)==original,'data or version changed');need(c.exec_driver_sql('SELECT user_id,couple_id,side FROM current_couple_memberships ORDER BY user_id').all()==[(uid(1),uid(11),'A'),(uid(2),uid(11),'B')],'members mismatch');allcols={t:[x['name'] for x in sa.inspect(c).get_columns(t)] for t in sa.inspect(c).get_table_names()};allrows=snapshot(c,allcols)
        if kind=='SQLITE':need(not c.exec_driver_sql('PRAGMA foreign_key_check').all(),'foreign key check')
    say('PASS: '+kind+'_CLI_0009_DATA_AND_MEMBERSHIP_PRESERVED');cli('repeat_head','upgrade','head');cli('downgrade','downgrade',OLD,ok=False,reason='STOP: destructive downgrade prohibited')
    with engine.connect() as c:need(current(c)==(HEAD,) and snapshot(c,allcols)==allrows,'repeat or downgrade changed rows')
    say('PASS: '+kind+'_CLI_REPEAT_AND_DOWNGRADE_GUARDS')

def main():
    root,site,vendor=[Path(x).resolve(strict=True) for x in sys.argv[1:4]];need(not any(os.getenv(k) for k in BLOCK),'ambient migration environment')
    source=root/'Development/Stage/B4_3B2_MYSQL_R2_20261125_212034_29f10f01';prev=root/'Testing/Runs/B4_3C2A_BACKUP_RESTORE_R3_20261125_213154_71cb28de/r3_gate_result.json';evidence=json.loads(prev.read_text(encoding='utf-8-sig'));need(all(evidence.get(k) is True for k in ('passed','semantic_schema_verified','backup_hashes_verified','container_cleanup_verified')),'R3 gate not verified')
    sys.path[:0]=[str(site),str(vendor)];import sqlalchemy as sa
    def git(*a):return subprocess.check_output(['git','-C',str(root),*a],text=True,timeout=30).strip()
    need(Path(git('rev-parse','--show-toplevel')).resolve()==root,'Git root mismatch');exclude=Path(git('rev-parse','--path-format=absolute','--git-path','info/exclude'));stamp=datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8];target=root/'Development/Stage'/('B4_3C2B_CLI_R1_'+stamp);run=root/'Testing/Runs'/('B4_3C2B_CLI_R1_'+stamp)
    for p in (target,run):
        relative=p.relative_to(root).as_posix()
        with exclude.open('a',encoding='ascii') as f:f.write('\n/'+relative+'/\n')
        need(subprocess.run(['git','-C',str(root),'check-ignore','--no-index','-q','--',relative+'/probe']).returncode==0,'Git exclusion');p.mkdir(parents=True,exist_ok=False)
    say('CANDIDATE_DIRECTORY: '+str(target));say('TEST_DIRECTORY: '+str(run));before=manifest(source);original_config={k:digest(root/'backend'/k) for k in CONFIG};runner_hash=digest(Path(__file__));shutil.copy2(__file__,run/'b4_3c2b_cli_r1.py');b=assemble(source,root/'backend',target);built=manifest(b);nonce=uuid4().hex;(run/'cli_test_proof.json').write_text(json.dumps({'nonce':nonce,'backend':str(b.resolve())}))
    report=dict(sqlite_cli_passed=False,mysql_cli_passed=False,container_removed=False,source_unchanged=False,candidate_unchanged=False,production_config_unchanged=False,production_cli_tested=False,production_migration_applied=False,release_status='V1_NO_GO')
    try:
        e=sa.create_engine(sa.engine.URL.create('sqlite+pysqlite',database=str(run/'cli_synthetic.sqlite3')))
        try:exercise(e,b,run,site,vendor,nonce)
        finally:e.dispose()
        report['sqlite_cli_passed']=True;owner=load(source/'run_mysql.py');need(not any(n.startswith(('btwn-b3-','btwn-b4-')) for n in owner.cmd('ps','-a','--format','{{.Names}}').stdout.splitlines()),'existing test containers');owner.test=lambda engine,backend,new:exercise(engine,b,run,site,vendor,nonce);sys.argv=[str(source/'run_mysql.py'),str(source),str(site),str(vendor),str(run)];owner.main();report['mysql_cli_passed']=json.loads((run/'result.json').read_text()).get('mysql_synthetic_passed') is True
    finally:
        if (run/'result.json').is_file():report['container_removed']=json.loads((run/'result.json').read_text()).get('container_removed') is True
        report['source_unchanged']=manifest(source)==before;report['candidate_unchanged']=manifest(b)==built and digest(run/'b4_3c2b_cli_r1.py')==runner_hash==digest(Path(__file__));report['production_config_unchanged']=all(digest(root/'backend'/k)==h for k,h in original_config.items());(run/'b4_3c2b_result.json').write_text(json.dumps(report,indent=2));say(json.dumps(report,indent=2))
    need(all(report[k] for k in ('sqlite_cli_passed','mysql_cli_passed','container_removed','source_unchanged','candidate_unchanged','production_config_unchanged')),'CLI gate failed');say('PASS: B4_3C2B_ISOLATED_CLI_GATE');say('G02_S2_P0_OPEN');say('V1_NO_GO')
if __name__=='__main__':
    try:main()
    except Exception as exc:
        for f in traceback.extract_tb(exc.__traceback__):print(f'TRACE_LOCATION: {Path(f.filename).name}:{f.lineno} in {f.name}',file=sys.stderr)
        print('STOP: '+type(exc).__name__,file=sys.stderr);sys.exit(2)
