"""Download EPL (results + odds) and PSL (results) into ml/data/.

EPL: football-data.co.uk, one CSV per season.
PSL: engsoccerdata's safrica.csv (2002-2017). Recent PSL seasons can be added
later from FBref with the Chrome collector pattern used in research/.
"""
from __future__ import annotations

import io
import pathlib
import urllib.request

import pandas as pd

ROOT = pathlib.Path(__file__).parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)

EPL_URL = "https://www.football-data.co.uk/mmz4281/{season}/E0.csv"
PSL_URL = "https://raw.githubusercontent.com/jalapic/engsoccerdata/master/data-raw/safrica.csv"


def season_code(start_year: int) -> str:
    return f"{str(start_year)[2:]}{str(start_year + 1)[2:]}"


def fetch_epl(first_year: int = 2000, last_year: int = 2026) -> pd.DataFrame:
    frames = []
    for year in range(first_year, last_year + 1):
        url = EPL_URL.format(season=season_code(year))
        try:
            raw = urllib.request.urlopen(url, timeout=30).read()
        except Exception as exc:  # noqa: BLE001 - a missing future season is fine
            print("EPL skip", year, exc)
            continue
        # Older seasons have ragged rows and latin-1 team names.
        df = pd.read_csv(io.BytesIO(raw), encoding="latin-1", on_bad_lines="skip")
        df["season"] = f"{year}-{str(year + 1)[2:]}"
        frames.append(df)
        print(f"EPL {year}: {len(df)} matches")
    epl = pd.concat(frames, ignore_index=True)
    out = pd.DataFrame(
        {
            "date": pd.to_datetime(epl["Date"], dayfirst=True, errors="coerce"),
            "league": "EPL",
            "season": epl["season"],
            "home": epl["HomeTeam"],
            "away": epl["AwayTeam"],
            "home_goals": epl["FTHG"],
            "away_goals": epl["FTAG"],
            "home_shots": epl.get("HS"),
            "away_shots": epl.get("AS"),
            "home_sot": epl.get("HST"),
            "away_sot": epl.get("AST"),
            "psh": epl.get("PSH"),
            "psd": epl.get("PSD"),
            "psa": epl.get("PSA"),
            "b365h": epl.get("B365H"),
            "b365d": epl.get("B365D"),
            "b365a": epl.get("B365A"),
        }
    )
    return out.dropna(subset=["date", "home_goals", "away_goals"]).reset_index(drop=True)


def fetch_psl() -> pd.DataFrame:
    raw = pd.read_csv(PSL_URL)
    out = pd.DataFrame(
        {
            "date": pd.to_datetime(raw["Date"], errors="coerce"),
            "league": "PSL",
            "season": raw["Season"].astype(str),
            "home": raw["home"],
            "away": raw["visitor"],
            "home_goals": raw["hgoal"],
            "away_goals": raw["vgoal"],
            "home_shots": pd.NA,
            "away_shots": pd.NA,
            "home_sot": pd.NA,
            "away_sot": pd.NA,
            "psh": pd.NA,
            "psd": pd.NA,
            "psa": pd.NA,
            "b365h": pd.NA,
            "b365d": pd.NA,
            "b365a": pd.NA,
        }
    )
    return out.dropna(subset=["date", "home_goals", "away_goals"]).reset_index(drop=True)


def main() -> None:
    epl = fetch_epl()
    psl = fetch_psl()
    epl.to_csv(DATA / "epl.csv", index=False)
    psl.to_csv(DATA / "psl.csv", index=False)
    for name, df in (("EPL", epl), ("PSL", psl)):
        print(f"{name}: {len(df)} matches, {df['date'].min().date()} -> {df['date'].max().date()}, {df['home'].nunique()} teams")


if __name__ == "__main__":
    main()
