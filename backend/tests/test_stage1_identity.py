"""Stage 1 acceptance tests — run via `docker compose exec api pytest`.

Uses the live API process to avoid ASGI/event-loop pool issues with aiomysql.
"""

from __future__ import annotations

import uuid

import pytest
from httpx import AsyncClient

BASE = "http://127.0.0.1:8000"


def _email() -> str:
    return f"buyer-{uuid.uuid4().hex[:10]}@example.com"


@pytest.mark.asyncio
async def test_register_verify_login_me_address_flow() -> None:
    async with AsyncClient(base_url=BASE) as client:
        email = _email()
        reg = await client.post(
            "/api/auth/register",
            json={
                "email": email,
                "password": "Password1!",
                "full_name": "Test Buyer",
            },
        )
        assert reg.status_code == 200, reg.text
        body = reg.json()
        assert body["user"]["status"] == "PENDING_VERIFICATION"
        assert body["mock_otp"]  # labeled mock from DevOtpProvider

        verify = await client.post(
            "/api/auth/verify-otp",
            json={"challenge_id": body["challenge_id"], "code": body["mock_otp"]},
        )
        assert verify.status_code == 200, verify.text
        assert verify.json()["status"] == "ACTIVE"

        login = await client.post(
            "/api/auth/login",
            json={"identifier": email, "password": "Password1!"},
        )
        assert login.status_code == 200, login.text
        assert "sohoz_session" in login.cookies

        me = await client.get("/api/me")
        assert me.status_code == 200
        assert me.json()["email"] == email
        assert any(r["code"] == "BUYER" for r in me.json()["roles"])

        addr = await client.post(
            "/api/me/addresses",
            json={
                "division": "Dhaka",
                "district": "Dhaka",
                "upazila": "Dhanmondi",
                "area": "Road 2",
                "line": "House 10",
                "is_default": True,
            },
        )
        assert addr.status_code == 200, addr.text


@pytest.mark.asyncio
async def test_seller_onboarding_and_admin_approve() -> None:
    async with AsyncClient(base_url=BASE) as client:
        email = _email()
        reg = await client.post(
            "/api/auth/register",
            json={"email": email, "password": "Password1!", "full_name": "Seller One"},
        )
        assert reg.status_code == 200
        mock_otp = reg.json()["mock_otp"]
        await client.post(
            "/api/auth/verify-otp",
            json={"challenge_id": reg.json()["challenge_id"], "code": mock_otp},
        )
        await client.post("/api/auth/login", json={"identifier": email, "password": "Password1!"})

        application = await client.post(
            "/api/seller/applications",
            json={
                "seller_type": "INDIVIDUAL",
                "legal_name": "Seller One",
                "notes": "NID pending",
            },
        )
        assert application.status_code == 200, application.text
        app_id = application.json()["id"]
        assert application.json()["status"] == "PENDING"

        async with AsyncClient(base_url=BASE) as admin:
            login = await admin.post(
                "/api/auth/login",
                json={"identifier": "admin@sohoz.local", "password": "ChangeMeAdmin1!"},
            )
            assert login.status_code == 200, login.text
            review = await admin.post(
                f"/api/admin/seller-applications/{app_id}/review",
                json={"action": "APPROVE", "reason": "Docs OK"},
            )
            assert review.status_code == 200, review.text
            assert review.json()["status"] == "APPROVED"

        store = await client.post(
            "/api/seller/store",
            json={"name": f"Shop {uuid.uuid4().hex[:6]}", "description": "Test store"},
        )
        assert store.status_code == 200, store.text

        pay = await client.post(
            "/api/seller/payment-accounts",
            json={"provider": "sandbox", "use_sandbox": True},
        )
        assert pay.status_code == 200, pay.text
        assert pay.json()["is_sandbox"] is True
        assert pay.json()["status"] == "SANDBOX"


@pytest.mark.asyncio
async def test_buyer_cannot_access_admin() -> None:
    async with AsyncClient(base_url=BASE) as client:
        email = _email()
        reg = await client.post(
            "/api/auth/register",
            json={"email": email, "password": "Password1!"},
        )
        await client.post(
            "/api/auth/verify-otp",
            json={"challenge_id": reg.json()["challenge_id"], "code": reg.json()["mock_otp"]},
        )
        await client.post("/api/auth/login", json={"identifier": email, "password": "Password1!"})
        denied = await client.get("/api/admin/seller-applications")
        assert denied.status_code == 403
