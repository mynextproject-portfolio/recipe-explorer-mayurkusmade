from datetime import datetime
from typing import Annotated, Any, List
import uuid

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, field_validator

from app.models import MAX_INGREDIENTS, MAX_TITLE_LENGTH


class RecipeFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=MAX_TITLE_LENGTH)
    description: str = Field(min_length=1)
    ingredients: List[Annotated[str, Field(min_length=1)]] = Field(
        min_length=1, max_length=MAX_INGREDIENTS
    )
    instructions: List[Annotated[str, Field(min_length=1)]] = Field(min_length=1)
    tags: List[Annotated[str, Field(min_length=1)]] = Field(default_factory=list)
    cuisine: str = Field(min_length=1)

    @field_validator("title", "description", "cuisine", mode="before")
    @classmethod
    def strip_required_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("ingredients", "instructions", "tags", mode="before")
    @classmethod
    def strip_list_text(cls, value):
        if isinstance(value, list):
            return [item.strip() if isinstance(item, str) else item for item in value]
        return value


class RecipeCreateRequest(RecipeFields):
    pass


class RecipeUpdateRequest(RecipeFields):
    tags: List[Annotated[str, Field(min_length=1)]]


class ValidatedRecipe(RecipeFields):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), min_length=1)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


def validate_recipes_data(recipes_data: Any) -> List[ValidatedRecipe]:
    """Validate a JSON-compatible collection of recipes against the import schema."""
    return TypeAdapter(List[ValidatedRecipe]).validate_python(recipes_data)


def format_validation_errors(errors: list[dict]) -> list[dict[str, str]]:
    """Return concise, JSON-safe validation errors without echoing submitted data."""
    return [
        {
            "field": ".".join(str(part) for part in error["loc"] if part != "body")
            or "body",
            "message": error["msg"],
        }
        for error in errors
    ]
