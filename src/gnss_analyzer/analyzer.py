"""Compose quality rules and retain the last accepted reference point."""
from .filters import AccuracyFilter, SatelliteFilter
from .geometry import haversine_distance, temporal_reason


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


class MotionSummary:
    """Fold accepted points into distance, time, speed and altitude metrics."""
    def __init__(self, moving_threshold, max_gap):
        self.moving_threshold = moving_threshold
        self.max_gap = max_gap
        self.previous = None
        self.count = self.gaps = 0
        self.distance_m = self.moving_seconds = 0.0
        self.maximum_speed = self.min_altitude = self.max_altitude = None

    def add(self, point):
        if self.previous is not None:
            seconds = (point.timestamp - self.previous.timestamp).total_seconds()
            if seconds > self.max_gap:
                self.gaps += 1
            else:
                self.distance_m += haversine_distance(self.previous.latitude, self.previous.longitude,
                                                      point.latitude, point.longitude)
                if self.previous.speed_kmh > self.moving_threshold:
                    self.moving_seconds += seconds
        if self.count == 0:
            self.maximum_speed = point.speed_kmh
            self.min_altitude = self.max_altitude = point.altitude_m
        else:
            self.maximum_speed = max(self.maximum_speed, point.speed_kmh)
            self.min_altitude = min(self.min_altitude, point.altitude_m)
            self.max_altitude = max(self.max_altitude, point.altitude_m)
        self.count += 1
        self.previous = point
