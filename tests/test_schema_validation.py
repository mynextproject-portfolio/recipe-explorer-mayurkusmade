import json

from scripts.validate_recipe_schema import main


def test_validation_script_accepts_sample_data(capsys):
    assert main([]) == 0
    assert "3 recipes conform" in capsys.readouterr().out


def test_validation_script_reports_schema_errors(tmp_path, capsys):
    invalid_file = tmp_path / "invalid-recipes.json"
    invalid_file.write_text(json.dumps([{"title": "Incomplete recipe"}]), encoding="utf-8")

    assert main([str(invalid_file)]) == 1
    error_output = capsys.readouterr().err
    assert "recipe at index 0 is invalid" in error_output
    assert "ingredients" in error_output


def test_validation_script_rejects_non_array_document(tmp_path, capsys):
    invalid_file = tmp_path / "invalid-root.json"
    invalid_file.write_text(json.dumps({"title": "Not an array"}), encoding="utf-8")

    assert main([str(invalid_file)]) == 1
    assert "expected an array" in capsys.readouterr().err
