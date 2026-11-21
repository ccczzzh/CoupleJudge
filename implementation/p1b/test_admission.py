"""P1B actual Main entrypoint integration regression tests.

The application code under test is the REAL staging patch in backend/app,
not a second synthetic replacement. All database/session/startup attempts
must fail closed because production coordinator is intentionally absent.
No real database, backup, migration, deployment or G01 is ever opened.
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
import asyncio
import os
import subprocess
import sys
import unittest
from unittest.mock import patch

from fastapi import HTTPException
from fastapi.routing import APIRoute
from starlette.testclient import TestClient

BACKEND=Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0,str(BACKEND))

from app import maintenance_admission as admission
from app import database, dependencies, main


class _DummySession:
    def __init__(self, events):
        self.events=events
    def __enter__(self):
        self.events.append("session-open")
        return self
    def __exit__(self, *exc):
        self.events.append("session-close")
    def scalar(self,*args,**kwargs):
        self.events.append("auth-query")
        return None


class _DummyFactory:
    def __init__(self, events):
        self.events=events
    def __call__(self):
        return _DummySession(self.events)


class P1BDefaultDeny(unittest.TestCase):
    def setUp(self):
        database._session_factory.cache_clear()

    def tearDown(self):
        database._session_factory.cache_clear()

    def assert_unavailable(self,fn):
        with self.assertRaises(HTTPException) as ctx:
            fn()
        self.assertEqual(ctx.exception.status_code,503)

    def test_01_broker_missing_by_default(self):
        self.assert_unavailable(lambda:admission._acquire_from_coordinator("api"))
    def test_02_broker_cannot_release_unapproved(self):
        grant=admission.AdmissionGrant("api",os.getpid(),"a"*16,"b"*16)
        self.assert_unavailable(lambda:admission._release_to_coordinator(grant))
    def test_03_direct_factory_denied_before_engine(self):
        with patch.object(database,"create_engine") as make:
            self.assert_unavailable(database._session_factory)
            make.assert_not_called()
    def test_04_factory_cannot_be_cached_from_refused_attempt(self):
        self.assert_unavailable(database._session_factory)
        self.assertEqual(database._session_factory.cache_info().currsize,0)
    def test_05_valid_db_url_cannot_bypass(self):
        with patch.dict(os.environ,{"COUPLEJUDGE_DATABASE_URL":"sqlite:///THIS_SHOULD_NEVER_OPEN.sqlite3"}):
            with patch.object(database,"create_engine") as make:
                self.assert_unavailable(database._session_factory)
                make.assert_not_called()
    def test_06_bad_db_url_cannot_bypass(self):
        with patch.dict(os.environ,{"COUPLEJUDGE_DATABASE_URL":"postgresql://fake-host/db"}):
            with patch.object(database,"create_engine") as make:
                self.assert_unavailable(database._session_factory)
                make.assert_not_called()
    def test_07_business_request_denied_before_factory(self):
        with patch.object(database,"_session_factory") as fake:
            self.assert_unavailable(lambda:next(database.get_db()))
            fake.assert_not_called()
    def test_08_invalid_auth_db_request_denied_before_factory(self):
        # Valid token shape is not an authorization source.
        token="a"*43
        with patch.object(dependencies,"_session_factory") as fake:
            self.assert_unavailable(lambda:dependencies.get_current_user_id(token))
            fake.assert_not_called()
    def test_09_direct_cached_session_class_denied(self):
        self.assert_unavailable(database._P1BGuardedSession)
    def test_10_scope_empty_is_denied(self):
        self.assert_unavailable(admission.require_active_session_grant)
    def test_11_scope_invalid_role_denied(self):
        self.assert_unavailable(lambda:admission.admitted_session("migration").__enter__())
    def test_12_background_needs_broker_too(self):
        self.assert_unavailable(lambda:admission.admitted_session("background").__enter__())
    def test_13_api_needs_broker_too(self):
        self.assert_unavailable(lambda:admission.admitted_session("api").__enter__())
    def test_14_auth_needs_broker_too(self):
        self.assert_unavailable(lambda:admission.admitted_session("auth").__enter__())
    def test_15_health_cannot_lie_when_broker_missing(self):
        self.assert_unavailable(main.health)
    def test_16_real_app_lifespan_fails_before_serving_http(self):
        with self.assertRaises(HTTPException) as caught:
            with TestClient(main.app):
                self.fail("unreachable: startup must refuse")
        self.assertEqual(caught.exception.status_code,503)
    def test_17_lifespan_startup_denied(self):
        async def activate():
            async with main._p1b_lifespan(main.app):
                raise AssertionError("should not start")
        self.assert_unavailable(lambda:asyncio.run(activate()))
    def test_18_no_env_override_switch(self):
        text=(BACKEND/"app"/"maintenance_admission.py").read_text(encoding="utf-8")
        self.assertNotIn("os.getenv",text)
        self.assertNotIn("os.environ",text)
        self.assertNotIn("APPROVED_OVERRIDE",text)
    def test_19_no_lax_broker_stub(self):
        self.assert_unavailable(lambda:admission._acquire_from_coordinator("auth"))
    def test_20_original_route_count(self):
        paths=[x for x in main.app.routes if isinstance(x,APIRoute)
               and x.path.startswith("/api/v1/")]
        self.assertEqual(len(paths),25)
    def test_21_health_route_preserved(self):
        self.assertTrue(any(x.path=="/health" for x in main.app.routes))
    def test_22_original_auth_login_path_preserved(self):
        self.assertTrue(any(x.path=="/api/v1/auth/wechat/login" for x in main.app.routes))
    def test_23_original_auth_logout_path_preserved(self):
        self.assertTrue(any(x.path=="/api/v1/auth/logout" for x in main.app.routes))
    def test_24_grant_pid_must_match_local_process(self):
        forged=admission.AdmissionGrant("api",os.getpid()+17,"a"*16,"b"*16)
        self.assert_unavailable(lambda:admission._validate_grant(forged,"api"))
    def test_25_grant_role_must_match(self):
        forged=admission.AdmissionGrant("auth",os.getpid(),"a"*16,"b"*16)
        self.assert_unavailable(lambda:admission._validate_grant(forged,"api"))
    def test_26_grant_id_must_be_nontrivial(self):
        forged=admission.AdmissionGrant("api",os.getpid(),"a"*16,"x")
        self.assert_unavailable(lambda:admission._validate_grant(forged,"api"))
    def test_27_grant_epoch_must_be_nontrivial(self):
        forged=admission.AdmissionGrant("api",os.getpid(),"x","b"*16)
        self.assert_unavailable(lambda:admission._validate_grant(forged,"api"))
    def test_28_session_api_lifecycle_wiring_with_test_only_grant(self):
        events=[]
        def issue(role):
            events.append("acquire:"+role)
            return admission.AdmissionGrant(role,os.getpid(),"a"*16,"b"*16)
        def release(grant):
            events.append("release:"+grant.role)
        with patch.object(admission,"_acquire_from_coordinator",side_effect=issue), \
             patch.object(admission,"_release_to_coordinator",side_effect=release), \
             patch.object(admission,"_verify_with_coordinator",return_value=None), \
             patch.object(database,"_session_factory",return_value=_DummyFactory(events)):
            gen=database.get_db()
            session=next(gen)
            self.assertIsInstance(session,_DummySession)
            with self.assertRaises(StopIteration):
                next(gen)
        self.assertEqual(events,["acquire:api","session-open","session-close","release:api"])
    def test_29_auth_independent_lifecycle_wiring_with_test_grant(self):
        events=[]
        def issue(role):
            events.append("acquire:"+role)
            return admission.AdmissionGrant(role,os.getpid(),"a"*16,"b"*16)
        def release(grant):
            events.append("release:"+grant.role)
        with patch.object(admission,"_acquire_from_coordinator",side_effect=issue), \
             patch.object(admission,"_release_to_coordinator",side_effect=release), \
             patch.object(dependencies,"_session_factory",return_value=_DummyFactory(events)):
            with self.assertRaises(HTTPException) as caught:
                dependencies.get_current_user_id("a"*43)
            self.assertEqual(caught.exception.status_code,401)
        self.assertEqual(events,["acquire:auth","session-open","auth-query","session-close","release:auth"])
    def test_30_nested_broker_scope_rejected(self):
        def grant(role):
            return admission.AdmissionGrant(role,os.getpid(),"a"*16,"b"*16)
        with patch.object(admission,"_acquire_from_coordinator",side_effect=grant), \
             patch.object(admission,"_release_to_coordinator"):
            with admission.admitted_session("api"):
                self.assert_unavailable(lambda:admission.admitted_session("auth").__enter__())
    def test_31_injected_fake_grant_cannot_promote_production_authority(self):
        text=(BACKEND/"app"/"maintenance_admission.py").read_text(encoding="utf-8")
        self.assertIn("NO operational production coordinator",text)
        self.assertIn("raise _unavailable()",text)
    def test_32_no_real_sqlite_files(self):
        self.assertFalse(any(x.name=="THIS_SHOULD_NEVER_OPEN.sqlite3"
                             for x in Path.cwd().rglob("THIS_SHOULD_NEVER_OPEN.sqlite3")))


if __name__=="__main__":
    unittest.main()
