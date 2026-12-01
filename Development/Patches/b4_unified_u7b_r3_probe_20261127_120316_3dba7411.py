import importlib
import importlib.metadata as metadata
import importlib.machinery
import json
import sys
import sysconfig
from pathlib import Path

result = {
    "python": sys.version.split()[0],
    "executable": sys.executable,
    "status": "FAIL"
}

try:
    site = Path(
        sysconfig.get_path("purelib")
    ).resolve(strict=True)

    vendor = Path(sys.argv[1]).resolve(strict=True)

    sys.path.insert(0, str(vendor))

    packages = [
        "fastapi",
        "pydantic",
        "pydantic_core",
        "sqlalchemy",
        "alembic",
        "httpx",
        "uvicorn"
    ]

    versions = {}

    for name in packages:
        module = importlib.import_module(name)

        location = Path(
            module.__file__
        ).resolve()

        if not location.is_relative_to(site):
            raise RuntimeError(
                "Unexpected dependency location: " + name
            )

        versions[name] = metadata.version(name)

    from pydantic_core import ArgsKwargs
    from pydantic import BaseModel

    core = importlib.import_module(
        "pydantic_core._pydantic_core"
    )

    binary = Path(core.__file__).resolve()

    if not binary.is_relative_to(site):
        raise RuntimeError(
            "Pydantic binary outside selected environment"
        )

    if not any(
        binary.name.endswith(suffix)
        for suffix in importlib.machinery.EXTENSION_SUFFIXES
    ):
        raise RuntimeError(
            "Pydantic binary extension not verified"
        )

    class SyntheticModel(BaseModel):
        value: int

    assert SyntheticModel(value="123").value == 123

    import pymysql

    if not Path(
        pymysql.__file__
    ).resolve().is_relative_to(vendor):
        raise RuntimeError(
            "PyMySQL outside approved vendor"
        )

    versions["pymysql"] = metadata.version("PyMySQL")

    if versions["pymysql"] != "1.1.2":
        raise RuntimeError("Unexpected PyMySQL version")

    result.update({
        "status": "PASS",
        "versions": versions,
        "site": str(site),
        "pydantic_binary": binary.name,
        "args_kwargs_import": "PASS",
        "pydantic_model_validation": "PASS"
    })

except Exception as error:
    result["error_type"] = type(error).__name__
    result["error"] = str(error)

print(json.dumps(result, ensure_ascii=True))

raise SystemExit(
    0 if result["status"] == "PASS" else 1
)
