"""As-of-kickoff features for EPL and PSL matches.

Everything is computed from matches that happened before the current one:
Elo, rolling form, rest days, shots on target form, and (when available)
market-implied probabilities. The same builder can produce a feature row for
an upcoming fixture after processing all history.
"""
from __future__ import annotations

import pathlib
from collections import deque
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from names import match_team

ROLL = 5
HOME_ADVANTAGE = 60.0
ELO_K = 20.0

FEATURES = [
    "elo_home",
    "elo_away",
    "elo_diff",
    "form5_points_home",
    "form5_points_away",
    "form5_points_diff",
    "form5_gf_home",
    "form5_gf_away",
    "form5_ga_home",
    "form5_ga_away",
    "form5_gd_diff",
    "form5_sot_diff_home",
    "form5_sot_diff_away",
    "rest_home",
    "rest_away",
    "rest_diff",
    "played_home",
    "played_away",
    "market_home",
    "market_draw",
    "market_away",
    "market_overround",
    "league_epl",
    "fifa_overall_home",
    "fifa_overall_away",
    "fifa_overall_diff",
    "fifa_potential_diff",
    "fifa_value_diff",
    "fifa_age_diff",
]


def fifa_edition(date: pd.Timestamp) -> int:
    """FIFA 15 covers 2014/15; later seasons reuse the newest edition (still pre-match)."""
    year = date.year if date.month >= 7 else date.year - 1
    return int(np.clip(year - 2000 + 1, 15, 22))


@dataclass
class TeamState:
    elo: float = 1500.0
    results: deque = field(default_factory=lambda: deque(maxlen=ROLL))
    last_date: pd.Timestamp | None = None
    played: int = 0


class FeatureBuilder:
    def __init__(self) -> None:
        self.states: dict[tuple[str, str], TeamState] = {}
        path = pathlib.Path(__file__).parent / "data" / "fifa_squads.csv"
        self.fifa = pd.read_csv(path) if path.exists() else pd.DataFrame()
        self._fifa_clubs: dict[int, list[str]] = {}
        if len(self.fifa):
            self._fifa_clubs = {int(e): sorted(g["club"].unique()) for e, g in self.fifa.groupby("edition")}
        self._fifa_cache: dict[tuple[str, int], dict] = {}

    def _fifa(self, team: str, edition: int) -> dict:
        key = (team, edition)
        if key in self._fifa_cache:
            return self._fifa_cache[key]
        clubs = self._fifa_clubs.get(edition, [])
        club = match_team(team, clubs) if clubs else team
        rows = self.fifa[(self.fifa["edition"] == edition) & (self.fifa["club"] == club)] if len(self.fifa) else self.fifa
        value = rows.iloc[0].to_dict() if len(rows) else {}
        self._fifa_cache[key] = value
        return value

    def _state(self, league: str, team: str) -> TeamState:
        return self.states.setdefault((league, team), TeamState())

    @staticmethod
    def _form(results: deque) -> dict[str, float]:
        if not results:
            nan = float("nan")
            return {"points": nan, "gf": nan, "ga": nan, "sot_diff": nan}
        rows = list(results)
        return {
            "points": float(np.mean([r[0] for r in rows])),
            "gf": float(np.mean([r[1] for r in rows])),
            "ga": float(np.mean([r[2] for r in rows])),
            "sot_diff": float(np.mean([r[3] for r in rows])),
        }

    @staticmethod
    def _rest(state: TeamState, date: pd.Timestamp) -> float:
        if state.last_date is None:
            return float("nan")
        return float(np.clip((date - state.last_date).days, 0, 30))

    @staticmethod
    def _market(row: pd.Series) -> tuple[float, float, float, float]:
        h, d, a = row.get("psh"), row.get("psd"), row.get("psa")
        if pd.isna(h) or pd.isna(d) or pd.isna(a):
            h, d, a = row.get("b365h"), row.get("b365d"), row.get("b365a")
        if pd.isna(h) or pd.isna(d) or pd.isna(a):
            return (float("nan"),) * 4
        inv = 1.0 / float(h) + 1.0 / float(d) + 1.0 / float(a)
        return (1.0 / float(h) / inv, 1.0 / float(d) / inv, 1.0 / float(a) / inv, inv - 1.0)

    def features_for(self, league: str, home: str, away: str, date: pd.Timestamp, market: tuple[float, float, float, float] = (float("nan"),) * 4) -> dict[str, float]:
        hs = self._state(league, home)
        as_ = self._state(league, away)
        hf = self._form(hs.results)
        af = self._form(as_.results)
        hr = self._rest(hs, date)
        ar = self._rest(as_, date)
        edition = fifa_edition(date)
        fh, fa = self._fifa(home, edition), self._fifa(away, edition)
        fval = lambda key, data: float(data[key]) if key in data and pd.notna(data[key]) else float("nan")
        fo_h, fo_a = fval("overall_mean", fh), fval("overall_mean", fa)
        return {
            "elo_home": hs.elo,
            "elo_away": as_.elo,
            "elo_diff": hs.elo - as_.elo,
            "form5_points_home": hf["points"],
            "form5_points_away": af["points"],
            "form5_points_diff": hf["points"] - af["points"],
            "form5_gf_home": hf["gf"],
            "form5_gf_away": af["gf"],
            "form5_ga_home": hf["ga"],
            "form5_ga_away": af["ga"],
            "form5_gd_diff": (hf["gf"] - hf["ga"]) - (af["gf"] - af["ga"]),
            "form5_sot_diff_home": hf["sot_diff"],
            "form5_sot_diff_away": af["sot_diff"],
            "rest_home": hr,
            "rest_away": ar,
            "rest_diff": hr - ar,
            "played_home": float(hs.played),
            "played_away": float(as_.played),
            "market_home": market[0],
            "market_draw": market[1],
            "market_away": market[2],
            "market_overround": market[3],
            "league_epl": 1.0 if league == "EPL" else 0.0,
            "fifa_overall_home": fo_h,
            "fifa_overall_away": fo_a,
            "fifa_overall_diff": fo_h - fo_a,
            "fifa_potential_diff": fval("potential_mean", fh) - fval("potential_mean", fa),
            "fifa_value_diff": fval("value_log", fh) - fval("value_log", fa),
            "fifa_age_diff": fval("age_mean", fh) - fval("age_mean", fa),
        }

    def update(self, league: str, home: str, away: str, date: pd.Timestamp, home_goals: int, away_goals: int, home_sot: float = float("nan"), away_sot: float = float("nan")) -> None:
        hs = self._state(league, home)
        as_ = self._state(league, away)
        expected_h = 1.0 / (1.0 + 10 ** ((as_.elo - hs.elo - HOME_ADVANTAGE) / 400.0))
        score_h = 1.0 if home_goals > away_goals else 0.5 if home_goals == away_goals else 0.0
        margin = 1.0 if home_goals == away_goals else float(np.sqrt(abs(home_goals - away_goals)))
        delta = ELO_K * margin * (score_h - expected_h)
        hs.elo += delta
        as_.elo -= delta

        hp = 3 if home_goals > away_goals else 1 if home_goals == away_goals else 0
        ap = 3 if away_goals > home_goals else 1 if home_goals == away_goals else 0
        hs.results.append((hp, home_goals, away_goals, (home_sot - away_sot) if pd.notna(home_sot) and pd.notna(away_sot) else float("nan")))
        as_.results.append((ap, away_goals, home_goals, (away_sot - home_sot) if pd.notna(home_sot) and pd.notna(away_sot) else float("nan")))
        hs.last_date = as_.last_date = date
        hs.played += 1
        as_.played += 1

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.sort_values(["league", "date"]).reset_index(drop=True)
        rows = []
        for _, row in df.iterrows():
            date = pd.Timestamp(row["date"])
            features = self.features_for(row["league"], row["home"], row["away"], date, self._market(row))
            features.update(
                {
                    "date": date,
                    "league": row["league"],
                    "season": row["season"],
                    "home": row["home"],
                    "away": row["away"],
                    "home_goals": int(row["home_goals"]),
                    "away_goals": int(row["away_goals"]),
                    "result": 0 if row["home_goals"] > row["away_goals"] else 1 if row["home_goals"] == row["away_goals"] else 2,
                }
            )
            rows.append(features)
            self.update(
                row["league"],
                row["home"],
                row["away"],
                date,
                int(row["home_goals"]),
                int(row["away_goals"]),
                float(row["home_sot"]) if pd.notna(row["home_sot"]) else float("nan"),
                float(row["away_sot"]) if pd.notna(row["away_sot"]) else float("nan"),
            )
        return pd.DataFrame(rows)
