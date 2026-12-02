"""Typed measurements and an ordered track for in-memory exploration."""
from dataclasses import dataclass
from datetime import datetime
from .parsing import parse_fields


@dataclass(frozen=True)
class GNSSPoint:
    record_id: str
    timestamp: datetime | None
    latitude: float | None
    longitude: float | None
    altitude_m: float | None
    speed_kmh: float | None
    accuracy_m: float | None
    satellites: int | None
    fix_type: str

    @classmethod
    def from_row(cls, row):
        return cls(**parse_fields(row))

    @property
    def has_position(self):
        return self.latitude is not None and self.longitude is not None

    def __str__(self):
        time = self.timestamp.isoformat() if self.timestamp else "unknown time"
        return f"GNSS record {self.record_id} at {time}"


class GNSSTrack:
    """Keep input order, including records with missing timestamps."""
    def __init__(self, points):
        self.points = tuple(points)

    def __len__(self):
        return len(self.points)

    @property
    def start_time(self):
        return min((p.timestamp for p in self.points if p.timestamp), default=None)

    @property
    def end_time(self):
        return max((p.timestamp for p in self.points if p.timestamp), default=None)

    def valid_position_points(self):
        return [p for p in self.points if p.has_position]
