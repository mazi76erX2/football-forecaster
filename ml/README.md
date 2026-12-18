# Scoreline ML

Match models for the **EPL** and the South African **PSL**, trained on free
historical results (plus closing odds for the EPL).

## Data

| League | Source | Coverage |
|---|---|---|
| EPL | [football-data.co.uk](https://www.football-data.co.uk/englandm.php) `E0.csv` per season, including closing odds | 2000 → today |
| PSL | [engsoccerdata](https://github.com/jalapic/engsoccerdata) `safrica.csv` | 2002 → 2020 |
| PSL | [RSSSF](https://www.rsssf.org/tablesz/) season pages | 2020 → 2025 |

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python fetch_data.py        # EPL + old PSL
python fetch_psl_recent.py   # PSL 2020/21 → 2024/25 from RSSSF
```

Raw CSVs land in `data/` (gitignored).

## Warehouse: Postgres + DuckDB

Postgres is the system of record; DuckDB is the analytical layer attached to it
(`db.py`):

- writes: psycopg `COPY` / upserts
- reads: DuckDB's `postgres` extension, so queries are plain SQL over `pg.matches`
  or `pg.features`

`pg_duckdb` is not available in the local Postgres.app install, so the DuckDB side
is driven from Python instead. The result is the same read path: DuckDB executes
the analytical query against Postgres.

```bash
createdb scoreline_ml
python setup_db.py      # schema + all matches
python fetch_fifa.py    # FIFA squad ratings (optional ablation)
python fetch_fc_current.py  # EA FC 27 ratings -> pg.squad_ratings
python fetch_sentiment.py  # current headlines -> pg.sentiment
python train.py         # reads pg.matches; writes pg.features + pg.model_runs
python predict.py       # upserts pg.predictions and predictions/upcoming.json
uvicorn serve:app --port 8000
```

Tables: `matches` (15,495 rows), `features` (one row per match with all
features), `model_runs` (metrics JSON per training run), `predictions` (latest
model output keyed by API-Football fixture id) and `sentiment` (team-day tone
from current headlines). Set `ML_PG_DSN` to use another database; CSV is the
fallback if Postgres is unreachable.

## Features (`features.py`)

All as-of-kickoff: Elo (with home advantage and goal-margin K), last-5 points,
goals for/against, shots-on-target difference, rest days, matches played, market
probabilities (with the overround removed) when odds exist, and a league flag.

## Models (`train.py`)

Time split: train before 2022-07-01, validate 2022–2024, test from 2024-07-01.
No random splits, so no leakage.

Two heads plus a blend:

- `HistGradientBoostingClassifier` → 1X2 directly
- two Poisson goal regressors → score matrix → 1X2
- 50/50 blend of both

Latest test results (1,156 matches: 910 EPL, 246 PSL):

| Model | Log loss | Brier | Accuracy | ECE |
|---|---|---|---|---|
| Class priors | 1.0784 | 0.6528 | 0.427 | 0.011 |
| Market closing odds (EPL only) | **1.0016** | **0.6001** | 0.508 | 0.039 |
| 1X2 classifier | 1.0165 | 0.6084 | 0.500 | 0.053 |
| Poisson goals | 1.0136 | 0.6075 | 0.504 | 0.020 |
| **50/50 blend** | **1.0116** | **0.6058** | 0.502 | 0.025 |

The blend beats the base rate and is close to, but still behind, closing odds on
the EPL. That is the honest benchmark: the market is very strong. PSL has no
odds, so the model is the main signal there.

Ablations:

- **FIFA squad ratings** (`--with-fifa`, FIFA 15-22 aggregated to top-11 overall,
  potential, value and age): blend log loss **1.0125 → 1.0209** (EPL 1.0122 →
  1.0195, PSL 1.0128 → 1.0277). They hurt, so they are off by default.
- **Sentiment**: current BBC/Sky/SuperSport headlines are scored with VADER and
  stored in `pg.sentiment` (`fetch_sentiment.py`). There is no keyless historical
  news corpus here (GDELT rate-limited us), so sentiment cannot be trained or
  ablated on past matches yet. It stays a live-context signal, not a model feature.

## Current squad ratings (EA FC 27)

`fetch_fc_current.py` downloads the FC27 player dataset from Kaggle, aggregates
the top 11 by overall rating per club, and stores the result in
`pg.squad_ratings` (+ `data/fc27_squads.csv`). `predict.py` attaches the ratings
to each prediction and the app shows them in the prediction details.

FC27's database in these datasets has **no PSL clubs**, so only EPL fixtures get
a rating. It is context, not a model input: the model was not trained with it.
`enrich_predictions.py` re-attaches ratings to already-stored predictions when
the fixture provider is rate-limited.

## Serving

```bash
python predict.py     # next 2 days of EPL/PSL fixtures -> predictions/upcoming.json
uvicorn serve:app --port 8000
```

`serve.py` implements the contract the app already expects:

```
GET /predictions?fixtures=1,2,3
→ [{ fixtureId, homeWin, draw, awayWin, homeGoals, awayGoals, confidence, model }]
```

Point the app at it with `PREDICTIONS_API_URL=http://localhost:8000` in
`.env.local`. Fixtures outside EPL/PSL keep their labelled preview numbers.

## Limits

- The free API-Football plan only exposes today ±1 day, so `predict.py` pulls by
  date rather than by season.
- PSL has no odds and the RSSSF pages vary; counts per season are 206–262 rather
  than exactly 240.
- Team names are matched fuzzily between providers and history; promoted clubs
  with no history start at Elo 1500.
- Retrain and regenerate predictions regularly; `models/` and `predictions/` are
  gitignored.
