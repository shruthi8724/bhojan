from tests.conftest import register_test_user


def test_analytics_overview_and_cooking_copilot(client):
    user = register_test_user(client)
    headers = user["headers"]

    recipes = client.get("/api/v1/recipes", headers=headers).json()
    recipe = recipes[0]

    # Start cooking copilot session
    start_resp = client.post(
        "/api/v1/copilot/sessions",
        headers=headers,
        json={"recipe_id": recipe["id"], "servings": 2},
    )
    assert start_resp.status_code == 201
    session = start_resp.json()
    assert session["status"] == "in_progress"

    # Ask substitution question
    ask_resp = client.post(
        f"/api/v1/copilot/sessions/{session['id']}/ask",
        headers=headers,
        json={"question": "What can I substitute if I don't have ghee or oil?", "current_step": 1},
    )
    assert ask_resp.status_code == 200
    assert len(ask_resp.json()["answer"]) > 15

    # Complete session
    step_resp = client.patch(
        f"/api/v1/copilot/sessions/{session['id']}/step",
        headers=headers,
        json={"current_step": 2, "status": "completed"},
    )
    assert step_resp.status_code == 200
    assert step_resp.json()["status"] == "completed"

    # Check analytics overview
    analytics = client.get("/api/v1/analytics/overview", headers=headers)
    assert analytics.status_code == 200
    adata = analytics.json()
    assert adata["estimated_savings"]["is_estimated"] is True
    assert "tracked database records" in adata["data_transparency_note"]
