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
FIELDS = ("fixtureId", "homeWin", "draw", "awayWin", "homeGoals", "awayGoals", "confidence", "model")

app = FastAPI(title="Scoreline predictions", version="1.0.0")


def load() -> dict:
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
