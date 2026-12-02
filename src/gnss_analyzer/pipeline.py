"""Run one configurable analysis on any CSV with the course schema."""
from collections import Counter
from dataclasses import asdict, dataclass
import json
import logging
from math import isfinite
from pathlib import Path
from tempfile import TemporaryDirectory

from .analyzer import MotionSummary, TrackAnalyzer
from .diagnostics import JsonFormatter, timed
from .explorer import Explorer
from .loader import open_records
from .outputs import decision_writers


@dataclass(frozen=True)
class Settings:
    min_satellites: int = 8
    max_accuracy: float = 5.0
    max_speed: float = 60.0
    max_ground_speed: float | None = None
    moving_threshold: float = 1.0
    max_gap: float = 10.0

    def __post_init__(self):
        for key, value in asdict(self).items():
            if value is not None and (not isfinite(value) or value < 0):
                raise ValueError(f"{key} must be finite and nonnegative")


@timed
def analyze(source, folder, settings, *, logger, observe=None):
    raw = Explorer()
    motion = MotionSummary(settings.moving_threshold, settings.max_gap)
    analyzer = TrackAnalyzer(min_satellites=settings.min_satellites, max_accuracy=settings.max_accuracy,
                             max_speed=settings.max_speed, max_ground_speed=settings.max_ground_speed)
    counts = Counter()
    with open_records(source) as (header, records), decision_writers(folder, header) as (good, bad):
        for line, row, point in records:
            raw.add(row, vars(point))
            reasons = analyzer.classify(point)
            if reasons:
                counts.update(reasons)
                bad.writerow({**row, "rejection_reasons": "|".join(reasons)})
                logger.warning("rejection", extra={"details": {
                    "line": line, "record_id": point.record_id, "reasons": reasons}})
            else:
                motion.add(point)
                good.writerow(row)
            if observe is not None:
                observe(row, point, reasons)
    duration = (raw.last - raw.first).total_seconds() if raw.first is not None else None
    return {
        "input": source.name, "raw": raw.summary(), "settings": asdict(settings),
        "units": {"distance": "km", "time": "s", "speed": "km/h", "accuracy": "m",
                  "altitude": "m", "coordinates": "decimal degrees", "timestamps": "UTC"},
        "summary": {"total_records": raw.total, "accepted_records": motion.count,
                    "rejected_records": raw.total - motion.count, "distance_km": motion.distance_m / 1000,
                    "session_duration_seconds": duration, "moving_seconds": motion.moving_seconds,
                    "maximum_accepted_speed_kmh": motion.maximum_speed,
                    "minimum_accepted_altitude_m": motion.min_altitude,
                    "maximum_accepted_altitude_m": motion.max_altitude, "long_gaps": motion.gaps},
        "rejection_reasons": dict(counts),
    }


def run_pipeline(source, output, settings=Settings(), *, plots=None):
    source, output = Path(source), Path(output)
    report = output if output.suffix.lower() == ".json" else output / "report.json"
    folder = report.parent
    names = ["accepted.csv", "rejected.csv", "analysis.log", report.name]
    if plots is not None:
        names.extend(plots.filenames)
    targets = [(folder / name).resolve() for name in names]
    if source.resolve() in targets or len(set(targets)) != len(targets):
        raise ValueError("Input and output files must have distinct paths.")
    folder.mkdir(parents=True, exist_ok=True)
    logger = logging.Logger("gnss")
    with TemporaryDirectory(dir=folder) as temp:
        staging = Path(temp)
        try:
            with (staging / "analysis.log").open("w", encoding="utf-8") as log:
                handler = logging.StreamHandler(log)
                handler.setFormatter(JsonFormatter())
                logger.addHandler(handler)
                try:
                    result = analyze(source, staging, settings, logger=logger,
                                     observe=plots.add if plots is not None else None)
                    if plots is not None:
                        plots.save(staging)
                    (staging / report.name).write_text(
                        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
                except (OSError, ValueError, ImportError) as error:
                    logger.error("fatal", extra={"details": {"error": str(error)}})
                    raise
        except (OSError, ValueError, ImportError):
            if (staging / "analysis.log").exists():
                (staging / "analysis.log").replace(folder / "analysis.log")
            raise
        for name in names:
            (staging / name).replace(folder / name)
    return result
