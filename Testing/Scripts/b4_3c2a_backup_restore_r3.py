"""B4.3C2A R3: narrow MySQL DDL equivalence plus effective metadata; not deployment CLI."""
import sqlite3, re, hashlib, importlib.util, json, os, shutil, subprocess, sys, traceback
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


def mysql_schema_canonical(records):
    """Only normalize the exact observed redundant charset clause on matching table defaults."""
    result=[]
    column=re.compile(r"^(\s+`(?:``|[^`])+`\s+(?:(?:char|varchar)\(\d+\)|(?:tiny|medium|long)?text)) CHARACTER SET utf8mb4( COLLATE utf8mb4_0900_bin(?:\s|,|$).*)$")
    for record in records:
        values=tuple(record)
        if len(values)==2 and isinstance(values[1],str):
            lines=values[1].split('\n')
            if (lines[0].startswith('CREATE TABLE `')
                and lines[-1].startswith(') ENGINE=')
                and re.search(r'\bDEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_bin(?:\s|$)',lines[-1])):
                lines=[column.sub(r'\1\2',line) for line in lines]
                values=(values[0],'\n'.join(lines))
        result.append(values)
    return result

def mysql_metadata(c):
    # Effective definitions, independent of SHOW CREATE TABLE formatting.
    queries={
        'database': """SELECT DEFAULT_CHARACTER_SET_NAME, DEFAULT_COLLATION_NAME
            FROM information_schema.SCHEMATA WHERE SCHEMA_NAME=DATABASE()""",
        'tables': """SELECT TABLE_NAME, TABLE_TYPE, ENGINE, ROW_FORMAT, TABLE_COLLATION,
            CREATE_OPTIONS, TABLE_COMMENT FROM information_schema.TABLES
            WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME""",
        'columns': """SELECT TABLE_NAME, COLUMN_NAME, ORDINAL_POSITION, COLUMN_TYPE,
            IS_NULLABLE, COLUMN_DEFAULT, CHARACTER_SET_NAME, COLLATION_NAME,
            CHARACTER_MAXIMUM_LENGTH, CHARACTER_OCTET_LENGTH, NUMERIC_PRECISION,
            NUMERIC_SCALE, DATETIME_PRECISION, COLUMN_KEY, EXTRA, COLUMN_COMMENT,
            GENERATION_EXPRESSION FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME, ORDINAL_POSITION""",
        'triggers': """SELECT TRIGGER_NAME, EVENT_MANIPULATION, EVENT_OBJECT_TABLE,
            ACTION_ORDER, ACTION_CONDITION, ACTION_STATEMENT, ACTION_ORIENTATION,
            ACTION_TIMING, SQL_MODE, DEFINER, CHARACTER_SET_CLIENT,
            COLLATION_CONNECTION, DATABASE_COLLATION FROM information_schema.TRIGGERS
            WHERE TRIGGER_SCHEMA=DATABASE() ORDER BY TRIGGER_NAME"""
    }
    return {k:[tuple(row) for row in c.exec_driver_sql(q)] for k,q in queries.items()}

def normalization_selftest():
    before='CREATE TABLE `t` (\n  `id` char(32) COLLATE utf8mb4_0900_bin NOT NULL,\n  `note` text COLLATE utf8mb4_0900_bin\n) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_bin'
    after=before.replace(' COLLATE utf8mb4_0900_bin',' CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin',2)
    def norm(text): return mysql_schema_canonical([('t',text)])
    need(norm(before)==norm(after),'allowed normalization selftest failed')
    for changed in [
        after.replace('char(32)','char(33)'),
        after.replace('NOT NULL','DEFAULT NULL'),
        after.replace('CHARACTER SET utf8mb4','CHARACTER SET utf8mb3',1),
        after.replace('COLLATE utf8mb4_0900_bin','COLLATE utf8mb4_bin',1),
        after.replace('DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_bin','DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin'),
        after.replace(') ENGINE=', '  , CHECK (1=1)\n) ENGINE='),
    ]:
        need(norm(before)!=norm(changed),'normalization masked a substantive difference')
    say('PASS: MYSQL_NARROW_SCHEMA_NORMALIZATION_SELFTEST')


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

def exercise(engine,backend,migration,folder,run):
    import sqlalchemy as sa
    from alembic import command
    from alembic.migration import MigrationContext
    cfg=prepare(backend,migration,folder)
    kind=engine.dialect.name.upper()
    key='b4_3b1_synthetic' if kind=='SQLITE' else 'b4_3b2_synthetic'
    def upgrade(c,rev):
        cfg.attributes['connection']=c
        c.info[key]=True
        try: command.upgrade(cfg,rev)
        finally: cfg.attributes.pop('connection',None); c.info.pop(key,None)
    def current(c): return MigrationContext.configure(c).get_current_heads()
    def execute(c,sql,**params): return c.execute(sa.text(sql),params)
    def snapshot(c,columns=None):
        inspector=sa.inspect(c)
        if columns is None:
            columns={t:[x['name'] for x in inspector.get_columns(t)] for t in inspector.get_table_names()}
        quote=engine.dialect.identifier_preparer.quote
        return {t:sorted([tuple(row) for row in c.exec_driver_sql('SELECT '+','.join(quote(x) for x in cols)+' FROM '+quote(t))],key=repr) for t,cols in columns.items()}
    def schema(c):
        if kind=='SQLITE':
            return c.exec_driver_sql("SELECT type,name,tbl_name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name").all()
        return [(t,c.exec_driver_sql('SHOW CREATE TABLE '+engine.dialect.identifier_preparer.quote(t)).one()[1]) for t in sorted(sa.inspect(c).get_table_names())]+c.exec_driver_sql("SELECT TRIGGER_NAME,ACTION_STATEMENT FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=DATABASE() ORDER BY TRIGGER_NAME").all()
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
        seed(c)
    with engine.connect() as c:
        need(current(c)==(OLD,),'0008 not persisted')
        cols={t:[x['name'] for x in sa.inspect(c).get_columns(t)] for t in sa.inspect(c).get_table_names() if t!='alembic_version'}
        original=snapshot(c)
        old_schema=schema(c)
        old_metadata=mysql_metadata(c) if kind=="MYSQL" else None
        need(len(cols)==11 and all(original.values()),'fixture coverage incomplete')
    backup=run/('sqlite_0008_backup.sqlite3' if kind=='SQLITE' else 'mysql_0008_backup.sql')
    need(not backup.exists(),'backup already exists')
    def owned_id():
        proof=json.loads((run/'owned_container.json').read_text())
        cid=proof['id'];name=proof['name'];label=proof['label']
        need(re.fullmatch(r'[a-f0-9]{64}',cid) and re.fullmatch(r'btwn-b4-[a-f0-9]{14}',name) and re.fullmatch(r'btwn\.b4\.nonce=[a-f0-9]{32}',label),'invalid ownership proof')
        d=json.loads(subprocess.check_output(['docker','inspect',cid],timeout=30))[0]
        need(d['Id']==cid and d['Name']=='/'+name and d['Image']==proof['image'] and d['Config']['Labels'].get('btwn.b4.nonce')==label.split('=',1)[1],'container ownership mismatch')
        port=d['NetworkSettings']['Ports']['3306/tcp']
        need(len(port)==1 and port[0]['HostIp']=='127.0.0.1' and int(port[0]['HostPort'])==engine.url.port and engine.url.database=='btwn_b4_synthetic' and engine.url.host=='127.0.0.1','unexpected connection target')
        return cid
    def docker_sql(shell,**kwargs):
        cid=owned_id()
        # Credentials remain inside the disposable container. Never print stderr or SQL.
        p=subprocess.run(['docker','exec','-i',cid,'sh','-c',shell],stderr=subprocess.PIPE,timeout=90,**kwargs)
        need(p.returncode==0,'owned container backup/restore command failed')
    if kind=='SQLITE':
        with engine.connect() as c:
            with sqlite3.connect(str(backup)) as target:
                c.connection.driver_connection.backup(target)
    else:
        with backup.open('xb') as f:
            docker_sql('MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysqldump -uroot --single-transaction --no-tablespaces --set-gtid-purged=OFF --column-statistics=0 --skip-dump-date --add-drop-database --databases btwn_b4_synthetic',stdout=f)
    need(backup.stat().st_size>0,'empty backup')
    backup_hash=digest(backup)
    hash_path=run/(kind.lower()+'_backup_sha256.txt')
    with hash_path.open('x',encoding='ascii') as f:
        f.write(backup_hash+'  '+backup.name+'\n')
    say('PASS: '+kind+'_0008_BACKUP_CREATED')
    class InjectedFailure(RuntimeError): pass
    hit=[]
    def fault(conn,cursor,statement,parameters,context,executemany):
        normalized=' '.join(statement.lower().replace('`','').replace('"','').split())
        if re.match(r'^alter table couples add (?:column )?unlinked_at\b',normalized):
            hit.append(True)
            raise InjectedFailure('synthetic failure after first DDL')
    sa.event.listen(engine,'after_cursor_execute',fault)
    try:
        try:
            with engine.begin() as c: upgrade(c,HEAD)
        except InjectedFailure: pass
        else: raise AssertionError('fault not raised')
    finally: sa.event.remove(engine,'after_cursor_execute',fault)
    need(hit==[True],'fault not triggered once')
    with engine.connect() as c:
        need(current(c)==(OLD,),'failed migration advanced revision')
        after_cols=[x['name'] for x in sa.inspect(c).get_columns('couples')]
        if kind=='MYSQL': need('unlinked_at' in after_cols and 'unlink_method' not in after_cols,'expected partial MySQL DDL absent')
    say('PASS: '+kind+'_INJECTED_DDL_FAILURE_REVISION_UNCHANGED')
    need(digest(backup)==backup_hash,'backup hash changed')
    if kind=='SQLITE':
        with engine.connect() as c:
            with sqlite3.connect(str(backup)) as source:
                source.backup(c.connection.driver_connection)
    else:
        engine.dispose()
        with backup.open('rb') as f:
            docker_sql('MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql -uroot',stdin=f,stdout=subprocess.DEVNULL)
    with engine.connect() as c:
        # Evaluate independently; never short-circuit diagnostics or relax the gate.
        restored_revision=current(c)
        restored_rows=snapshot(c)
        restored_schema=schema(c)
        revision_ok=restored_revision==(OLD,)
        rows_ok=restored_rows==original
        raw_schema_ok=restored_schema==old_schema
        metadata_ok=None
        metadata_differences=[]
        canonical_ok=raw_schema_ok
        if kind=='MYSQL':
            restored_metadata=mysql_metadata(c)
            metadata_differences=[k for k in old_metadata if old_metadata[k]!=restored_metadata[k]]
            metadata_ok=not metadata_differences
            canonical_ok=mysql_schema_canonical(restored_schema)==mysql_schema_canonical(old_schema)
            schema_ok=canonical_ok and metadata_ok
            (run/'mysql_effective_metadata_comparison.json').write_text(json.dumps({
                'equal':metadata_ok, 'different_sections':metadata_differences,
                'before':old_metadata, 'after':restored_metadata,
            },indent=2,default=str),encoding='utf-8')
        else:
            schema_ok=raw_schema_ok
        table_names=sorted(set(original)|set(restored_rows))
        row_differences=[{
            'table':t,
            'before_count':len(original[t]) if t in original else None,
            'after_count':len(restored_rows[t]) if t in restored_rows else None,
            'before_row_digest':hashlib.sha256(repr(original[t]).encode('utf-8')).hexdigest() if t in original else None,
            'after_row_digest':hashlib.sha256(repr(restored_rows[t]).encode('utf-8')).hexdigest() if t in restored_rows else None,
        } for t in table_names if original.get(t)!=restored_rows.get(t)]
        import difflib
        # All DDL here comes from isolated synthetic schemas, not a live user database.
        def schema_lines(records):
            lines=[]
            for record in records:
                for value in tuple(record):
                    lines.extend(str(value).splitlines() or [''])
                lines.append('--- END SCHEMA OBJECT ---')
            return lines
        schema_diff=list(difflib.unified_diff(schema_lines(old_schema),schema_lines(restored_schema),fromfile='before_restore',tofile='after_restore',lineterm=''))
        diag={
            'revision_equal':revision_ok,
            'expected_revision':OLD,
            'observed_revisions':list(restored_revision),
            'rows_equal':rows_ok,
            'schema_equal':schema_ok,
            'raw_schema_equal':raw_schema_ok,
            'canonical_schema_equal':canonical_ok,
            'effective_mysql_metadata_equal':metadata_ok,
            'metadata_different_sections':metadata_differences,
            'row_differences':row_differences,
            'schema_diff_lines':len(schema_diff),
            'backup_sha256':backup_hash,
        }
        (run/(kind.lower()+'_restore_diagnostics.json')).write_text(json.dumps(diag,indent=2),encoding='utf-8')
        (run/(kind.lower()+'_schema_diff.txt')).write_text('\n'.join(schema_diff),encoding='utf-8')
        say('RESTORE_DIAGNOSTICS '+kind+' '+json.dumps(diag))
        if schema_diff:
            say('SCHEMA_DIFF '+kind+'\n'+'\n'.join(schema_diff[:200]))
            if len(schema_diff)>200: say('SCHEMA_DIFF_TRUNCATED: see full local diff')
        need(revision_ok and rows_ok and schema_ok,'restored schema/data/revision mismatch')
        if kind=='MYSQL':
            say('PASS: MYSQL_NARROW_DDL_EQUIVALENCE')
            say('PASS: MYSQL_EFFECTIVE_METADATA_UNCHANGED')
        if kind=='SQLITE': need(not c.exec_driver_sql('PRAGMA foreign_key_check').all(),'restore FK check failed')
    say('PASS: '+kind+'_RESTORED_0008_SCHEMA_AND_ALL_ROWS')
    with engine.begin() as c: upgrade(c,HEAD)
    with engine.connect() as c:
        need(current(c)==(HEAD,) and snapshot(c,cols)=={t:original[t] for t in cols},'recovery upgrade mismatch')
        expected=[(uid(u),uid(co),s) for u,co,s in [(1,11,'A'),(2,11,'B'),(3,12,'A'),(4,12,'B')]]
        need(c.exec_driver_sql('SELECT user_id,couple_id,side FROM current_couple_memberships ORDER BY user_id').all()==expected,'membership mismatch')
        if kind=='SQLITE': need(not c.exec_driver_sql('PRAGMA foreign_key_check').all(),'upgrade FK check failed')
    need(digest(backup)==backup_hash,'backup hash changed after restore')
    say('PASS: '+kind+'_REUPGRADE_AFTER_RESTORE')
    need(hash_path.read_text(encoding='ascii')==backup_hash+'  '+backup.name+'\n','backup hash record changed')

def sqlite_test(backend,migration,folder,run):
    import sqlalchemy as sa
    engine=sa.create_engine('sqlite:///:memory:',poolclass=sa.pool.StaticPool)
    @sa.event.listens_for(engine,'connect')
    def enable_fk(dbapi,record): dbapi.execute('PRAGMA foreign_keys=ON')
    try: exercise(engine,backend,migration,folder,run)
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
    report={'sqlite_backup_restore_passed':False,'mysql_backup_restore_passed':False,'candidate_unchanged':False,'container_removed':False,'production_cli_tested':False,'production_migration_applied':False,'release_status':'V1_NO_GO'}
    try:
        normalization_selftest()
        sqlite_test(backend,candidate/'migration.py',run/'sqlite_alembic',run)
        report['sqlite_backup_restore_passed']=True
        # Reuse R2's exact, tested container creation and ownership cleanup, not its old test body.
        spec=importlib.util.spec_from_file_location('b4_r2_owner',candidate/'run_mysql.py')
        owner=importlib.util.module_from_spec(spec);spec.loader.exec_module(owner)
        need(not any(n.startswith(('btwn-b3-','btwn-b4-')) for n in owner.cmd('ps','-a','--format','{{.Names}}').stdout.splitlines()),'existing test container')
        owner.test=lambda engine,backend,new: exercise(engine,backend,candidate/'migration_mysql.py',run/'mysql_alembic',run)
        owner.main()
        raw=json.loads((run/'result.json').read_text())
        report['container_removed']=raw.get('container_removed') is True
        report['mysql_backup_restore_passed']=raw.get('mysql_synthetic_passed') is True and report['container_removed']
        need(report['mysql_backup_restore_passed'],'mysql revision harness failed')
    finally:
        report['candidate_unchanged']=manifest(candidate)==before
        if (run/'result.json').is_file():
            raw=json.loads((run/'result.json').read_text())
            report['container_removed']=raw.get('container_removed') is True
        (run/'b4_3c2a_result.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        say(json.dumps(report,indent=2))
    need(all(report[k] for k in ('sqlite_backup_restore_passed','mysql_backup_restore_passed','candidate_unchanged','container_removed')),'C2A gate failed')
    say('PASS: B4_3C2A_SYNTHETIC_BACKUP_RESTORE_GATE')
    say('G02_S2_P0_OPEN');say('V1_NO_GO')

if __name__=='__main__':
    try: main()
    except Exception as exc:
        for frame in traceback.extract_tb(exc.__traceback__):
            print(f'TRACE_LOCATION: {Path(frame.filename).name}:{frame.lineno} in {frame.name}',file=sys.stderr)
        print('STOP: '+type(exc).__name__,file=sys.stderr)
        sys.exit(2)
