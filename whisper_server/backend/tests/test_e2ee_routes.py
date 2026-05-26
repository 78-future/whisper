import os
from pathlib import Path

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

TEST_DB = Path(__file__).with_name("test_e2ee.db")
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB}"

from app.db.database import engine  # noqa: E402
from app.db.models import Base  # noqa: E402
from app.main import app  # noqa: E402


@pytest_asyncio.fixture(autouse=True)
async def reset_database():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    yield

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def register_user(client: AsyncClient, username: str) -> dict:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "username": username,
            "email": f"{username}@example.com",
            "password": "Password123!",
        },
    )
    assert response.status_code == 200, response.text
    return response.json()["data"]


@pytest.mark.asyncio
async def test_key_bundle_upload_and_one_time_prekey_consumption():
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
    ) as client:
        alice = await register_user(client, "alice")
        bob = await register_user(client, "bob")

        upload_response = await client.post(
            "/api/v1/e2ee/key-bundle",
            headers={"Authorization": f"Bearer {alice['token']}"},
            json={
                "identityPublicKey": "alice-identity-public-key",
                "identityKeyFingerprint": "alice-fingerprint",
                "signedPreKey": {
                    "keyId": 1,
                    "publicKey": "alice-signed-pre-key",
                    "signature": "alice-signed-pre-key-signature",
                },
                "oneTimePreKeys": [
                    {"keyId": 101, "publicKey": "alice-one-time-pre-key"},
                ],
            },
        )
        assert upload_response.status_code == 200, upload_response.text
        assert upload_response.json()["data"]["uploadedOneTimePreKeys"] == 1

        alice_id = alice["user"]["userId"]
        bundle_response = await client.get(
            f"/api/v1/e2ee/key-bundle/{alice_id}",
            headers={"Authorization": f"Bearer {bob['token']}"},
        )
        assert bundle_response.status_code == 200, bundle_response.text
        bundle = bundle_response.json()["data"]
        assert bundle["identityPublicKey"] == "alice-identity-public-key"
        assert bundle["signedPreKey"]["keyId"] == 1
        assert bundle["oneTimePreKey"] == {
            "keyId": 101,
            "publicKey": "alice-one-time-pre-key",
        }

        second_bundle_response = await client.get(
            f"/api/v1/e2ee/key-bundle/{alice_id}",
            headers={"Authorization": f"Bearer {bob['token']}"},
        )
        assert second_bundle_response.status_code == 200, second_bundle_response.text
        assert second_bundle_response.json()["data"]["oneTimePreKey"] is None


@pytest.mark.asyncio
async def test_missing_key_bundle_returns_404():
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
    ) as client:
        alice = await register_user(client, "alice")

        response = await client.get(
            f"/api/v1/e2ee/key-bundle/{alice['user']['userId']}",
            headers={"Authorization": f"Bearer {alice['token']}"},
        )

        assert response.status_code == 404
