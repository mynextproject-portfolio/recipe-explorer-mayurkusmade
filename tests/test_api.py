"""Contract tests for the Recipe Explorer API."""

import json


def test_health_check(client):
    """Smoke test: API is running and responding"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_home_page_loads(client):
    """Smoke test: Home page renders without error"""
    response = client.get("/")
    assert response.status_code == 200
    assert "Recipe Explorer" in response.text


def test_get_all_recipes(client, clean_storage):
    """Contract test: GET /api/recipes returns correct structure"""
    response = client.get("/api/recipes")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


def test_search_and_export_recipes(client, clean_storage, sample_recipe_data):
    created = client.post("/api/recipes", json=sample_recipe_data)
    assert created.status_code == 201

    search_response = client.get("/api/recipes", params={"search": "test"})
    assert search_response.status_code == 200
    assert [recipe["id"] for recipe in search_response.json()] == [created.json()["id"]]

    export_response = client.get("/api/recipes/export")
    assert export_response.status_code == 200
    assert [recipe["id"] for recipe in export_response.json()] == [created.json()["id"]]


def test_create_and_get_recipe(client, clean_storage, sample_recipe_data):
    create_response = client.post("/api/recipes", json=sample_recipe_data)
    assert create_response.status_code == 201
    
    recipe = create_response.json()
    assert "id" in recipe
    assert "title" in recipe
    assert "created_at" in recipe
    assert recipe["title"] == sample_recipe_data["title"]
    
    # Get recipe
    get_response = client.get(f"/api/recipes/{recipe['id']}")
    assert get_response.status_code == 200
    assert get_response.json()["id"] == recipe["id"]


def test_update_recipe(client, clean_storage, sample_recipe_data):
    created = client.post("/api/recipes", json=sample_recipe_data).json()
    updated_data = {**sample_recipe_data, "title": "Updated recipe"}

    response = client.put(f"/api/recipes/{created['id']}", json=updated_data)

    assert response.status_code == 200
    assert response.json()["title"] == "Updated recipe"


def test_recipe_not_found(client, clean_storage):
    response = client.get("/api/recipes/non-existent-id")
    assert response.status_code == 404
    assert response.json()["detail"] == "Recipe not found"


def test_update_and_delete_missing_recipe_return_404(client, clean_storage, sample_recipe_data):
    update_response = client.put("/api/recipes/missing", json=sample_recipe_data)
    delete_response = client.delete("/api/recipes/missing")

    assert update_response.status_code == 404
    assert update_response.json()["detail"] == "Recipe not found"
    assert delete_response.status_code == 404
    assert delete_response.json()["detail"] == "Recipe not found"


def test_delete_recipe(client, clean_storage, sample_recipe_data):
    created = client.post("/api/recipes", json=sample_recipe_data).json()

    response = client.delete(f"/api/recipes/{created['id']}")

    assert response.status_code == 200
    assert response.json() == {
        "message": "Recipe deleted successfully",
        "status": "success",
    }


def test_invalid_request_data_returns_descriptive_422(
    client, clean_storage, sample_recipe_data
):
    invalid_data = {**sample_recipe_data, "title": "   "}

    response = client.post("/api/recipes", json=invalid_data)

    assert response.status_code == 422
    assert response.json()["detail"] == "Request validation failed"
    assert {
        "field": "title",
        "message": "String should have at least 1 character",
    } in response.json()["errors"]


def test_malformed_json_returns_400(client, clean_storage):
    response = client.post(
        "/api/recipes",
        content='{"title":',
        headers={"content-type": "application/json"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Malformed JSON request body"


def test_import_and_import_validation(client, clean_storage, sample_recipe_data):
    original_recipe_id = client.post("/api/recipes", json=sample_recipe_data).json()["id"]
    valid_upload = client.post(
        "/api/recipes/import",
        files={"file": ("recipes.json", json.dumps([sample_recipe_data]), "application/json")},
    )
    assert valid_upload.status_code == 200
    assert valid_upload.json()["count"] == 1
    retained_recipe_id = client.get("/api/recipes").json()[0]["id"]
    assert retained_recipe_id != original_recipe_id

    invalid_upload = client.post(
        "/api/recipes/import",
        files={"file": ("recipes.json", json.dumps({"not": "an array"}), "application/json")},
    )
    assert invalid_upload.status_code == 422
    assert invalid_upload.json()["detail"]["message"] == (
        "Imported recipes do not match the recipe schema"
    )

    recipes_after_failure = client.get("/api/recipes").json()
    assert [recipe["id"] for recipe in recipes_after_failure] == [retained_recipe_id]

    malformed_upload = client.post(
        "/api/recipes/import",
        files={"file": ("recipes.json", "{", "application/json")},
    )
    assert malformed_upload.status_code == 400
    assert malformed_upload.json()["detail"] == "Invalid JSON format"


def test_recipe_pages_load(client, clean_storage, sample_recipe_data):
    """Smoke test: Recipe HTML pages load without error"""
    # Create a recipe first
    create_response = client.post("/api/recipes", json=sample_recipe_data)
    recipe_id = create_response.json()["id"]
    
    # Test recipe detail page
    response = client.get(f"/recipes/{recipe_id}")
    assert response.status_code == 200
    
    # Test new recipe form
    response = client.get("/recipes/new")
    assert response.status_code == 200
    
    # Test import page
    response = client.get("/import")
    assert response.status_code == 200
