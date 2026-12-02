"""Explore an unmodified GNSS CSV file."""
import argparse
import json
from pathlib import Path
from src.gnss_analyzer.loader import read_rows
from src.gnss_analyzer.parsing import parse_fields
from src.gnss_analyzer.explorer import Explorer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    explorer = Explorer()
    try:
        for _, row in read_rows(args.input):
            explorer.add(row, parse_fields(row))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(json.dumps(explorer.summary(), indent=2))


if __name__ == "__main__":
    main()
