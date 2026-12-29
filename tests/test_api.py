"""
Basic smoke and contract tests for Recipe Explorer API.
These tests verify that endpoints exist and return expected status codes.
"""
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


def test_create_and_get_recipe(client, clean_storage, sample_recipe_data):
    """Contract test: Create recipe and verify response structure"""
    # Create recipe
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


def test_recipe_not_found(client, clean_storage):
    """Contract test: Non-existent recipe returns 404"""
    response = client.get("/api/recipes/non-existent-id")
    assert response.status_code == 404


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


def test_search_export_and_delete_contract(client, clean_storage, sample_recipe_data):
    created = client.post("/api/recipes", json=sample_recipe_data)
    assert created.status_code == 201
    recipe_id = created.json()["id"]

    search_response = client.get("/api/recipes", params={"search": "TEST"})
    assert search_response.status_code == 200
    assert [recipe["id"] for recipe in search_response.json()] == [recipe_id]

    export_response = client.get("/api/recipes/export")
    assert export_response.status_code == 200
    assert [recipe["id"] for recipe in export_response.json()] == [recipe_id]

    delete_response = client.delete(f"/api/recipes/{recipe_id}")
    assert delete_response.status_code == 200
    assert delete_response.json() == {"message": "Recipe deleted successfully"}
    assert client.get(f"/api/recipes/{recipe_id}").status_code == 404
    assert client.delete(f"/api/recipes/{recipe_id}").status_code == 404


def test_update_recipe_contract(client, clean_storage, sample_recipe_data):
    recipe_id = client.post("/api/recipes", json=sample_recipe_data).json()["id"]
    updated_data = {**sample_recipe_data, "title": "Updated Recipe"}

    response = client.put(f"/api/recipes/{recipe_id}", json=updated_data)
    assert response.status_code == 200
    assert response.json()["title"] == "Updated Recipe"
    assert client.put("/api/recipes/missing", json=updated_data).status_code == 404


def test_invalid_recipe_returns_field_level_422(client, clean_storage):
    response = client.post("/api/recipes", json={
        "title": " ",
        "description": "A recipe",
        "ingredients": [],
        "instructions": ["Cook it"],
        "cuisine": "Test",
    })

    assert response.status_code == 422
    errors = response.json()["detail"]
    assert any(error["field"] == "title" for error in errors)
    assert any(error["field"] == "ingredients" for error in errors)


def test_malformed_json_returns_400(client, clean_storage):
    response = client.post(
        "/api/recipes",
        content='{"title":',
        headers={"content-type": "application/json"},
    )

    assert response.status_code == 400
    assert response.json() == {"detail": "Malformed JSON request body"}


def test_missing_or_unknown_recipe_fields_return_422(client, clean_storage):
    response = client.post("/api/recipes", json={"invalid": "unexpected"})

    assert response.status_code == 422
    errors = response.json()["detail"]
    assert any(error["field"] == "title" for error in errors)
    assert any(error["field"] == "invalid" for error in errors)


def test_import_contract_and_atomic_validation(client, clean_storage, sample_recipe_data):
    existing = client.post("/api/recipes", json=sample_recipe_data).json()
    invalid_import = [{"title": "Incomplete recipe"}]

    invalid_response = client.post(
        "/api/recipes/import",
        files={"file": ("recipes.json", json.dumps(invalid_import), "application/json")},
    )
    assert invalid_response.status_code == 422
    assert invalid_response.json()["detail"][0]["field"].startswith("0.")
    assert client.get(f"/api/recipes/{existing['id']}").status_code == 200

    malformed_response = client.post(
        "/api/recipes/import",
        files={"file": ("recipes.json", "{", "application/json")},
    )
    assert malformed_response.status_code == 400
    assert malformed_response.json() == {"detail": "Invalid JSON format"}

    wrong_root_response = client.post(
        "/api/recipes/import",
        files={"file": ("recipes.json", "{}", "application/json")},
    )
    assert wrong_root_response.status_code == 422

    valid_response = client.post(
        "/api/recipes/import",
        files={"file": ("recipes.json", json.dumps([sample_recipe_data]), "application/json")},
    )
    assert valid_response.status_code == 200
    assert valid_response.json()["count"] == 1
    assert client.get("/api/recipes/export").status_code == 200


def test_import_rejects_oversized_file(client, clean_storage):
    response = client.post(
        "/api/recipes/import",
        files={"file": ("large.json", " " * 1_000_001, "application/json")},
    )

    assert response.status_code == 413
    assert response.json() == {"detail": "Import file exceeds the 1 MB limit"}


def test_openapi_declares_response_contracts(client):
    schema = client.get("/openapi.json").json()
    paths = schema["paths"]

    export_items = paths["/api/recipes/export"]["get"]["responses"]["200"]["content"][
        "application/json"
    ]["schema"]["items"]
    assert export_items["$ref"].endswith("/Recipe")

    import_schema_ref = paths["/api/recipes/import"]["post"]["responses"]["200"][
        "content"
    ]["application/json"]["schema"]["$ref"]
    import_properties = schema["components"]["schemas"][
        import_schema_ref.rsplit("/", 1)[-1]
    ]["properties"]
    assert {"message", "count"} <= import_properties.keys()

    delete_schema_ref = paths["/api/recipes/{recipe_id}"]["delete"]["responses"]["200"][
        "content"
    ]["application/json"]["schema"]["$ref"]
    delete_properties = schema["components"]["schemas"][
        delete_schema_ref.rsplit("/", 1)[-1]
    ]["properties"]
    assert "message" in delete_properties
