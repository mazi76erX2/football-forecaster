"""Attach current EA FC 27 squad ratings to already-stored predictions.

Useful when the fixture provider is rate-limited: the predictions are already in
Postgres, and the squad ratings come from the local FC27 dataset.

Run:  ml/.venv/bin/python ml/enrich_predictions.py
"""
from __future__ import annotations

import json
import pathlib

from db import execute, query_df
from names import match_team

ROOT = pathlib.Path(__file__).parent
PREDICTIONS = ROOT / "predictions"


def main() -> None:
    squad_df = query_df("SELECT club, overall_mean FROM pg.squad_ratings")
    squad = {str(c): float(v) for c, v in zip(squad_df["club"], squad_df["overall_mean"])}
    clubs = list(squad)

    rows = query_df(
        "SELECT fixture_id, league, kickoff, home, away, home_win, draw, away_win, home_goals, away_goals, confidence, model FROM pg.predictions ORDER BY kickoff"
    )
    fixtures = []
    for row in rows.itertuples():
        # FC27 has no PSL clubs; only rate EPL fixtures to avoid fuzzy false matches.
        squad_home = squad.get(match_team(row.home, clubs)) if row.league == "EPL" else None
        squad_away = squad.get(match_team(row.away, clubs)) if row.league == "EPL" else None
        execute("UPDATE predictions SET squad_home = %s, squad_away = %s WHERE fixture_id = %s", (squad_home, squad_away, row.fixture_id))
        fixtures.append(
            {
                "fixtureId": int(row.fixture_id),
                "kickoff": row.kickoff.isoformat(),
                "league": row.league,
                "home": row.home,
                "away": row.away,
                "homeWin": row.home_win,
                "draw": row.draw,
                "awayWin": row.away_win,
                "homeGoals": row.home_goals,
                "awayGoals": row.away_goals,
                "confidence": row.confidence,
                "model": row.model,
                "squadHome": squad_home,
                "squadAway": squad_away,
            }
        )
    PREDICTIONS.mkdir(exist_ok=True)
    (PREDICTIONS / "upcoming.json").write_text(json.dumps({"generatedAt": None, "fixtures": fixtures}, indent=2) + "\n")
    print(f"enriched {len(fixtures)} stored predictions")
    for f in fixtures:
        print(f"{f['home']} v {f['away']}: squad {f['squadHome']} vs {f['squadAway']}")


if __name__ == "__main__":
    main()
