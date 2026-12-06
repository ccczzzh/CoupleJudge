import os,json,re,subprocess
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
