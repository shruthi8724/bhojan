from datetime import date, timedelta

from tests.conftest import register_test_user


def test_pantry_crud_consume_discard_and_waste_engine(client):
    user = register_test_user(client)
    headers = user["headers"]

    soon_date = (date.today() + timedelta(days=1)).isoformat()
    add_tom = client.post(
        "/api/v1/pantry",
        headers=headers,
        json={
            "item_name": "Tomato",
            "category": "vegetables",
            "quantity": 500,
            "unit": "g",
            "min_stock_threshold": 200,
            "actual_expiry_date": soon_date,
            "purchase_price_inr": 25.0,
        },
    )
    assert add_tom.status_code == 201
    tom = add_tom.json()
    assert tom["expiry_alert_level"] == "critical"
    assert "estimate" in tom["safety_notice"].lower()

    # Consume 350g -> triggers low stock (150 <= 200)
    consume_resp = client.post(
        f"/api/v1/pantry/{tom['id']}/consume",
        headers=headers,
        json={"quantity": 350, "reason": "Made Tomato Pappu"},
    )
    assert consume_resp.status_code == 200
    assert consume_resp.json()["quantity"] == 150.0
    assert consume_resp.json()["is_low_stock"] is True

    # Discard remaining 150g -> logs FoodWasteRecord & InventoryTransaction
    discard_resp = client.post(
        f"/api/v1/pantry/{tom['id']}/discard",
        headers=headers,
        json={"quantity": 150, "waste_reason": "spoiled", "reason": "Bruised"},
    )
    assert discard_resp.status_code == 200
    assert discard_resp.json()["quantity"] == 0.0

    # Check inventory history
    hist = client.get("/api/v1/pantry/history/transactions", headers=headers)
    assert hist.status_code == 200
    txn_types = [t["transaction_type"] for t in hist.json()]
    assert "add" in txn_types
    assert "consume" in txn_types
    assert "discard" in txn_types

    # Add another expiring item to verify Waste Prevention rescue recipes
    client.post(
        "/api/v1/pantry",
        headers=headers,
        json={
            "item_name": "Spinach (Palak)",
            "category": "vegetables",
            "quantity": 250,
            "unit": "g",
            "actual_expiry_date": soon_date,
        },
    )
    waste_report = client.get("/api/v1/waste/report", headers=headers)
    assert waste_report.status_code == 200
    report = waste_report.json()
    assert report["monthly_waste_stats"]["measured_discard_events_this_month"] >= 1
    assert report["monthly_waste_stats"]["estimated_monthly_loss_inr"] > 0
    assert any(e["item_name"] == "Spinach (Palak)" for e in report["expiring_soon_items"])
