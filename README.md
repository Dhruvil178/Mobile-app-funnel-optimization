# Mobile App Gamification Funnel Optimization

A practice project in Python and SQL: build a cleaning pipeline for messy app-event data, measure where users drop out of a task-and-reward funnel, and follow individual sessions with SQL window functions.

**The data is simulated.** `data_generator.py` creates about 52,000 events for 2,493 users and deliberately plants five problems: typos in event names, duplicate taps, mixed timestamp formats, missing session IDs, and a server error that hits Android users at the reward-claiming step. Because I know what was planted, the project tests whether the pipeline recovers it. It does not discover anything about a real app.

## Files

| File | What it does |
|---|---|
| `data_generator.py` | Generates the messy event log (`raw_app_events.csv`). Not seeded, so a re-run gives different numbers. |
| `db_ingestion.py` | Loads the CSV into the `staging_app_events` table in `app_analytics.db`. Safe to re-run. |
| `pipeline_analysis.ipynb` | Cleaning view and the user-level funnel by device (conditional aggregation). |
| `journey_analysis_window_functions.ipynb` | Session rebuilding, error analysis and recovery with window functions. |

The committed `raw_app_events.csv` and `app_analytics.db` are the reference data for every number below.

## Pipeline

1. Generate raw events and load them untouched into a staging table.
2. Clean them in a SQL view, leaving the raw table as it was:
   - `DISTINCT` removes 619 duplicate rows (52,002 down to 51,383).
   - A `CASE` expression maps typo'd names (`ap_open`, `view_tasklist`, `clck_reward`) to the correct event.
   - A `CASE` expression converts the 4,007 Unix-epoch timestamps to the same text format as the rest.
3. Count distinct users at each funnel step, by device.
4. Rebuild sessions and follow individual journeys with window functions.

## Results

**Funnel (distinct users, by device)**

| Device | Opened app | Completed a task | Claimed points | Completed but never claimed |
|---|---|---|---|---|
| Android | 1,519 | 1,435 | 1,093 | 23.8% |
| iOS | 976 | 930 | 835 | 10.2% |

**Window-function analysis** (`journey_analysis_window_functions.ipynb`)

- All 970 `server_error_500` events are on Android, and 969 come right after `complete_task`, the step where points are claimed.
- 22.3% of Android sessions with a completed task ended in an error (iOS: none).
- 45.4% of errors were followed by a later successful claim from the same user, so some users retry and get through.

Window functions used: `LAG`, `SUM() OVER` with a running frame, `ROW_NUMBER`, and `MAX() OVER` with a forward-looking frame.

## Data problems I found along the way

- **Timezone bug in my first cleaning view.** The epoch timestamps are converted to UTC, but the text timestamps are in local time (UTC+5:30), so about 8% of events were 5.5 hours off. The first notebook's funnel counts are unaffected because they count distinct users, but any time-ordered analysis would be wrong. The second notebook uses the corrected view `clean_app_events_v2`.
- **Missing session IDs.** 1,552 events (3%) have no `session_id`. The second notebook rebuilds sessions from timestamps with a 30-minute gap rule and checks the result against the real IDs: no real session is split, and about 3% of rebuilt sessions merge two or three real ones.
- **The CSV had been re-saved in Excel**, which changed its date format and dropped seconds. I regenerated it from the database so it matches exactly.

## Limitations

- Simulated data with a planted error, as described above.
- The 30-minute session rule is an assumption.
- "Recovered" means a later claim exists. It does not show the error caused or fixed anything.
- The 8% timestamp offset is inferred from the data and assumes the data was generated in UTC+5:30.

## How to run

```
pip install pandas jupyter
python db_ingestion.py
jupyter notebook
```

Run `pipeline_analysis.ipynb` first, then `journey_analysis_window_functions.ipynb`. Requires SQLite 3.25 or newer for window functions. Don't run `data_generator.py` unless you want a new dataset: it overwrites the CSV and the numbers will change.
