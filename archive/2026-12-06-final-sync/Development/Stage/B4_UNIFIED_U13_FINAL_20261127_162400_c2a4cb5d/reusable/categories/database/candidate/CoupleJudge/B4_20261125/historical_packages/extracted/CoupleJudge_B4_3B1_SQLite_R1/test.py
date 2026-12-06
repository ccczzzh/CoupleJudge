import sys,importlib.util,pathlib
from uuid import UUID
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy.exc import IntegrityError

def load(p):
    spec=importlib.util.spec_from_file_location('migration_'+p.stem,p)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def run(backend, migration):
    paths=sorted((backend/'migrations/versions').glob('*.py'))
    assert len(paths)==8
    modules=[load(p) for p in paths];new=load(migration)
    assert modules[0].down_revision is None and all(b.down_revision==a.revision for a,b in zip(modules,modules[1:])) and new.down_revision==modules[-1].revision
    def seed(c, invalid=None):
        for i in range(1,9):
            c.execute(sa.text('INSERT INTO users (user_id,user_name,role,is_couple_linked,long_distance) VALUES (:id,:name,\'user\',:linked,0)'),dict(id=UUID(int=i).hex,name='synthetic',linked=int(i<=4 and not (invalid=='flag' and i==1))))
        for i,a,b,status in [(11,1,2,'active'),(12,3,4,'paused'),(13,5,6,'unlinked')]+([(14,1,7,'active')] if invalid=='duplicate' else []):
            c.execute(sa.text('INSERT INTO couples (couple_id,partner_a_id,partner_b_id,status) VALUES (:id,:a,:b,:status)'),dict(id=UUID(int=i).hex,a=UUID(int=a).hex,b=UUID(int=b).hex,status=status))
        c.execute(sa.text("INSERT INTO decisions (case_id,created_by,couple_id,title,outcome_submitted,status) VALUES (:id,:a,:c,'synthetic',0,'created')"),dict(id=UUID(int=21).hex,a=UUID(int=1).hex,c=UUID(int=11).hex))
    def invoke(c, m):
        with Operations.context(MigrationContext.configure(c)):m.upgrade()
    def reject(c, sql):
        try:
            with c.begin_nested():c.exec_driver_sql(sql)
        except IntegrityError:return
        raise AssertionError('invalid SQL accepted: '+sql)
    def check(v,msg):
        if not v:raise AssertionError(msg)
    for case in ['normal','duplicate','flag','unmarked']:
        eng=sa.create_engine('sqlite:///:memory:')
        with eng.begin() as c:
            c.exec_driver_sql('PRAGMA foreign_keys=ON')
            for m in modules:invoke(c,m)
            seed(c,case)
            tables=set(sa.inspect(c).get_table_names()); cols=[v['name'] for v in sa.inspect(c).get_columns('couples')]
            before={t:c.exec_driver_sql('SELECT * FROM '+t+' ORDER BY 1').all() for t in tables}
            if case!='unmarked':c.info['b4_3b1_synthetic']=True
            if case!='normal':
                try:invoke(c,new)
                except RuntimeError as e:check(str(e).startswith('STOP:'),'wrong exception')
                else:raise AssertionError('expected rejection')
                check(set(sa.inspect(c).get_table_names())==tables and [v['name'] for v in sa.inspect(c).get_columns('couples')]==cols,'DDL on reject')
                check(all(c.exec_driver_sql('SELECT * FROM '+t+' ORDER BY 1').all()==v for t,v in before.items()),'data modified on reject')
                print('PASS: REJECT_'+case.upper());continue
            invoke(c,new)
            check(c.exec_driver_sql('SELECT COUNT(*) FROM current_couple_memberships').scalar()==4,'membership count')
            check(c.exec_driver_sql('SELECT user_id,couple_id,side FROM current_couple_memberships ORDER BY user_id').all()==[(UUID(int=u).hex,UUID(int=co).hex,s) for u,co,s in [(1,11,'A'),(2,11,'B'),(3,12,'A'),(4,12,'B')]],'mapping')
            check(all(c.exec_driver_sql('SELECT * FROM '+t+' ORDER BY 1').all()==v for t,v in before.items() if t!='couples'),'old data changed')
            check(c.exec_driver_sql('SELECT '+','.join(cols)+' FROM couples ORDER BY 1').all()==before['couples'],'old couples changed')
            check(c.exec_driver_sql('SELECT unlinked_at,unlink_method,version FROM couples').all()==[(None,None,0)]*3,'invented metadata')
            cid=UUID(int=11).hex;terminal=UUID(int=13).hex
            reject(c,f"UPDATE couples SET status='unlinked', unlinked_at='2026-01-01', version=1 WHERE couple_id='{cid}'")
            reject(c,f"UPDATE couples SET status='active' WHERE couple_id='{terminal}'")
            reject(c,f"UPDATE couples SET version=-1 WHERE couple_id='{cid}'")
            reject(c,f"UPDATE couples SET status='unlinked',unlinked_at='2026-01-01',unlink_method='safety',version=2 WHERE couple_id='{cid}'")
            c.exec_driver_sql(f"UPDATE couples SET status='unlinked',unlinked_at='2026-01-01',unlink_method='safety',version=1 WHERE couple_id='{cid}'")
            reject(c,f"UPDATE couples SET version=2 WHERE couple_id='{cid}'")
            check(c.exec_driver_sql('PRAGMA foreign_key_check').all()==[],'FK violations')
            print('PASS: FULL_0001_TO_0009_SYNTHETIC_SQLITE_CHAIN_AND_LEGACY_DATA')
        eng.dispose()
    print('PASS: B4_3B1_SYNTHETIC_SQLITE_TESTS')
if __name__=='__main__':run(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
