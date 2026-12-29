import json
from typing import List, Optional

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from pydantic import ValidationError

from app.models import Recipe
from app.schemas import (
    RecipeCreateRequest,
    RecipeUpdateRequest,
    format_validation_errors,
    validate_recipes_data,
)
from app.services.storage import recipe_storage

router = APIRouter(prefix="/api")


@router.get("/recipes", response_model=List[Recipe])
def get_recipes(search: Optional[str] = None):
    """Get all recipes or search by title"""
    # TODO: Add pagination when we have more than 100 recipes
    if search:
        recipes = recipe_storage.search_recipes(search)
    else:
        recipes = recipe_storage.get_all_recipes()
    
    return recipes


@router.get("/recipes/export", response_model=List[Recipe])
def export_recipes():
    """Export all recipes as JSON"""
    return recipe_storage.get_all_recipes()


@router.get("/recipes/{recipe_id}")
def get_recipe(recipe_id: str):
    """Get a specific recipe by ID"""
    recipe = recipe_storage.get_recipe(recipe_id)
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return recipe


@router.post("/recipes", response_model=Recipe, status_code=status.HTTP_201_CREATED)
def create_recipe(recipe: RecipeCreateRequest):
    """Create a new recipe"""
    new_recipe = recipe_storage.create_recipe(recipe)
    return new_recipe


@router.put("/recipes/{recipe_id}")
def update_recipe(recipe_id: str, recipe: RecipeUpdateRequest):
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
    return {"message": "Recipe deleted successfully", "status": "success"}


@router.post("/recipes/import")
async def import_recipes(file: UploadFile = File(...)):
    """Import recipes from a JSON file after validating the recipe schema."""
    try:
        # Read file
        content = await file.read()
        
        if len(content) > 1000000:
            raise HTTPException(status_code=413, detail="Import file exceeds the 1 MB limit")
        
        # Parse JSON
        recipes_data = json.loads(content)
        
        validated_recipes = validate_recipes_data(recipes_data)
        count = recipe_storage.import_recipes(
            [recipe.model_dump(mode="json") for recipe in validated_recipes]
        )
        return {"message": f"Successfully imported {count} recipes", "count": count}
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON format")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="Import file must contain valid UTF-8 JSON")
    except ValidationError as error:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Imported recipes do not match the recipe schema",
                "errors": format_validation_errors(error.errors()),
            },
        )
