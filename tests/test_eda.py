from types import SimpleNamespace

import pytest

from backend.app.csv_preparation import PreparedDataset
from backend.app.eda import summarize_dataset


def dataset(columns, rows):
    return PreparedDataset(
        columns=tuple(columns),
        rows=tuple(tuple(row) for row in rows),
        source_profile=SimpleNamespace(),
        applied_operations=(),
    )


def test_numeric_summary_and_missing_values():
    result = summarize_dataset(
        dataset(
            ("score",),
            (("2",), ("4",), ("",), ("6",)),
        )
    )

    item = result.columns[0]

    assert item.kind == "numeric"
    assert item.count == 3
    assert item.missing_count == 1
    assert item.missing_percent == 25.0

    assert dict(item.numeric_stats) == {
        "mean": 4.0,
        "median": 4.0,
        "min": 2.0,
        "max": 6.0,
        "std_dev": 2.0,
    }


def test_categorical_frequency_is_sorted():
    result = summarize_dataset(
        dataset(
            ("city",),
            (("Pune",), ("Chennai",), ("Pune",), ("",)),
        )
    )

    item = result.columns[0]

    assert item.kind == "categorical"
    assert item.unique_count == 2
    assert item.frequencies == (
        ("Chennai", 1),
        ("Pune", 2),
    )
    assert item.missing_count == 1


def test_mixed_values_are_categorical():
    result = summarize_dataset(
        dataset(
            ("value",),
            (("10",), ("unknown",), ("20",)),
        )
    )

    assert result.columns[0].kind == "categorical"


def test_all_missing_column_is_empty():
    result = summarize_dataset(
        dataset(
            ("blank",),
            (("",), ("  ",)),
        )
    )

    item = result.columns[0]

    assert item.kind == "empty"
    assert item.count == 0
    assert item.missing_count == 2
    assert item.missing_percent == 100.0


def test_single_numeric_value_has_no_sample_std_dev():
    result = summarize_dataset(
        dataset(("x",), (("5",),))
    )

    assert dict(result.columns[0].numeric_stats)["std_dev"] is None


def test_empty_dataset():
    result = summarize_dataset(
        dataset(("x", "y"), ())
    )

    assert result.row_count == 0
    assert result.column_count == 2

    assert all(
        item.missing_percent == 0.0
        for item in result.columns
    )


def test_non_finite_values_are_categorical():
    result = summarize_dataset(
        dataset(("x",), (("1",), ("inf",)))
    )

    assert result.columns[0].kind == "categorical"


def test_serialization_does_not_expose_source_rows():
    result = summarize_dataset(
        dataset(("name",), (("private-value",),))
    )

    payload = result.to_dict()

    assert "rows" not in payload
    assert "private-value" not in str(payload)


@pytest.mark.parametrize(
    "columns,rows",
    [
        (("x", "x"), (("1", "2"),)),
        (("",), (("1",),)),
        (("x", "y"), (("1",),)),
    ],
)
def test_invalid_dataset_shape_is_rejected(columns, rows):
    with pytest.raises(ValueError):
        summarize_dataset(dataset(columns, rows))


def test_wrong_dataset_type_is_rejected():
    with pytest.raises(TypeError):
        summarize_dataset(object())