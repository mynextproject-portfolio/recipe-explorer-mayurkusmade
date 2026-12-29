import json

from scripts.validate_recipes import DEFAULT_RECIPES_PATH, main


def test_validation_script_accepts_sample_data(capsys):
    assert main([str(DEFAULT_RECIPES_PATH)]) == 0
    assert "Validated 3 recipe(s)" in capsys.readouterr().out


def test_validation_script_reports_schema_errors(tmp_path, capsys):
    invalid_file = tmp_path / "invalid-recipes.json"
    invalid_file.write_text(json.dumps([{"title": "Incomplete recipe"}]), encoding="utf-8")

    assert main([str(invalid_file)]) == 1
    error_output = capsys.readouterr().err
    assert "Recipe schema validation failed" in error_output
    assert "ingredients" in error_output
