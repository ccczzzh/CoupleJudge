"""P1C-1 run ACTUAL original entrypoints and assert they fail before any DB I/O.

No database, backup, production server or migration is ever opened.
Every test uses fake (nonexistent) TEMP file names and tests the original
PowerShell scripts / Python modules directly, never a replacement wrapper.
"""
from __future__ import annotations

import ast
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
BACKEND=ROOT/"backend"
DENIAL="BTWN_P1C_ENTRYPOINT_DENIED_NO_APPROVED_COORDINATOR"

PYTHON_ENTRYPOINTS={
    "migrations/env.py":"sqlite_alembic_env",
    "migrations_mysql/env.py":"mysql_alembic_env",
    "scripts/init_local_db.py":"init_local_db",
    "scripts/baseline_existing_db.py":"baseline_existing_db",
    **{f"scripts/{name}.py":name for name in
       ("upgrade_step12","upgrade_step13","upgrade_step14",
        "upgrade_step15","upgrade_step18","upgrade_step22_8",
        "upgrade_step22_9_7")},
}
POWERSHELL_ENTRYPOINTS={
    "backup-local-persistent.ps1":("backup_local_persistent",["-Backup"]),
    "run-scheduled-backup.ps1":("scheduled_backup",["-Run"]),
    "start-local-persistent.ps1":("persistent_startup",["-CheckOnly"]),
    "start-dev.ps1":("dev_reload_startup",[]),
}


def fake_environment(temp:Path)->dict:
    env=os.environ.copy()
    # No production paths/credential secrets from runner get passed along.
    for name in tuple(env):
        if (name.startswith("COUPLEJUDGE_") or
            name.startswith("BTWN_") or name in
            ("PYTHONPATH","PYTHONSTARTUP","PYTHONINSPECT")):
            env.pop(name,None)
    db=temp/"NEVER_CREATED.sqlite3"
    env["COUPLEJUDGE_MIGRATION_SQLITE_PATH"]=str(db)
    env["COUPLEJUDGE_DATABASE_URL"]="sqlite:///"+db.as_posix()
    env["PYTHONNOUSERSITE"]="1"
    env["PYTHONDONTWRITEBYTECODE"]="1"
    return env


class P1CActualOriginalEntrypoints(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix="BTWN_P1C1_")
        self.root=Path(self.temp.name)
        self.env=fake_environment(self.root)
    def tearDown(self):
        # Exit handlers must not leave any created SQLite or backup artifact.
        self.assertEqual(list(self.root.iterdir()),[])
        self.temp.cleanup()
    def refused(self,argv,label,*,cwd=BACKEND):
        cp=subprocess.run(argv,cwd=cwd,env=self.env,
                          capture_output=True,text=True,encoding="utf-8",
                          errors="replace",timeout=15,check=False)
        self.assertNotEqual(cp.returncode,0,(argv,cp.stdout,cp.stderr))
        # PowerShell 7 inserts ANSI colors and line wraps long exception
        # text on Ubuntu. Remove ONLY presentation formatting. The exact
        # denial content, process return code and no-I/O requirements remain.
        rendered=re.sub(r"\x1b\[[0-9;]*m","",cp.stdout+cp.stderr)
        # PowerShell's native error formatter inserts a separate '|' gutter
        # before the wrapped payload. Remove the presentation gutter only.
        rendered=re.sub(r"\s*\|\s*"," ",rendered)
        rendered=re.sub(r"\s+"," ",rendered)
        self.assertIn(DENIAL+": "+label,rendered)
        self.assertFalse((self.root/"NEVER_CREATED.sqlite3").exists())
        return cp
    def test_01_source_first_executable_is_guard(self):
        for relative,label in PYTHON_ENTRYPOINTS.items():
            with self.subTest(relative=relative):
                src=(BACKEND/relative).read_text(encoding="utf-8-sig")
                tree=ast.parse(src,filename=relative)
                stmts=list(tree.body)
                if (stmts and isinstance(stmts[0],ast.Expr) and
                    isinstance(stmts[0].value,ast.Constant) and
                    isinstance(stmts[0].value.value,str)):
                    stmts.pop(0)
                while (stmts and isinstance(stmts[0],ast.ImportFrom)
                       and stmts[0].module=="__future__"):
                    stmts.pop(0)
                self.assertGreaterEqual(len(stmts),2)
                self.assertIsInstance(stmts[0],ast.ImportFrom)
                self.assertEqual(stmts[0].module,"p1c_gate")
                self.assertIsInstance(stmts[1],ast.Expr)
                self.assertIsInstance(stmts[1].value,ast.Call)
                self.assertIsInstance(stmts[1].value.func,ast.Name)
                self.assertEqual(stmts[1].value.func.id,"_p1c_require_entrypoint")
                self.assertEqual(stmts[1].value.args[0].value,label)
    def test_02_direct_original_python_cli_exits_before_schema_or_db(self):
        for relative,label in PYTHON_ENTRYPOINTS.items():
            if relative.startswith("scripts/"):
                cmd=[sys.executable,"-B","-m",
                     "scripts."+Path(relative).stem]
            else:
                # Direct Alembic env evaluation, but NOT Alembic command.upgrade.
                cmd=[sys.executable,"-B","-c",
                     "import runpy;runpy.run_path("+repr(relative)+")"]
            with self.subTest(entrypoint=relative):
                self.refused(cmd,label)
    def test_03_real_original_pwsh_scripts_block_before_config(self):
        pwsh=shutil.which("pwsh")
        if pwsh is None:
            self.fail("P1C_PWSH_REQUIRED_ON_WINDOWS_AND_UBUNTU")
        for relative,(label,args) in POWERSHELL_ENTRYPOINTS.items():
            with self.subTest(script=relative):
                self.refused([pwsh,"-NoProfile","-NonInteractive",
                              "-File",str(BACKEND/relative),*args],label)
    def test_04_original_powershell_checkonly_also_requires_admission(self):
        pwsh=shutil.which("pwsh")
        if pwsh is None:self.fail("P1C_PWSH_REQUIRED")
        for relative,label in (
            ("backup-local-persistent.ps1","backup_local_persistent"),
            ("run-scheduled-backup.ps1","scheduled_backup"),
        ):
            with self.subTest(script=relative):
                self.refused([pwsh,"-NoProfile","-NonInteractive",
                              "-File",str(BACKEND/relative),"-CheckOnly"],label)
    def test_05_original_ps_scripts_throw_before_any_filesystem_use(self):
        for relative,(label,_) in POWERSHELL_ENTRYPOINTS.items():
            src=(BACKEND/relative).read_text(encoding="utf-8-sig")
            marker="throw \""+DENIAL+": "+label+"\""
            self.assertIn(marker,src)
            prefix=src[:src.index(marker)]
            # A parameter declaration and ErrorActionPreference are allowed,
            # but NO project path, env file, Test-Path, Get-Item or location.
            for dangerous in ("Test-Path","Get-Item","Get-Content","ReadAllLines",
                              "Set-Location","Write-Host",
                              "Join-Path $PSScriptRoot",
                              "sqlite3","uvicorn"):
                self.assertNotIn(dangerous,prefix,relative)
    def test_06_docker_original_cmd_denies_before_uvicorn(self):
        src=(BACKEND/"Dockerfile").read_text(encoding="utf-8")
        self.assertIn("COPY --chown=appuser:appuser p1c_gate.py ./p1c_gate.py",src)
        cmdlines=[line for line in src.splitlines() if line.startswith("CMD ")]
        self.assertEqual(len(cmdlines),1)
        cmd=json.loads(cmdlines[0][4:])
        self.assertEqual(cmd[:2],["sh","-c"])
        self.assertIn("require_entrypoint('container_startup')",cmd[2])
        self.assertIn(" && exec python -m uvicorn ",cmd[2])
        self.assertLess(cmd[2].index("require_entrypoint("),cmd[2].index("uvicorn"))
        # Unix GitHub Runner can directly run the original shell command.
        # Windows verifies the identical Python guard rather than
        # launching WSL/Docker or touching a running container.
        if sys.platform != "win32" and shutil.which("sh"):
            self.refused(["sh","-c",cmd[2]],"container_startup")
        else:
            self.refused([sys.executable,"-B","-c",
                "from p1c_gate import require_entrypoint;"
                "require_entrypoint('container_startup')"],"container_startup")
    def test_07_unknown_module_label_denied_not_allowed(self):
        self.refused([sys.executable,"-B","-c",
            "from p1c_gate import require_entrypoint;"
            "require_entrypoint('UNKNOWN')"],"UNKNOWN_ENTRYPOINT")
    def test_08_environment_cannot_turn_gate_on(self):
        self.env.update({
            "BTWN_P1C_ALLOW":"true",
            "COUPLEJUDGE_ALLOW_MIGRATIONS":"1",
            "P1B4_NATIVE_IPC":"enabled",
        })
        self.refused([sys.executable,"-B","-m","scripts.init_local_db"],
                     "init_local_db")
    def test_09_guard_is_stdlib_only_no_network(self):
        src=(BACKEND/"p1c_gate.py").read_text(encoding="utf-8")
        tree=ast.parse(src)
        modimports=[s for s in tree.body
                    if isinstance(s,(ast.Import,ast.ImportFrom))]
        self.assertTrue(all(isinstance(s,ast.ImportFrom) and
                            s.module=="__future__" for s in modimports))
        self.assertNotIn("os.environ",src)
        self.assertNotIn("socket.",src)
        self.assertNotIn("sqlite3.",src)
    def test_10_no_original_migration_version_0009_added(self):
        migrations=list((BACKEND/"migrations/versions").glob("*.py"))
        self.assertEqual(len(migrations),8)
        self.assertFalse(any(p.name.startswith("0009") for p in migrations))

if __name__=="__main__":unittest.main()
