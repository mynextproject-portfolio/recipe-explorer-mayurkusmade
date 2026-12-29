from typing import Annotated
from datetime import datetime
import uuid
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

MAX_TITLE_LENGTH = 200
MAX_INGREDIENTS = 50

Title = Annotated[str, StringConstraints(min_length=1, max_length=MAX_TITLE_LENGTH, strip_whitespace=True)]
Description = Annotated[str, StringConstraints(min_length=1, max_length=2000, strip_whitespace=True)]
Ingredient = Annotated[str, StringConstraints(min_length=1, max_length=300, strip_whitespace=True)]
Instruction = Annotated[str, StringConstraints(min_length=1, max_length=2000, strip_whitespace=True)]
Tag = Annotated[str, StringConstraints(min_length=1, max_length=50, strip_whitespace=True)]
Cuisine = Annotated[str, StringConstraints(min_length=1, max_length=100, strip_whitespace=True)]


class RecipeFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Title
    description: Description
    ingredients: Annotated[list[Ingredient], Field(min_length=1, max_length=MAX_INGREDIENTS)]
    instructions: Annotated[list[Instruction], Field(min_length=1)]
    tags: list[Tag] = Field(default_factory=list, max_length=50)
    cuisine: Cuisine


class Recipe(RecipeFields):
    id: Annotated[str, Field(min_length=1)] = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class RecipeCreate(RecipeFields):
    pass


class RecipeUpdate(RecipeFields):
    tags: Annotated[list[Tag], Field(max_length=50)]


class RecipeImportResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str
    count: Annotated[int, Field(ge=0)]


class RecipeDeleteResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str
