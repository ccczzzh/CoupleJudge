"""Only deterministic synthetic fixtures; no live keys or authority."""
import unittest
from dataclasses import FrozenInstanceError
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from authorization import Hold, canonical, digest
from aws_authorization import HOST
from aws_install_no_start import installation_manifest_sha256
import aws_owner_attested_install_authorization as b

T0 = 1798243200  # 2026-12-26T00:00:00Z, fixed synthetic exercise
EXERCISE = "P026-20261226T000000Z"
KEYS = {role: Ed25519PrivateKey.from_private_bytes(bytes([i])*32)
        for i, role in enumerate(b.ROLES, 1)}  # synthetic, never retained as key files


def fixture(stage="READBACK", target="source", overrides=None):
    changes = overrides or {}
    def row(name, value):
        return {**value, **changes.get(name, {})}
    def doc(schema, **fields):
        return dict(schema=schema, scope=b.SCOPE, **fields)
    def raw(value):
        return canonical(value)
    def h(s):
        return digest(s.encode())
    def host(role, i):
        originals = {field: (role+field).encode() for field in HOST if field.endswith("_sha256")}
        record = dict(account_id=str(i)*12, region="eu-west-2",
                      availability_zone_id=f"euw2-az{i}", instance_id="i-"+str(i)*17,
                      instance_type="t3.small", image_id="ami-"+"a"*17,
                      launch_time="2026-12-26T00:00:10Z", eni_id="eni-"+str(i)*17,
                      volume_id="vol-"+str(i)*17,
                      **{k: digest(v) for k,v in originals.items()})
        return record, originals
    source, se = host("source", 1)
    recovery, re = host("recovery", 2)
    selected = source if target == "source" else recovery
    epoch = h("synthetic authority epoch")
    anchor = row("anchor", doc(b.ANCHOR, exercise_id=EXERCISE, authority_epoch_sha256=epoch,
        authority_version_sha256=h("synthetic immutable authority version"),
        t0=T0, operation_cutoff=T0+36*3600, absolute_exit=T0+48*3600))
    slots = row("slots", doc(b.SLOT_MANIFEST, exercise_id=EXERCISE, authority_epoch_sha256=epoch,
        slots=[dict(target_role=t, stage=s) for t in b.TARGETS for s in b.STAGES]))
    window = row("window", doc(b.WINDOW, exercise_id=EXERCISE, authority_epoch_sha256=epoch,
        stage=stage, target_role=target, boot_id_sha256=selected["boot_id_sha256"],
        not_before=T0+20, expires=T0+1800))
    risk = b"synthetic independent reviewed scope and risk record"
    review = b"synthetic report original"
    owner = b"synthetic Owner stage decision original"
    channel = b"synthetic independent review channel reference"
    roles = {k: ("synthetic identity "+k).encode() for k in b.ROLES}
    public = {k: v.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex()
              for k,v in KEYS.items()}
    policy = row("policy", doc(b.POLICY, evidence_grade=b.GRADE,
        risk_acceptance_sha256=digest(risk), ledger_anchor_sha256=digest(raw(anchor)),
        slot_manifest_sha256=digest(raw(slots)), role_keys=public))
    plan = b"synthetic independently pinned exact stage plan"
    prev = b"synthetic previous-stage evidence reference"
    source_install = None
    if target == "recovery" and stage == "INSTALL_NO_START":
        source_install = raw(row("source_install", doc(b.SOURCE_INSTALL, exercise_id=EXERCISE,
            authority_epoch_sha256=epoch, stage="INSTALL_NO_START", target_role="source",
            host_sha256=digest(raw(source)), boot_id_sha256=source["boot_id_sha256"],
            acceptance_evidence_sha256=h("synthetic Source acceptance original digest"),
            decision="PASS_SCOPED_SOURCE_INSTALL_REFERENCE_ONLY")))
    prior = row("prior", doc(b.PRIOR, exercise_id=EXERCISE, authority_epoch_sha256=epoch,
        stage=stage, target_role=target,
        previous_stage=("BOOTSTRAP","READBACK","GUARD_SIMULATION")[b.STAGES.index(stage)],
        host_sha256=digest(raw(selected)), boot_id_sha256=selected["boot_id_sha256"],
        evidence_sha256=digest(prev),
        source_install_evidence_sha256=None if source_install is None else digest(source_install)))
    pins = row("pins", doc(b.PINS, exercise_id=EXERCISE, authority_epoch_sha256=epoch,
        slot_manifest_sha256=digest(raw(slots)), source_host=source, recovery_host=recovery,
        target_role=target, stage=stage, boot_id_sha256=selected["boot_id_sha256"],
        window_binding_sha256=digest(raw(window)),
        installation_manifest_sha256=installation_manifest_sha256(),
        exact_stage_plan_sha256=digest(plan), previous_stage_evidence_sha256=digest(raw(prior))))
    enrollment = row("enrollment", doc(b.ENROLLMENT, policy_sha256=digest(raw(policy)),
        ledger_anchor_sha256=digest(raw(anchor)), slot_manifest_sha256=digest(raw(slots)),
        expected_pins_sha256=digest(raw(pins)), role_identity_evidence={k:digest(v) for k,v in roles.items()},
        review_channel_binding_sha256=digest(channel), not_before=T0+20, expires=T0+1800))
    common = dict(evidence_grade=b.GRADE, policy_sha256=digest(raw(policy)),
                  enrollment_sha256=digest(raw(enrollment)), stage=stage, target_role=target)
    request = row("request", doc(b.REQUEST, **common, exercise_id=EXERCISE,
        authority_epoch_sha256=epoch, attempt=1, challenge_sha256=h("synthetic challenge"),
        expected_pins_sha256=digest(raw(pins)), slot_manifest_sha256=digest(raw(slots)),
        requested_at=T0+30, expires=T0+1700))
    receipt = row("review", doc(b.REVIEW, **common, request_sha256=digest(raw(request)),
        decision="PASS_SCOPED_B_INSTALL_STAGE_PLAN", reviewed_at=T0+40,
        review_evidence_sha256=digest(review), review_channel_binding_sha256=digest(channel)))
    attestation = row("owner", doc(b.OWNER, **common, request_sha256=digest(raw(request)),
        review_receipt_sha256=digest(raw(receipt)), review_evidence_sha256=digest(review),
        owner_decision_evidence_sha256=digest(owner), authority_epoch_sha256=epoch,
        challenge_sha256=request["challenge_sha256"], decision="AUTHORIZE_B_STAGE_ONCE_OWNER_ATTESTED_REVIEW",
        issued_at=T0+50, expires=request["expires"]))
    signatures = {}
    for role, schema, value in (("request_authority", b.REQUEST, request), ("owner", b.OWNER, attestation)):
        # Explicit independent fixture preimage, not calling module's helper.
        preimage = raw(dict(schema="CJ_P026_B_INSTALL_ED25519_V1", role=role,
            document_schema=schema, document_sha256=digest(raw(value)),
            policy_sha256=digest(raw(policy)), enrollment_sha256=digest(raw(enrollment))))
        signatures[role] = KEYS[role].sign(preimage)
    return dict(request_raw=raw(request), review_raw=raw(receipt), owner_raw=raw(attestation),
                policy_raw=raw(policy), enrollment_raw=raw(enrollment),
                expected_enrollment_sha256=digest(raw(enrollment)), pins_raw=raw(pins),
                anchor_raw=raw(anchor), slot_manifest_raw=raw(slots), window_raw=raw(window),
                exact_stage_plan_raw=plan, previous_stage_raw=raw(prior), previous_evidence=prev,
                source_install_evidence=source_install, review_evidence=review, owner_evidence=owner,
                risk_evidence=risk, review_channel_evidence=channel, role_evidence=roles,
                host_evidence=dict(source=se,recovery=re), signatures=signatures,
                now=T0+60, monotonic_ns=100)


class BContractTests(unittest.TestCase):
    def reject(self, kwargs):
        with self.assertRaises(Hold):
            b.compare_candidate(**kwargs)

    def test_all_six_stage_targets_remain_nonactivating(self):
        slots = set()
        for stage in b.STAGES:
            for target in b.TARGETS:
                with self.subTest(stage=stage,target=target):
                    r = b.compare_candidate(**fixture(stage,target))
                    slots.add(r.slot_key)
                    self.assertEqual((r.runtime_authorization,r.installation_acceptance,r.grant_consumed),
                                     ("HOLD","HOLD",False))
                    self.assertEqual(r.deadline_ns,100+1640*10**9)
                    with self.assertRaises(FrozenInstanceError):
                        r.grant_consumed = True
        self.assertEqual(len(slots),6)

    def test_external_enrollment_and_raw_byte_pins(self):
        v=fixture()
        for k in ("enrollment_raw","policy_raw","pins_raw","anchor_raw","slot_manifest_raw",
                  "window_raw","previous_stage_raw","exact_stage_plan_raw"):
            with self.subTest(k=k):
                self.reject({**v,k:v[k]+b" "})
        self.reject({**v,"expected_enrollment_sha256":"0"*64})

    def test_real_review_and_distinct_owner_originals_required(self):
        v=fixture()
        for k in ("review_evidence","owner_evidence","risk_evidence","review_channel_evidence",
                  "previous_evidence"):
            with self.subTest(k=k):
                self.reject({**v,k:b""})
                self.reject({**v,k:b"wrong original"})
        self.reject(fixture(overrides={"owner":{"owner_decision_evidence_sha256":digest(v["review_evidence"])}}))

    def test_schema_grade_role_and_domain_refuse_fallback(self):
        for obj, fields in (("request",{"schema":"CJ_P026_AWS_REQUEST_V1"}),
                            ("policy",{"schema":"CJ_P026_AWS_SIGNER_POLICY_V1"}),
                            ("owner",{"evidence_grade":"REVIEWER_SIGNATURE"}),
                            ("review",{"decision":"PASS"}),
                            ("request",{"scope":"G02_SYNTHETIC_0009_RESTORE_0010"}),
                            ("review",{"fake_reviewer_verified":True})):
            with self.subTest(obj=obj,fields=fields):
                self.reject(fixture(overrides={obj:fields}))
        v=fixture()
        self.reject({**v,"signatures":{**v["signatures"],"independent_reviewer":b"x"*64}})
        self.reject({**v,"signatures":{"request_authority":v["signatures"]["owner"],
                                      "owner":v["signatures"]["request_authority"]}})

    def test_role_evidence_and_review_receipt_identity(self):
        v=fixture()
        self.reject({**v,"role_evidence":{"owner":v["role_evidence"]["request_authority"],
                                          "request_authority":v["role_evidence"]["owner"]}})
        self.reject({**v,"review_raw":fixture("GUARD_SIMULATION")["review_raw"]})
        self.reject(fixture(overrides={"enrollment":{"role_identity_evidence":
                    {role:digest(v["role_evidence"]["owner"]) for role in b.ROLES}}}))

    def test_bad_signature_or_duplicate_keys(self):
        v=fixture()
        bad=dict(v["signatures"]);bad["owner"]=b"x"*64
        self.reject({**v,"signatures":bad})
        self.reject({**v,"signatures":{"request_authority":b"x","owner":b"y"*64}})
        public=KEYS["owner"].public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex()
        self.reject(fixture(overrides={"policy":{"role_keys":{k:public for k in b.ROLES}}}))

    def test_noncanonical_duplicate_keys_wrong_types(self):
        v=fixture()
        self.reject({**v,"request_raw":b'{"schema":"a","schema":"b"}'})
        self.reject({**v,"request_raw":v["request_raw"]+b"\n"})
        self.reject({**v,"request_raw":bytearray(v["request_raw"])})
        self.reject(fixture(overrides={"request":{"attempt":True}}))
        self.reject(fixture(overrides={"request":{"attempt":2}}))

    def test_signed_wrong_role_stage_slot_and_previous_reference(self):
        for obj, fields in (("request",{"stage":"G02"}),
                            ("owner",{"target_role":"recovery"}),
                            ("prior",{"previous_stage":"GUARD_SIMULATION"}),
                            ("pins",{"installation_manifest_sha256":"a"*64}),
                            ("window",{"boot_id_sha256":"a"*64}),
                            ("slots",{"slots":[{"stage":"READBACK","target_role":"source"}]})):
            with self.subTest(obj=obj,fields=fields):
                self.reject(fixture(overrides={obj:fields}))

    def test_host_originals_and_boot_cannot_be_substituted(self):
        v=fixture()
        self.reject({**v,"host_evidence":{"source":v["host_evidence"]["recovery"],
                                       "recovery":v["host_evidence"]["source"]}})
        self.reject(fixture(overrides={"prior":{"host_sha256":"f"*64}}))
        self.reject(fixture(overrides={"pins":{"boot_id_sha256":"f"*64}}))

    def test_recovery_install_requires_exact_source_reference(self):
        v=fixture("INSTALL_NO_START","recovery")
        self.reject({**v,"source_install_evidence":None})
        self.reject(fixture("INSTALL_NO_START","recovery",
             {"source_install":{"target_role":"recovery"}}))
        self.reject(fixture("INSTALL_NO_START","recovery",
             {"source_install":{"boot_id_sha256":"f"*64}}))
        self.reject({**fixture(), "source_install_evidence":v["source_install_evidence"]})

    def test_chronology_deadline_and_reserved_time(self):
        for obj, fields in (("owner",{"issued_at":T0+100}),
                            ("review",{"reviewed_at":T0+55}),
                            ("request",{"requested_at":T0+45}),
                            ("request",{"expires":T0+800}),
                            ("window",{"expires":T0+1000}),
                            ("anchor",{"absolute_exit":T0+49*3600}),
                            ("anchor",{"operation_cutoff":T0+1000})):
            with self.subTest(obj=obj,fields=fields):
                self.reject(fixture(overrides={obj:fields}))
        v=fixture()
        self.reject({**v,"now":True})
        self.reject({**v,"monotonic_ns":-1})

    def test_same_slot_despite_new_challenge_signature(self):
        a=b.compare_candidate(**fixture())
        c=b.compare_candidate(**fixture(overrides={"request":{"challenge_sha256":"f"*64}}))
        self.assertEqual(a.slot_key,c.slot_key)
        self.assertNotEqual(a.binding_raw,c.binding_raw)
        # This proves stable namespace, not atomic consumption or repeat detection.

    def test_reservation_reference_every_single_field_bound(self):
        from authorization import json_object
        v=fixture("INSTALL_NO_START","source")
        compared=b.compare_candidate(**v)
        raw=compared.binding_raw
        result=b.compare_reservation_reference(verification=v,reservation_raw=raw,
                                                expected_reservation_sha256=digest(raw))
        self.assertFalse(result.grant_consumed)
        fields=json_object(raw)
        for k,val in fields.items():
            with self.subTest(k=k):
                modified=canonical({**fields,k:"tampered"})
                with self.assertRaises(Hold):
                    b.compare_reservation_reference(verification=v,reservation_raw=modified,
                                            expected_reservation_sha256=digest(modified))
        with self.assertRaises(Hold):
            b.compare_reservation_reference(verification=v,reservation_raw=raw,
                                            expected_reservation_sha256="0"*64)

    def test_reservation_reference_reverifies_originals(self):
        v=fixture()
        raw=b.compare_candidate(**v).binding_raw
        with self.assertRaises(Hold):
            b.compare_reservation_reference(verification={**v,"owner_evidence":b"tampered"},
                                            reservation_raw=raw,expected_reservation_sha256=digest(raw))
        with self.assertRaises(Hold):
            b.compare_reservation_reference(verification=b.compare_candidate(**v),
                                            reservation_raw=raw,expected_reservation_sha256=digest(raw))

    def test_invalid_stage_and_live_entry_have_no_effect_calls(self):
        # Targeted offline boundary only; no real installer or authority imported.
        for stage in ("GUARD_SIMULATION","INSTALL_NO_START"):
            with self.subTest(stage=stage), patch("builtins.open") as opened, \
                    patch("os.mkdir") as mkdir, patch("subprocess.run") as command:
                valid=fixture(stage)
                self.reject(fixture(stage,overrides={"owner":{"decision":"DENY"}}))
                self.reject({**valid,"owner_evidence":b""})
                self.reject({**valid,"now":T0+1700})
                self.reject({**valid,"signatures":{}})
                compared=b.compare_candidate(**valid)
                # Even an exact supplied reference cannot activate or dispatch.
                with self.assertRaises(Hold):
                    b.activate_live(stage, reservation_raw=compared.binding_raw)
                opened.assert_not_called()
                mkdir.assert_not_called()
                command.assert_not_called()


if __name__=="__main__":
    unittest.main()
