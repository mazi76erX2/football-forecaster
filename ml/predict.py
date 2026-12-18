"""Predict upcoming EPL and PSL fixtures with the trained model.

Rebuilds team state from all history, pulls the next fixtures from API-Football,
maps provider team names to the historical names, and writes
predictions/upcoming.json for serve.py.

Run:  ml/.venv/bin/python ml/predict.py
"""
from __future__ import annotations

import json
import os
import pathlib
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

import joblib
import numpy as np
import pandas as pd

from db import execute, query_df
from features import FEATURES, FeatureBuilder
from names import match_team
from train import poisson_outcomes

ROOT = pathlib.Path(__file__).parent
DATA = ROOT / "data"
MODELS = ROOT / "models"
PREDICTIONS = ROOT / "predictions"
API = "https://v3.football.api-sports.io"
LEAGUES = {39: "EPL", 288: "PSL"}
NEXT_FIXTURES = 12


def api_key() -> str:
    key = os.environ.get("API_FOOTBALL_KEY")
    if key:
        return key
    env = ROOT.parent / ".env.local"
    if env.exists():
        for line in env.read_text().splitlines():
            if line.startswith("API_FOOTBALL_KEY="):
                return line.split("=", 1)[1].strip()
    raise SystemExit("API_FOOTBALL_KEY is not set (environment or .env.local).")


def api(path: str, params: dict) -> list:
    url = f"{API}{path}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(url, headers={"x-apisports-key": api_key()})
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    errors = payload.get("errors")
    if errors and (len(errors) if isinstance(errors, list) else any(errors.values())):
        print("provider errors:", errors)
    return payload.get("response") or []


def load_squad_ratings() -> dict[str, float]:
    """Current EA FC 27 club ratings, context only (never a model input)."""
    try:
        df = query_df("SELECT club, overall_mean FROM pg.squad_ratings")
    except Exception:  # noqa: BLE001 - optional context
        path = DATA / "fc27_squads.csv"
        if not path.exists():
            return {}
        df = pd.read_csv(path)
    return {str(c): float(v) for c, v in zip(df["club"], df["overall_mean"])}


def load_history() -> tuple[FeatureBuilder, pd.DataFrame]:
    frames = [pd.read_csv(DATA / n) for n in ("epl.csv", "psl.csv", "psl_recent.csv")]
    df = pd.concat(frames, ignore_index=True)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["league", "date"])
    builder = FeatureBuilder()
    for _, row in df.iterrows():
        builder.update(
            row["league"], row["home"], row["away"], pd.Timestamp(row["date"]),
            int(row["home_goals"]), int(row["away_goals"]),
            float(row["home_sot"]) if pd.notna(row["home_sot"]) else float("nan"),
            float(row["away_sot"]) if pd.notna(row["away_sot"]) else float("nan"),
        )
    return builder, df


def upcoming_fixtures(days: int = 2) -> list[dict]:
    """The free API plan blocks `next` and league+date needs a season, so pull by
    date and keep only EPL/PSL matches."""
    today = datetime.now(timezone.utc).date()
    seen: dict[int, dict] = {}
    for offset in range(days):
        date = (today + timedelta(days=offset)).isoformat()
        for item in api("/fixtures", {"date": date, "timezone": "UTC"}):
            if item["league"]["id"] in LEAGUES:
                seen[item["fixture"]["id"]] = item
    return list(seen.values())[: NEXT_FIXTURES * len(LEAGUES)]


UPSERT = """
INSERT INTO predictions (fixture_id, league, kickoff, home, away, home_win, draw, away_win, home_goals, away_goals, confidence, model, squad_home, squad_away, generated_at)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, now())
ON CONFLICT (fixture_id) DO UPDATE SET
  league = EXCLUDED.league, kickoff = EXCLUDED.kickoff, home = EXCLUDED.home, away = EXCLUDED.away,
  home_win = EXCLUDED.home_win, draw = EXCLUDED.draw, away_win = EXCLUDED.away_win,
  home_goals = EXCLUDED.home_goals, away_goals = EXCLUDED.away_goals,
  confidence = EXCLUDED.confidence, model = EXCLUDED.model,
  squad_home = EXCLUDED.squad_home, squad_away = EXCLUDED.squad_away, generated_at = now()
"""


def save_predictions(rows: list[dict]) -> None:
    try:
        for row in rows:
            execute(
                UPSERT,
                (
                    row["fixtureId"], row["league"], row["kickoff"], row["home"], row["away"],
                    row["homeWin"], row["draw"], row["awayWin"], row["homeGoals"], row["awayGoals"],
                    row["confidence"], row["model"], row["squadHome"], row["squadAway"],
                ),
            )
        print(f"upserted {len(rows)} predictions into postgres")
    except Exception as exc:  # noqa: BLE001 - the JSON file still works without postgres
        print("postgres not updated:", exc)


def main() -> None:
    PREDICTIONS.mkdir(exist_ok=True)
    model = joblib.load(MODELS / "model.joblib")
    builder, history = load_history()
    squad = load_squad_ratings()
    squad_clubs = list(squad)

    fixtures = upcoming_fixtures()
    rows = []
    for item in fixtures:
        league_id = item["league"]["id"]
        league = LEAGUES.get(league_id)
        if not league:
            continue
        candidates = sorted(set(history.loc[history["league"] == league, "home"]) | set(history.loc[history["league"] == league, "away"]))
        home = match_team(item["teams"]["home"]["name"], candidates)
        away = match_team(item["teams"]["away"]["name"], candidates)
        # FC27 has no PSL clubs; only rate EPL fixtures to avoid fuzzy false matches.
        squad_home = squad.get(match_team(home, squad_clubs)) if league == "EPL" else None
        squad_away = squad.get(match_team(away, squad_clubs)) if league == "EPL" else None
        kickoff = pd.Timestamp(item["fixture"]["date"]).tz_convert(None) if pd.Timestamp(item["fixture"]["date"]).tz else pd.Timestamp(item["fixture"]["date"])
        features = builder.features_for(league, home, away, kickoff)
        X = pd.DataFrame([features])[model["features"]]
        p_clf = model["classifier"].predict_proba(X)[0]
        home_rate = max(float(model["goal_home"].predict(X)[0]), 0.05)
        away_rate = max(float(model["goal_away"].predict(X)[0]), 0.05)
        p_poisson = poisson_outcomes(np.array([home_rate]), np.array([away_rate]))[0]
        p = (p_clf + p_poisson) / 2
        p = p / p.sum()
        rows.append(
            {
                "fixtureId": item["fixture"]["id"],
                "kickoff": item["fixture"]["date"],
                "league": league,
                "home": item["teams"]["home"]["name"],
                "away": item["teams"]["away"]["name"],
                "matchedHome": home,
                "matchedAway": away,
                "homeWin": round(float(p[0]), 4),
                "draw": round(float(p[1]), 4),
                "awayWin": round(float(p[2]), 4),
                "homeGoals": int(round(home_rate)),
                "awayGoals": int(round(away_rate)),
                "confidence": round(float(p.max()), 4),
                "model": "scoreline-blend-v1",
                "squadHome": squad_home,
                "squadAway": squad_away,
            }
        )

    if not rows:
        print("no upcoming fixtures (provider limit or none scheduled); keeping the previous predictions")
        return

    rows.sort(key=lambda r: r["kickoff"])
    payload = {"generatedAt": datetime.now(timezone.utc).isoformat(), "fixtures": rows}
    (PREDICTIONS / "upcoming.json").write_text(json.dumps(payload, indent=2) + "\n")
    save_predictions(rows)
    print(f"wrote {len(rows)} predictions to {PREDICTIONS / 'upcoming.json'}")
    for row in rows[:10]:
        print(f"{row['league']} {row['home']} v {row['away']}: {row['homeWin']:.2f}/{row['draw']:.2f}/{row['awayWin']:.2f} ({row['homeGoals']}-{row['awayGoals']})")


if __name__ == "__main__":
    main()
