"""Explicit, deterministic CSV preparation without modifying the source."""

import csv
from dataclasses import dataclass
from pathlib import Path

from backend.app.csv_profiler import CSVProfile, CSVProfileError, profile_csv


@dataclass(frozen=True)
class PreparationConfig:
    """Only requested operations are applied; defaults preserve all source values."""

    drop_columns: tuple[str, ...] = ()
    rename_columns: tuple[tuple[str, str], ...] = ()
    fill_missing: tuple[tuple[str, str], ...] = ()
    drop_rows_with_missing: bool = False
    drop_duplicate_rows: bool = False


@dataclass(frozen=True)
class PreparedDataset:
    """In-memory prepared snapshot. Values remain strings; no inferred coercion."""

    columns: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    source_profile: CSVProfile
    applied_operations: tuple[str, ...]

    @property
    def row_count(self) -> int:
        return len(self.rows)

    @property
    def column_count(self) -> int:
        return len(self.columns)

    def to_dict(self) -> dict[str, object]:
        return {
            "columns": list(self.columns),
            "rows": [list(row) for row in self.rows],
            "row_count": self.row_count,
            "column_count": self.column_count,
            "applied_operations": list(self.applied_operations),
            "source_profile": self.source_profile.to_dict(),
        }


def _validate_config(config: PreparationConfig, columns: tuple[str, ...]) -> None:
    if not isinstance(config, PreparationConfig):
        raise TypeError("config must be a PreparationConfig.")
    if len(set(columns)) != len(columns) or any(not name.strip() for name in columns):
        raise CSVProfileError("Preparation requires unique, non-empty column names.")

    known = set(columns)
    if len(set(config.drop_columns)) != len(config.drop_columns):
        raise ValueError("drop_columns cannot contain duplicates.")
    if set(config.drop_columns) - known:
        raise ValueError("drop_columns contains an unknown column.")

    rename_sources = [source for source, _ in config.rename_columns]
    if len(set(rename_sources)) != len(rename_sources):
        raise ValueError("A column can only be renamed once.")
    if set(rename_sources) - known:
        raise ValueError("rename_columns contains an unknown source column.")
    if any(not target.strip() for _, target in config.rename_columns):
        raise ValueError("Renamed column names must be non-empty.")

    fill_columns = [name for name, _ in config.fill_missing]
    if len(set(fill_columns)) != len(fill_columns):
        raise ValueError("A column can only have one missing-value fill.")
    if set(fill_columns) - known:
        raise ValueError("fill_missing contains an unknown column.")

    removed = set(config.drop_columns)
    remaining_names = [
        dict(config.rename_columns).get(name, name)
        for name in columns
        if name not in removed
    ]
    if len(set(remaining_names)) != len(remaining_names):
        raise ValueError("Renaming would create duplicate column names.")
    if removed.intersection(fill_columns):
        raise ValueError("Cannot fill missing values in a column also being dropped.")


def prepare_csv(
    file_path: str | Path,
    config: PreparationConfig = PreparationConfig(),
) -> PreparedDataset:
    """Prepare a bounded CSV in memory; the original file is never modified.

    Supported operations are explicit column removal/renaming, explicit missing
    value replacement, optional removal of rows with missing cells, and optional
    exact duplicate-row removal. No automatic type conversion is performed.
    """
    profile = profile_csv(file_path)
    path = Path(file_path)

    try:
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream, delimiter=profile.delimiter, strict=True)
            header = next((row for row in reader if row), None)
            if header is None:
                raise CSVProfileError("CSV file does not contain a header row.")
            columns = tuple(header)
            _validate_config(config, columns)

            records: list[tuple[str, ...]] = []
            for row in reader:
                if not row:
                    continue
                if len(row) != len(columns):
                    raise CSVProfileError("CSV row width changed after profiling.")
                records.append(tuple(row))
    except UnicodeDecodeError as exc:
        raise CSVProfileError("CSV must use UTF-8 encoding.") from exc
    except csv.Error as exc:
        raise CSVProfileError(f"Malformed CSV: {exc}") from exc

    drop = set(config.drop_columns)
    rename = dict(config.rename_columns)
    fill = dict(config.fill_missing)
    keep_indices = [i for i, name in enumerate(columns) if name not in drop]
    prepared_columns = tuple(rename.get(columns[i], columns[i]) for i in keep_indices)

    output_rows: list[tuple[str, ...]] = []
    seen: set[tuple[str, ...]] = set()
    for record in records:
        transformed = tuple(
            fill.get(columns[index], value) if not value.strip() else value
            for index, value in ((i, record[i]) for i in keep_indices)
        )

        if config.drop_rows_with_missing and any(
            not value.strip() for value in transformed
        ):
            continue

        if config.drop_duplicate_rows and transformed in seen:
            continue

        seen.add(transformed)
        output_rows.append(transformed)

    operations: list[str] = []
    if config.drop_columns:
        operations.append("drop_columns")
    if config.rename_columns:
        operations.append("rename_columns")
    if config.fill_missing:
        operations.append("fill_missing")
    if config.drop_rows_with_missing:
        operations.append("drop_rows_with_missing")
    if config.drop_duplicate_rows:
        operations.append("drop_duplicate_rows")

    return PreparedDataset(
        columns=prepared_columns,
        rows=tuple(output_rows),
        source_profile=profile,
        applied_operations=tuple(operations),
    )
