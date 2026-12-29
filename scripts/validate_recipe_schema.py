#!/usr/bin/env python3
"""Check that a JSON file is an array of recipes matching the API schema."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pydantic import ValidationError

from app.models import Recipe


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "path",
        nargs="?",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "sample-recipes.json",
        help="JSON file to validate (defaults to sample-recipes.json)",
    )
    args = parser.parse_args(argv)

    try:
        with args.path.open(encoding="utf-8") as recipe_file:
            data = json.load(recipe_file)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as error:
        print(f"{args.path}: {error}", file=sys.stderr)
        return 1

    if not isinstance(data, list):
        print(f"{args.path}: expected an array of recipes", file=sys.stderr)
        return 1

    failures = []
    for index, recipe_data in enumerate(data):
        try:
            Recipe.model_validate(recipe_data)
        except (ValidationError, TypeError) as error:
            failures.append((index, error))

    if failures:
        for index, error in failures:
            print(f"{args.path}: recipe at index {index} is invalid: {error}", file=sys.stderr)
        return 1

    print(f"{args.path}: {len(data)} recipes conform to the recipe schema")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
