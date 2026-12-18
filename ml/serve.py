"""FastAPI service matching the app's PREDICTIONS_API_URL contract.

GET /predictions?fixtures=1,2,3 -> [{fixtureId, homeWin, draw, awayWin,
homeGoals, awayGoals, confidence, model}]

Reads predictions/upcoming.json, which predict.py regenerates.

Run:  cd ml && .venv/bin/uvicorn serve:app --port 8000
"""
from __future__ import annotations

import json
import pathlib

from fastapi import FastAPI

ROOT = pathlib.Path(__file__).parent
FILE = ROOT / "predictions" / "upcoming.json"
FIELDS = ("fixtureId", "homeWin", "draw", "awayWin", "homeGoals", "awayGoals", "confidence", "model", "squadHome", "squadAway")

app = FastAPI(title="Scoreline predictions", version="1.0.0")


def load() -> dict:
    """Postgres first; the JSON file keeps serving working without it."""
    try:
        from db import pg

        with pg() as conn, conn.cursor() as cur:
            cur.execute("SELECT fixture_id, home_win, draw, away_win, home_goals, away_goals, confidence, model, squad_home, squad_away FROM predictions ORDER BY kickoff")
            rows = [
                {"fixtureId": r[0], "homeWin": r[1], "draw": r[2], "awayWin": r[3], "homeGoals": r[4], "awayGoals": r[5], "confidence": r[6], "model": r[7], "squadHome": r[8], "squadAway": r[9]}
                for r in cur.fetchall()
            ]
        return {"fixtures": rows, "generatedAt": "postgres"}
    except Exception:  # noqa: BLE001 - file fallback is intentional
        return json.loads(FILE.read_text()) if FILE.exists() else {"fixtures": []}


@app.get("/health")
def health() -> dict:
    data = load()
    return {"ok": True, "fixtures": len(data.get("fixtures", [])), "generatedAt": data.get("generatedAt")}


@app.get("/predictions")
def predictions(fixtures: str = "") -> list[dict]:
    ids = {int(part) for part in fixtures.split(",") if part.strip().isdigit()}
    rows = load().get("fixtures", [])
    if ids:
        rows = [row for row in rows if row["fixtureId"] in ids]
    return [{key: row[key] for key in FIELDS} for row in rows]
