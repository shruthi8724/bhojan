import uuid

from fastapi.testclient import TestClient
import pytest

from app.core.database import SessionLocal
from app.main import app
from app.services.seed_data import seed_culinary_database


@pytest.fixture(scope="session")
def ensure_seeded():
    with SessionLocal() as db:
        seed_culinary_database(db)


@pytest.fixture()
def client(ensure_seeded):
    with TestClient(app) as c:
        yield c


def register_test_user(
    client: TestClient,
    region: str = "Telangana",
    budget_inr: float = 150.0,
    servings: int = 2,
) -> dict:
    uid = uuid.uuid4().hex[:10]
    email = f"bhojan_{uid}@example.com"
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "full_name": f"Test User {uid}",
            "household_name": f"Kitchen {uid}",
            "region": region,
            "daily_budget_inr": budget_inr,
            "default_servings": servings,
        },
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return {
        "email": email,
        "token": data["access_token"],
        "headers": {"Authorization": f"Bearer {data['access_token']}"},
        "user": data["user"],
        "household_id": data["default_household_id"],
    }
