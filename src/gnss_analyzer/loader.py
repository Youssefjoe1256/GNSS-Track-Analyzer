"""Read the course CSV in source order without modifying it."""
import csv
from pathlib import Path

COLUMNS = ("record_id", "timestamp", "latitude", "longitude", "altitude_m",
           "speed_kmh", "accuracy_m", "satellites", "fix_type")


class InputDataError(ValueError):
    """The input cannot be interpreted as a GNSS table."""


def read_rows(path: Path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        try:
            header = reader.fieldnames or []
            if len(set(header)) != len(header) or set(header) != set(COLUMNS):
                raise InputDataError("Expected each GNSS column exactly once: " + ", ".join(COLUMNS))
            for row in reader:
                if None in row:
                    raise InputDataError(f"CSV line {reader.line_num} has more cells than headers")
                yield reader.line_num, row
        except csv.Error as error:
            raise InputDataError(f"Malformed CSV near line {reader.line_num}: {error}") from error
