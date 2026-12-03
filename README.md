# GNSS Track Analyzer

Use Python 3.14. Run either command from the repository root.

```sh
python main.py data/rower_pomiar_surowy.csv
python main.py data/dron_pomiar_surowy.csv
```

The explorer reads all 3,000 cycling or 1,080 drone records. A blank,
malformed or out-of-range field is counted against that field. Speed statistics
use every finite, nonnegative recorded speed, even when coordinates are missing.
Unusually high but parseable speeds remain visible in the raw report.
Naive timestamps in these educational CSVs represent UTC.

Add `--format text` to print the explorer statistics, ranked fix types,
field problems and rejection counts in the terminal. The default console
format and the saved report file are JSON.

## Filtering

```sh
python main.py data/rower_pomiar_surowy.csv --min-satellites 8 --max-accuracy 5
```

The default limits are at least 8 satellites, at most 5 m reported error and
a recorded speed of 0–60 km/h. The optional `--max-ground-speed` (km/h)
checks displacement from the last accepted position using the UTC interval.
Rejected points never update that reference. Duplicate or backwards times
relative to the accepted reference are rejected. The output folder contains
accepted.csv and rejected.csv, with source identifiers and all failed rules.

### Strict and permissive filters

Run these commands on the original cycling CSV. Both use the same recorded
speed limit of 60 km/h, with the optional displacement check disabled.

```sh
python main.py data/rower_pomiar_surowy.csv --min-satellites 12 --max-accuracy 2 --output output/strict --format text
python main.py data/rower_pomiar_surowy.csv --min-satellites 4 --max-accuracy 20 --output output/permissive --format text
```

| Configuration | Minimum satellites | Maximum reported error | Accepted | Rejected |
|---|---:|---:|---:|---:|
| Strict | 12 | 2 m | 1,747 | 1,253 |
| Course defaults | 8 | 5 m | 2,964 | 36 |
| Permissive | 4 | 20 m | 2,972 | 28 |

Treating rejection as a flag for a bad measurement, the strict settings can
produce false positives by flagging usable fixes. The permissive settings
can produce false negatives by accepting unreliable fixes. The strict run
rejects 1,225 more rows than the permissive run. The CSV has no independent
per-row quality labels with which to count actual false positives or negatives.

## Object model

```mermaid
classDiagram
  GNSSTrack o-- GNSSPoint
  TrackAnalyzer o-- BaseFilter
  BaseFilter <|-- AccuracyFilter
  BaseFilter <|-- SatelliteFilter
```

A point records one observation. A track preserves source order and gives the
earliest and latest usable UTC times. The analyzer applies its filtering
components and updates the time reference only on acceptance.

## Analysis

```sh
python main.py data/rower_pomiar_surowy.csv --output output/cycling/report.json
python main.py data/dron_pomiar_surowy.csv --output output/drone/report.json
```

Each report includes the raw profile, filter settings, units, motion summary and
reason counts. The JSON-lines analysis.log records row numbers, source IDs,
reasons and elapsed processing time. The pipeline reads and classifies one row
at a time. Session duration spans the earliest to the latest usable timestamp.
An accepted interval contributes its Haversine distance. It contributes moving
time when its **starting** recorded speed exceeds 1 km/h. Gaps over 10 seconds
start a new segment and contribute neither distance nor moving time. Both
limits are configurable. Horizontal distance from noisy accepted positions
can differ from the cycling loop's 9.23 km reference.

## Reproduce the final results

In a fresh clone, run these commands from the repository root. On Windows,
use `py -3.14 -m venv .venv` and activate with `.venv\Scripts\activate`.

```sh
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py data/rower_pomiar_surowy.csv --max-ground-speed 60 --plots --output output/cycling/report.json
python main.py data/dron_pomiar_surowy.csv --max-ground-speed 60 --plots --output output/drone/report.json
python -m pytest -q
```

| Measurement | Bicycle loop | Drone survey |
|---|---:|---:|
| Input rows | 3,000 | 1,080 |
| Accepted / rejected | 2,959 / 41 | 1,052 / 28 |
| Horizontal distance | 9.494 km | 2.726 km |
| Session time / moving time | 2,999 / 2,705 s | 1,079 / 1,071 s |
| Maximum raw / accepted recorded speed | 143.97 / 17.35 km/h | 105.11 / 14.30 km/h |
| Accepted altitude range | 204.28–473.17 m | 133.83–365.55 m |

The two commands apply identical settings. Without the optional 60 km/h
ground-speed check, the cycling estimate rises to 17.224 km and the drone
estimate to 8.922 km. A point can pass the accuracy and satellite thresholds
while its position jumps implausibly far in one second. A faster UAV could
legitimately exceed 60 km/h, so both speed limits should reflect the mission.
Altitude is recorded separately. Vertical changes do not enter the horizontal
distance, and this analysis performs no altitude-spike filtering.

The route plot uses every usable raw position in source order. Crosses mark
rejected observations whose coordinates can be drawn. The speed plot includes
finite rejected speeds, and its caption counts rows lacking a usable time or
speed. The gap policy affects motion totals. Lines on plots connect observations
for visualization. The educational routes are synthetic.

![Bicycle speed and rejected observations](docs/images/cycling-speed.png)

![Drone survey with rejected positioning jumps](docs/images/drone-trajectory.png)

## Repository guide

| Path | Purpose |
|---|---|
| `data/` | Original course CSVs |
| `main.py` | CLI options, error handling and printed report |
| `src/gnss_analyzer/loader.py`, `parsing.py`, `models.py` | Stream source rows, interpret individual fields and construct typed points |
| `explorer.py`, `filters.py`, `geometry.py`, `analyzer.py` | Profile raw fields, classify observations and accumulate horizontal motion |
| `pipeline.py`, `outputs.py`, `diagnostics.py` | Coordinate analysis, CSV exports, JSON and logs |
| `visualizer.py` | Render trajectory and recorded-speed figures with matplotlib |
| `tests/` | Pytest suite with boundary conditions and end-to-end file checks |
| `output/` | Generated reports, decisions, diagnostics and optional plots, ignored by Git |

Earliest and latest timestamps use every parseable source time. Raw speed
statistics exclude missing, non-finite and negative speeds. Filters evaluate
each observation independently before the temporal check. Rejections may have
multiple reasons, so their counts can sum to more than the rejected row count.
Undefined statistics appear as JSON null. Distinct fix labels are counted as
they occur. The loader requires each of the nine named columns exactly once
and accepts different column orders. Empty physical lines are separators.
An invalid header or malformed CSV structure stops the run with an error.
Summary-only analysis keeps running aggregates; plotting retains the series
in memory.
