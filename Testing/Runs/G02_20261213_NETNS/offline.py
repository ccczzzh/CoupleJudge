"""Build the isolated helper's native tool payload from the verified Desktop ISO."""
import hashlib
import io
import json
import re
import struct
import subprocess
import tarfile
from pathlib import Path, PurePosixPath

out = Path(__file__).resolve().parent
iso = Path("C:/Program Files/Docker/Docker/resources/docker-desktop.iso")
expected = "09b902ec756a7c697b2be55d71ba672e30c50d5f2a32c28a0bd1eab819437a02"
with iso.open("rb") as f:
    assert hashlib.file_digest(f, "sha256").hexdigest() == expected == Path(str(iso)+".sha256").read_text().strip()

def extract(path):
    return subprocess.check_output(["tar", "-xOf", str(iso), path])

listing = subprocess.check_output(["tar", "-tvf", str(iso)]).decode(errors="replace")
links = dict(re.findall(r" (usr/\S+) -> (\S+)", listing))
def needed(blob):
    assert blob[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<H", blob, 18)[0] == 62
    start = struct.unpack_from("<Q", blob, 40)[0]
    size, count = struct.unpack_from("<HH", blob, 58)
    sections = [struct.unpack_from("<IIQQQQIIQQ", blob, start+i*size) for i in range(count)]
    dyn, = [s for s in sections if s[1] == 6]
    strings = sections[dyn[6]][4]
    result = []
    for pos in range(dyn[4], dyn[4]+dyn[5], dyn[9]):
        tag, index = struct.unpack_from("<qQ", blob, pos)
        if tag == 1:
            off = strings+index
            result.append(blob[off:blob.index(0,off)].decode())
    return result

pending = {"nft":"usr/sbin/nft","ld-linux-x86-64.so.2":"usr/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2"}
manifest = {}
payload = {}
while pending:
    name, path = pending.popitem()
    if name in manifest:
        continue
    while path in links:
        path = str(PurePosixPath(path).parent / links[path])
    blob = extract(path)
    deps = needed(blob)
    manifest[name] = dict(source=path, size=len(blob), sha256=hashlib.sha256(blob).hexdigest(), needed=deps)
    payload[name] = blob
    for lib in deps:
        assert re.fullmatch(r"[A-Za-z0-9_.+-]+",lib)
        pending[lib] = "usr/lib/x86_64-linux-gnu/"+lib
assert all(n in manifest for m in manifest.values() for n in m["needed"])
with (out/"offline.tar").open("xb") as f, tarfile.open(fileobj=f,mode="w") as t:
    for name, data in payload.items():
        item = tarfile.TarInfo("g02tool/"+name)
        item.size, item.mode = len(data), 0o555
        t.addfile(item, io.BytesIO(data))
with (out/"tools.json").open("x") as f:
    json.dump(dict(iso=expected,files=manifest),f,indent=2)
print("Verified x86-64 ELF files",len(manifest),sorted(manifest))
