"""Great-circle horizontal distance for WGS84 latitude/longitude in degrees."""
from math import asin, cos, radians, sin, sqrt

EARTH_RADIUS_M = 6_371_008.8


def haversine_distance(lat1, lon1, lat2, lon2):
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    h = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_M * asin(sqrt(min(1.0, max(0.0, h))))


def temporal_reason(previous, current, max_ground_speed=None):
    if previous is None or current["timestamp"] is None:
        return None
    seconds = (current["timestamp"] - previous["timestamp"]).total_seconds()
    if seconds == 0:
        return "duplicate_timestamp"
    if seconds < 0:
        return "out_of_order_timestamp"
    if max_ground_speed is not None and None not in (current["latitude"], current["longitude"]):
        distance = haversine_distance(previous["latitude"], previous["longitude"],
                                      current["latitude"], current["longitude"])
        if distance * 3.6 / seconds > max_ground_speed:
            return "implausible_ground_speed"
    return None
