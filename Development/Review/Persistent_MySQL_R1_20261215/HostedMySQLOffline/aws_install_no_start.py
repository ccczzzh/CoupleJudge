"""AWS P0-26 six-package NO-START offline preparation/receipt-shape candidate.

No package/service/host/API action, process launch, filesystem write, Grant, or
installation entry exists here. Input observations are caller-supplied data,
not attestation. All results remain HOLD, including well-formed observations.
Actual capture, time/resource/Owner authorization and independent review of
the same fresh Guest and actual install transcript are separate requirements.
"""
from dataclasses import dataclass
import re
from typing import ClassVar

from authorization import canonical, digest, hex64, need


@dataclass(frozen=True, slots=True)
class PackagePin:
    package: str
    version: str
    filename: str
    size: int
    sha256: str


# Exact bytes and order: R4's three required Debian packages plus R2's three
# Docker packages. Epochs are part of package versions, not deb basenames.
# Python/venv, recommended and reference-only packages are OUT of this stage.
PACKAGES = (
    PackagePin("libjansson4", "2.14-2+b3", "libjansson4_2.14-2+b3_amd64.deb", 39792,
               "60707a62fe6c1228c3389b12a13ca4efd76defc5532473e547a29e99cf7d2a6e"),
    PackagePin("libnftables1", "1.1.3-1", "libnftables1_1.1.3-1_amd64.deb", 332448,
               "c7cbee3dce8452ae5c3c4269f6f52e96b896d36a46ea3c490e0e11e8ff359896"),
    PackagePin("nftables", "1.1.3-1", "nftables_1.1.3-1_amd64.deb", 75864,
               "2ddfa61baaf3a76e2c499db9e521ba6affb226f85af0b6fef739f346ac5f0c39"),
    PackagePin("containerd.io", "2.4.3-1~debian.13~trixie",
               "containerd.io_2.4.3-1~debian.13~trixie_amd64.deb", 23328556,
               "2980f0c5ed7b2f2166032c378a1f9b51ffe06a69cdfc8b4a7f3c7d4d3e2c6bed"),
    PackagePin("docker-ce-cli", "5:29.10.2-1~debian.13~trixie",
               "docker-ce-cli_29.10.2-1~debian.13~trixie_amd64.deb", 8622920,
               "30db99b3dd3b948e9c18749307fdcaf55724c26f5b7a6a7a029dc0eb1ec95f67"),
    PackagePin("docker-ce", "5:29.10.2-1~debian.13~trixie",
               "docker-ce_29.10.2-1~debian.13~trixie_amd64.deb", 24991004,
               "65d17c2375af8ad5279245b3aa47ffa353321d4de1c25eabe17f8b1e42519d4c"),
)
# R3/R4 expected versions are a narrow, conservative comparator, not proof
# that a future guest or its entire dependency/trigger/ABI closure matches.
EXISTING = (
    ("dpkg", "1.22.22"),
    ("init-system-helpers", "1.69~deb13u1"),
    ("iptables", "1.8.11-2"),
    ("libc-bin", "2.41-12+deb13u6"),
    ("libc6", "2.41-12+deb13u6"),
    ("libedit2", "3.1-20250104-1"),
    ("libgmp10", "2:6.3.0+dfsg-3"),
    ("libmnl0", "1.0.5-3"),
    ("libnftnl11", "1.2.9-1"),
    ("libseccomp2", "2.6.0-2"),
    ("libsystemd0", "257.13-1~deb13u1"),
    ("libxtables12", "1.8.11-2"),
    ("man-db", "2.13.1-1"),
    ("systemd", "257.13-1~deb13u1"),
)
CONFLICTS = frozenset(("containerd", "runc", "docker-cli", "docker.io",
                       "docker-ce-rootless-extras", "docker-compose",
                       "docker-compose-plugin", "docker-buildx-plugin"))
UNITS = ("containerd.service", "docker.service", "docker.socket", "nftables.service")
POLICY_PATH = "/usr/sbin/policy-rc.d"
MARKER_PATH = "/etc/cj-p026-install-no-start.hold"
POLICY_BYTES = b"#!/bin/sh\nexit 101\n"
CONDITION_BYTES = b"[Unit]\nConditionPathExists=!/etc/cj-p026-install-no-start.hold\n"
POLICY_SHA256 = "c2bcd9decf63ff2c0d9f473f38bc3607900530aad80f99139855d56678456230"
CONDITION_SHA256 = "0afa37f02a3c3eca5811656898bf8c30d7900698516f10a3fd2e996cf70eee0b"
HELPERS = (
    ("/usr/bin/deb-systemd-helper", "a895d5f077651960b6ca4ed9c53f8b36eae422ae170f61c972d0c6579e9f8732"),
    ("/usr/bin/deb-systemd-invoke", "92eadae89f4df4cd6088f6316f5390b685faf8d0e312a4e5af3a507caaf81bdb"),
    ("/usr/sbin/invoke-rc.d", "1d389fa6f6297e77b2ba1d2df4a6ec60f4d4d37815b727889f38ba602e713f77"),
)
# R4 actual readback/reference comparators. The two reference debs themselves
# MUST NOT be installed. A match does not establish actual trigger execution.
TRIGGER_PINS = (
    ("/etc/dpkg/dpkg.cfg", "fead43b89af3ea5691c48f32d7fe1ba0f7ab229fb5d230f612d76fe8e6f5a015"),
    ("/var/lib/dpkg/triggers/File", "f19a53fac3d00cc963fcafbcf31178c11199d07c3c3068ce0e2a897830e1ae24"),
    ("/var/lib/dpkg/triggers/Unincorp", digest(b"")),
    ("/var/lib/dpkg/info/man-db.postinst", "abad869cb7243dd96f235bc96e4733dd0c2dbe1a93de7732cbffefca35bc9b1c"),
    ("/var/lib/dpkg/info/man-db.triggers", "0a0a9141e038168b0a6d0978584b1d74c1805d5004b5be2b07f1be1ddb886c44"),
    ("/var/lib/dpkg/info/libc-bin.postinst", "3daa7e3ffd429c1d77287f0fc840a490a607697906d2303452f70578647ce0d4"),
    ("/var/lib/dpkg/info/libc-bin.triggers", "c3d6b5df131336e54c31dc5687929467de7abea5c5798e3d6a6b2a64ef971fd4"),
)
TOOL_PINS = (
    ("/usr/bin/dockerd", "5a28b51cf822a8a4f908c4dd5ce818e9e893f2c193f0f48f295986f153b8223a"),
    ("/usr/bin/docker", "8a042cd6f544de4e5851e423508014e4a0a1a69385658b78f40af5daa5771a8b"),
    ("/usr/bin/containerd", "690120c5d59d06a613085e951f647e273e7e03d4bcb9b6f1616fa50376ccaf7d"),
    ("/usr/bin/containerd-shim-runc-v2", "4b772f20146fe699adde68dccafc89a5296c0f5f9a1752504f2b32ed491bfb47"),
    ("/usr/bin/runc", "7e27d3053ab319a16c38bd60d81aacfc77bf5f8973cea65a06f60d327925c989"),
)
SOCKETS = ("/run/docker.sock", "/var/run/docker.sock", "/run/containerd/containerd.sock",
           "/run/containerd/containerd.sock.ttrpc")


def condition_path(unit):
    return f"/etc/systemd/system/{unit}.d/99-cj-p026-no-start.conf"


MASK_PATHS = tuple(f"{directory}/{unit}" for directory in ("/etc/systemd/system",
                   "/run/systemd/system") for unit in UNITS)
# lstat-based absence incl dangling links. Parent and alias/drop-in checks
# require actual readback, not merely checking listed names.
ABSENT_PATHS = tuple(sorted((POLICY_PATH, MARKER_PATH, "/etc/nftables.conf",
                            "/etc/init.d/docker", *SOCKETS,
                            *(path for path, _ in TOOL_PINS),
                            *MASK_PATHS,
                            *(f"/usr/lib/systemd/system/{unit}" for unit in UNITS),
                            *(f"/lib/systemd/system/{unit}" for unit in UNITS),
                            *(f"/etc/systemd/system/{unit}.d" for unit in UNITS),
                            *(f"/run/systemd/system/{unit}.d" for unit in UNITS),
                            *(f"/var/lib/systemd/deb-systemd-helper-masked/{unit}" for unit in UNITS))))
PREFLIGHT_CHECKS = (
    "fresh_same_guest_identity_and_original_deadline",
    "owner_only_window_budget_and_space",
    "complete_sorted_inventory_captured",
    "all_transitive_dependencies_and_conflicts_reviewed",
    "normal_systemd_pid1_no_shutdown",
    "no_existing_unit_alias_or_drop_in",
    "no_existing_docker_group_or_legacy_configs",
    "no_default_process_socket_listener_or_jobs",
    "no_other_package_manager_hooks_or_pending_triggers",
    "root_controlled_path_ancestry_and_usrmerge_verified",
    "dpkg_systemctl_update_rc_d_release_sources_verified",
    "network_rules_interface_route_baseline_captured_readonly",
    "fixed_bundle_staging_identity_verified",
    "clean_absolute_dpkg_invocation_no_dpkg_root_no_force",
)
GUARD_CHECKS = (
    "same_guest_generation_and_original_deadline",
    "systemd_reloaded_masked_inactive_no_pending_jobs",
    "no_existing_helper_managed_mask_or_conflicting_drop_in",
    "no_default_process_socket_or_listener",
    "nftables_native_rule_baseline_not_inferred_from_iptables",
)
POST_CHECKS = (
    "same_guest_generation_and_original_deadline",
    "simulation_exact_plan_only",
    "actual_install_original_exit_zero_and_no_unknown_scripts",
    "complete_dpkg_trigger_log_and_journal_preserved",
    "all_four_guards_held_throughout_install",
    "no_start_no_socket_no_default_engine_throughout",
    "exact_units_disabled_remasked_inactive_without_stop",
    "no_unexpected_upgrade_remove_or_extra_install",
    "no_pending_dpkg_or_systemd_jobs",
    "new_docker_group_empty_no_regular_primary_gid",
    "readonly_network_baseline_no_unexplained_rules_or_route_change",
    "no_nft_start_stop_reload_or_flush",
    "sudo_or_other_writers_excluded_by_separate_review",
)
DOMAIN = "CJ_P026_AWS_NO_START_PLAN_V1"
# Ordered future stages, deliberately descriptive only (no executable argv).
FUTURE_STAGES = (
    "FRESH_READ_ONLY_PREFLIGHT",
    "CREATE_EXACT_GUARDS_ONLY_IF_ABSENT",
    "GUARD_READBACK_AND_ACTUAL_101_OBSERVATIONS",
    "FIXED_OFFLINE_SIX_PACKAGE_SIMULATION",
    "ACTUAL_INSTALL_ONLY_AFTER_SEPARATE_OWNER_APPROVAL",
    "FULL_INSTALL_INTERVAL_EVIDENCE_AND_REASSERT_MASKS",
    "FINAL_REVIEW_HOLD_OR_SEPARATELY_AUTHORIZED_NEXT_STAGE",
)


def package_pin_records():
    """Expected metadata; NOT observations or new approval."""
    return [{"package": p.package, "version": p.version, "filename": p.filename,
             "size": p.size, "sha256": p.sha256} for p in PACKAGES]


def _keys(obj, names, reason):
    need(type(obj) is dict and set(obj) == set(names), reason)


def _complete_checks(checks, expected):
    _keys(checks, expected, "unknown/missing required observations")
    need(all(checks[k] is True for k in expected), "precondition not established")


def _inventory(rows, *, after=False):
    """Require a complete sorted normalized binary inventory as supplied data.

    Row = [base package, architecture, Debian version (incl epoch), status].
    No other architectures, duplicate names or non-installed/residual states
    are silently accepted. Completeness and live provenance remain external.
    """
    need(type(rows) is list and len(EXISTING) <= len(rows) <= 16384, "inventory shape")
    seen = {}
    prev = ""
    required_names = {k for k, _ in EXISTING} | {p.package for p in PACKAGES}
    for row in rows:
        need(type(row) is list and len(row) == 4 and
             all(type(value) is str for value in row), "inventory row shape")
        name, arch, version, status = row
        need(re.fullmatch(r"[a-z0-9][a-z0-9+.-]{0,127}", name) is not None
             and name > prev and arch in ("amd64", "all")
             and 0 < len(version) <= 128
             and re.fullmatch(r"[0-9A-Za-z.+:~_-]+", version) is not None
             and status == "install ok installed", "inventory state/order")
        # Platform-critical executables/libraries and all six candidate
        # packages are architecture-specific. init-system-helpers is 'all'.
        if name in required_names:
            need(arch == ("all" if name == "init-system-helpers" else "amd64"),
                 "required package architecture")
        seen[name] = version
        prev = name
    need(all(seen.get(k) == v for k, v in EXISTING), "dependency/version mismatch")
    need(not set(seen) & CONFLICTS, "prior/conflicting package")
    if after:
        need(all(seen.get(p.package) == p.version for p in PACKAGES), "installed pin mismatch")
    else:
        need(not any(p.package in seen for p in PACKAGES), "not a clean first install")


def _package_observations(rows):
    # Only measured values supplied by the caller; actual byte hashing and
    # immutable ownership of the install bundle are separate capture gates.
    expected = package_pin_records()
    need(type(rows) is list and len(rows) == len(expected), "package set/order")
    for row, pin in zip(rows, expected):
        _keys(row, pin, "package observation shape")
        need(type(row["size"]) is int and row == pin, "package pin/size/order mismatch")


def _helper_observations(obs):
    _keys(obs, (x[0] for x in HELPERS), "helper paths")
    for path, sha in HELPERS:
        m = obs[path]
        _keys(m, ("kind", "uid", "gid", "mode", "sha256"), "helper stat shape")
        need(all(type(m[k]) is int for k in ("uid", "gid", "mode")) and
             m == {"kind": "regular", "uid": 0, "gid": 0, "mode": 0o755, "sha256": sha},
             "helper identity mismatch")


def unit_state_records(*, guarded):
    """Normalized captured systemd state for each exact unit, never query systemd."""
    return {u: {"load": "masked" if guarded else "not-found",
                "active": "inactive", "pending_jobs": 0}
            for u in UNITS}


def _unit_states(obs, *, guarded):
    expected = unit_state_records(guarded=guarded)
    _keys(obs, expected, "unit-state coverage")
    for unit, wanted in expected.items():
        row = obs[unit]
        _keys(row, wanted, "unit-state shape")
        need(row == wanted and type(row["pending_jobs"]) is int, "unit-state mismatch")


def _exact_absence(obs, expected):
    _keys(obs, expected, "path coverage")
    need(all(obs[k] == "ABSENT_LSTAT" for k in expected), "existing path or dangling link")


@dataclass(frozen=True, slots=True)
class InstallationPlan:
    window_binding_sha256: str
    preflight_sha256: str
    inventory_sha256: str
    installation_manifest_sha256: str
    preflight_inventory: tuple[tuple[str, ...], ...]
    plan_sha256: str
    install_order: ClassVar[tuple[PackagePin, ...]] = PACKAGES
    guard_units: ClassVar[tuple[str, ...]] = UNITS
    future_stages: ClassVar[tuple[str, ...]] = FUTURE_STAGES
    installation_status: ClassVar[str] = "HOLD"
    runtime_authorization: ClassVar[str] = "HOLD"
    execution_status: ClassVar[str] = "NOT_EXECUTED"


def prepare_installation(evidence):
    """Validate a supplied preflight shape and freeze a draft plan, no action.

    Neither a correct self-reported hash nor a true observation flag authorizes
    an installation. The external trusted capture/review of same-window
    actual bytes, current identity, provenance and owner approval is missing.
    """
    _keys(evidence, ("domain", "window_binding_sha256", "capture_sha256", "guest",
                     "packages", "inventory", "helpers", "trigger_hashes", "paths", "units", "checks"),
          "install preflight shape")
    need(evidence["domain"] == DOMAIN and
         all(hex64(evidence[k]) for k in ("window_binding_sha256", "capture_sha256")),
         "preflight binding")
    need(evidence["guest"] == ["debian", "13", "amd64"], "guest pin mismatch")
    _package_observations(evidence["packages"])
    _inventory(evidence["inventory"])
    _helper_observations(evidence["helpers"])
    need(type(evidence["trigger_hashes"]) is dict
         and evidence["trigger_hashes"] == dict(TRIGGER_PINS), "trigger drift")
    _exact_absence(evidence["paths"], ABSENT_PATHS)
    _unit_states(evidence["units"], guarded=False)
    _complete_checks(evidence["checks"], PREFLIGHT_CHECKS)
    need(digest(POLICY_BYTES) == POLICY_SHA256 and digest(CONDITION_BYTES) == CONDITION_SHA256,
         "guard literal mismatch")
    preflight_sha = digest(canonical(evidence))
    inventory_sha = digest(canonical(evidence["inventory"]))
    inventory = tuple(tuple(row) for row in evidence["inventory"])
    manifest_sha = installation_manifest_sha256()
    plan_sha = digest(canonical({"domain": DOMAIN, "window": evidence["window_binding_sha256"],
                                "preflight": preflight_sha, "inventory": inventory_sha,
                                "installation_manifest_sha256": manifest_sha}))
    return InstallationPlan(evidence["window_binding_sha256"], preflight_sha, inventory_sha,
                            manifest_sha, inventory, plan_sha)


def policy_matrix_args():
    """Expected actual 101 observations for four units plus SysV docker.

    Static review already covered three-unit R3 literal; this enumerates
    the fourth unit in the same shape without executing policy/helper paths.
    """
    return [args for name in ("docker", *UNITS)
            for action in ("start", "restart", "try-restart", "stop", "reload", "(start)")
            for args in ([name, action], ["--quiet", name, action, "3"])]


def _regular(mode, sha):
    return {"kind": "regular", "uid": 0, "gid": 0, "mode": mode, "sha256": sha, "nlink": 1}


def guard_path_records():
    """Expected records, not commands; no permission to create/overwrite paths."""
    paths = {POLICY_PATH: _regular(0o755, POLICY_SHA256),
             MARKER_PATH: _regular(0o644, digest(b""))}
    paths.update({condition_path(u): _regular(0o644, CONDITION_SHA256) for u in UNITS})
    paths.update({f"/etc/systemd/system/{u}.d": {"kind": "directory", "uid": 0,
                  "gid": 0, "mode": 0o755} for u in UNITS})
    paths.update({p: {"kind": "symlink", "uid": 0, "gid": 0, "target": "/dev/null"}
                  for p in MASK_PATHS})
    return paths


def installation_manifest_sha256():
    """Host-independent pin for the fixed six packages and four-unit design."""
    return digest(canonical({"domain": DOMAIN, "packages": package_pin_records(),
                             "units": UNITS, "guard_paths": guard_path_records(),
                             "policy_args": policy_matrix_args(), "initial_units": unit_state_records(guarded=False),
                             "guarded_units": unit_state_records(guarded=True), "existing": EXISTING,
                             "conflicts": sorted(CONFLICTS), "absent_paths": ABSENT_PATHS,
                             "helpers": HELPERS, "trigger_pins": TRIGGER_PINS,
                             "tool_pins": TOOL_PINS, "preflight_checks": PREFLIGHT_CHECKS,
                             "guard_checks": GUARD_CHECKS, "post_checks": POST_CHECKS,
                             "future_stages": FUTURE_STAGES}))


@dataclass(frozen=True, slots=True)
class ObservationShape:
    plan_sha256: str
    observation_sha256: str
    kind: str
    installation_status: ClassVar[str] = "HOLD"
    runtime_authorization: ClassVar[str] = "HOLD"
    execution_status: ClassVar[str] = "NOT_EXECUTED"


def _bound(plan, observation, keys):
    need(type(plan) is InstallationPlan and
         all(hex64(getattr(plan, name)) for name in ("plan_sha256", "window_binding_sha256",
                                                    "preflight_sha256", "inventory_sha256")) and
         plan.installation_manifest_sha256 == installation_manifest_sha256(),
         "invalid draft plan")
    need(type(plan.preflight_inventory) is tuple and
         all(type(row) is tuple and len(row) == 4 and
             all(type(field) is str for field in row) for row in plan.preflight_inventory),
         "invalid draft inventory shape")
    need(digest(canonical(plan.preflight_inventory)) == plan.inventory_sha256 and
         digest(canonical({"domain": DOMAIN, "window": plan.window_binding_sha256,
                           "preflight": plan.preflight_sha256, "inventory": plan.inventory_sha256,
                           "installation_manifest_sha256": plan.installation_manifest_sha256})) ==
         plan.plan_sha256, "draft plan digest mismatch")
    _keys(observation, ("plan_sha256", "window_binding_sha256", "capture_sha256", *keys),
          "observation shape")
    need(observation["plan_sha256"] == plan.plan_sha256 and
         observation["window_binding_sha256"] == plan.window_binding_sha256 and
         hex64(observation["capture_sha256"]), "observation binding mismatch")


def review_guard(plan, observation):
    """Check the captured guard shape only; never perform a start/stop test."""
    _bound(plan, observation, ("paths", "units", "policy_returns", "checks"))
    expected = guard_path_records()
    _keys(observation["paths"], expected, "guard path coverage")
    for path, wanted in expected.items():
        actual = observation["paths"][path]
        _keys(actual, wanted, "guard stat shape")
        need(actual == wanted and all(type(actual[k]) is type(v) for k, v in wanted.items()),
             "guard file/link drift")
    _unit_states(observation["units"], guarded=True)
    rows = observation["policy_returns"]
    args = policy_matrix_args()
    need(type(rows) is list and len(rows) == len(args), "policy matrix coverage")
    for row, expected_args in zip(rows, args):
        _keys(row, ("args", "exit"), "policy observation shape")
        need(row["args"] == expected_args and type(row["exit"]) is int
             and row["exit"] == 101, "policy denial not established")
    _complete_checks(observation["checks"], GUARD_CHECKS)
    return ObservationShape(plan.plan_sha256, digest(canonical(observation)), "GUARD_SHAPE_ONLY")


def review_post_install(plan, observation):
    """Future actual post-install evidence shape; still cannot accept execution.

    Before any cleanup or next stage the reviewer must independently inspect
    original stdout/stderr, dpkg/trigger/journal/unit/process/socket/guard
    interval and fresh identity. In particular never stop/restart/reload
    nftables: its ExecStop flushes the ruleset. A final mask does not establish
    that there was no earlier start. No automatic repair/unmask/retry.
    """
    _bound(plan, observation, ("inventory", "tools", "guard", "checks", "absent_sockets"))
    _inventory(observation["inventory"], after=True)
    # No additions, removals, updates or changed architecture outside six
    # fixed packages. Captured full inventory, not an implicit apt resolution.
    before = plan.preflight_inventory
    by_name = {row[0]: row for row in before}
    by_name.update({p.package: (p.package, "amd64", p.version, "install ok installed")
                    for p in PACKAGES})
    need(tuple(tuple(row) for row in observation["inventory"]) ==
         tuple(by_name[key] for key in sorted(by_name)), "extra package/inventory change")
    need(type(observation["tools"]) is dict
         and observation["tools"] == dict(TOOL_PINS), "installed binary pin mismatch")
    review_guard(plan, observation["guard"])
    _exact_absence(observation["absent_sockets"], SOCKETS)
    _complete_checks(observation["checks"], POST_CHECKS)
    return ObservationShape(plan.plan_sha256, digest(canonical(observation)), "POST_SHAPE_ONLY")
