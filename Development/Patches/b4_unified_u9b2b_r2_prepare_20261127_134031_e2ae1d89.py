import hashlib
import subprocess
import sys
import tokenize

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd().resolve()
PATCHES = ROOT / "Development/Patches"

ORIGINAL = PATCHES / (
    "b4_unified_u9b2b_r1_20261127_131953_5a623f84.py"
)

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def replace_once(source, old, new):
    need(
        source.count(old)==1,
        "Unexpected R1 patch anchor"
    )
    return source.replace(old,new,1)

try:
    need(ORIGINAL.is_file(),"R1 script missing")

    original_hash = sha(ORIGINAL)

    with tokenize.open(ORIGINAL) as f:
        source = f.read()

    source = replace_once(
        source,
        "import shutil\n",
        "import shutil\nimport socket\n"
    )

    source = replace_once(
        source,
        '"B4_UNIFIED_U9B2B_R1_"',
        '"B4_UNIFIED_U9B2B_R2_"'
    )

    source = replace_once(
        source,
        "===== BTWN U9B2B FINAL REPORT =====",
        "===== BTWN U9B2B R2 FINAL REPORT ====="
    )

    helpers = r'''
OLD_PORT = 18069
OLD_PROXY_CONTAINER = "btwn-b6d-proxy-a95760f3badd"

OLD_PATHS = (
    "/api/v1/auth/wechat/login",
    "/api/v1/couples/invites",
    "/api/v1/couples/invites/accept",
    "/api/v1/couples/invites/revoke",
    "/api/v1/couples/me",
    "/api/v1/decisions",
    "/health"
)

OLD_HANDLERS = {
    path: {
        "Proxy":f"http://127.0.0.1:{OLD_PORT}{path}"
    }
    for path in OLD_PATHS
}

def verify_old_proxy():
    template = (
        '{{.Name}}|{{.State.Running}}|{{.Image}}'
    )

    actual = docker(
        "inspect","--format",template,
        OLD_PROXY_CONTAINER
    )

    expected = (
        "/"+OLD_PROXY_CONTAINER+"|false|"
        "sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3"
    )

    need(
        actual==expected,
        "Historical proxy identity or state differs"
    )

    bindings = json.loads(
        docker(
            "inspect",
            "--format",
            "{{json .HostConfig.PortBindings}}",
            OLD_PROXY_CONTAINER
        )
    )

    need(
        bindings=={
            "8080/tcp":[
                {
                    "HostIp":"127.0.0.1",
                    "HostPort":str(OLD_PORT)
                }
            ]
        },
        "Historical proxy port ownership mismatch"
    )

    with socket.socket(
        socket.AF_INET,socket.SOCK_STREAM
    ) as sock:
        sock.settimeout(2)

        need(
            sock.connect_ex(
                ("127.0.0.1",OLD_PORT)
            )!=0,
            "Historical port is actively listening"
        )

def current_handlers(config):
    need(
        not any(
            bool(value)
            for key,value in (
                config.get("AllowFunnel") or {}
            ).items()
            if str(key).endswith(":8443")
        ),
        "Public Funnel enabled on test listener"
    )

    web = config.get("Web") or {}

    keys = [
        key for key in web
        if str(key).endswith(":8443")
    ]

    need(
        not keys or keys==[target_key],
        "Unexpected 8443 listener hostname"
    )

    tcp = (config.get("TCP") or {}).get("8443")

    if not keys:
        need(
            tcp is None,
            "Unexpected empty 8443 TCP listener"
        )
        return {}

    need(
        tcp=={"HTTPS":True},
        "Unexpected 8443 listener properties"
    )

    entry = web[target_key]

    need(
        set(entry)=={"Handlers"},
        "Unexpected HTTPS listener metadata"
    )

    handlers = entry["Handlers"]

    need(
        isinstance(handlers,dict),
        "Invalid handler map"
    )

    return handlers

def verify_transition(config, expected):
    need(
        canonical_config(
            without_owned_route(config)
        )==canonical_config(
            without_owned_route(baseline)
        ),
        "Unrelated Serve configuration changed"
    )

    need(
        current_handlers(config)==expected,
        "Unexpected route transition"
    )

def set_route(path,target):
    ts(
        "serve","--bg","--https=8443",
        "--set-path="+path,target
    )

def restore_historical_routes():
    config = serve_config()

    actual = current_handlers(config)

    verify_transition(config,actual)

    # Roll back only when every existing route belongs
    # to the known old/new test configuration.
    allowed = dict(OLD_HANDLERS)

    for path,handler in actual.items():
        need(
            handler==allowed.get(path)
            or (
                path=="/health"
                and handler=={"Proxy":target_proxy}
            ),
            "Unknown route; manual rollback required"
        )

    verify_old_proxy()

    if actual.get("/health")=={
        "Proxy":target_proxy
    }:
        set_route("/health","off")
        actual.pop("/health")

        verify_transition(
            serve_config(),actual
        )

    for path,handler in OLD_HANDLERS.items():
        if path not in actual:
            set_route(path,handler["Proxy"])
            actual[path]=handler

            verify_transition(
                serve_config(),actual
            )

    need(
        canonical_config(serve_config())
        ==canonical_config(baseline),
        "Historical configuration not fully restored"
    )

'''

    source = replace_once(
        source,
        "def verify_owned_route(config):",
        helpers+"\ndef verify_owned_route(config):"
    )

    source = replace_once(
        source,
        '''    port_is_unused(baseline)

    record("HTTPS_8443_AVAILABLE","PASS")''',
        '''    verify_old_proxy()

    record("HISTORICAL_PROXY_IDENTITY","PASS")
    record("HISTORICAL_PROXY_STOPPED","PASS")
    record("HISTORICAL_PORT_18069_INACTIVE","PASS")

    need(
        current_handlers(baseline)==OLD_HANDLERS,
        "Historical route inventory differs"
    )

    record("HISTORICAL_ROUTE_INVENTORY","7/7 PASS")
    record("PUBLIC_FUNNEL_8443_BEFORE","DISABLED")

    save_json(
        "HISTORICAL_ROUTE_MAP.json",
        OLD_HANDLERS
    )

    record("HTTPS_8443_REUSE","APPROVED")'''
    )

    source = replace_once(
        source,
        '''    progress(45,"Creating private health-only HTTPS route")

    attempted = True

    ts(
        "serve","--bg","--https=8443",
        "--set-path=/health",target_proxy
    )

    configured = serve_config()''',
        '''    progress(40,"Disabling six historical business routes")

    verify_transition(
        serve_config(),OLD_HANDLERS
    )

    attempted = True
    remaining = copy.deepcopy(OLD_HANDLERS)

    for index,path in enumerate(OLD_PATHS[:-1],1):
        verify_transition(
            serve_config(),remaining
        )

        set_route(path,"off")

        remaining.pop(path)

        verify_transition(
            serve_config(),remaining
        )

        progress(
            40+index*2,
            f"Historical business routes closed: {index}/6"
        )

    record(
        "HISTORICAL_BUSINESS_ROUTES_CLOSED",
        "6/6 PASS"
    )

    progress(54,"Switching health route to new test proxy")

    verify_transition(
        serve_config(),remaining
    )

    set_route("/health","off")

    verify_transition(
        serve_config(),{}
    )

    set_route("/health",target_proxy)

    configured = serve_config()'''
    )

    source = replace_once(
        source,
        '''    for path in (
        "/",
        "/api/v1/auth/login",
        "/api/v1/couples/me",
        "/api/v1/decisions",
        "/docs",
        "/openapi.json"
    ):''',
        '''    denied_paths = (
        *OLD_PATHS[:-1],
        "/",
        "/api/v1/auth/login",
        "/docs",
        "/openapi.json"
    )

    for path in denied_paths:'''
    )

    source = replace_once(
        source,
        'record("UNOPENED_ROUTE_DENIAL","6/6 PASS")',
        '''record(
        "UNOPENED_ROUTE_DENIAL",
        f"{len(denied_paths)}/{len(denied_paths)} PASS"
    )'''
    )

    old_rollback = '''            config = serve_config()

            web = config.get("Web") or {}

            if target_key in web:
                # Never remove a route with unknown ownership.
                verify_owned_route(config)

                ts(
                    "serve","--bg","--https=8443",
                    "--set-path=/health","off"
                )

            restored = serve_config()

            port_is_unused(restored)

            need(
                canonical_config(
                    without_owned_route(restored)
                )==canonical_config(
                    without_owned_route(baseline)
                ),
                "Serve baseline differs"
            )

            record("OWNED_ROUTE_ROLLBACK","PASS")'''

    source = replace_once(
        source,
        old_rollback,
        '''            restore_historical_routes()

            record("OWNED_ROUTE_ROLLBACK","PASS")
            record("HISTORICAL_ROUTES_RESTORED",7)'''
    )

    compile(source,"u9b2b_r2.py","exec")

    stamp = (
        datetime.now().strftime("%Y%m%d_%H%M%S")
        + "_" + uuid4().hex[:8]
    )

    target = PATCHES / (
        "b4_unified_u9b2b_r2_"+stamp+".py"
    )

    with target.open("x",encoding="utf-8") as f:
        f.write(source)

    target_hash = sha(target)

    print("[PRECHECK] R2 syntax: PASS")

    print("\nPlanned configuration change:")
    print("  HTTPS port: 8443 only")
    print("  Old proxy: 18069")
    print("  New proxy: 7140")
    print("  Close six historical business routes")
    print("  Replace health route")
    print("  Preserve unrelated listeners")
    print("  Restore known baseline on safe failure")
    print("  No public Funnel or credential injection")

    approval = input(
        "\nType MIGRATE to approve: "
    ).strip()

    if approval!="MIGRATE":
        print("CANCELLED: No route changes made.")
        raise SystemExit(2)

    result = subprocess.run(
        [sys.executable,"-B",str(target)],
        cwd=ROOT
    )

    unchanged = sha(ORIGINAL)==original_hash

    final_code = (
        result.returncode if unchanged else 1
    )

    print("\n===== U9B2B R2 PATCH VERIFICATION =====")
    print("R1_UNCHANGED:",unchanged)
    print("R1_SHA256:",original_hash)
    print("R2_SHA256:",target_hash)
    print("SYNTAX_PREFLIGHT: PASS")
    print("BUSINESS_SOURCE_MODIFIED: NO")
    print("FINAL_EXIT_CODE:",final_code)
    print("===== END PATCH VERIFICATION =====")

    raise SystemExit(final_code)

except Exception as error:
    print("\n===== U9B2B R2 PRECHECK REPORT =====")
    print("STATUS: FAIL")
    print("ERROR_TYPE:",type(error).__name__)
    print("ERROR:",str(error))
    print("RELEASE_GATE: V1_NO_GO")
    print("===== END REPORT =====")

    raise SystemExit(1)
