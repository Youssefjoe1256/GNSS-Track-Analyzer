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
