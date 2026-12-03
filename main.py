"""Analyze a synthetic GNSS track and export its quality decisions."""
import argparse
from pathlib import Path
from src.gnss_analyzer.presentation import display_report
from src.gnss_analyzer.pipeline import Settings, run_pipeline


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, default=Path("output/report.json"),
                        help="report JSON path or output directory")
    parser.add_argument("--min-satellites", type=int, default=8)
    parser.add_argument("--max-accuracy", type=float, default=5.0, help="meters")
    parser.add_argument("--max-speed", type=float, default=60.0, help="recorded km/h")
    parser.add_argument("--max-ground-speed", type=float, help="optional displacement limit in km/h")
    parser.add_argument("--moving-threshold", type=float, default=1.0, help="km/h")
    parser.add_argument("--max-gap", type=float, default=10.0, help="seconds")
    parser.add_argument("--plots", action="store_true", help="save trajectory and speed PNGs")
    parser.add_argument("--format", choices=("json", "text"), default="json",
                        help="console format; text includes the ranked fix-type table")
    args = vars(parser.parse_args())
    text_output = args.pop("format") == "text"
    source, output = args.pop("input"), args.pop("output")
    try:
        from src.gnss_analyzer.visualizer import TrackPlots
        plots = TrackPlots() if args.pop("plots") else None
        report = run_pipeline(source, output, Settings(**args), plots=plots)
    except (OSError, ValueError, ImportError) as error:
        parser.exit(1, f"Error: {error}\n")
    display_report(report, text=text_output)


if __name__ == "__main__":
    main()
