import os
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

import httpx


# Required before importing notifier modules that read env at import time.
os.environ.setdefault("FARAZSMS_API_KEY", "test-farazsms-api-key")
os.environ.setdefault("FARAZSMS_LINE_NUMBER", "50002178584000")
os.environ.setdefault("FARAZSMS_NUMBER_FORMAT", "english")
os.environ.setdefault("RABBITMQ_EXCHANGE", "micro_notif")
os.environ.setdefault("RABBITMQ_CONN_STR", "amqp://guest:guest@localhost:5672/")
os.environ.setdefault(
    "SMS_NOTIFIER_CLS",
    "micro_notif.notifiers.sms.farazsms.FarazSMSNotifier",
)
os.environ.setdefault("KAVENEGAR_API_KEY", "unused")
os.environ.setdefault("KAVENEGAR_SENDER", "unused")


from micro_notif.notifiers.sms.farazsms import (  # noqa: E402
    FARAZSMS_API_BASE_URL,
    FARAZSMS_PATTERN_SMS_PATH,
    FARAZSMS_SIMPLE_SMS_PATH,
    FarazSMSNotifier,
)
from micro_notif.notifiers.utils import _get_class_by_name  # noqa: E402


SUCCESS_BODY = {
    "status": "success",
    "message": "",
    "data": {
        "id": 6976329,
        "type": "simple",
        "status": "in-queue",
        "metadata": {},
        "schedule": None,
    },
}


def _json_response(status_code: int, payload) -> httpx.Response:
    request = httpx.Request("POST", f"{FARAZSMS_API_BASE_URL}/ws/v1/sms/simple")
    return httpx.Response(status_code, json=payload, request=request)


class FarazSMSNotifierTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.client = MagicMock()
        self.client.post = AsyncMock(
            return_value=_json_response(200, SUCCESS_BODY)
        )
        self.notifier = FarazSMSNotifier(client=self.client)

    async def test_send_posts_simple_sms_payload(self):
        result = await self.notifier.send("09120000000", "Hello Faraz SMS")

        self.assertTrue(result)
        self.client.post.assert_awaited_once()
        args, kwargs = self.client.post.await_args
        self.assertEqual(args[0], FARAZSMS_SIMPLE_SMS_PATH)
        self.assertEqual(
            kwargs["json"],
            {
                "text": "Hello Faraz SMS",
                "recipients": ["09120000000"],
                "line_number": "50002178584000",
                "number_format": "english",
            },
        )
        self.assertEqual(
            kwargs["headers"],
            {
                "Api-Key": "test-farazsms-api-key",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
        )

    async def test_send_pattern_posts_pattern_sms_payload(self):
        result = await self.notifier.send_pattern(
            "09120000000",
            "otp-pattern",
            {"var1": "123456"},
        )

        self.assertTrue(result)
        args, kwargs = self.client.post.await_args
        self.assertEqual(args[0], FARAZSMS_PATTERN_SMS_PATH)
        self.assertEqual(
            kwargs["json"],
            {
                "code": "otp-pattern",
                "attributes": {"var1": "123456"},
                "recipient": "09120000000",
                "line_number": "50002178584000",
                "number_format": "english",
            },
        )

    async def test_send_pattern_defaults_attributes_to_empty_dict(self):
        result = await self.notifier.send_pattern("09120000000", "otp-pattern")

        self.assertTrue(result)
        _, kwargs = self.client.post.await_args
        self.assertEqual(kwargs["json"]["attributes"], {})

    async def test_send_returns_false_on_http_error_status(self):
        self.client.post.return_value = _json_response(
            401, {"status": "error", "message": "unauthorized", "data": {}}
        )

        result = await self.notifier.send("09120000000", "Hello")

        self.assertFalse(result)

    async def test_send_returns_false_on_api_error_status(self):
        self.client.post.return_value = _json_response(
            200, {"status": "error", "message": "invalid line", "data": {}}
        )

        result = await self.notifier.send("09120000000", "Hello")

        self.assertFalse(result)

    async def test_send_returns_false_on_network_error(self):
        self.client.post.side_effect = httpx.ConnectError("connection failed")

        result = await self.notifier.send("09120000000", "Hello")

        self.assertFalse(result)

    async def test_send_returns_false_on_invalid_json(self):
        request = httpx.Request(
            "POST", f"{FARAZSMS_API_BASE_URL}{FARAZSMS_SIMPLE_SMS_PATH}"
        )
        self.client.post.return_value = httpx.Response(
            200, content=b"not-json", request=request
        )

        result = await self.notifier.send("09120000000", "Hello")

        self.assertFalse(result)

    async def test_send_pattern_returns_false_on_http_error_status(self):
        self.client.post.return_value = _json_response(
            500, {"status": "error", "message": "server error", "data": {}}
        )

        result = await self.notifier.send_pattern(
            "09120000000", "otp-pattern", {"var1": "1"}
        )

        self.assertFalse(result)

    def test_default_client_uses_official_base_url_and_headers(self):
        with patch(
            "micro_notif.notifiers.sms.farazsms.httpx.AsyncClient"
        ) as async_client_cls:
            FarazSMSNotifier()

        async_client_cls.assert_called_once()
        _, kwargs = async_client_cls.call_args
        self.assertEqual(kwargs["base_url"], "https://api.farazsms.com")
        self.assertEqual(kwargs["headers"]["Api-Key"], "test-farazsms-api-key")
        self.assertEqual(kwargs["headers"]["Content-Type"], "application/json")
        self.assertEqual(kwargs["headers"]["Accept"], "application/json")

    def test_factory_resolves_farazsms_notifier_class(self):
        cls = _get_class_by_name(
            "micro_notif.notifiers.sms.farazsms.FarazSMSNotifier"
        )
        self.assertIs(cls, FarazSMSNotifier)


class FarazSMSNotifierFactoryTests(unittest.TestCase):
    def test_get_sms_notifier_returns_farazsms_instance(self):
        from micro_notif.notifiers.utils import get_sms_notifier

        with patch("micro_notif.notifiers.sms.farazsms.httpx.AsyncClient"):
            notifier = get_sms_notifier()

        self.assertIsInstance(notifier, FarazSMSNotifier)


if __name__ == "__main__":
    unittest.main()
