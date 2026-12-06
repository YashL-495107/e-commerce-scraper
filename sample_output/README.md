# Sample output

| Path | Real or simulated? | What it is |
|---|---|---|
| `products_sample.csv` | **Real** | First 20 rows of `data/latest.csv` from the scheduled GitHub Actions run on 2026-12-04 (UTC). |
| `quality_report_sample.json` / `.md` | **Real** | The quality report from that same run. |
| `simulated/` | **SIMULATED** | Demo replay: fake price and stock changes applied to a copy of the real snapshot, including one simulated FAIL day, to show what change tracking and a red run look like. See `simulated/README.md`. |

The live, always-current files are in `data/` and `reports/` (written only by GitHub Actions).
