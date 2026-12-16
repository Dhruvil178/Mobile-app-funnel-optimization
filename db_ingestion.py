"""Load raw_app_events.csv into a local SQLite database (staging table).

Run from the repository folder:  python db_ingestion.py
Re-running is safe: the staging table is replaced, not appended to.
"""
import sqlite3
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
CSV_PATH = HERE / "raw_app_events.csv"
DB_PATH = HERE / "app_analytics.db"

df = pd.read_csv(CSV_PATH, dtype=str)  # keep every column as text so mixed timestamp formats survive untouched

with sqlite3.connect(DB_PATH) as conn:
    df.to_sql("staging_app_events", conn, if_exists="replace", index=False)
    n = conn.execute("SELECT COUNT(*) FROM staging_app_events").fetchone()[0]

print(f"Loaded {n:,} rows into staging_app_events ({DB_PATH.name})")
