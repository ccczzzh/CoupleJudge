"""Only new, non-activating AWS MySQL pin/receipt comparison candidate tests."""
import json
from pathlib import Path
import unittest

from authorization import Hold, canonical, digest, IMAGE_CONFIG as LEGACY_IMAGE_CONFIG
import aws_mysql_identity as candidate
from controller_helper import REV9, REV10
import migration_branch

FIX = Path(__file__).resolve().parent
MANIFEST = (FIX / "AWS_MYSQL_MANIFEST.json").read_bytes()
CONFIG = (FIX / "AWS_MYSQL_CONFIG.json").read_bytes()


def artifact(manifest=MANIFEST, config=CONFIG, archive=candidate.MYSQL_ARCHIVE_SHA256):
    return candidate.verify_aws_mysql_artifact(manifest, config, image_archive_sha256=archive)


def branch(**overrides):
    opts = {"image_archive_sha256": candidate.MYSQL_ARCHIVE_SHA256,
            "source_sha": candidate.SOURCE_SHA, "backend_sha256": candidate.BACKEND_SHA256,
            "role": "S", "phase": "0009"}
    opts.update(overrides)
    return json.loads(candidate.plan_aws_mysql_branch(MANIFEST, CONFIG, **opts))


def fixture_observation(repos=None):
    # These are synthetic inspect/build shapes, not actual image/container/Guest records.
    a = json.loads(artifact())
    image = {"Id": candidate.IMAGE_CONFIG, "Os": "linux", "Architecture": "amd64",
             "RootFS": {"Type": "layers", "Layers": [x["diff_id"] for x in a["layers"]]},
             "RepoDigests": ["mysql@" + candidate.IMAGE_MANIFEST] if repos is None else repos}
    container = {"Id": "1" * 64, "Image": candidate.IMAGE_CONFIG, "State": {"Running": True}}
    expected = {"server_version": "8.0.46", "package_name": "mysql-community-server-minimal",
                "package_version_release": "8.0.46-1.el9", "package_architecture": "x86_64",
                "mysqld_binary_sha256": "2" * 64, "independent_build_review_sha256": "3" * 64}
    observed = {k: v for k, v in expected.items() if k != "independent_build_review_sha256"}
    observed.update(container_id=container["Id"], image_config=candidate.IMAGE_CONFIG,
                    server_generation_sha256="4" * 64, build_evidence_sha256="5" * 64)
    return image, container, expected, observed


def compare(evidence):
    image, container, expected, observed = evidence
    return json.loads(candidate.compare_aws_mysql_observation(
        MANIFEST, CONFIG, image_archive_sha256=candidate.MYSQL_ARCHIVE_SHA256,
        image_inspect_raw=canonical(image), container_inspect_raw=canonical(container),
        expected_build_raw=canonical(expected), observed_build_raw=canonical(observed)))


class AwsMysqlIdentityTests(unittest.TestCase):
    def test_pin_original_metadata_exact_order(self):
        a = json.loads(artifact())
        m, c = json.loads(MANIFEST), json.loads(CONFIG)
        self.assertEqual(a["image_manifest"], "sha256:" + digest(MANIFEST))
        self.assertEqual(a["image_config"], "sha256:" + digest(CONFIG))
        self.assertEqual(a["layers"], [{"compressed_digest": r["digest"], "compressed_size": r["size"],
                                       "diff_id": d} for r, d in zip(m["layers"], c["rootfs"]["diff_ids"])])
        self.assertEqual(len(a["layers"]), 11)
        self.assertEqual(a["mysql_version_declared"], "8.0.46-1.el9")
        self.assertEqual(a["mysql_archive_sha256"], candidate.MYSQL_ARCHIVE_SHA256)
        self.assertFalse(a["archive_bytes_measured_here"])
        self.assertEqual(a["server_build_acceptance"], "NOT_ESTABLISHED")
        self.assertEqual(a["runtime_authorization"], "HOLD")

    def test_manifest_or_config_byte_drift_rejected(self):
        for m, c in ((CONFIG, MANIFEST), (MANIFEST[:-1] + b" ", CONFIG),
                     (MANIFEST, CONFIG[:-1] + b" "), (bytearray(MANIFEST), CONFIG)):
            with self.subTest(manifest_type=type(m).__name__, lengths=(len(m), len(c))):
                with self.assertRaises(Hold):
                    artifact(m, c)
        m = json.loads(MANIFEST); m["layers"].reverse()
        with self.assertRaises(Hold):
            artifact(canonical(m), CONFIG)

    def test_archive_pin_is_distinct_and_exact(self):
        for value in (candidate.IMAGE_CONFIG[7:], candidate.IMAGE_MANIFEST[7:], LEGACY_IMAGE_CONFIG[7:],
                      "", "f" * 64):
            with self.subTest(value=value):
                with self.assertRaises(Hold):
                    artifact(archive=value)

    def test_exact_branch_revision_plan_only(self):
        for role, phase, before, after in (("S", "0009", None, REV9), ("T", "0010", REV9, REV10)):
            p = branch(role=role, phase=phase)
            self.assertEqual(p["artifact_pins_sha256"], digest(artifact()))
            self.assertEqual(p["source_sha"], candidate.SOURCE_SHA)
            self.assertEqual(p["backend_sha256"], candidate.BACKEND_SHA256)
            self.assertEqual(p["revision_0010_blob"], candidate.REV10_BLOB)
            self.assertEqual(p["expected_before_revision"], before)
            self.assertEqual(p["expected_after_revision"], after)
            self.assertEqual(p["migration_execution"], "NOT_EXECUTED")
            self.assertEqual(p["runtime_authorization"], "HOLD")
            self.assertFalse(p["backend_bytes_measured_here"])

    def test_wrong_branch_source_or_phase_rejected(self):
        for opts in ({"source_sha": "4dcfe537b687dcaf52f2f43c95d1867864861056"},
                     {"backend_sha256": "a" * 64}, {"role": "S", "phase": "0010"},
                     {"role": "T", "phase": "0009"}, {"phase": 9}, {"phase": "head"}):
            with self.subTest(opts=opts):
                with self.assertRaises(Hold):
                    branch(**opts)

    def test_observation_comparison_stays_hold(self):
        evidence = fixture_observation()
        result = compare(evidence)
        self.assertEqual(result["runtime_authorization"], "HOLD")
        self.assertEqual(result["server_build_acceptance"], "NOT_ESTABLISHED")
        self.assertFalse(result["authenticated_live_observation"])
        self.assertEqual(result["expected_build_sha256"], digest(canonical(evidence[2])))
        self.assertEqual(result["observed_build_sha256"], digest(canonical(evidence[3])))
        self.assertEqual(result["repo_digest_status"], "PRESENT_COMPARISON_ONLY")

    def test_absent_repo_digests_never_fabricate_manifest_receipt(self):
        evidence = fixture_observation(repos=[])
        result = compare(evidence)
        self.assertEqual(result["repo_digest_status"], "ABSENT_ACTUAL_LOAD_CONTRACT_REQUIRED")
        self.assertEqual(result["runtime_authorization"], "HOLD")
        self.assertFalse(result["authenticated_live_observation"])

    def test_wrong_repo_digest_legacy_or_config_id_rejected(self):
        for repos in (["mysql@" + candidate.IMAGE_CONFIG], ["mysql@" + LEGACY_IMAGE_CONFIG],
                      ["other@" + candidate.IMAGE_MANIFEST], ["mysql:8.0"], None,
                      ["mysql@" + candidate.IMAGE_MANIFEST] * 2):
            with self.subTest(repos=repos):
                e = fixture_observation(); e[0]["RepoDigests"] = repos
                with self.assertRaises(Hold):
                    compare(e)

    def test_actual_image_id_and_container_image_field_are_distinct(self):
        for target, field in ((0, "Id"), (1, "Image")):
            for bad in (LEGACY_IMAGE_CONFIG, candidate.IMAGE_MANIFEST, "mysql:8.0.46"):
                e = fixture_observation(); e[target][field] = bad
                # A matching tag/config field is not instead an immutable Image ID.
                e[1]["Config"] = {"Image": candidate.IMAGE_CONFIG}
                with self.subTest(target=target, field=field, bad=bad):
                    with self.assertRaises(Hold):
                        compare(e)

    def test_platform_and_diff_id_order_drift(self):
        for field, value in (("Architecture", "arm64"), ("Os", "windows")):
            e = fixture_observation(); e[0][field] = value
            with self.subTest(field=field):
                with self.assertRaises(Hold):
                    compare(e)
        e = fixture_observation(); e[0]["RootFS"]["Layers"].reverse()
        with self.assertRaises(Hold):
            compare(e)

    def test_declared_version_alone_is_not_server_build(self):
        for i, field, bad in ((2, "mysqld_binary_sha256", ""), (3, "server_version", "8.0"),
                              (3, "package_version_release", "8.0.46"), (3, "mysqld_binary_sha256", "a"*64),
                              (3, "container_id", "9"*64), (3, "build_evidence_sha256", ""),
                              (3, "image_config", candidate.IMAGE_MANIFEST)):
            e = fixture_observation(); e[i][field] = bad
            with self.subTest(field=field):
                with self.assertRaises(Hold):
                    compare(e)
        e = fixture_observation(); del e[2]["independent_build_review_sha256"]
        with self.assertRaises(Hold):
            compare(e)

    def test_duplicate_build_observation_field_rejected(self):
        image, container, expected, obs = fixture_observation()
        bad = canonical(obs)[:-1] + b',"container_id":"' + b"1"*64 + b'"}'
        with self.assertRaises(Hold):
            candidate.compare_aws_mysql_observation(
                MANIFEST, CONFIG, image_archive_sha256=candidate.MYSQL_ARCHIVE_SHA256,
                image_inspect_raw=canonical(image), container_inspect_raw=canonical(container),
                expected_build_raw=canonical(expected), observed_build_raw=bad)

    def test_legacy_and_new_activation_still_hold(self):
        with self.assertRaises(Hold):
            migration_branch.activate_live()
        with self.assertRaises(Hold):
            candidate.activate_live(plan=branch(), observation=compare(fixture_observation()))
        self.assertNotEqual(candidate.IMAGE_CONFIG, LEGACY_IMAGE_CONFIG)


if __name__ == "__main__":
    unittest.main()
