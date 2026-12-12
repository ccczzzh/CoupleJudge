"""Exercise HTTPX's real request logger without sockets, accounts or a database."""
import logging
import os
import unittest
from unittest.mock import patch

from fastapi import HTTPException
import httpx

from app.services.wechat_auth import exchange_wechat_code


class WechatLogPrivacy(unittest.TestCase):
    def test_exchange_url_never_reaches_log_handlers(self):
        fixtures = {"COUPLEJUDGE_WECHAT_APP_ID": "fixture-app",
                    "COUPLEJUDGE_WECHAT_APP_SECRET": "fixture-secret"}
        for status, payload, error in (
            (200, {"openid": "fixture-user", "session_key": "fixture-session"}, None),
            (200, {"errcode": 40029}, 401),
            (302, {}, 502),
            (500, {}, 502),
        ):
            with self.subTest(status=status, error=error):
                response = httpx.Response(status, json=payload)
                with patch.dict(os.environ, fixtures), \
                     patch.object(httpx.HTTPTransport, "handle_request", return_value=response) as send, \
                     self.assertLogs("httpx", level=logging.INFO) as logs:
                    if error is None:
                        self.assertEqual(exchange_wechat_code("fixture-code"), "fixture-user")
                    else:
                        with self.assertRaises(HTTPException) as caught:
                            exchange_wechat_code("fixture-code")
                        self.assertEqual(caught.exception.status_code, error)
                    # Keep unrelated logs visible. Never print the captured URL on failure.
                    logging.getLogger("httpx").info("unrelated request")
                self.assertEqual(send.call_count, 1)
                self.assertEqual(len(logs.records), 1)
                self.assertEqual(logs.records[0].msg, "unrelated request")
