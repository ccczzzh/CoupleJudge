import importlib, importlib.metadata as md, json, os, pathlib, site, sys
p = pathlib.Path
venv, expected_base, candidate = map(lambda s: p(s).resolve(), sys.argv[1:4])
assert p(sys.executable).resolve() == (venv/'Scripts'/'python.exe').resolve(), 'venv launcher identity'
assert p(sys.prefix).resolve() == venv and p(sys.base_prefix).resolve() == expected_base.parent, 'prefix identity'
assert p(sys._base_executable).resolve() == expected_base, 'base executable identity'
assert tuple(sys.version_info[:3]) == (3,13,15), 'base version mismatch'
assert sys.flags.isolated and not site.ENABLE_USER_SITE and sys.flags.dont_write_bytecode, 'isolation flags'
assert not any(k.upper().startswith(('COUPLEJUDGE','MYSQL','POSTGRES','DATABASE','DB_','PYTHONPATH','PYTHONHOME')) for k in os.environ), 'unexpected ambient DB/Python environment'
site_root = (venv/'Lib'/'site-packages').resolve()
for entry in sys.path:
    if not entry: raise RuntimeError('empty import path')
    q=p(entry).resolve()
    assert q.is_relative_to(venv) or q.is_relative_to(expected_base.parent), 'external import path'
    if q.is_relative_to(expected_base.parent) and not q.is_relative_to(venv):
        assert 'site-packages' not in [v.lower() for v in q.parts], 'system site-packages'
expected={'sqlalchemy':'2.1.4','fastapi':'0.143.1','uvicorn':'0.54.0','httpx':'0.28.1','alembic':'1.20.0'}
for name, version in expected.items():
    assert md.version(name)==version, 'dependency metadata changed: '+name
    module=importlib.import_module(name)
    assert p(module.__file__).resolve().is_relative_to(site_root), 'dependency origin: '+name
    print('IMPORT_PASS='+name+'=='+version)
assert not any(k.startswith('app.') or k=='app' for k in sys.modules), 'unexpected product import'
print(json.dumps({'python_version':sys.version,'prefix':str(venv),'base_executable':str(expected_base),'isolated':True,'database_environment':'ABSENT','imports':expected}))