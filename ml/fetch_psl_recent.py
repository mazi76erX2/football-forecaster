"""Extend PSL results past 2020 from RSSSF season pages.

RSSSF pages (https://www.rsssf.org/tablesz/zaf<end-year>.html) list every match
as `Home  2-1 Away`, grouped by round with `[Sep 14]` date markers. We keep the
date marker's date for each following match, skip annulled games, and write the
same schema as ml/data/psl.csv.
"""
from __future__ import annotations

import pathlib
import re
import urllib.request

import pandas as pd

ROOT = pathlib.Path(__file__).parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)

URL = "https://www.rsssf.org/tablesz/zaf{year}.html"
MONTHS = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}
FIRST_END_YEAR = 2021  # 2020/21 season
LAST_END_YEAR = 2027   # 2026/27 if published


def parse(html: str, end_year: int) -> list[dict]:
    text = re.sub(r"<(br|/tr|/p)[^>]*>", "\n", html, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    rows: list[dict] = []
    date: pd.Timestamp | None = None
    in_results = False
    last_round = 0
    for line in text.splitlines():
        m_round = re.match(r"^\s*Round (\d+)", line)
        if m_round:
            number = int(m_round.group(1))
            # A new competition restarts at Round 1; keep only the Premiership block.
            if in_results and number <= last_round:
                break
            in_results, last_round = True, number
            continue
        if in_results and re.match(r"^\s*(Cup Tournaments|National First Division|First Division|Premiership Final Table)\s*$", line, re.I):
            break
        # Tables can sit between rounds; their rows are not matches, but keep going.
        if re.match(r"^\s*\d+\.", line):
            continue
        m = re.match(r"^\s*\[([A-Z][a-z]{2}) (\d{1,2})\]\s*$", line)
        if m and in_results:
            month, day = MONTHS.get(m.group(1)), int(m.group(2))
            if month:
                year = end_year - 1 if month >= 7 else end_year
                date = pd.Timestamp(year=year, month=month, day=day)
            continue
        if not in_results or date is None:
            continue
        m = re.match(r"^\s*(.+?)\s{2,}(\d+)-(\d+)\s+(.+?)\s*(\[annulled\])?\s*$", line)
        if not m or m.group(5):
            continue
        home = m.group(1).strip()
        away = re.split(r"\s{2,}|\[", m.group(4))[0].strip()
        if not home or not away:
            continue
        rows.append(
            {
                "date": date,
                "league": "PSL",
                "season": f"{end_year - 1}-{str(end_year)[2:]}",
                "home": home,
                "away": away,
                "home_goals": int(m.group(2)),
                "away_goals": int(m.group(3)),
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
    return rows


def main() -> None:
    frames = []
    for end_year in range(FIRST_END_YEAR, LAST_END_YEAR + 1):
        try:
            html = urllib.request.urlopen(URL.format(year=end_year), timeout=30).read().decode("latin-1")
        except Exception as exc:  # noqa: BLE001 - future seasons may not exist
            print("skip", end_year, exc)
            continue
        rows = parse(html, end_year)
        print(end_year, len(rows), "matches")
        frames.append(pd.DataFrame(rows))
    df = pd.concat(frames, ignore_index=True)
    df = df.dropna(subset=["date", "home_goals", "away_goals"]).drop_duplicates(subset=["date", "home", "away"])
    # Cup / playoff games share the page: a Premiership team plays 20+ matches a
    # season, so keep only teams with at least 10 appearances in that season.
    kept = []
    for _, group in df.groupby("season"):
        counts = pd.concat([group["home"], group["away"]]).value_counts()
        teams = set(counts[counts >= 10].index)
        kept.append(group[group["home"].isin(teams) & group["away"].isin(teams)])
    df = pd.concat(kept, ignore_index=True)
    df.to_csv(DATA / "psl_recent.csv", index=False)
    print(f"PSL recent: {len(df)} matches, {df['date'].min().date()} -> {df['date'].max().date()}, {df['home'].nunique()} teams")


if __name__ == "__main__":
    main()
