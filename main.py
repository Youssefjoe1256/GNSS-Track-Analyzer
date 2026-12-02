from pathlib import Path
import argparse
from src.gnss_analyzer.loader import read_rows

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    rows = list(read_rows(args.input))
    speeds = []
    for _, row in rows:
        try:
            speeds.append(float(row["speed_kmh"]))
        except (TypeError, ValueError):
            pass
    print("Records:", len(rows))
    print("Invalid speeds:", len(rows) - len(speeds))
    print("Average speed:", sum(speeds) / len(speeds) if speeds else None)
