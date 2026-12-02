"""Compose quality rules and retain the last accepted reference point."""
from .filters import AccuracyFilter, SatelliteFilter
from .geometry import temporal_reason


class TrackAnalyzer:
    def __init__(self, *, min_satellites=8, max_accuracy=5.0, max_speed=60.0,
                 max_ground_speed=None):
        self.filters = (SatelliteFilter(min_satellites), AccuracyFilter(max_accuracy))
        self.max_speed = max_speed
        self.max_ground_speed = max_ground_speed
        self.previous = None

    def classify(self, point):
        reasons = [rule.reason for rule in self.filters if not rule.accepts(point)]
        if not point.has_position:
            reasons.append("valid_coordinates")
        if point.speed_kmh is None or point.speed_kmh > self.max_speed:
            reasons.append("speed_in_range")
        for field in ("record_id", "timestamp", "altitude_m", "fix_type"):
            if getattr(point, field) in (None, ""):
                reasons.append(f"invalid_{field}")
        timing = temporal_reason(self.previous, point, self.max_ground_speed)
        if timing:
            reasons.append(timing)
        if not reasons:
            self.previous = point
        return reasons
