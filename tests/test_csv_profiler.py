import pytest  # type: ignore[import-not-found]

import backend.app.csv_profiler as csv_profiler
from backend.app.csv_profiler import CSVProfileError, profile_csv


def write_csv(tmp_path, content, filename="sample.csv"):
    path = tmp_path / filename
    path.write_text(content, encoding="utf-8")
    return path


def test_profiles_comma_delimited_csv(tmp_path):
    path = write_csv(
        tmp_path,
        "name,age,active\nAlice,25,true\nBob,30,false\n",
    )

    profile = profile_csv(path)

    assert profile.delimiter == ","
    assert profile.row_count == 2
    assert profile.column_count == 3
    assert [column.inferred_type for column in profile.columns] == [
        "string",
        "integer",
        "boolean",
    ]


def test_profiles_semicolon_delimited_csv(tmp_path):
    path = write_csv(
        tmp_path,
        "name;score\nAlice;10.5\nBob;20.5\n",
    )

    profile = profile_csv(path)

    assert profile.delimiter == ";"
    assert profile.row_count == 2
    assert profile.columns[1].inferred_type == "number"


def test_counts_missing_values_and_percentage(tmp_path):
    path = write_csv(
        tmp_path,
        "name,age\nAlice,20\nBob,\nCara,  \n",
    )

    profile = profile_csv(path)

    age = profile.columns[1]
    assert age.missing_count == 2
    assert age.missing_percent == 66.67


def test_detects_duplicate_rows(tmp_path):
    path = write_csv(
        tmp_path,
        "name,age\nAlice,20\nBob,30\nAlice,20\n",
    )

    profile = profile_csv(path)

    assert profile.duplicate_row_count == 1
    assert any(
        issue.code == "duplicate_rows"
        for issue in profile.quality_issues
    )


def test_detects_blank_duplicate_and_empty_columns(tmp_path):
    path = write_csv(
        tmp_path,
        ",name,name,empty\n1,A,A,\n2,B,B,\n",
    )

    profile = profile_csv(path)
    issue_codes = {issue.code for issue in profile.quality_issues}

    assert "blank_column_name" in issue_codes
    assert "duplicate_column_name" in issue_codes
    assert "empty_column" in issue_codes


def test_rejects_missing_file(tmp_path):
    with pytest.raises(CSVProfileError, match="does not exist"):
        profile_csv(tmp_path / "missing.csv")


def test_rejects_non_csv_file(tmp_path):
    path = write_csv(tmp_path, "a,b\n1,2\n", filename="sample.txt")

    with pytest.raises(CSVProfileError, match="Only CSV"):
        profile_csv(path)


def test_rejects_oversized_file(tmp_path, monkeypatch):
    path = write_csv(tmp_path, "name\nAlice\n")
    monkeypatch.setattr(csv_profiler, "MAX_FILE_SIZE_BYTES", 5)

    with pytest.raises(CSVProfileError, match="25 MB"):
        profile_csv(path)


def test_rejects_too_many_rows(tmp_path, monkeypatch):
    path = write_csv(tmp_path, "name\nAlice\nBob\nCara\n")
    monkeypatch.setattr(csv_profiler, "MAX_ROWS", 2)

    with pytest.raises(CSVProfileError, match="maximum of 2 data rows"):
        profile_csv(path)


def test_rejects_too_many_columns(tmp_path, monkeypatch):
    path = write_csv(tmp_path, "a,b,c\n1,2,3\n")
    monkeypatch.setattr(csv_profiler, "MAX_COLUMNS", 2)

    with pytest.raises(CSVProfileError, match="maximum of 2 columns"):
        profile_csv(path)


def test_rejects_invalid_utf8(tmp_path):
    path = tmp_path / "invalid.csv"
    path.write_bytes(b"name\n\xff\n")

    with pytest.raises(CSVProfileError, match="UTF-8"):
        profile_csv(path)


def test_rejects_inconsistent_row_width(tmp_path):
    path = write_csv(tmp_path, "name,age\nAlice,20\nBob,30,extra\n")

    with pytest.raises(CSVProfileError, match="expected 2"):
        profile_csv(path)


def test_rejects_malformed_quoting(tmp_path):
    path = write_csv(tmp_path, 'name,age\n"Alice,20\n')

    with pytest.raises(CSVProfileError, match="Malformed CSV"):
        profile_csv(path)


def test_empty_column_has_unknown_type(tmp_path):
    path = write_csv(tmp_path, "name,age\nAlice,\nBob,\n")

    profile = profile_csv(path)

    assert profile.columns[1].inferred_type == "unknown"
    assert profile.columns[1].missing_count == 2


def test_profile_can_be_converted_to_dict(tmp_path):
    path = write_csv(tmp_path, "name\nAlice\n")

    result = profile_csv(path).to_dict()

    assert result["row_count"] == 1
    assert result["columns"][0]["name"] == "name"