from tests.conftest import register_test_user


def test_health_and_root(client):
    root = client.get("/")
    assert root.status_code == 200
    assert root.json()["application"] == "BHOJAN"
    assert root.json()["assistant"] == "AMMU"

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["database"] == "postgresql_connected"


def test_register_login_and_household_isolation(client):
    user_a = register_test_user(client)
    user_b = register_test_user(client)

    # Unauthenticated request rejected
    unauth = client.get("/api/v1/pantry")
    assert unauth.status_code == 401

    # Login with valid and invalid password
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": user_a["email"], "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    good_login = client.post(
        "/api/v1/auth/login",
        json={"email": user_a["email"], "password": "StrongPassword123!"},
    )
    assert good_login.status_code == 200
    assert good_login.json()["default_household_id"] == user_a["household_id"]

    # User A adds a private pantry item
    add_resp = client.post(
        "/api/v1/pantry",
        headers=user_a["headers"],
        json={
            "item_name": "Secret Saffron",
            "category": "spices_condiments",
            "quantity": 10,
            "unit": "g",
        },
    )
    assert add_resp.status_code == 201
    item_id = add_resp.json()["id"]

    # User B cannot access User A's household or pantry item
    hh_forbidden = client.get(
        f"/api/v1/households/{user_a['household_id']}",
        headers=user_b["headers"],
    )
    assert hh_forbidden.status_code == 404

    pantry_b = client.get("/api/v1/pantry", headers=user_b["headers"])
    assert pantry_b.status_code == 200
    assert all(i["id"] != item_id for i in pantry_b.json())

    del_forbidden = client.delete(f"/api/v1/pantry/{item_id}", headers=user_b["headers"])
    assert del_forbidden.status_code == 404
