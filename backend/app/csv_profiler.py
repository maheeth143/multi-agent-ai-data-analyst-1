"""Deterministic profiling for supported CSV datasets."""

import csv
import hashlib
import math
import re
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

from backend.app.upload_policy import MAX_FILE_SIZE_BYTES

MAX_ROWS = 100_000
MAX_COLUMNS = 100
SAMPLE_SIZE = 8192


class CSVProfileError(ValueError):
    """Raised when a CSV cannot be safely profiled."""


@dataclass(frozen=True)
class ColumnProfile:
    name: str
    inferred_type: str
    missing_count: int
    missing_percent: float


@dataclass(frozen=True)
class QualityIssue:
    code: str
    message: str
    column: str | None = None


@dataclass(frozen=True)
class CSVProfile:
    delimiter: str
    row_count: int
    column_count: int
    duplicate_row_count: int
    columns: tuple[ColumnProfile, ...]
    quality_issues: tuple[QualityIssue, ...]

    def to_dict(self) -> dict:
        """Return a JSON-serializable representation."""
        return asdict(self)


def _detect_delimiter(path: Path) -> str:
    """Detect comma or semicolon using a bounded UTF-8 sample."""
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as file:
            sample = file.read(SAMPLE_SIZE)
    except UnicodeDecodeError as exc:
        raise CSVProfileError("CSV must use UTF-8 encoding.") from exc

    if not sample:
        raise CSVProfileError("CSV file is empty.")

    try:
        return csv.Sniffer().sniff(sample, delimiters=",;").delimiter
    except csv.Error:
        # A one-column CSV has no reliable delimiter to detect.
        if ";" in sample and "," not in sample:
            return ";"
        return ","


def _value_kind(value: str) -> str:
    """Classify one non-missing cell without guessing date formats."""
    normalized = value.strip().lower()

    if normalized in {"true", "false"}:
        return "boolean"

    if re.fullmatch(r"[+-]?\d+", normalized):
        return "integer"

    try:
        number = float(normalized)
        if math.isfinite(number):
            return "number"
    except ValueError:
        pass

    return "string"


def _infer_type(kinds: set[str]) -> str:
    if not kinds:
        return "unknown"
    if kinds == {"boolean"}:
        return "boolean"
    if kinds == {"integer"}:
        return "integer"
    if kinds <= {"integer", "number"}:
        return "number"
    if kinds == {"string"}:
        return "string"
    return "mixed"


def _row_digest(row: list[str]) -> bytes:
    """Hash a row with length prefixes so cell boundaries remain unambiguous."""
    digest = hashlib.sha256()
    for value in row:
        encoded = value.encode("utf-8")
        digest.update(len(encoded).to_bytes(8, "big"))
        digest.update(encoded)
    return digest.digest()


def profile_csv(file_path: str | Path) -> CSVProfile:
    """Validate and profile a CSV without modifying the source file."""
    path = Path(file_path)

    if not path.is_file():
        raise CSVProfileError("CSV file does not exist.")

    if path.suffix.lower() != ".csv":
        raise CSVProfileError("Only CSV files can be profiled.")

    if path.stat().st_size > MAX_FILE_SIZE_BYTES:
        raise CSVProfileError("File exceeds the maximum allowed size of 25 MB.")

    delimiter = _detect_delimiter(path)

    try:
        with path.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.reader(file, delimiter=delimiter, strict=True)

            header = next((row for row in reader if row), None)
            if header is None:
                raise CSVProfileError("CSV file does not contain a header row.")

            column_count = len(header)
            if column_count > MAX_COLUMNS:
                raise CSVProfileError(
                    f"CSV exceeds the maximum of {MAX_COLUMNS} columns."
                )

            missing_counts = [0] * column_count
            value_kinds = [set() for _ in header]
            seen_rows: set[bytes] = set()
            duplicate_row_count = 0
            row_count = 0

            for row in reader:
                # Ignore physically blank lines.
                if not row:
                    continue

                if len(row) != column_count:
                    raise CSVProfileError(
                        f"Row {reader.line_num} has {len(row)} fields; "
                        f"expected {column_count}."
                    )

                row_count += 1
                if row_count > MAX_ROWS:
                    raise CSVProfileError(
                        f"CSV exceeds the maximum of {MAX_ROWS} data rows."
                    )

                row_hash = _row_digest(row)
                if row_hash in seen_rows:
                    duplicate_row_count += 1
                else:
                    seen_rows.add(row_hash)

                for index, value in enumerate(row):
                    if not value.strip():
                        missing_counts[index] += 1
                    else:
                        value_kinds[index].add(_value_kind(value))

    except UnicodeDecodeError as exc:
        raise CSVProfileError("CSV must use UTF-8 encoding.") from exc
    except csv.Error as exc:
        raise CSVProfileError(f"Malformed CSV: {exc}") from exc

    columns = tuple(
        ColumnProfile(
            name=name,
            inferred_type=_infer_type(value_kinds[index]),
            missing_count=missing_counts[index],
            missing_percent=(
                round(missing_counts[index] * 100 / row_count, 2)
                if row_count
                else 0.0
            ),
        )
        for index, name in enumerate(header)
    )

    issues: list[QualityIssue] = []

    blank_headers = [index for index, name in enumerate(header) if not name.strip()]
    for index in blank_headers:
        issues.append(
            QualityIssue(
                code="blank_column_name",
                message="Column has an empty or whitespace-only header.",
                column=header[index],
            )
        )

    for name, count in Counter(header).items():
        if count > 1:
            issues.append(
                QualityIssue(
                    code="duplicate_column_name",
                    message=f"Column name appears {count} times.",
                    column=name,
                )
            )

    for column in columns:
        if row_count and column.missing_count == row_count:
            issues.append(
                QualityIssue(
                    code="empty_column",
                    message="Column contains no non-missing values.",
                    column=column.name,
                )
            )

    if duplicate_row_count:
        issues.append(
            QualityIssue(
                code="duplicate_rows",
                message=f"Found {duplicate_row_count} duplicate data rows.",
            )
        )

    return CSVProfile(
        delimiter=delimiter,
        row_count=row_count,
        column_count=column_count,
        duplicate_row_count=duplicate_row_count,
        columns=columns,
        quality_issues=tuple(issues),
    )