"""OTP provider adapters. Dev adapter is a labeled mock and blocked in production."""

from __future__ import annotations

import logging
import secrets
from abc import ABC, abstractmethod

from app.core.config import settings

logger = logging.getLogger(__name__)


class OtpProvider(ABC):
    @abstractmethod
    async def send(self, *, channel: str, destination: str, code: str, purpose: str) -> None:
        raise NotImplementedError


class DevOtpProvider(OtpProvider):
    """MOCK / DEV ONLY — logs OTP codes. Never enable in production."""

    async def send(self, *, channel: str, destination: str, code: str, purpose: str) -> None:
        logger.warning(
            "[MOCK OTP] provider=dev channel=%s destination=%s purpose=%s code=%s",
            channel,
            destination,
            purpose,
            code,
        )


def get_otp_provider() -> OtpProvider:
    if settings.otp_provider == "dev":
        if settings.is_production:
            raise RuntimeError("Dev OTP provider cannot run in production")
        return DevOtpProvider()
    raise RuntimeError(f"Unsupported OTP_PROVIDER={settings.otp_provider}")


def generate_otp_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"
