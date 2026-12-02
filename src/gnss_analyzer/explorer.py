"""Field-by-field statistics for the complete, unfiltered input."""
from collections import Counter

ACCURACY_REFERENCE_M = 5
SATELLITE_REFERENCE = 8


class Explorer:
    def __init__(self):
        self.total = self.missing_positions = self.high_accuracy_error = self.low_satellites = 0
        self.speed_count = self.speed_sum = 0
        self.min_speed = self.max_speed = self.first = self.last = None
        self.fixes = Counter()
        self.invalid = Counter()

    def add(self, row, fields):
        self.total += 1
        self.fixes[fields["fix_type"] or "(missing)"] += 1
        self.invalid.update(k for k, v in fields.items() if v is None or v == "")
        if any(not (row.get(k) or "").strip() for k in ("latitude", "longitude")):
            self.missing_positions += 1
        stamp = fields["timestamp"]
        if stamp is not None:
            self.first = stamp if self.first is None else min(self.first, stamp)
            self.last = stamp if self.last is None else max(self.last, stamp)
        speed = fields["speed_kmh"]
        if speed is not None:
            self.speed_count += 1
            self.speed_sum += speed
            self.min_speed = speed if self.min_speed is None else min(self.min_speed, speed)
            self.max_speed = speed if self.max_speed is None else max(self.max_speed, speed)
        accuracy, satellites = fields["accuracy_m"], fields["satellites"]
        self.high_accuracy_error += accuracy is not None and accuracy > ACCURACY_REFERENCE_M
        self.low_satellites += satellites is not None and satellites < SATELLITE_REFERENCE

    def summary(self):
        return {
            "total_records": self.total,
            "earliest_utc": self.first.isoformat() if self.first else None,
            "latest_utc": self.last.isoformat() if self.last else None,
            "fix_type_counts": dict(self.fixes.most_common()),
            "rows_missing_coordinates": self.missing_positions,
            "missing_or_invalid_by_field": dict(self.invalid),
            "valid_speed_records": self.speed_count,
            "minimum_recorded_speed_kmh": self.min_speed,
            "maximum_recorded_speed_kmh": self.max_speed,
            "mean_recorded_speed_kmh": self.speed_sum / self.speed_count if self.speed_count else None,
            "accuracy_above_5m": self.high_accuracy_error,
            "satellites_below_8": self.low_satellites,
        }
