from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from typing import List, Optional
import json
from pydantic import ValidationError
from app.models import Recipe, RecipeCreate, RecipeUpdate
from app.services.storage import recipe_storage

router = APIRouter(prefix="/api")


@router.get("/recipes", response_model=List[Recipe])
def get_recipes(search: Optional[str] = None):
    """Get all recipes or search by title"""
    if search:
        recipes = recipe_storage.search_recipes(search)
    else:
        recipes = recipe_storage.get_all_recipes()
    return recipes


@router.get("/recipes/export")
def export_recipes():
    """Export all recipes as JSON."""
    recipes = recipe_storage.get_all_recipes()
    recipes_dict = [recipe.model_dump(mode="json") for recipe in recipes]
    return JSONResponse(content=recipes_dict)


@router.get("/recipes/{recipe_id}", response_model=Recipe)
def get_recipe(recipe_id: str):
    """Get a specific recipe by ID"""
    recipe = recipe_storage.get_recipe(recipe_id)
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return recipe


@router.post("/recipes", response_model=Recipe, status_code=201)
def create_recipe(recipe: RecipeCreate):
    """Create a new recipe"""
    new_recipe = recipe_storage.create_recipe(recipe)
    return new_recipe


@router.put("/recipes/{recipe_id}", response_model=Recipe)
def update_recipe(recipe_id: str, recipe: RecipeUpdate):
    """Update an existing recipe"""
    updated_recipe = recipe_storage.update_recipe(recipe_id, recipe)
    if not updated_recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return updated_recipe


@router.delete("/recipes/{recipe_id}")
def delete_recipe(recipe_id: str):
    """Delete a recipe"""
    success = recipe_storage.delete_recipe(recipe_id)
    if not success:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return {"message": "Recipe deleted successfully"}


@router.post("/recipes/import")
async def import_recipes(file: UploadFile = File(...)):
    """Validate and atomically import a JSON array of recipes."""
    content = await file.read(1_000_001)
    if len(content) > 1_000_000:
        raise HTTPException(status_code=413, detail="Import file exceeds the 1 MB limit")

    try:
        recipes_data = json.loads(content)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise HTTPException(status_code=400, detail="Invalid JSON format") from error

    if not isinstance(recipes_data, list):
        raise HTTPException(status_code=422, detail="Import data must be an array of recipes")

    try:
        count = recipe_storage.import_recipes(recipes_data)
    except ValidationError as error:
        raise HTTPException(status_code=422, detail=validation_errors(error)) from error

    return {"message": f"Successfully imported {count} recipes", "count": count}


def validation_errors(error: ValidationError) -> list[dict[str, str]]:
    """Return client-safe, location-aware Pydantic validation details."""
    return [
        {
            "field": ".".join(str(part) for part in item["loc"]),
            "message": item["msg"],
            "type": item["type"],
        }
        for item in error.errors()
    ]
