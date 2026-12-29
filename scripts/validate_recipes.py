import argparse
import json
from pathlib import Path
import sys
from typing import Optional, List

from pydantic import ValidationError

from app.schemas import format_validation_errors, validate_recipes_data


DEFAULT_RECIPES_PATH = Path(__file__).resolve().parents[1] / "sample-recipes.json"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check a recipe JSON file against the Recipe Explorer schema."
    )
    parser.add_argument("path", nargs="?", type=Path, default=DEFAULT_RECIPES_PATH)
    args = parser.parse_args(argv)

    try:
        recipes_data = json.loads(args.path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        print(f"Could not read valid JSON from {args.path}: {error}", file=sys.stderr)
        return 1

    try:
        recipes = validate_recipes_data(recipes_data)
    except ValidationError as error:
        print(f"Recipe schema validation failed for {args.path}:", file=sys.stderr)
        for item in format_validation_errors(error.errors()):
            print(f"- {item['field']}: {item['message']}", file=sys.stderr)
        return 1

    print(f"Validated {len(recipes)} recipe(s) in {args.path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
