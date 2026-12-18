"""Train EPL + PSL match models.

Two heads are compared on a strictly time-based split:
  A. HistGradientBoosting multiclass classifier -> 1X2 probabilities
  B. two Poisson goal regressors -> score matrix -> 1X2 probabilities
Baselines: training priors and, for EPL, the closing market odds.

Run:  ml/.venv/bin/python ml/train.py
"""
from __future__ import annotations

import argparse
import json
import pathlib
import shutil
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
from scipy.stats import poisson
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.metrics import accuracy_score, log_loss

from db import execute, query_df, replace_table
from features import FEATURES, FeatureBuilder

ROOT = pathlib.Path(__file__).parent
DATA = ROOT / "data"
MODELS = ROOT / "models"
MODELS.mkdir(exist_ok=True)

VAL_START = pd.Timestamp("2022-07-01")
TEST_START = pd.Timestamp("2024-07-01")


def load_matches() -> pd.DataFrame:
    """Postgres warehouse first, CSV as an offline fallback."""
    try:
        df = query_df("SELECT league, season, date, home, away, home_goals, away_goals, home_shots, away_shots, home_sot, away_sot, psh, psd, psa, b365h, b365d, b365a FROM pg.matches")
        df["date"] = pd.to_datetime(df["date"], utc=True).dt.tz_localize(None)
        return df
    except Exception as exc:  # noqa: BLE001 - offline fallback is intentional
        print("postgres unavailable, using CSV:", exc)
        frames = [pd.read_csv(DATA / name) for name in ("epl.csv", "psl.csv", "psl_recent.csv")]
        df = pd.concat(frames, ignore_index=True)
        df["date"] = pd.to_datetime(df["date"])
        return df


def load_dataset() -> pd.DataFrame:
    return FeatureBuilder().transform(load_matches())


def brier(y: np.ndarray, p: np.ndarray) -> float:
    onehot = np.eye(3)[y]
    return float(np.mean(np.sum((p - onehot) ** 2, axis=1)))


def ece(y: np.ndarray, p: np.ndarray, bins: int = 10) -> float:
    conf = p.max(axis=1)
    correct = (p.argmax(axis=1) == y).astype(float)
    edges = np.linspace(0, 1, bins + 1)
    total = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        mask = (conf > lo) & (conf <= hi)
        if mask.sum():
            total += mask.mean() * abs(correct[mask].mean() - conf[mask].mean())
    return float(total)


def report(y: np.ndarray, p: np.ndarray) -> dict:
    p = np.clip(p, 1e-9, 1)
    p = p / p.sum(axis=1, keepdims=True)
    return {
        "n": int(len(y)),
        "log_loss": round(float(log_loss(y, p, labels=[0, 1, 2])), 4),
        "brier": round(brier(y, p), 4),
        "accuracy": round(float(accuracy_score(y, p.argmax(axis=1))), 4),
        "ece": round(ece(y, p), 4),
    }


def poisson_outcomes(home_rate: np.ndarray, away_rate: np.ndarray, max_goals: int = 8) -> np.ndarray:
    out = []
    grid = np.arange(max_goals)
    for h, a in zip(home_rate, away_rate):
        h = max(float(h), 0.05)
        a = max(float(a), 0.05)
        matrix = np.outer(poisson.pmf(grid, h), poisson.pmf(grid, a))
        matrix /= matrix.sum()
        out.append([np.tril(matrix, -1).sum(), np.trace(matrix), np.triu(matrix, 1).sum()])
    return np.array(out)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", default="all", help="name for this run's metrics/model files")
    parser.add_argument("--with-fifa", action="store_true", help="ablation: include the FIFA features (measured worse, so off by default)")
    args = parser.parse_args()
    features = [f for f in FEATURES if args.with_fifa or not f.startswith("fifa_")]

    df = load_dataset()
    train = df[df["date"] < VAL_START]
    val = df[(df["date"] >= VAL_START) & (df["date"] < TEST_START)]
    test = df[df["date"] >= TEST_START]
    print(f"rows: train {len(train)}, val {len(val)}, test {len(test)}")
    print(f"leagues in test: {test['league'].value_counts().to_dict()}")

    X_train, y_train = train[features], train["result"].to_numpy()
    X_val, y_val = val[features], val["result"].to_numpy()
    X_test, y_test = test[features], test["result"].to_numpy()

    priors = np.bincount(y_train, minlength=3) / len(y_train)
    baseline_test = np.tile(priors, (len(y_test), 1))
    market = test[["market_home", "market_draw", "market_away"]].to_numpy()
    has_market = ~np.isnan(market).any(axis=1)

    clf = HistGradientBoostingClassifier(max_iter=400, learning_rate=0.05, max_leaf_nodes=31, l2_regularization=1.0, early_stopping=True, validation_fraction=0.15, random_state=42)
    clf.fit(X_train, y_train)
    p_clf = clf.predict_proba(X_test)

    goal_home = HistGradientBoostingRegressor(loss="poisson", max_iter=300, learning_rate=0.05, max_leaf_nodes=31, early_stopping=True, validation_fraction=0.15, random_state=42)
    goal_away = HistGradientBoostingRegressor(loss="poisson", max_iter=300, learning_rate=0.05, max_leaf_nodes=31, early_stopping=True, validation_fraction=0.15, random_state=43)
    goal_home.fit(X_train, train["home_goals"])
    goal_away.fit(X_train, train["away_goals"])
    p_poisson = poisson_outcomes(goal_home.predict(X_test), goal_away.predict(X_test))
    p_blend = (p_clf + p_poisson) / 2

    metrics = {
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "rows": {"train": len(train), "val": len(val), "test": len(test)},
        "test": {
            "priors_baseline": report(y_test, baseline_test),
            "market_baseline": report(y_test[has_market], market[has_market]) if has_market.sum() else None,
            "classifier": report(y_test, p_clf),
            "poisson_goals": report(y_test, p_poisson),
            "blend_50_50": report(y_test, p_blend),
        },
    }
    for league in ("EPL", "PSL"):
        mask = (test["league"] == league).to_numpy()
        if mask.sum():
            metrics["test"][f"classifier_{league}"] = report(y_test[mask], p_clf[mask])
            metrics["test"][f"poisson_{league}"] = report(y_test[mask], p_poisson[mask])

    print(json.dumps(metrics["test"], indent=2))

    MODELS.joinpath("model.joblib").unlink(missing_ok=True)
    joblib.dump(
        {
            "classifier": clf,
            "goal_home": goal_home,
            "goal_away": goal_away,
            "features": features,
            "trained_at": metrics["trained_at"],
        },
        MODELS / "model.joblib",
    )
    shutil.copy(MODELS / "model.joblib", MODELS / f"model-{args.tag}.joblib")
    MODELS.joinpath(f"metrics-{args.tag}.json").write_text(json.dumps(metrics, indent=2) + "\n")
    MODELS.joinpath("metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")

    preds = test[["date", "league", "home", "away", "result"]].copy()
    preds["p_home"], preds["p_draw"], preds["p_away"] = p_clf.T
    preds.to_csv(MODELS / "test_predictions.csv", index=False)

    n_features = replace_table(df, "features")
    execute("INSERT INTO model_runs (model, metrics) VALUES (%s, %s::jsonb)", (f"scoreline-blend-v1-{args.tag}", json.dumps(metrics)))
    print(f"saved {n_features} feature rows and the model run to postgres")
    print("saved", MODELS / "model.joblib")


if __name__ == "__main__":
    main()
