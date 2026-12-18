"""Aggregate current EA FC 27 base ratings into club squad strength.

Source: Kaggle mikedpad/ea-sports-fc27-player-ratings (downloaded with the
Kaggle CLI). FC27's database in these datasets has no South African PSL clubs,
so this covers the EPL only; PSL keeps its historical FIFA signal.

The rating is context for a prediction, not a model input: the model was not
trained with it.

Run:  ml/.venv/bin/python ml/fetch_fc_current.py
"""
from __future__ import annotations

import pathlib
import shutil
import subprocess

import pandas as pd

from db import replace_table

ROOT = pathlib.Path(__file__).parent
DATA = ROOT / "data"
RAW = DATA / "fc27" / "players.csv"
DATASET = "mikedpad/ea-sports-fc27-player-ratings"


def download() -> None:
    kaggle = shutil.which("kaggle") or str(pathlib.Path.home() / ".local" / "bin" / "kaggle")
    RAW.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([kaggle, "datasets", "download", "-d", DATASET, "-p", str(RAW.parent), "--unzip"], check=True)


def main() -> None:
    if not RAW.exists():
        download()
    df = pd.read_csv(RAW)
    df["birthdate"] = pd.to_datetime(df["birthdate"], errors="coerce")
    df["age"] = (pd.Timestamp.now() - df["birthdate"]).dt.days / 365.25

    rows = []
    for club, group in df.groupby("club"):
        top = group.nlargest(11, "overall_rating")
        rows.append(
            {
                "edition": "FC27",
                "club": club,
                "league": group["league"].mode().iloc[0] if len(group["league"].mode()) else None,
                "squad_size": len(group),
                "overall_mean": round(float(top["overall_rating"].mean()), 2),
                "overall_top5": round(float(group.nlargest(5, "overall_rating")["overall_rating"].mean()), 2),
                "overall_max": int(group["overall_rating"].max()),
                "age_mean": round(float(top["age"].mean()), 1),
            }
        )
    out = pd.DataFrame(rows).sort_values("overall_mean", ascending=False)
    out.to_csv(DATA / "fc27_squads.csv", index=False)
    try:
        print("stored", replace_table(out, "squad_ratings"), "club ratings in postgres")
    except Exception as exc:  # noqa: BLE001 - the CSV still works without postgres
        print("postgres not updated:", exc)
    print(out.head(6)[["club", "league", "overall_mean", "overall_top5"]].to_string(index=False))


if __name__ == "__main__":
    main()
