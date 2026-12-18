from datetime import date, timedelta

from tests.conftest import register_test_user


def test_recipe_intelligence_and_ammu_conversational_agent(client):
    user = register_test_user(client)
    headers = user["headers"]

    # Regional Indian filter check
    telangana = client.get("/api/v1/recipes?region=Telangana", headers=headers).json()
    assert len(telangana) >= 2
    assert any("Sarva Pindi" in r["name"] for r in telangana)

    # Parse recipe text and save
    raw_recipe = """Telangana Jeera Dal Fry
Ingredients:
150 g Toor Dal
2 Tomatoes
1 Onion
15 ml Ghee
5 g Cumin Seeds (Jeera)
Instructions:
1. Pressure cook toor dal for 10 minutes until soft.
2. Sauté cumin, onions, and tomatoes in ghee for 5 minutes and combine.
"""
    parsed = client.post(
        "/api/v1/recipes/parse-text",
        headers=headers,
        json={"raw_text": raw_recipe, "default_region": "Telangana", "save_to_library": True},
    )
    assert parsed.status_code == 200
    pdata = parsed.json()
    assert pdata["success"] is True
    assert pdata["saved_recipe"]["name"] == "Telangana Jeera Dal Fry"
    assert len(pdata["saved_recipe"]["ingredients"]) >= 5

    # Honest error on unreachable / invalid URL
    bad_url = client.post(
        "/api/v1/recipes/import-url",
        headers=headers,
        json={"url": "http://127.0.0.1:59999/nonexistent-recipe"},
    )
    assert bad_url.status_code == 200
    assert bad_url.json()["success"] is False
    assert "paste" in bad_url.json()["error_message"].lower()

    # Stock pantry and talk to AMMU
    client.post(
        "/api/v1/pantry",
        headers=headers,
        json={
            "item_name": "Tomato",
            "category": "vegetables",
            "quantity": 300,
            "unit": "g",
            "actual_expiry_date": (date.today() + timedelta(days=1)).isoformat(),
        },
    )
    client.post(
        "/api/v1/pantry",
        headers=headers,
        json={"item_name": "Sona Masoori Rice", "category": "grains", "quantity": 1000, "unit": "g"},
    )

    chat1 = client.post(
        "/api/v1/ammu/chat",
        headers=headers,
        json={"message": "Hey Ammu, what can I cook today under ₹100?"},
    )
    assert chat1.status_code == 200
    c1 = chat1.json()
    assert c1["ammu_reply"]["is_fallback"] is True
    assert c1["ammu_reply"]["retrieved_context_summary"]["pantry_items_checked"] == 2

    chat2 = client.post(
        "/api/v1/ammu/chat",
        headers=headers,
        json={
            "message": "Which ingredients will expire soon?",
            "conversation_id": c1["conversation_id"],
        },
    )
    assert chat2.status_code == 200
    assert "Tomato" in chat2.json()["ammu_reply"]["content"]
