"""Convert each field independently so unrelated measurements stay usable."""
from datetime import datetime, timezone
from math import isfinite


def number(value, lower=None, upper=None, *, integer=False):
    try:
        result = int(value) if integer else float(value)
    except (ValueError, TypeError):
        return None
    if not isfinite(result):
        return None
    if lower is not None and result < lower or upper is not None and result > upper:
        return None
    return result


def utc_time(value):
    if not value or len(value.strip()) < 16:
        return None
    try:
        stamp = datetime.fromisoformat(value.strip())
        if stamp.tzinfo is None:
            return stamp.replace(tzinfo=timezone.utc)
        return stamp.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        return None


def parse_fields(row):
    return dict(
        record_id=(row.get("record_id") or "").strip(),
        timestamp=utc_time(row.get("timestamp")),
        latitude=number(row.get("latitude"), -90, 90),
        longitude=number(row.get("longitude"), -180, 180),
        altitude_m=number(row.get("altitude_m")),
        speed_kmh=number(row.get("speed_kmh"), 0),
        accuracy_m=number(row.get("accuracy_m"), 0),
        satellites=number(row.get("satellites"), 0, integer=True),
        fix_type=(row.get("fix_type") or "").strip(),
    )
