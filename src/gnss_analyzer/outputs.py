"""Write the original CSV columns in their input order; annotate rejections."""
import csv
from contextlib import contextmanager
from .loader import COLUMNS


@contextmanager
def decision_writers(directory, columns=COLUMNS):
    with (directory / "accepted.csv").open("w", newline="", encoding="utf-8") as good, \
         (directory / "rejected.csv").open("w", newline="", encoding="utf-8") as bad:
        accepted = csv.DictWriter(good, fieldnames=columns)
        rejected = csv.DictWriter(bad, fieldnames=[*columns, "rejection_reasons"])
        accepted.writeheader()
        rejected.writeheader()
        yield accepted, rejected
