"""P0-26 AWS MySQL identity/branch candidate, non-activating.

Raw OCI metadata is pinned independently from the image archive and config/Image
ID. The caller-supplied archive digest is a comparison, not an archive read.
Image/Container inspect and build comparisons are offline evidence-shape checks,
not authenticated observations, approvals, loaded-image or SQL acceptance.
No old guard or Hosted contract is changed. No CLI, runtime, or SQL path exists.
"""
from authorization import Hold, canonical, digest, digest_id, hex64, json_object, need
from controller_helper import REV9, REV10

IMAGE_MANIFEST = "sha256:62fb722c78b24245ddff1796a0fcee4a49cc5b87e0aaaf20c92d1da9e0a2497b"
IMAGE_CONFIG = "sha256:6cd09145362dfe6831b14545de3d5fd6cc75c37cfd6ef8561429c1fc73518b39"
MYSQL_ARCHIVE_SHA256 = "2e2ed85fb8c72098af0ba8e3923c3f01f337692f8ae4ff85316a8af4fb2512e9"
MYSQL_ARCHIVE_BYTES = 233615360
MYSQL_VERSION_DECLARED = "8.0.46-1.el9"
SERVER_VERSION_CANDIDATE = "8.0.46"
SERVER_PACKAGE_CANDIDATE = "mysql-community-server-minimal"
SOURCE_SHA = "0f9efbe21d7f8276a28ede0fd3972f93cffe78ab"
BACKEND_SHA256 = "3134bfe26107f88be70e4d2489d0dc29d580e9069d026307ef1a2cc65a405597"
BACKEND_ARCHIVE_BYTES = 450560
REV10_BLOB = "7f00a1c7126afc18392075575efdff14cd8fd43a"
_MAX_OBSERVATION = 65536
_BUILD_KEYS = {"server_version", "package_name", "package_version_release", "package_architecture",
               "mysqld_binary_sha256"}


def verify_aws_mysql_artifact(manifest_raw, config_raw, *, image_archive_sha256):
    """Compare fixed public R2 OCI metadata bytes; produce canonical non-authority pins.

    The full reviewed compressed-layer/DiffID and archive hashes are reused, not
    recomputed by this method. Ordered layer descriptors and DiffIDs are read
    only from the exact pinned original metadata bytes. This does not read an
    archive, load an image, manufacture RepoDigests or establish server build.
    """
    try:
        need(type(manifest_raw) is bytes and len(manifest_raw) == 3045
             and "sha256:" + digest(manifest_raw) == IMAGE_MANIFEST, "manifest byte identity")
        need(type(config_raw) is bytes and len(config_raw) == 6946
             and "sha256:" + digest(config_raw) == IMAGE_CONFIG, "config byte identity")
        need(hex64(image_archive_sha256) and image_archive_sha256 == MYSQL_ARCHIVE_SHA256, "archive pin mismatch")
        m, c = json_object(manifest_raw), json_object(config_raw)
        need(type(m["schemaVersion"]) is int and m["schemaVersion"] == 2
             and m["mediaType"] == "application/vnd.oci.image.manifest.v1+json"
             and m["config"] == {"mediaType": "application/vnd.oci.image.config.v1+json",
                                  "digest": IMAGE_CONFIG, "size": len(config_raw)}, "OCI config descriptor")
        need(c["os"] == "linux" and c["architecture"] == "amd64"
             and c["rootfs"]["type"] == "layers", "OCI platform/rootfs")
        rows, diffs = m["layers"], c["rootfs"]["diff_ids"]
        need(type(rows) is list and type(diffs) is list and len(rows) == len(diffs) == 11
             and all(digest_id(x) for x in diffs), "ordered OCI layers")
        need(all(type(r) is dict and set(r) == {"mediaType", "digest", "size"}
                 and r["mediaType"] == "application/vnd.oci.image.layer.v1.tar+gzip"
                 and digest_id(r["digest"]) and type(r["size"]) is int and r["size"] > 0
                 for r in rows) and sum(r["size"] for r in rows) == 233581538, "compressed layer descriptors")
        env = c["config"]["Env"]
        need(type(env) is list and [x for x in env if x.startswith("MYSQL_VERSION=")]
             == ["MYSQL_VERSION=" + MYSQL_VERSION_DECLARED], "declared MySQL version")
        return canonical({
            "kind": "CJ_P026_AWS_MYSQL_ARTIFACT_PIN_COMPARISON_ONLY_V1",
            "mysql_archive_sha256": MYSQL_ARCHIVE_SHA256,
            "mysql_archive_bytes": MYSQL_ARCHIVE_BYTES,
            "image_manifest": IMAGE_MANIFEST, "image_config": IMAGE_CONFIG,
            "os": "linux", "architecture": "amd64",
            "layers": [{"compressed_digest": r["digest"], "compressed_size": r["size"], "diff_id": d}
                       for r, d in zip(rows, diffs)],
            "mysql_version_declared": MYSQL_VERSION_DECLARED,
            "server_build_acceptance": "NOT_ESTABLISHED",
            "archive_bytes_measured_here": False, "runtime_authorization": "HOLD",
        })
    except (KeyError, TypeError, ValueError, AttributeError):
        raise Hold("offline OCI identity rejected") from None


def plan_aws_mysql_branch(manifest_raw, config_raw, *, image_archive_sha256,
                          source_sha, backend_sha256, role, phase):
    """Bind only candidate source and phase pins to the existing revision contract.

    The backend bytes must be checked independently by the reviewed acquisition
    boundary; this comparison does not stage them. REV9/REV10 are reused from
    controller_helper. No Hosted Target or online Grant is fabricated. The
    resulting before/after revisions are intended states, never observed SQL.
    """
    need(type(source_sha) is str and hex64(backend_sha256)
         and source_sha == SOURCE_SHA and backend_sha256 == BACKEND_SHA256, "fixed source pin mismatch")
    need(type(role) is str and type(phase) is str and
         (role, phase) in (("S", "0009"), ("T", "0010")), "phase/role mismatch")
    artifact_raw = verify_aws_mysql_artifact(manifest_raw, config_raw,
                                              image_archive_sha256=image_archive_sha256)
    return canonical({
        "kind": "CJ_P026_AWS_MYSQL_BRANCH_PLAN_ONLY_V1", "artifact": json_object(artifact_raw),
        "artifact_pins_sha256": digest(artifact_raw), "source_sha": source_sha,
        "backend_sha256": backend_sha256, "backend_archive_bytes": BACKEND_ARCHIVE_BYTES,
        "revision_0010_blob": REV10_BLOB, "role": role, "phase": phase,
        "expected_before_revision": None if phase == "0009" else REV9,
        "expected_after_revision": REV9 if phase == "0009" else REV10,
        "backend_bytes_measured_here": False, "migration_execution": "NOT_EXECUTED",
        "runtime_authorization": "HOLD",
    })


def _bounded_json(raw):
    need(type(raw) is bytes and 0 < len(raw) <= _MAX_OBSERVATION, "candidate evidence size")
    return json_object(raw)


def compare_aws_mysql_observation(manifest_raw, config_raw, *, image_archive_sha256,
                                  image_inspect_raw, container_inspect_raw,
                                  expected_build_raw, observed_build_raw):
    """Offline comparison of *supplied* image/container/build evidence shapes.

    Exact manifest bytes are checked before comparing immutable Image ID and
    ordered RootFS DiffIDs. Absent RepoDigests is not invented from Image ID:
    the existing Engine lifecycle still requires a manifest-bearing receipt,
    so it remains blocked pending a separately reviewed actual load contract.
    A supplied, future independently reviewed expected build record is compared
    against actual-shaped evidence of the same container; neither is trusted
    by this function. No real binary digest/build pin was obtained here.
    """
    try:
        pins_raw = verify_aws_mysql_artifact(manifest_raw, config_raw,
                                               image_archive_sha256=image_archive_sha256)
        pins = json_object(pins_raw)
        image, container = _bounded_json(image_inspect_raw), _bounded_json(container_inspect_raw)
        need(image["Id"] == IMAGE_CONFIG and image["Os"] == "linux"
             and image["Architecture"] == "amd64" and image["RootFS"]["Type"] == "layers"
             and image["RootFS"]["Layers"] == [r["diff_id"] for r in pins["layers"]],
             "image inspect config/platform/ordered DiffIDs mismatch")
        repos = image["RepoDigests"]
        need(type(repos) is list and all(type(x) is str and x in (
            "mysql@" + IMAGE_MANIFEST, "library/mysql@" + IMAGE_MANIFEST,
            "docker.io/library/mysql@" + IMAGE_MANIFEST) for x in repos)
             and len(set(repos)) == len(repos),
            "observed RepoDigests mismatch")
        need(hex64(container["Id"]) and container["Image"] == IMAGE_CONFIG
             and container["State"]["Running"] is True, "container Image ID or candidate state mismatch")
        expected, observed = _bounded_json(expected_build_raw), _bounded_json(observed_build_raw)
        need(set(expected) == _BUILD_KEYS | {"independent_build_review_sha256"}
             and set(observed) == _BUILD_KEYS | {"container_id", "image_config",
                                                 "server_generation_sha256", "build_evidence_sha256"},
             "separate build evidence fields")
        need(expected["server_version"] == SERVER_VERSION_CANDIDATE
             and expected["package_name"] == SERVER_PACKAGE_CANDIDATE
             and expected["package_version_release"] == MYSQL_VERSION_DECLARED
             and expected["package_architecture"] == "x86_64"
             and hex64(expected["mysqld_binary_sha256"])
             and hex64(expected["independent_build_review_sha256"]), "expected actual-build pins")
        need(all(type(observed[k]) is type(expected[k]) and observed[k] == expected[k]
                 for k in _BUILD_KEYS)
             and observed["container_id"] == container["Id"] and observed["image_config"] == IMAGE_CONFIG
             and hex64(observed["server_generation_sha256"])
             and hex64(observed["build_evidence_sha256"]), "observed build or container mismatch")
        return canonical({
            "kind": "CJ_P026_AWS_MYSQL_OBSERVATION_COMPARISON_ONLY_V1",
            "artifact_pins_sha256": digest(pins_raw),
            "image_manifest": IMAGE_MANIFEST, "image_config": IMAGE_CONFIG,
            "repo_digest_status": ("PRESENT_COMPARISON_ONLY" if repos else
                                   "ABSENT_ACTUAL_LOAD_CONTRACT_REQUIRED"),
            "image_inspect_sha256": digest(image_inspect_raw),
            "container_inspect_sha256": digest(container_inspect_raw),
            "expected_build_sha256": digest(expected_build_raw),
            "observed_build_sha256": digest(observed_build_raw),
            "authenticated_live_observation": False, "server_build_acceptance": "NOT_ESTABLISHED",
            "runtime_authorization": "HOLD",
        })
    except (KeyError, TypeError, ValueError, AttributeError):
        raise Hold("offline MySQL observation rejected") from None


def activate_live(*args, **kwargs):
    raise Hold("AWS MYSQL MIGRATION HOLD: actual load, source, build, Helper and live authorization not established")
