"""Explore and filter a synthetic GNSS track."""
import argparse
from collections import Counter
from functools import partial
import json
from pathlib import Path
from src.gnss_analyzer.explorer import Explorer
from src.gnss_analyzer.filters import (valid_coordinates, min_satellites, make_max_accuracy_filter,
                                       speed_in_range, rejection_reasons)
from src.gnss_analyzer.geometry import temporal_reason
from src.gnss_analyzer.loader import COLUMNS, read_rows
from src.gnss_analyzer.outputs import decision_writers
from src.gnss_analyzer.parsing import number, parse_fields


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, default=Path("output"))
    parser.add_argument("--min-satellites", type=int, default=8)
    parser.add_argument("--max-accuracy", type=float, default=5.0)
    parser.add_argument("--max-speed", type=float, default=60.0)
    parser.add_argument("--max-ground-speed", type=float)
    args = parser.parse_args()
    for value in (args.min_satellites, args.max_accuracy, args.max_speed, args.max_ground_speed):
        if value is not None and number(value, 0) is None:
            parser.error("Thresholds must be finite and nonnegative.")
    explorer, counts, previous = Explorer(), Counter(), None
    rules = (valid_coordinates, partial(min_satellites, minimum=args.min_satellites),
             make_max_accuracy_filter(args.max_accuracy), partial(speed_in_range, maximum=args.max_speed))
    try:
        args.output.mkdir(parents=True, exist_ok=True)
        if args.input.resolve() in {(args.output / name).resolve() for name in ("accepted.csv", "rejected.csv")}:
            raise ValueError("An output file would overwrite the input.")
        rows = [row for _, row in read_rows(args.input)]
        with decision_writers(args.output, list(rows[0]) if rows else COLUMNS) as (good, bad):
            for row in rows:
                fields = parse_fields(row)
                explorer.add(row, fields)
                reasons = rejection_reasons(row, rules)
                reasons.extend(f"invalid_{k}" for k in ("record_id", "timestamp", "altitude_m", "fix_type")
                               if fields[k] in (None, ""))
                timing = temporal_reason(previous, fields, args.max_ground_speed)
                if timing:
                    reasons.append(timing)
                if reasons:
                    counts.update(reasons)
                    bad.writerow({**row, "rejection_reasons": "|".join(reasons)})
                else:
                    good.writerow(row)
                    previous = fields
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(json.dumps({"raw": explorer.summary(), "rejection_reasons": counts}, indent=2))


if __name__ == "__main__":
    main()
