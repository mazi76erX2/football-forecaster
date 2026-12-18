"""Aggregate FIFA 15-22 player ratings into club-season squad strength.

Source: wimmerth/fifa-data-visualization (public GitHub CSV, SoFIFA data).
Each edition maps to a season: FIFA 15 -> 2014/15 ... FIFA 22 -> 2021/22. Later
seasons reuse the newest edition, which is still pre-match information.
"""
from __future__ import annotations

import pathlib
import urllib.request

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)
URL = "https://raw.githubusercontent.com/wimmerth/fifa-data-visualization/main/fifa_players_15_22_clean.csv"
COLUMNS = ["year", "club_name", "overall", "potential", "value_eur", "age", "player_positions"]


def main() -> None:
    raw = DATA / "fifa_players.csv"
    if not raw.exists():
        print("downloading FIFA player data (85 MB)...")
        urllib.request.urlretrieve(URL, raw)
    df = pd.read_csv(raw, usecols=COLUMNS).dropna(subset=["club_name", "overall"])
    df["edition"] = df["year"].astype(int) - 2000

    rows = []
    for (edition, club), group in df.groupby(["edition", "club_name"]):
        top = group.nlargest(11, "overall")
        rows.append(
            {
                "edition": int(edition),
                "club": club,
                "squad_size": len(group),
                "overall_mean": float(top["overall"].mean()),
                "overall_max": float(top["overall"].max()),
                "potential_mean": float(top["potential"].mean()),
                "value_log": float(np.log1p(top["value_eur"].fillna(0).sum())),
                "age_mean": float(top["age"].mean()),
            }
        )
    out = pd.DataFrame(rows)
    out.to_csv(DATA / "fifa_squads.csv", index=False)
    print(f"FIFA squads: {len(out)} club-editions, editions {sorted(out.edition.unique())}, {out.club.nunique()} clubs")


if __name__ == "__main__":
    main()
