"""Stage 2 catalogue / listing / search tests against live API."""

from __future__ import annotations

import io
import uuid
from decimal import Decimal

import pytest
from httpx import AsyncClient

BASE = "http://127.0.0.1:8000"


def _png_bytes() -> bytes:
    # Minimal valid 1x1 PNG
    return (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f"
        b"\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82"
    )


def _email() -> str:
    return f"seller-{uuid.uuid4().hex[:10]}@example.com"


async def _register_login(client: AsyncClient, email: str) -> None:
    reg = await client.post(
        "/api/auth/register",
        json={"email": email, "password": "Password1!", "full_name": "Stage2 Seller"},
    )
    assert reg.status_code == 200, reg.text
    await client.post(
        "/api/auth/verify-otp",
        json={"challenge_id": reg.json()["challenge_id"], "code": reg.json()["mock_otp"]},
    )
    login = await client.post(
        "/api/auth/login", json={"identifier": email, "password": "Password1!"}
    )
    assert login.status_code == 200, login.text


@pytest.mark.asyncio
async def test_catalogue_listing_moderation_and_search() -> None:
    async with AsyncClient(base_url=BASE) as admin:
        alogin = await admin.post(
            "/api/auth/login",
            json={"identifier": "admin@sohoz.local", "password": "ChangeMeAdmin1!"},
        )
        assert alogin.status_code == 200, alogin.text

        cat = await admin.post(
            "/api/catalogue/categories",
            json={"name": f"Electronics {uuid.uuid4().hex[:6]}"},
        )
        assert cat.status_code == 200, cat.text
        category_id = cat.json()["id"]

        brand = await admin.post(
            "/api/catalogue/brands",
            json={"name": f"Brand {uuid.uuid4().hex[:6]}"},
        )
        assert brand.status_code == 200, brand.text
        brand_id = brand.json()["id"]

    async with AsyncClient(base_url=BASE) as seller:
        email = _email()
        await _register_login(seller, email)

        application = await seller.post(
            "/api/seller/applications",
            json={"seller_type": "INDIVIDUAL", "legal_name": "Stage2 Seller"},
        )
        assert application.status_code == 200, application.text
        app_id = application.json()["id"]

        async with AsyncClient(base_url=BASE) as admin2:
            await admin2.post(
                "/api/auth/login",
                json={"identifier": "admin@sohoz.local", "password": "ChangeMeAdmin1!"},
            )
            review = await admin2.post(
                f"/api/admin/seller-applications/{app_id}/review",
                json={"action": "APPROVE"},
            )
            assert review.status_code == 200, review.text

        store = await seller.post(
            "/api/seller/store",
            json={"name": f"Store {uuid.uuid4().hex[:6]}"},
        )
        assert store.status_code == 200, store.text
        pay = await seller.post(
            "/api/seller/payment-accounts",
            json={"provider": "sandbox", "use_sandbox": True},
        )
        assert pay.status_code == 200, pay.text

        listing = await seller.post(
            "/api/seller/listings",
            json={
                "title": f"Used Phone {uuid.uuid4().hex[:6]}",
                "description": "A solid used phone in good condition for Bangladesh buyers.",
                "category_id": category_id,
                "brand_id": brand_id,
                "condition_type": "USED",
                "condition_grade": "GOOD",
                "price": "12500.50",
                "quantity": 2,
                "defects": "Minor scratch",
            },
        )
        assert listing.status_code == 200, listing.text
        listing_id = listing.json()["id"]
        assert listing.json()["status"] == "DRAFT"
        assert Decimal(listing.json()["price"]) == Decimal("12500.50")

        media = await seller.post(
            f"/api/seller/listings/{listing_id}/media",
            files={"file": ("phone.png", io.BytesIO(_png_bytes()), "image/png")},
            data={"is_primary": "true"},
        )
        assert media.status_code == 200, media.text

        submit = await seller.post(
            f"/api/seller/listings/{listing_id}/transition",
            json={"to_status": "SUBMITTED"},
        )
        assert submit.status_code == 200, submit.text
        assert submit.json()["status"] == "UNDER_MODERATION"

        # Seller cannot self-publish
        blocked = await seller.post(
            f"/api/seller/listings/{listing_id}/transition",
            json={"to_status": "PUBLISHED"},
        )
        assert blocked.status_code == 403

        async with AsyncClient(base_url=BASE) as admin3:
            await admin3.post(
                "/api/auth/login",
                json={"identifier": "admin@sohoz.local", "password": "ChangeMeAdmin1!"},
            )
            publish = await admin3.post(
                f"/api/admin/listings/{listing_id}/transition",
                json={"to_status": "PUBLISHED", "reason": "Looks good"},
            )
            assert publish.status_code == 200, publish.text
            assert publish.json()["status"] == "PUBLISHED"

            reindex = await admin3.post("/api/admin/search/reindex")
            assert reindex.status_code == 200, reindex.text
            assert reindex.json()["backend"] == "memory-mock"

        search = await seller.get(
            "/api/listings/search",
            params={"q": "Phone", "category_id": category_id},
        )
        assert search.status_code == 200, search.text
        body = search.json()
        assert body["backend"] == "memory-mock"
        assert body["total"] >= 1
        assert any(item["id"] == listing_id for item in body["items"])

        detail = await seller.get(f"/api/listings/{listing_id}")
        assert detail.status_code == 200
        assert detail.json()["status"] == "PUBLISHED"
