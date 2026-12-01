
import contextlib
import importlib.util
import json
import os
import socket
import traceback

from pathlib import Path

def load(path):
    spec = importlib.util.spec_from_file_location(
        "u7c_" + Path(path).stem, path
    )

    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def execute(url_text, backend, run_path, f02_path):
    run = Path(run_path)
    backend = Path(backend)

    with (run / "FULL_API_REGRESSION.log").open(
        "w", encoding="utf-8"
    ) as log, contextlib.redirect_stdout(log), \
         contextlib.redirect_stderr(log):

        engine = None

        try:
            import sqlalchemy as sa

            from sqlalchemy.engine import make_url
            from app.services.g01_send_supervisor_candidate import installed

            assert installed(), "Supervisor not installed"

            url = make_url(url_text)

            assert url.host == "127.0.0.1"
            assert url.database == "btwn_b4_synthetic"
            assert url.get_backend_name() == "mysql"

            # Only the owned MySQL localhost endpoint is allowed.
            original_connect = socket.socket.connect
            original_connect_ex = socket.socket.connect_ex

            def allowed(address):
                return (
                    isinstance(address, tuple)
                    and address[0] == "127.0.0.1"
                    and address[1] == url.port
                )

            def checked_connect(self, address):
                if not allowed(address):
                    raise RuntimeError(
                        "External socket connection blocked"
                    )

                return original_connect(self, address)

            def checked_connect_ex(self, address):
                if not allowed(address):
                    raise RuntimeError(
                        "External socket connection blocked"
                    )

                return original_connect_ex(self, address)

            socket.socket.connect = checked_connect
            socket.socket.connect_ex = checked_connect_ex

            reg = load(
                run / "adapted_full_regression.py"
            )

            migration = load(f02_path)

            def marker(message):
                print(message, flush=True)

                if message.startswith("PASS: "):
                    with (
                        run / "TEST_PROGRESS.txt"
                    ).open("a", encoding="ascii") as f:

                        f.write(message[6:] + "\n")

            reg.say = marker

            engine = sa.create_engine(
                url,
                isolation_level="READ COMMITTED",
                hide_parameters=True,
                connect_args={
                    "connect_timeout": 3,
                    "read_timeout": 20,
                    "write_timeout": 20
                }
            )

            reg.exercise(
                engine,
                backend,
                migration.migrate
            )

            (run / "WORKER_RESULT.json").write_text(
                json.dumps({
                    "status": "PASS",
                    "supervisor_installed": True,
                    "external_wechat_mocked": True
                }),
                encoding="utf-8"
            )

        except Exception as error:

            details = {
                "status": "FAIL",
                "error_type": type(error).__name__,
                "trace": [
                    {
                        "file": Path(f.filename).name,
                        "line": f.lineno,
                        "function": f.name
                    }
                    for f in traceback.extract_tb(
                        error.__traceback__
                    )
                ]
            }

            if (
                isinstance(error, RuntimeError)
                and str(error).startswith("STOP: ")
            ):
                details["assertion"] = str(error)

            (run / "WORKER_RESULT.json").write_text(
                json.dumps(details, indent=2),
                encoding="utf-8"
            )

            raise SystemExit(2)

        finally:
            if engine is not None:
                engine.dispose()
