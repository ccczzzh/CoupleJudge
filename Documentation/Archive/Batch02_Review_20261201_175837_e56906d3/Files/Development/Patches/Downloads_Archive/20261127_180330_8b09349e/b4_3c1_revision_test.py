"""B4.3C1: synthetic Alembic command API/version tracking, not deployment CLI."""
import hashlib, importlib.util, json, os, shutil, subprocess, sys, traceback
from pathlib import Path
from uuid import UUID

OLD='0008_wechat_auth_sessions'
HEAD='0009_g01_unlink_lifecycle'
HASHES={'baseline.json':'50552933acaee90d4d683fdec636efec044c5129ce13554ecde71fda0fdfda95','changes.json':'5633e2ee0e8aaa64f1ef90cf1a465937a82d4eb20d944a784c03d3d3686ea5ba','migration.py':'b85b007cfba2dd76b119402f46ea29a2683966affb1f8a6ece6635b1a905c261','migration_mysql.py':'5e7cb4eee0e7f62e3916272ac58413288cc74738e9c398286b15f3b65a6d7ca1','run_mysql.py':'9abb933311ecd8f9641b9efe4bb2d548f53a26c90a9f629682b52c30b48c4be0'}

def need(ok,msg):
    if not ok: raise RuntimeError('STOP: '+msg)
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def manifest(root): return {p.relative_to(root).as_posix():digest(p) for p in root.rglob('*') if p.is_file()}
def say(s): print(s,flush=True)
def uid(i): return UUID(int=i).hex

def prepare(backend,migration,folder):
    from alembic.config import Config
    from alembic.script import ScriptDirectory
    folder.mkdir(exist_ok=False)
    shutil.copytree(backend/'migrations/versions',folder/'versions')
    target=folder/'versions/0009_g01_unlink_lifecycle.py'
    need(not target.exists(),'0009 already exists')
    shutil.copy2(migration,target)
    (folder/'env.py').write_text('''from alembic import context
connection = context.config.attributes["connection"]
if context.is_offline_mode():
    raise RuntimeError("STOP: offline mode not supported by synthetic harness")
context.configure(connection=connection, transactional_ddl=False)
with context.begin_transaction():
    context.run_migrations()
''',encoding='utf-8')
    cfg=Config()
    cfg.set_main_option('script_location',str(folder).replace('%','%%'))
    graph=ScriptDirectory.from_config(cfg)
    need(graph.get_heads()==[HEAD] and len(list(graph.walk_revisions()))==9,'unexpected revision graph')
    return cfg

def exercise(engine,backend,migration,folder):
    import sqlalchemy as sa
    from alembic import command
    from alembic.migration import MigrationContext
    cfg=prepare(backend,migration,folder)
    kind=engine.dialect.name.upper()
    key='b4_3b1_synthetic' if kind=='SQLITE' else 'b4_3b2_synthetic'
    def upgrade(c,rev,marked=True):
        cfg.attributes['connection']=c
        c.info[key]=marked
        try: command.upgrade(cfg,rev)
        finally: cfg.attributes.pop('connection',None); c.info.pop(key,None)
    def current(c): return MigrationContext.configure(c).get_current_heads()
    def execute(c,sql,**params): return c.execute(sa.text(sql),params)
    def snapshot(c,columns=None):
        inspector=sa.inspect(c)
        if columns is None:
            columns={t:[x['name'] for x in inspector.get_columns(t)] for t in inspector.get_table_names() if t!='alembic_version'}
        quote=engine.dialect.identifier_preparer.quote
        return {t:sorted([tuple(row) for row in c.exec_driver_sql('SELECT '+','.join(quote(x) for x in cols)+' FROM '+quote(t))],key=repr) for t,cols in columns.items()}
    def seed(c):
        for i in range(1,9):
            execute(c,"INSERT INTO users (user_id,user_name,role,is_couple_linked,long_distance) VALUES (:id,:name,'user',:linked,0)",id=uid(i),name='合成用户 '+str(i),linked=int(i<=4))
        for i,a,b,status in [(11,1,2,'active'),(12,3,4,'paused'),(13,5,6,'unlinked'),(14,1,7,'unlinked')]:
            execute(c,'INSERT INTO couples (couple_id,partner_a_id,partner_b_id,status) VALUES (:id,:a,:b,:status)',id=uid(i),a=uid(a),b=uid(b),status=status)
        execute(c,"INSERT INTO couple_invites (invite_id,inviter_user_id,code_hash,status,created_at,expires_at) VALUES (:id,:a,:h,'pending','2026-01-01','2026-01-02')",id=uid(15),a=uid(8),h='c'*64)
        execute(c,"INSERT INTO notifications (notification_id,user_id,title,message,is_read) VALUES (:id,:a,:title,:msg,0)",id=uid(16),a=uid(1),title='合成通知',msg='legacy notice')
        for i,a,pair in [(21,1,11),(22,3,12),(23,5,13)]:
            execute(c,"INSERT INTO decisions (case_id,created_by,couple_id,title,outcome_submitted,status,final_choice,outcome_revision,recommendation_rule_version,invitation_status) VALUES (:id,:a,:p,:title,1,'completed','option_a',2,'v1','accepted')",id=uid(i),a=uid(a),p=uid(pair),title='合成决策 '+str(i))
        execute(c,'INSERT INTO compromise_records (compromise_id,case_id,compromising_user_id,supported_user_id,confirmed_revision) VALUES (:id,:case,:a,:b,2)',id=uid(31),case=uid(21),a=uid(1),b=uid(2))
        execute(c,"INSERT INTO outcome_reviews (case_id,user_id,confirmation,satisfaction_score) VALUES (:case,:a,'confirmed',5)",case=uid(21),a=uid(1))
        execute(c,"INSERT INTO outcome_revisions (case_id,revision,old_choice,new_choice,revised_by,reason,revised_at) VALUES (:case,2,'option_b','option_a',:a,'synthetic','2026-01-01')",case=uid(21),a=uid(1))
        execute(c,"INSERT INTO outcome_review_archives (case_id,revision,user_id,confirmation,satisfaction_score) VALUES (:case,1,:a,'disputed',2)",case=uid(21),a=uid(2))
        execute(c,"INSERT INTO decision_constraints (constraint_id,case_id,submitted_by,side,required_features,offered_features,budget_max_minor,currency) VALUES (:id,:case,:a,'A',:features,:features,1234,'GBP')",id=uid(41),case=uid(21),a=uid(1),features='["synthetic"]')
        execute(c,"INSERT INTO auth_sessions (session_id,user_id,token_hash,created_at,expires_at) VALUES (:id,:a,:h,'2026-01-01','2026-01-02')",id=uid(51),a=uid(1),h='d'*64)
    with engine.begin() as c:
        need(not sa.inspect(c).get_table_names(),'database not empty')
        upgrade(c,OLD)
        need(current(c)==(OLD,),'0008 revision missing')
        seed(c)
    with engine.connect() as c:
        need(current(c)==(OLD,),'0008 not persisted')
        cols={t:[x['name'] for x in sa.inspect(c).get_columns(t)] for t in sa.inspect(c).get_table_names() if t!='alembic_version'}
        original=snapshot(c,cols)
        need(len(original)==11 and all(original.values()),'historical fixture coverage incomplete')
    say('PASS: '+kind+'_0008_REVISION_AND_11_POPULATED_TABLES')
    with engine.begin() as c:
        execute(c,'UPDATE users SET is_couple_linked=0 WHERE user_id=:a',a=uid(1))
    # Deliberately committed invalid synthetic data; preflight must reject it without advancing revision.
    with engine.connect() as c:
        invalid=snapshot(c,cols)
    try:
        with engine.begin() as c: upgrade(c,HEAD)
    except RuntimeError as exc:
        need(str(exc)=='STOP: existing user linked flag is inconsistent','wrong preflight rejection')
    else: raise AssertionError('invalid legacy accepted')
    with engine.begin() as c:
        need(current(c)==(OLD,) and snapshot(c,cols)==invalid,'rejected migration changed version/data')
        need(set(sa.inspect(c).get_table_names())==set(cols)|{'alembic_version'},'rejected migration added table')
        need([x['name'] for x in sa.inspect(c).get_columns('couples')]==cols['couples'],'rejected migration added column')
        execute(c,'UPDATE users SET is_couple_linked=1 WHERE user_id=:a',a=uid(1))
        need(snapshot(c,cols)==original,'synthetic correction failed')
    say('PASS: '+kind+'_INVALID_LEGACY_REVISION_AND_SCHEMA_UNCHANGED')
    with engine.begin() as c: upgrade(c,HEAD)
    with engine.connect() as c:
        need(current(c)==(HEAD,) and snapshot(c,cols)==original,'0009 revision or old data mismatch')
        expected=[(uid(u),uid(co),s) for u,co,s in [(1,11,'A'),(2,11,'B'),(3,12,'A'),(4,12,'B')]]
        need(c.exec_driver_sql('SELECT user_id,couple_id,side FROM current_couple_memberships ORDER BY user_id').all()==expected,'current membership mismatch')
        need(c.exec_driver_sql('SELECT unlinked_at,unlink_method,version FROM couples').all()==[(None,None,0)]*4,'fabricated history')
        all_rows=snapshot(c)
        need(set(all_rows)==set(cols)|{'current_couple_memberships','couple_unlink_requests','couple_lifecycle_events','couple_operation_idempotency'},'unexpected schema')
        if kind=='SQLITE': need(not c.exec_driver_sql('PRAGMA foreign_key_check').all(),'foreign key check failed')
    say('PASS: '+kind+'_0009_REVISION_AND_ALL_LEGACY_ROWS_PRESERVED')
    with engine.begin() as c: upgrade(c,HEAD)
    with engine.connect() as c: need(current(c)==(HEAD,) and snapshot(c)==all_rows,'repeat upgrade changed data')
    say('PASS: '+kind+'_REPEAT_HEAD_NOOP')
    try:
        with engine.begin() as c:
            cfg.attributes['connection']=c
            try: command.downgrade(cfg,OLD)
            finally: cfg.attributes.pop('connection',None)
    except RuntimeError as exc: need(str(exc).startswith('STOP:'),'unexpected downgrade rejection')
    else: raise AssertionError('destructive downgrade accepted')
    with engine.connect() as c: need(current(c)==(HEAD,) and snapshot(c)==all_rows,'rejected downgrade changed data')
    say('PASS: '+kind+'_DESTRUCTIVE_DOWNGRADE_REJECTED')

def sqlite_test(backend,migration,folder):
    import sqlalchemy as sa
    engine=sa.create_engine('sqlite:///:memory:',poolclass=sa.pool.StaticPool)
    @sa.event.listens_for(engine,'connect')
    def enable_fk(dbapi,record): dbapi.execute('PRAGMA foreign_keys=ON')
    try: exercise(engine,backend,migration,folder)
    finally: engine.dispose()

def main():
    candidate,site,vendor,run=[Path(x).resolve(strict=True) for x in sys.argv[1:5]]
    need(not any(os.getenv(k) for k in ('DATABASE_URL','COUPLEJUDGE_DATABASE_URL','SQLALCHEMY_DATABASE_URL')),'preexisting database environment')
    need(not (run/'result.json').exists(),'run already used')
    sys.path[:0]=[str(vendor),str(site)]
    for name,h in HASHES.items(): need(digest(candidate/name)==h,'candidate component hash mismatch: '+name)
    backend=candidate/'backend'
    expected={**json.loads((candidate/'baseline.json').read_text()),**json.loads((candidate/'changes.json').read_text())}
    need(len(expected)==62 and manifest(backend)==expected,'backend baseline mismatch')
    before=manifest(candidate)
    report={'sqlite_revision_api_passed':False,'mysql_revision_api_passed':False,'candidate_unchanged':False,'container_removed':False,'production_cli_tested':False,'production_migration_applied':False,'backup_restore_tested':False,'release_status':'V1_NO_GO'}
    try:
        sqlite_test(backend,candidate/'migration.py',run/'sqlite_alembic')
        report['sqlite_revision_api_passed']=True
        # Reuse R2's exact, tested container creation and ownership cleanup, not its old test body.
        spec=importlib.util.spec_from_file_location('b4_r2_owner',candidate/'run_mysql.py')
        owner=importlib.util.module_from_spec(spec);spec.loader.exec_module(owner)
        need(not any(n.startswith(('btwn-b3-','btwn-b4-')) for n in owner.cmd('ps','-a','--format','{{.Names}}').stdout.splitlines()),'existing test container')
        owner.test=lambda engine,backend,new: exercise(engine,backend,candidate/'migration_mysql.py',run/'mysql_alembic')
        owner.main()
        raw=json.loads((run/'result.json').read_text())
        report['container_removed']=raw.get('container_removed') is True
        report['mysql_revision_api_passed']=raw.get('mysql_synthetic_passed') is True and report['container_removed']
        need(report['mysql_revision_api_passed'],'mysql revision harness failed')
    finally:
        report['candidate_unchanged']=manifest(candidate)==before
        if (run/'result.json').is_file():
            raw=json.loads((run/'result.json').read_text())
            report['container_removed']=raw.get('container_removed') is True
        (run/'b4_3c1_result.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        say(json.dumps(report,indent=2))
    need(all(report[k] for k in ('sqlite_revision_api_passed','mysql_revision_api_passed','candidate_unchanged','container_removed')),'C1 gate failed')
    say('PASS: B4_3C1_SYNTHETIC_ALEMBIC_REVISION_GATE')
    say('G02_S2_P0_OPEN');say('V1_NO_GO')

if __name__=='__main__':
    try: main()
    except Exception as exc:
        for frame in traceback.extract_tb(exc.__traceback__):
            print(f'TRACE_LOCATION: {Path(frame.filename).name}:{frame.lineno} in {frame.name}',file=sys.stderr)
        print('STOP: '+type(exc).__name__,file=sys.stderr)
        sys.exit(2)
