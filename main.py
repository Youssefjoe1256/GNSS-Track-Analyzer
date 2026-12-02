"""Explore and filter a synthetic GNSS track."""
import argparse
from collections import Counter
import json
from pathlib import Path
from src.gnss_analyzer.explorer import Explorer
from src.gnss_analyzer.analyzer import TrackAnalyzer
from src.gnss_analyzer.models import GNSSPoint
from src.gnss_analyzer.loader import COLUMNS, read_rows
from src.gnss_analyzer.outputs import decision_writers
from src.gnss_analyzer.parsing import number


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
    explorer, counts = Explorer(), Counter()
    analyzer = TrackAnalyzer(min_satellites=args.min_satellites, max_accuracy=args.max_accuracy,
                             max_speed=args.max_speed, max_ground_speed=args.max_ground_speed)
    try:
        args.output.mkdir(parents=True, exist_ok=True)
        if args.input.resolve() in {(args.output / name).resolve() for name in ("accepted.csv", "rejected.csv")}:
            raise ValueError("An output file would overwrite the input.")
        rows = [row for _, row in read_rows(args.input)]
        with decision_writers(args.output, list(rows[0]) if rows else COLUMNS) as (good, bad):
            for row in rows:
                point = GNSSPoint.from_row(row)
                explorer.add(row, vars(point))
                reasons = analyzer.classify(point)
                if reasons:
                    counts.update(reasons)
                    bad.writerow({**row, "rejection_reasons": "|".join(reasons)})
                else:
                    good.writerow(row)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(json.dumps({"raw": explorer.summary(), "rejection_reasons": counts}, indent=2))


if __name__ == "__main__":
    main()
