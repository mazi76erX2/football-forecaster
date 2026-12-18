"""Score current football headlines per team and store them in Postgres.

This is the live half of the sentiment idea. Free RSS feeds only carry the
present, so this cannot become a historical training feature; it fills the
`sentiment` table for matchday context until a historical news corpus
(GDELT, NewsAPI, a Guardian archive key...) is available.

Run:  ml/.venv/bin/python ml/fetch_sentiment.py
"""
from __future__ import annotations

import pathlib
import re
from datetime import datetime, timezone

import feedparser
import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from db import execute, query_df
from names import team_score

ROOT = pathlib.Path(__file__).parent
DATA = ROOT / "data"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"
FEEDS = [
    ("bbc", "https://feeds.bbci.co.uk/sport/football/rss.xml"),
    ("sky", "https://www.skysports.com/rss/12040"),
    ("supersport", "https://supersport.com/rss"),
]
THRESHOLD = 0.5

SCHEMA = """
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
"""

UPSERT = """
INSERT INTO sentiment (date, league, team, tone, articles, sample, updated_at)
VALUES (%s, %s, %s, %s, %s, %s, now())
ON CONFLICT (date, league, team) DO UPDATE SET
  tone = EXCLUDED.tone, articles = EXCLUDED.articles, sample = EXCLUDED.sample, updated_at = now()
"""


def load_teams() -> pd.DataFrame:
    try:
        return query_df("SELECT DISTINCT league, home AS team FROM pg.matches UNION SELECT DISTINCT league, away FROM pg.matches")
    except Exception:  # noqa: BLE001 - offline fallback
        frames = [pd.read_csv(DATA / name) for name in ("epl.csv", "psl.csv", "psl_recent.csv")]
        df = pd.concat(frames, ignore_index=True)
        return pd.concat([df[["league", "home"]].rename(columns={"home": "team"}), df[["league", "away"]].rename(columns={"away": "team"})]).drop_duplicates()


def main() -> None:
    execute(SCHEMA)
    teams = load_teams().to_dict("records")
    analyzer = SentimentIntensityAnalyzer()
    items = []
    for source, url in FEEDS:
        feed = feedparser.parse(url, agent=UA)
        print(f"{source}: {len(feed.entries)} entries")
        for entry in feed.entries:
            text = re.sub(r"<[^>]+>", " ", " ".join(filter(None, [entry.get("title", ""), entry.get("summary", "")])))
            tone = analyzer.polarity_scores(text)["compound"]
            published = entry.get("published_parsed") or entry.get("updated_parsed")
            date = datetime(*published[:6], tzinfo=timezone.utc).date() if published else datetime.now(timezone.utc).date()
            for row in teams:
                if team_score(text, row["team"]) >= THRESHOLD:
                    items.append({"date": date, "league": row["league"], "team": row["team"], "tone": tone, "title": entry.get("title", "")[:200]})
    if not items:
        print("no team-matched headlines")
        return
    df = pd.DataFrame(items).drop_duplicates(subset=["date", "league", "team", "title"])
    agg = (
        df.groupby(["date", "league", "team"])
        .agg(tone=("tone", "mean"), articles=("tone", "size"), sample=("title", "first"))
        .reset_index()
    )
    for row in agg.itertuples():
        execute(UPSERT, (row.date, row.league, row.team, float(row.tone), int(row.articles), row.sample))
    print(f"stored {len(agg)} team-day rows from {len(df)} matched headlines")
    print(agg.sort_values("tone").head(3)[["league", "team", "tone", "articles"]].to_string(index=False))
    print(agg.sort_values("tone", ascending=False).head(3)[["league", "team", "tone", "articles"]].to_string(index=False))


if __name__ == "__main__":
    main()
