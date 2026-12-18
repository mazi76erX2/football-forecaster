"""Create the ML warehouse in Postgres and load all match data.

Run:  ml/.venv/bin/python ml/setup_db.py
"""
from __future__ import annotations

import pathlib

import pandas as pd

from db import execute, pg, query_df, write_df

ROOT = pathlib.Path(__file__).parent
DATA = ROOT / "data"

MATCH_COLUMNS = [
    "league", "season", "date", "home", "away", "home_goals", "away_goals",
    "home_shots", "away_shots", "home_sot", "away_sot",
    "psh", "psd", "psa", "b365h", "b365d", "b365a",
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS matches (
  match_id bigserial PRIMARY KEY,
  league text NOT NULL,
  season text,
  date timestamptz NOT NULL,
  home text NOT NULL,
  away text NOT NULL,
  home_goals int NOT NULL,
  away_goals int NOT NULL,
  home_shots real,
  away_shots real,
  home_sot real,
  away_sot real,
  psh real, psd real, psa real,
  b365h real, b365d real, b365a real,
  UNIQUE (league, date, home, away)
);
CREATE INDEX IF NOT EXISTS matches_date_idx ON matches (date);
CREATE INDEX IF NOT EXISTS matches_league_idx ON matches (league);

CREATE TABLE IF NOT EXISTS model_runs (
  run_id bigserial PRIMARY KEY,
  trained_at timestamptz NOT NULL DEFAULT now(),
  model text NOT NULL,
  metrics jsonb NOT NULL
);

CREATE TABLE IF NOT EXISTS sentiment (
  date date NOT NULL,
  league text NOT NULL,
  team text NOT NULL,
  tone real NOT NULL,
  articles int NOT NULL,
  sample text,
  updated_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (date, league, team)
);

CREATE TABLE IF NOT EXISTS predictions (
  fixture_id bigint PRIMARY KEY,
  league text,
  kickoff timestamptz,
  home text,
  away text,
  home_win real NOT NULL,
  draw real NOT NULL,
  away_win real NOT NULL,
  home_goals int,
  away_goals int,
  confidence real,
  model text,
  generated_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE predictions ADD COLUMN IF NOT EXISTS squad_home real;
ALTER TABLE predictions ADD COLUMN IF NOT EXISTS squad_away real;
"""


def main() -> None:
    with pg() as conn, conn.cursor() as cur:
        cur.execute(SCHEMA)

    frames = [pd.read_csv(DATA / name) for name in ("epl.csv", "psl.csv", "psl_recent.csv")]
    df = pd.concat(frames, ignore_index=True)
    df["date"] = pd.to_datetime(df["date"])
    df = df.drop_duplicates(subset=["league", "date", "home", "away"])
    for col in ("home_goals", "away_goals"):
        df[col] = df[col].astype(int)

    execute("TRUNCATE matches RESTART IDENTITY")
    n = write_df(df, "matches", MATCH_COLUMNS)
    print(f"loaded {n} matches")

    print(query_df("SELECT league, count(*) AS matches, min(date) AS first, max(date) AS last FROM pg.matches GROUP BY league ORDER BY league").to_string(index=False))


if __name__ == "__main__":
    main()
