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
