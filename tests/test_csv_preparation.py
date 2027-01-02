"""Tests for explicit deterministic CSV preparation."""

from pathlib import Path

import pytest

from backend.app.csv_preparation import PreparationConfig, prepare_csv
from backend.app.csv_profiler import CSVProfileError


def write_csv(tmp_path: Path, content: str) -> Path:
    path = tmp_path / "source.csv"
    path.write_text(content, encoding="utf-8")
    return path


def test_default_config_preserves_values_and_source(tmp_path: Path) -> None:
    path = write_csv(tmp_path, "name,score\nAda,10\nBob,\n")
    original = path.read_bytes()

    result = prepare_csv(path)

    assert result.columns == ("name", "score")
    assert result.rows == (("Ada", "10"), ("Bob", ""))
    assert result.applied_operations == ()
    assert path.read_bytes() == original


def test_explicit_fill_rename_and_drop_column(tmp_path: Path) -> None:
    path = write_csv(tmp_path, "name,score,unused\nAda,,x\nBob,8,y\n")

    result = prepare_csv(
        path,
        PreparationConfig(
            drop_columns=("unused",),
            rename_columns=(("score", "points"),),
            fill_missing=(("score", "0"),),
        ),
    )

    assert result.columns == ("name", "points")
    assert result.rows == (("Ada", "0"), ("Bob", "8"))
    assert result.applied_operations == (
        "drop_columns", "rename_columns", "fill_missing"
    )


def test_drop_missing_rows_is_opt_in(tmp_path: Path) -> None:
    path = write_csv(tmp_path, "a,b\n1,2\n3,\n")

    result = prepare_csv(path, PreparationConfig(drop_rows_with_missing=True))

    assert result.rows == (("1", "2"),)


def test_drop_duplicate_rows_is_opt_in(tmp_path: Path) -> None:
    path = write_csv(tmp_path, "a,b\n1,2\n1,2\n1,3\n")

    result = prepare_csv(path, PreparationConfig(drop_duplicate_rows=True))

    assert result.rows == (("1", "2"), ("1", "3"))


@pytest.mark.parametrize(
    "config",
    [
        PreparationConfig(drop_columns=("missing",)),
        PreparationConfig(rename_columns=(("missing", "x"),)),
        PreparationConfig(fill_missing=(("missing", "x"),)),
        PreparationConfig(rename_columns=(("a", "b"),)),
    ],
)
def test_invalid_column_configuration_is_rejected(tmp_path: Path, config) -> None:
    path = write_csv(tmp_path, "a,b\n1,2\n")

    with pytest.raises(ValueError):
        prepare_csv(path, config)


def test_duplicate_or_blank_headers_are_rejected(tmp_path: Path) -> None:
    duplicate = write_csv(tmp_path, "a,a\n1,2\n")
    with pytest.raises(CSVProfileError, match="unique"):
        prepare_csv(duplicate)

    blank = write_csv(tmp_path, "a, \n1,2\n")
    with pytest.raises(CSVProfileError, match="unique"):
        prepare_csv(blank)


def test_fill_and_drop_same_column_is_rejected(tmp_path: Path) -> None:
    path = write_csv(tmp_path, "a,b\n,2\n")

    with pytest.raises(ValueError, match="also being dropped"):
        prepare_csv(
            path,
            PreparationConfig(
                drop_columns=("a",),
                fill_missing=(("a", "unknown"),),
            ),
        )


def test_no_automatic_numeric_conversion(tmp_path: Path) -> None:
    path = write_csv(tmp_path, "amount\n001\n2.50\n")

    result = prepare_csv(path)

    assert result.rows == (("001",), ("2.50",))
    assert all(isinstance(value, str) for row in result.rows for value in row)


def test_serialization_is_json_friendly(tmp_path: Path) -> None:
    path = write_csv(tmp_path, "x\n1\n")
    result = prepare_csv(path)

    payload = result.to_dict()

    assert payload["columns"] == ["x"]
    assert payload["rows"] == [["1"]]
    assert payload["row_count"] == 1
    assert payload["column_count"] == 1


def test_combined_preparation_applies_transformations_before_row_filtering(
    tmp_path: Path,
) -> None:
    path = write_csv(
        tmp_path,
        "name,score,notes,unused\n"
        "Ada,,ok,\n"
        "Ada,,ok,\n"
        "Bob,7,,z\n",
    )
    original = path.read_bytes()

    result = prepare_csv(
        path,
        PreparationConfig(
            drop_columns=("unused",),
            rename_columns=(("score", "points"),),
            fill_missing=(("score", "0"),),
            drop_rows_with_missing=True,
            drop_duplicate_rows=True,
        ),
    )

    assert result.columns == ("name", "points", "notes")
    assert result.rows == (("Ada", "0", "ok"),)
    assert result.applied_operations == (
        "drop_columns",
        "rename_columns",
        "fill_missing",
        "drop_rows_with_missing",
        "drop_duplicate_rows",
    )
    assert path.read_bytes() == original