"""Read GNSS CSV records without changing the source."""
import csv
from pathlib import Path

COLUMNS = ("record_id", "timestamp", "latitude", "longitude", "altitude_m",
           "speed_kmh", "accuracy_m", "satellites", "fix_type")


def read_rows(path: Path):
    with Path(path).open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames or not set(COLUMNS).issubset(reader.fieldnames):
            raise ValueError("CSV header is missing required GNSS columns")
        for number, row in enumerate(reader, start=2):
            yield number, row
