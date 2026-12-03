import csv
import json
from pathlib import Path
import subprocess
import sys
import pytest

from src.gnss_analyzer.analyzer import TrackAnalyzer
from src.gnss_analyzer.filters import apply_filters, max_accuracy, min_satellites
from src.gnss_analyzer.geometry import haversine_distance
from src.gnss_analyzer.loader import COLUMNS, InputDataError
from src.gnss_analyzer.models import GNSSPoint, GNSSTrack
from src.gnss_analyzer.pipeline import Settings, analyze, run_pipeline
from src.gnss_analyzer.visualizer import TrackPlots


@pytest.fixture
def row():
    return dict(zip(COLUMNS, ("001", "2026-10-03T12:00:00", "50", "18", "200", "12", "5", "8", "3D")))


def write_csv(path, rows, columns=COLUMNS):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def test_typed_track(row):
    p = GNSSPoint.from_row(row)
    q = GNSSPoint.from_row(dict(row, timestamp="2026-10-03T14:00:05+02:00", latitude=""))
    track = GNSSTrack([q, p])
    assert len(track) == 2 and track.valid_position_points() == [p]
    assert p.record_id == "001" and q.latitude is None
    assert (track.end_time - track.start_time).total_seconds() == 5
    assert p == GNSSPoint.from_row(row)


@pytest.mark.parametrize("key,value,reason", [
    ("latitude", "-91", "valid_coordinates"), ("longitude", "181", "valid_coordinates"),
    ("accuracy_m", "NaN", "accuracy_within_limit"), ("satellites", "7", "min_satellites"),
    ("speed_kmh", "-1", "speed_in_range"), ("timestamp", "yesterday", "invalid_timestamp")])
def test_bad_field(row, key, value, reason):
    assert reason in TrackAnalyzer().classify(GNSSPoint.from_row(dict(row, **{key: value})))


def test_predicate_composition(row):
    bad = dict(row, satellites="6", accuracy_m="8")
    good, rejected = apply_filters([row, bad], min_satellites, max_accuracy)
    assert good == [row] and rejected == [(bad, ["min_satellites", "max_accuracy"])]


def test_distance():
    assert haversine_distance(0, 0, 0, 0) == 0
    assert haversine_distance(0, 0, 0, 1) == pytest.approx(111195, abs=1)


def test_temporal_reference(row):
    analyzer = TrackAnalyzer(max_ground_speed=60)
    p = GNSSPoint.from_row(row)
    assert analyzer.classify(p) == []
    assert analyzer.classify(p) == ["duplicate_timestamp"]
    assert analyzer.classify(GNSSPoint.from_row(dict(row, timestamp="2026-10-03T11:59:59"))) == ["out_of_order_timestamp"]
    jump = dict(row, timestamp="2026-10-03T12:00:01", latitude="51")
    assert analyzer.classify(GNSSPoint.from_row(jump)) == ["implausible_ground_speed"]
    assert analyzer.classify(GNSSPoint.from_row(dict(jump, latitude="50.00001"))) == []


def test_reports_and_source_integrity(tmp_path, row):
    src = tmp_path / "input.csv"
    rows = [row, dict(row, record_id="002", latitude="", speed_kmh="40", accuracy_m="8"),
            dict(row, record_id="003", timestamp="2026-10-03T12:00:03", latitude="50.0001"),
            dict(row, record_id="004", timestamp="2026-10-03T12:01:00")]
    columns = tuple(reversed(COLUMNS))
    write_csv(src, rows, columns)
    original = src.read_bytes()
    target = tmp_path / "out" / "report.json"
    result = run_pipeline(src, target)
    assert json.loads(target.read_text()) == result and src.read_bytes() == original
    assert result["raw"]["maximum_recorded_speed_kmh"] == 40
    assert result["summary"]["moving_seconds"] == 3 and result["summary"]["long_gaps"] == 1
    assert result["summary"]["session_duration_seconds"] == 60
    assert result["summary"]["distance_km"] == pytest.approx(0.0111195, abs=0.00001)
    with (target.parent / "rejected.csv").open() as f:
        reader = csv.DictReader(f)
        assert tuple(reader.fieldnames) == (*columns, "rejection_reasons")
        assert next(reader)["record_id"] == "002"
    assert '"record_id": "002"' in (target.parent / "analysis.log").read_text()


def test_empty(tmp_path):
    src = tmp_path / "empty.csv"
    write_csv(src, [])
    r = run_pipeline(src, tmp_path / "out")
    assert r["summary"]["accepted_records"] == 0 and r["raw"]["mean_recorded_speed_kmh"] is None


def test_bad_header(tmp_path):
    src = tmp_path / "bad.csv"
    src.write_text("timestamp,latitude\n")
    with pytest.raises(InputDataError, match="column"):
        run_pipeline(src, tmp_path / "out")
    assert '"level": "ERROR"' in (tmp_path / "out/analysis.log").read_text()


def test_missing_file_cli(tmp_path):
    proc = subprocess.run([sys.executable, "main.py", str(tmp_path / "missing.csv"), "--output",
                           str(tmp_path / "out")], capture_output=True, text=True)
    assert proc.returncode != 0 and "Error:" in proc.stderr and "Traceback" not in proc.stderr


def test_plots(tmp_path, row):
    src = tmp_path / "track.csv"
    write_csv(src, [row, dict(row, latitude="", speed_kmh="80")])
    plots = TrackPlots()
    run_pipeline(src, tmp_path / "out", plots=plots)
    assert len(plots.rejected_speeds) == 1
    for name in plots.filenames:
        assert (tmp_path / "out" / name).read_bytes().startswith(b"\x89PNG")


def test_decorator_and_settings():
    assert analyze.__name__ == "analyze"
    with pytest.raises(ValueError):
        Settings(max_speed=float("nan"))


def test_output_collision_preserves_input(tmp_path, row):
    src = tmp_path / "accepted.csv"
    write_csv(src, [row])
    original = src.read_bytes()
    with pytest.raises(ValueError, match="distinct"):
        run_pipeline(src, tmp_path)
    assert src.read_bytes() == original


def test_explorer_console_report(tmp_path, row, capsys):
    from src.gnss_analyzer.presentation import display_report

    src = tmp_path / "input.csv"
    write_csv(src, [dict(row, fix_type="3D", latitude="", speed_kmh="40"),
                    dict(row, fix_type="RTK_FIX"), dict(row, fix_type="RTK_FIX", speed_kmh="")])
    result = run_pipeline(src, tmp_path / "out")
    display_report(result, text=True)
    output = capsys.readouterr().out
    assert "Valid recorded speeds: 2" in output and "Mean recorded speed: 26.00 km/h" in output
    assert output.index("RTK_FIX") < output.index("3D")
    assert "valid_coordinates: 1" in output and "speed_in_range: 1" in output

    display_report(result)
    assert json.loads(capsys.readouterr().out) == result
