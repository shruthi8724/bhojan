from tests.conftest import register_test_user


def test_decision_engine_core_scenario_and_allergy_safety(client):
    user = register_test_user(client, region="North Indian", budget_inr=150.0, servings=2)
    headers = user["headers"]
    hh_id = user["household_id"]

    # Stock the exact prompt scenario ingredients: Potatoes, Tomatoes, Onions, Rice, Basic Indian spices
    pantry_seed = [
        ("Potato", "vegetables", 1.0, "kg"),
        ("Tomato", "vegetables", 500, "g"),
        ("Onion", "vegetables", 500, "g"),
        ("Sona Masoori Rice", "grains", 1.0, "kg"),
        ("Cooking Oil", "oils_fats", 500, "ml"),
        ("Cumin Seeds (Jeera)", "spices_condiments", 100, "g"),
        ("Turmeric Powder", "spices_condiments", 100, "g"),
        ("Red Chilli Powder", "spices_condiments", 100, "g"),
        ("Salt", "spices_condiments", 500, "g"),
    ]
    for name, cat, qty, unit in pantry_seed:
        r = client.post(
            "/api/v1/pantry",
            headers=headers,
            json={"item_name": name, "category": cat, "quantity": qty, "unit": unit},
        )
        assert r.status_code == 201

    rec_resp = client.post(
        "/api/v1/decision/recommend",
        headers=headers,
        json={
            "servings": 2,
            "budget_inr": 150,
            "max_cooking_time_mins": 25,
            "nutrition_goal": "balanced",
        },
    )
    assert rec_resp.status_code == 200
    data = rec_resp.json()
    primary = data["primary_recommendation"]
    assert primary is not None
    assert primary["total_time_mins"] <= 25
    assert primary["estimated_missing_cost_inr"] <= 150
    assert primary["pantry_coverage_pct"] >= 80.0
    assert "Aloo Tamatar" in primary["recipe_name"] or "Tomato Rice" in primary["recipe_name"]
    assert data["fallback_used"] is True  # No LLM API key in test env -> deterministic fallback

    # Now add a household member with a PEANUT allergy and verify peanut recipes are HARD BLOCKED
    mem_resp = client.post(
        f"/api/v1/households/{hh_id}/members",
        headers=headers,
        json={
            "name": "Aarav",
            "age_group": "child",
            "diet_type": "vegetarian",
            "allergens": [{"allergen_name": "peanut", "severity": "severe"}],
        },
    )
    assert mem_resp.status_code == 201

    # Also test breakfast filter where Sarva Pindi & Kanda Poha have peanuts
    safe_resp = client.post(
        "/api/v1/decision/recommend",
        headers=headers,
        json={"servings": 2, "budget_inr": 200, "max_cooking_time_mins": 45},
    )
    assert safe_resp.status_code == 200
    safe_data = safe_resp.json()
    assert safe_data["blocked_for_safety_count"] >= 4
    recommended_names = [safe_data["primary_recommendation"]["recipe_name"]] + [
        a["recipe_name"] for a in safe_data["alternatives"]
    ]
    assert "Telangana Sarva Pindi" not in recommended_names
    assert "Maharashtra Kanda Poha" not in recommended_names
    assert "Kerala Nadan Egg Roast" not in recommended_names  # Vegetarian household safety

    # Select meal and verify meal plan creation
    select_resp = client.post(
        "/api/v1/decision/select-meal",
        headers=headers,
        json={
            "recipe_id": primary["recipe_id"],
            "servings": 2,
            "meal_type": "lunch",
            "deduct_pantry": True,
            "add_missing_to_grocery_list": True,
        },
    )
    assert select_resp.status_code == 200
    assert select_resp.json()["status"] == "cooked"
    assert len(select_resp.json()["deducted_pantry_items"]) >= 3
