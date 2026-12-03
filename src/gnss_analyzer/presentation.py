"""Render the existing analysis without changing its calculations."""
import json


def display_report(report, *, text=False):
    if not text:
        print(json.dumps(report, indent=2, allow_nan=False))
        return

    raw = report["raw"]
    summary = report["summary"]
    print(f'{report["input"]} | {raw["total_records"]:,} records')
    print(f'First UTC timestamp: {raw["earliest_utc"] or "unavailable"}')
    print(f'Last UTC timestamp:  {raw["latest_utc"] or "unavailable"}')
    print(f'Rows missing latitude or longitude: {raw["rows_missing_coordinates"]}')
    print(f'Rows with accuracy > 5 m: {raw["accuracy_above_5m"]}')
    print(f'Rows with satellites < 8: {raw["satellites_below_8"]}')
    print(f'Valid recorded speeds: {raw["valid_speed_records"]}')
    for label, key in (("Minimum", "minimum"), ("Maximum", "maximum"), ("Mean", "mean")):
        value = raw[f"{key}_recorded_speed_kmh"]
        speed = "unavailable" if value is None else f"{value:.2f} km/h"
        print(f"{label} recorded speed: {speed}")

    print("\nRank  Fix type             Records")
    for rank, (fix, count) in enumerate(raw["fix_type_counts"].items(), start=1):
        print(f"{rank:>4}  {fix:<18} {count:>7,}")

    print("\nMissing or invalid fields")
    for field, count in raw["missing_or_invalid_by_field"].items():
        print(f"  {field}: {count}")
    if not raw["missing_or_invalid_by_field"]:
        print("  None")

    print(f'\nAccepted: {summary["accepted_records"]:,}   Rejected: {summary["rejected_records"]:,}')
    print("Rejection reasons")
    for reason, count in report["rejection_reasons"].items():
        print(f"  {reason}: {count}")
    if not report["rejection_reasons"]:
        print("  None")
