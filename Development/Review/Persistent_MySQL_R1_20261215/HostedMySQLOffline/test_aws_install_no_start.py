"""New P0-26 installation candidate tests: synthetic normalized data only.
No guest capture, command execution, package parsing/install, or daemon/API.
"""
import copy
from dataclasses import replace
import unittest

import aws_install_no_start as n
from authorization import Hold


def preflight_fixture(window_binding_sha256="1" * 64, capture_sha256="2" * 64):
    """Synthetic fixture for offline tests only; never a measured observation."""
    return {
        "domain": n.DOMAIN, "window_binding_sha256": window_binding_sha256,
        "capture_sha256": capture_sha256, "guest": ["debian", "13", "amd64"],
        "packages": n.package_pin_records(),
        "inventory": [[name, "all" if name == "init-system-helpers" else "amd64",
                       ver, "install ok installed"] for name, ver in sorted(n.EXISTING)],
        "helpers": {path: {"kind": "regular", "uid": 0, "gid": 0, "mode": 0o755,
                           "sha256": sha} for path, sha in n.HELPERS},
        "trigger_hashes": dict(n.TRIGGER_PINS),
        "paths": dict.fromkeys(n.ABSENT_PATHS, "ABSENT_LSTAT"),
        "units": n.unit_state_records(guarded=False),
        "checks": dict.fromkeys(n.PREFLIGHT_CHECKS, True),
    }


def guard_fixture(plan):
    return {
        "window_binding_sha256": plan.window_binding_sha256,
        "plan_sha256": plan.plan_sha256, "capture_sha256": "3" * 64,
        "paths": n.guard_path_records(), "units": n.unit_state_records(guarded=True),
        "policy_returns": [{"args": args, "exit": 101} for args in n.policy_matrix_args()],
        "checks": dict.fromkeys(n.GUARD_CHECKS, True),
    }


def post_fixture(plan):
    inventory = [list(row) for row in plan.preflight_inventory]
    inventory.extend([p.package, "amd64", p.version, "install ok installed"] for p in n.PACKAGES)
    return {
        "window_binding_sha256": plan.window_binding_sha256,
        "plan_sha256": plan.plan_sha256, "capture_sha256": "4" * 64,
        "guard": guard_fixture(plan), "inventory": sorted(inventory),
        "tools": dict(n.TOOL_PINS), "absent_sockets": dict.fromkeys(n.SOCKETS, "ABSENT_LSTAT"),
        "checks": dict.fromkeys(n.POST_CHECKS, True),
    }


class AwsNoStartTests(unittest.TestCase):
    def test_fixed_six_manifest_bound_and_never_authorization(self):
        first = n.prepare_installation(preflight_fixture())
        second = n.prepare_installation(preflight_fixture("5" * 64, "6" * 64))
        self.assertEqual(tuple(p.package for p in first.install_order),
                         ("libjansson4", "libnftables1", "nftables",
                          "containerd.io", "docker-ce-cli", "docker-ce"))
        self.assertEqual(sum(p.size for p in first.install_order), 57390584)
        self.assertEqual(first.guard_units, ("containerd.service", "docker.service",
                                            "docker.socket", "nftables.service"))
        self.assertEqual(first.installation_manifest_sha256, second.installation_manifest_sha256)
        self.assertEqual(first.installation_manifest_sha256, n.installation_manifest_sha256())
        self.assertNotEqual(first.plan_sha256, second.plan_sha256)
        self.assertEqual((first.installation_status, first.runtime_authorization,
                          first.execution_status), ("HOLD", "HOLD", "NOT_EXECUTED"))

    def test_exact_package_pin_size_version_and_order(self):
        for error in ("digest", "size", "epoch", "order", "extra"):
            with self.subTest(error=error):
                f = preflight_fixture()
                if error == "digest":
                    f["packages"][0]["sha256"] = "0" * 64
                elif error == "size":
                    f["packages"][0]["size"] += 1
                elif error == "epoch":
                    f["packages"][-1]["version"] = f["packages"][-1]["version"].removeprefix("5:")
                elif error == "order":
                    f["packages"].reverse()
                else:
                    f["packages"].append({"filename": "reference-libc-bin.deb"})
                with self.assertRaises(Hold):
                    n.prepare_installation(f)

    def test_all_five_previous_missing_source_dependencies_and_inventory(self):
        for name in ("libgmp10", "libmnl0", "libnftnl11", "libxtables12", "libedit2"):
            for error in ("missing", "version", "architecture"):
                with self.subTest(name=name, error=error):
                    f = preflight_fixture()
                    row = next(r for r in f["inventory"] if r[0] == name)
                    if error == "missing":
                        f["inventory"].remove(row)
                    elif error == "version":
                        row[2] = "0.1"
                    else:
                        row[1] = "arm64"
                    with self.assertRaises(Hold):
                        n.prepare_installation(f)
        for error in ("duplicate", "unsorted", "half-configured", "installed-conflict", "prior-install"):
            with self.subTest(error=error):
                f = preflight_fixture()
                if error == "duplicate":
                    f["inventory"].append(copy.deepcopy(f["inventory"][0]))
                elif error == "unsorted":
                    f["inventory"].reverse()
                elif error == "half-configured":
                    f["inventory"][0][3] = "install ok half-configured"
                else:
                    name = "docker.io" if error == "installed-conflict" else "nftables"
                    f["inventory"].append([name, "amd64", "1.0.0", "install ok installed"])
                    f["inventory"].sort()
                with self.assertRaises(Hold):
                    n.prepare_installation(f)

    def test_helper_trigger_and_live_precondition_drift(self):
        for error in ("helper-hash", "helper-mode", "trigger", "no-jobs", "asserted-incomplete"):
            with self.subTest(error=error):
                f = preflight_fixture()
                if error == "helper-hash":
                    f["helpers"]["/usr/bin/deb-systemd-invoke"]["sha256"] = "f" * 64
                elif error == "helper-mode":
                    f["helpers"]["/usr/bin/deb-systemd-invoke"]["mode"] = 0o777
                elif error == "trigger":
                    f["trigger_hashes"]["/var/lib/dpkg/triggers/Unincorp"] = "f" * 64
                elif error == "no-jobs":
                    f["checks"]["no_default_process_socket_listener_or_jobs"] = 1
                else:
                    f["checks"]["complete_sorted_inventory_captured"] = False
                with self.assertRaises(Hold):
                    n.prepare_installation(f)

    def test_initial_fourth_unit_mask_and_policy_collision_rejected(self):
        for path in (n.POLICY_PATH, n.MARKER_PATH, "/etc/nftables.conf",
                     "/etc/systemd/system/nftables.service",
                     "/run/systemd/system/nftables.service",
                     "/var/lib/systemd/deb-systemd-helper-masked/nftables.service"):
            with self.subTest(path=path):
                f = preflight_fixture()
                f["paths"][path] = "DANGLING_SYMLINK_EXISTS"
                with self.assertRaises(Hold):
                    n.prepare_installation(f)
        f = preflight_fixture()
        del f["units"]["nftables.service"]
        with self.assertRaises(Hold):
            n.prepare_installation(f)

    def test_guard_matrix_and_all_four_unit_states_remain_hold(self):
        plan = n.prepare_installation(preflight_fixture())
        g = guard_fixture(plan)
        self.assertEqual(len(g["policy_returns"]), 60)
        result = n.review_guard(plan, g)
        self.assertEqual((result.kind, result.installation_status, result.runtime_authorization,
                          result.execution_status), ("GUARD_SHAPE_ONLY", "HOLD", "HOLD", "NOT_EXECUTED"))

    def test_reject_guard_drift_no_force_or_blind_cleanup(self):
        plan = n.prepare_installation(preflight_fixture())
        for error in ("fourth-mask", "marker", "nft-active", "policy-allow", "missing-101", "wrong-window", "forged-plan"):
            with self.subTest(error=error):
                g = guard_fixture(plan)
                if error == "fourth-mask":
                    del g["paths"]["/run/systemd/system/nftables.service"]
                elif error == "marker":
                    g["paths"][n.MARKER_PATH]["nlink"] = 2
                elif error == "nft-active":
                    g["units"]["nftables.service"]["active"] = "active"
                elif error == "policy-allow":
                    g["policy_returns"][-1]["exit"] = 104
                elif error == "missing-101":
                    g["policy_returns"].pop()
                elif error == "wrong-window":
                    g["window_binding_sha256"] = "6" * 64
                candidate = replace(plan, inventory_sha256="0" * 64) if error == "forged-plan" else plan
                with self.assertRaises(Hold):
                    n.review_guard(candidate, g)

    def test_post_exact_package_and_guard_observation_is_not_acceptance(self):
        plan = n.prepare_installation(preflight_fixture())
        result = n.review_post_install(plan, post_fixture(plan))
        self.assertEqual(result.kind, "POST_SHAPE_ONLY")
        self.assertEqual((result.installation_status, result.runtime_authorization,
                          result.execution_status), ("HOLD", "HOLD", "NOT_EXECUTED"))

    def test_post_drift_or_apparent_restart_cannot_be_repaired_into_pass(self):
        before = preflight_fixture()
        before["inventory"].append(["adduser", "all", "3.152", "install ok installed"])
        before["inventory"].sort()
        plan = n.prepare_installation(before)
        for error in ("extra-package", "upgrade", "binary", "socket", "guard-drift", "nft-stop"):
            with self.subTest(error=error):
                f = post_fixture(plan)
                if error == "extra-package":
                    f["inventory"].append(["python3-venv", "amd64", "3.13.5-1", "install ok installed"])
                    f["inventory"].sort()
                elif error == "upgrade":
                    next(r for r in f["inventory"] if r[0] == "adduser")[2] = "3.153"
                elif error == "binary":
                    f["tools"]["/usr/bin/docker"] = "f" * 64
                elif error == "socket":
                    f["absent_sockets"]["/run/docker.sock"] = "EXISTS"
                elif error == "guard-drift":
                    f["checks"]["all_four_guards_held_throughout_install"] = False
                else:
                    f["checks"]["no_nft_start_stop_reload_or_flush"] = False
                with self.assertRaises(Hold):
                    n.review_post_install(plan, f)
