"""Deterministic descriptive summaries for prepared tabular datasets."""

import math
import statistics
from collections import Counter
from dataclasses import dataclass

from backend.app.csv_preparation import PreparedDataset


@dataclass(frozen=True)
class ColumnSummary:
    name: str
    kind: str
    count: int
    missing_count: int
    missing_percent: float
    numeric_stats: tuple[tuple[str, float | int | None], ...] = ()
    unique_count: int | None = None
    frequencies: tuple[tuple[str, int], ...] = ()

    def to_dict(self) -> dict[str, object]:
        result: dict[str, object] = {
            "name": self.name,
            "kind": self.kind,
            "count": self.count,
            "missing_count": self.missing_count,
            "missing_percent": self.missing_percent,
        }

        if self.kind == "numeric":
            result["statistics"] = dict(self.numeric_stats)
        elif self.kind == "categorical":
            result["unique_count"] = self.unique_count

        return result


@dataclass(frozen=True)
class EDASummary:
    row_count: int
    column_count: int
    columns: tuple[ColumnSummary, ...]

    def to_dict(self) -> dict[str, object]:
        """Serialize statistics without exposing source rows."""
        return {
            "row_count": self.row_count,
            "column_count": self.column_count,
            "columns": [column.to_dict() for column in self.columns],
        }


def _numeric_values(values: list[str]) -> list[float] | None:
    """Return finite numeric values, or None if any value is non-numeric."""
    parsed: list[float] = []

    for value in values:
        try:
            number = float(value.strip())
        except ValueError:
            return None

        if not math.isfinite(number):
            return None

        parsed.append(number)

    return parsed


def _summarize_column(
    name: str,
    values: list[str],
    row_count: int,
) -> ColumnSummary:
    non_missing = [value for value in values if value.strip()]

    missing_count = row_count - len(non_missing)
    missing_percent = (
        missing_count / row_count * 100.0 if row_count else 0.0
    )

    if not non_missing:
        return ColumnSummary(
            name=name,
            kind="empty",
            count=0,
            missing_count=missing_count,
            missing_percent=missing_percent,
        )

    numbers = _numeric_values(non_missing)

    if numbers is not None:
        numeric_stats = (
            ("mean", statistics.fmean(numbers)),
            ("median", statistics.median(numbers)),
            ("min", min(numbers)),
            ("max", max(numbers)),
            (
                "std_dev",
                statistics.stdev(numbers) if len(numbers) > 1 else None,
            ),
        )

        return ColumnSummary(
            name=name,
            kind="numeric",
            count=len(numbers),
            missing_count=missing_count,
            missing_percent=missing_percent,
            numeric_stats=numeric_stats,
        )

    frequencies = tuple(sorted(Counter(non_missing).items()))

    return ColumnSummary(
        name=name,
        kind="categorical",
        count=len(non_missing),
        missing_count=missing_count,
        missing_percent=missing_percent,
        unique_count=len(frequencies),
        frequencies=frequencies,
    )


def summarize_dataset(dataset: PreparedDataset) -> EDASummary:
    """Calculate deterministic descriptive statistics.

    A column is numeric only when every non-missing value is finite
    and numeric. Blank and whitespace-only strings count as missing.

    Standard deviation uses the sample formula and is None when
    fewer than two numeric observations are available.
    """
    if not isinstance(dataset, PreparedDataset):
        raise TypeError("dataset must be a PreparedDataset.")

    if (
        len(set(dataset.columns)) != len(dataset.columns)
        or any(not name.strip() for name in dataset.columns)
    ):
        raise ValueError("Dataset columns must be unique and non-empty.")

    if any(len(row) != len(dataset.columns) for row in dataset.rows):
        raise ValueError("Dataset rows must match the column count.")

    summaries = tuple(
        _summarize_column(
            name,
            [row[index] for row in dataset.rows],
            dataset.row_count,
        )
        for index, name in enumerate(dataset.columns)
    )

    return EDASummary(
        row_count=dataset.row_count,
        column_count=dataset.column_count,
        columns=summaries,
    )