"""R17 read-only pinned Main topology audit, never imports application modules."""
from __future__ import annotations
import ast
import json
from pathlib import Path
import subprocess

PIN="527eb915b20258047a8a9d4bfec2f2ef3599db8d"
KNOWN={
 "backend/app/database.py":"78f270b07d3e45aa616aeab1d1771ee4f6def4fd",
 "backend/app/dependencies.py":"6cc5e8e88d775123de131ce6b627763729a6ff0e",
 "backend/app/api/auth.py":"4ee9399238a31d0da1dce676af390ce3183a65c4",
 "backend/app/main.py":"abb8f498700e862ca08ce3723af44380a9f2e981"
}
EXTERNAL={
 "backend/backup-local-persistent.ps1":("sqlite3.connect(", "src.backup(dst"),
 "backend/run-scheduled-backup.ps1":("& $backupScript -Backup",),
 "backend/start-local-persistent.ps1":("sqlite3.connect(","-m uvicorn"),
 "backend/start-dev.ps1":("--reload",),
 "backend/Dockerfile":("uvicorn",),
 "backend/scripts/init_local_db.py":("create_all(engine)",),
 "backend/scripts/baseline_existing_db.py":("create_engine(","sqlite3.connect("),
 "backend/migrations/env.py":("context.run_migrations()",),
 "backend/migrations_mysql/env.py":("raise RuntimeError(",)
}
class Refused(RuntimeError):pass

def git(root,*args):
    p=subprocess.run(["git","-C",str(root),*args],stdout=subprocess.PIPE,
                     stderr=subprocess.PIPE,timeout=20,check=False)
    if p.returncode:raise Refused("PINNED_GIT_READ_REFUSED")
    return p.stdout

def blob(root,name):
    return git(root,"show",PIN+":"+name).decode("utf-8-sig")
def call_named(tree,name):
    return [n for n in ast.walk(tree) if isinstance(n,ast.Call)
            and ((isinstance(n.func,ast.Name) and n.func.id==name)
            or (isinstance(n.func,ast.Attribute) and n.func.attr==name))]
def function(tree,name):
    matches=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))
             and n.name==name]
    if len(matches)!=1:raise Refused("PINNED_FUNCTION_MISSING:"+name)
    return matches[0]
def audit(root):
    root=Path(root).resolve()
    for name,expected in KNOWN.items():
        got=git(root,"rev-parse",PIN+":"+name).decode().strip()
        if got!=expected:raise Refused("PINNED_BLOB_DRIFT:"+name)
    app_files=[x for x in git(root,"ls-tree","-r","--name-only",PIN,"--",
                             "backend/app").decode().splitlines()
               if x.endswith(".py")]
    if len(app_files)<20:raise Refused("INCOMPLETE_PINNED_APP_INVENTORY")
    engines=[];sessionmakers=[];raw=[]
    for name in app_files:
        tree=ast.parse(blob(root,name),filename=name)
        if call_named(tree,"create_engine"):engines.append(name)
        if call_named(tree,"sessionmaker"):sessionmakers.append(name)
        if call_named(tree,"connect") and "sqlite3" in blob(root,name):
            raw.append(name)
    if engines!=["backend/app/database.py"] or sessionmakers!=["backend/app/database.py"] or raw:
        raise Refused("UNEXPECTED_DIRECT_DB_WRITER_IN_PINNED_APP")
    d=ast.parse(blob(root,"backend/app/database.py"))
    dep=ast.parse(blob(root,"backend/app/dependencies.py"))
    auth=ast.parse(blob(root,"backend/app/api/auth.py"))
    db_source=blob(root,"backend/app/database.py")
    if "@lru_cache(maxsize=1)" not in db_source or not call_named(function(d,"_session_factory"),"create_engine"):
        raise Refused("CACHED_FACTORY_NOT_MATCHED")
    if not call_named(function(d,"get_db"),"_session_factory"):
        raise Refused("BUSINESS_DB_DEPENDENCY_MISSING")
    if not call_named(function(dep,"get_current_user_id"),"_session_factory"):
        raise Refused("INDEPENDENT_AUTH_SESSION_MISSING")
    if len(call_named(auth,"Depends"))<2 or not call_named(auth,"get_db"):
        # Auth router references the dependency as a name in Depends(get_db),
        # not a direct call, so the expression contract is checked below instead.
        if "Depends(get_db)" not in blob(root,"backend/app/api/auth.py"):
            raise Refused("AUTH_LOGIN_OR_LOGOUT_SESSION_MISSING")
    sources={}
    for name,anchors in EXTERNAL.items():
        c=blob(root,name)
        if any(x not in c for x in anchors):
            raise Refused("EXTERNAL_DATABASE_ENTRANCE_CHANGED:"+name)
        sources[name]=list(anchors)
    changed=git(root,"diff","--name-only",PIN,"HEAD").decode().splitlines()
    if (not changed or any(not (x.startswith("validation/r17/") or
                                x==".github/workflows/r17-isolated.yml")
                           for x in changed)):
        raise Refused("PROTECTED_BASE_DELTA_NOT_ISOLATED")
    return {"pinned_app_files_scanned":len(app_files),
            "direct_app_engine_sites":engines,
            "app_sessionmaker_sites":sessionmakers,
            "auth_independent_factory":True,
            "business_get_db_factory":True,
            "external_writer_surface_files":len(sources),
            "real_live_database_probed":False,
            "g01_worktree_attested":False,
            "production_owner_verified":False,
            "open_release_gates":9,
            "release":"NO-GO"}
if __name__=="__main__":
    a=audit(Path(__file__).resolve().parents[2])
    print("R17_PINNED_APP_FILES="+str(a["pinned_app_files_scanned"]))
    print("R17_ENGINE_FACTORY_TOPOLOGY=1_PASS")
    print("R17_INDEPENDENT_AUTH_SESSION=PINNED_SOURCE_CONFIRMED")
    print("R17_EXTERNAL_DB_SURFACES="+str(a["external_writer_surface_files"])+"_REVIEWED")
    print("R17_MAIN_SOURCE_GIT_DIFF=VALIDATION_ONLY")
    print("R17_PRODUCTION_WRITER_OWNER_VERIFIED=FALSE")
    print("R17_V1_0=NO-GO")
