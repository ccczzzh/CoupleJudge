# Development-only input preparation, not a deliverable/public artifact.
from pathlib import Path
import shutil
import tempfile
import tarfile
import os
import aws_install_executor as e
import aws_install_no_start as n
base = Path.cwd().parents[1]
with tempfile.TemporaryDirectory(prefix="p026-executor-originals-") as tmp:
    d = Path(tmp) / "bundle"
    d.mkdir(mode=0o700)
    try:
        with tarfile.open(base / "P026_Offline_Candidate_20261223_R2.tar", "r:") as r2, tarfile.open(base / "P026_Debian_Additional_Dependency_Candidate_R4.tar.gz", "r:gz") as r4:
            for pin in n.PACKAGES:
                if pin.package in ("libjansson4", "libnftables1", "nftables"):
                    a, name = r4, "install-candidates/" + pin.filename
                else:
                    a, name = r2, pin.filename
                m = a.getmember(name)
                assert m.isfile() and m.size == pin.size
                target = d / pin.filename
                with a.extractfile(m) as f, target.open("xb") as out:
                    shutil.copyfileobj(f, out)
                target.chmod(0o400)
        d.chmod(0o500)
        bundle = e.verify_bundle(d)
        for pin, data in zip(n.PACKAGES, bundle.contents):
            print(f"{pin.package}: {len(data)} bytes SHA256={n.digest(data)} MATCH")
        print(f"ORIGINALS_VERIFIED={len(bundle.contents)}/{len(n.PACKAGES)} TOTAL_BYTES={sum(map(len,bundle.contents))}")
    finally:
        d.chmod(0o700)
