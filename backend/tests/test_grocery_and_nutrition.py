from datetime import date

from tests.conftest import register_test_user


def test_smart_grocery_optimizer_and_nutrition_scaling(client):
    user = register_test_user(client)
    headers = user["headers"]

    # Add 100g Onion in pantry (low stock threshold 200g)
    client.post(
        "/api/v1/pantry",
        headers=headers,
        json={
            "item_name": "Onion",
            "category": "vegetables",
            "quantity": 100,
            "unit": "g",
            "min_stock_threshold": 200,
        },
    )

    recipes = client.get("/api/v1/recipes", headers=headers).json()
    target = next(r for r in recipes if "Aloo Tamatar" in r["name"])

    # Generate smart grocery list
    gen = client.post(
        "/api/v1/groceries/lists/generate",
        headers=headers,
        json={
            "title": "Test Weekly List",
            "budget_inr": 500,
            "recipe_ids": [target["id"]],
            "include_low_stock_pantry": True,
        },
    )
    assert gen.status_code == 201
    glist = gen.json()
    assert len(glist["items"]) > 0
    assert glist["total_estimated_cost_inr"] > 0

    # Test duplicate prevention when adding an existing item
    first_item = glist["items"][0]
    initial_req = first_item["required_quantity"]
    dup_add = client.post(
        f"/api/v1/groceries/lists/{glist['id']}/items",
        headers=headers,
        json={
            "item_name": first_item["item_name"],
            "required_quantity": 50,
            "unit": first_item["unit"],
        },
    )
    assert dup_add.status_code == 201
    assert dup_add.json()["id"] == first_item["id"]
    assert dup_add.json()["required_quantity"] > initial_req

    # Mark item purchased -> adds to pantry & logs purchase
    purch = client.post(
        f"/api/v1/groceries/items/{first_item['id']}/purchase",
        headers=headers,
        json={"actual_cost_inr": 35.0, "add_to_pantry": True, "store_name": "Local Rythu Bazaar"},
    )
    assert purch.status_code == 200
    assert purch.json()["is_purchased"] is True

    # Nutrition scaling check
    nut_2 = client.get(f"/api/v1/nutrition/recipes/{target['id']}?servings=2", headers=headers).json()
    nut_4 = client.get(f"/api/v1/nutrition/recipes/{target['id']}?servings=4", headers=headers).json()
    assert abs(nut_4["whole_recipe"]["calories_kcal"] - nut_2["whole_recipe"]["calories_kcal"] * 2) <= 2.0
    assert abs(nut_4["per_serving"]["calories_kcal"] - nut_2["per_serving"]["calories_kcal"]) <= 1.0
    assert "not a medical diagnostic" in nut_2["disclaimer"].lower()

    # Daily nutrition summary
    client.post(
        "/api/v1/meal-plans",
        headers=headers,
        json={
            "recipe_id": target["id"],
            "meal_name": target["name"],
            "planned_date": date.today().isoformat(),
            "meal_type": "lunch",
            "servings": 2,
            "estimated_cost_inr": 45.0,
        },
    )
    daily = client.get("/api/v1/nutrition/daily-summary", headers=headers).json()
    assert daily["meals_count"] == 1
    assert daily["totals"]["calories_kcal"] > 100
