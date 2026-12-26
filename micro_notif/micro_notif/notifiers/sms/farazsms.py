import logging
from typing import Any, Mapping, cast

import httpx
from decouple import config

from .base import AbstractSMSNotifier


logger = logging.getLogger(__name__)


FARAZSMS_API_BASE_URL = "https://api.farazsms.com"
FARAZSMS_SIMPLE_SMS_PATH = "/ws/v1/sms/simple"
FARAZSMS_PATTERN_SMS_PATH = "/ws/v1/sms/pattern"

FARAZSMS_API_KEY = cast(str, config("FARAZSMS_API_KEY"))
FARAZSMS_LINE_NUMBER = cast(str, config("FARAZSMS_LINE_NUMBER"))
FARAZSMS_NUMBER_FORMAT = cast(
    str, config("FARAZSMS_NUMBER_FORMAT", default="english")
)


class FarazSMSNotifier(AbstractSMSNotifier):
    _api_key: str
    _line_number: str
    _number_format: str
    _client: httpx.AsyncClient

    def __init__(self, client: httpx.AsyncClient | None = None):
        self._api_key = FARAZSMS_API_KEY
        self._line_number = FARAZSMS_LINE_NUMBER
        self._number_format = FARAZSMS_NUMBER_FORMAT
        self._client = client or httpx.AsyncClient(
            base_url=FARAZSMS_API_BASE_URL,
            headers=self._headers(),
            timeout=30.0,
        )

    def _headers(self) -> dict[str, str]:
        return {
            "Api-Key": self._api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    async def send(self, to: str, message: str) -> bool:
        payload = {
            "text": message,
            "recipients": [to],
            "line_number": self._line_number,
            "number_format": self._number_format,
        }
        return await self._post(FARAZSMS_SIMPLE_SMS_PATH, payload)

    async def send_pattern(
        self,
        to: str,
        code: str,
        attributes: Mapping[str, Any] | None = None,
    ) -> bool:
        payload = {
            "code": code,
            "attributes": dict(attributes or {}),
            "recipient": to,
            "line_number": self._line_number,
            "number_format": self._number_format,
        }
        return await self._post(FARAZSMS_PATTERN_SMS_PATH, payload)

    async def _post(self, path: str, payload: dict[str, Any]) -> bool:
        try:
            response = await self._client.post(
                path,
                json=payload,
                headers=self._headers(),
            )
            response.raise_for_status()
            body = response.json()
        except (httpx.HTTPError, ValueError) as e:
            logger.exception(e)
            return False

        if not isinstance(body, dict) or body.get("status") != "success":
            logger.error(
                "Faraz SMS request to %s failed: %s",
                path,
                body.get("message") if isinstance(body, dict) else body,
            )
            return False

        return True
