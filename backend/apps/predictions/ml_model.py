"""
XGBoost-based match outcome prediction model.

Trains on historical match data with engineered features.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import numpy as np
from django.conf import settings
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import brier_score_loss, log_loss
from sklearn.model_selection import TimeSeriesSplit
from xgboost import XGBClassifier

from apps.matches.models import Match
from apps.predictions.features import MatchFeatures, build_features


MODEL_DIR = Path(settings.BASE_DIR) / "ml_models"
MODEL_DIR.mkdir(exist_ok=True)

LABEL_MAP: dict[str, int] = {"home_win": 0, "draw": 1, "away_win": 2}
LABEL_REVERSE: dict[int, str] = {v: k for k, v in LABEL_MAP.items()}


class PSLPredictor:
    """
    XGBoost ensemble for PSL match prediction.
    """

    def __init__(self, model_path: Path | None = None) -> None:
        self.model_path = model_path or MODEL_DIR / "psl_xgb.joblib"
        self.model: CalibratedClassifierCV | None = None
        self.feature_names: list[str] = MatchFeatures.feature_names()

    def load(self) -> bool:
        """
        Load a trained model from disk.
        """
        if self.model_path.exists():
            self.model = joblib.load(self.model_path)
            return True
        return False

    def save(self) -> None:
        """
        Save trained model to disk.
        """
        if self.model is not None:
            joblib.dump(self.model, self.model_path)

    async def train(self, min_matches: int = 50) -> dict[str, Any]:
        """
        Train the model on historical match data.
        """
        queryset = (
            Match.objects.filter(
                home_score__isnull=False,
                away_score__isnull=False,
            )
            .select_related("home_team", "away_team")
            .order_by("date")
        )

        X_rows: list[list[float]] = []
        y_labels: list[int] = []

        async for match in queryset:
            if match.home_score is None or match.away_score is None:
                continue

            if match.home_score > match.away_score:
                label = "home_win"
            elif match.home_score < match.away_score:
                label = "away_win"
            else:
                label = "draw"

            features = await build_features(match)
            X_rows.append(features.to_list())
            y_labels.append(LABEL_MAP[label])

        if len(X_rows) < min_matches:
            return {"error": "insufficient_data", "samples": len(X_rows)}

        X = np.array(X_rows, dtype=np.float32)
        y = np.array(y_labels, dtype=np.int32)

        base_model = XGBClassifier(
            n_estimators=200,
            max_depth=5,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            min_child_weight=2,
            reg_alpha=0.1,
            reg_lambda=1.0,
            objective="multi:softprob",
            num_class=3,
            eval_metric="mlogloss",
            random_state=42,
            n_jobs=-1,
            tree_method="hist",
        )

        tscv = TimeSeriesSplit(n_splits=3)
        self.model = CalibratedClassifierCV(
            estimator=base_model,
            method="isotonic",
            cv=tscv,
        )
        self.model.fit(X, y)

        probs = self.model.predict_proba(X)
        preds = self.model.predict(X)
        accuracy = float(np.mean(preds == y))

        brier = float(
            np.mean(
                [
                    brier_score_loss((y == c).astype(int), probs[:, c])
                    for c in range(3)
                ],
            ),
        )
        ll = float(log_loss(y, probs))

        self.save()
        return {
            "samples": len(X_rows),
            "accuracy": round(accuracy, 4),
            "brier_score": round(brier, 4),
            "log_loss": round(ll, 4),
        }

    def predict(self, features: MatchFeatures) -> dict[str, float]:
        """
        Predict match outcome probabilities.
        """
        if self.model is None and not self.load():
            return {"home_prob": 1 / 3, "draw_prob": 1 / 3, "away_prob": 1 / 3}

        X = np.array([features.to_list()], dtype=np.float32)
        probs = self.model.predict_proba(X)[0]

        return {
            "home_prob": round(float(probs[0]), 4),
            "draw_prob": round(float(probs[1]), 4),
            "away_prob": round(float(probs[2]), 4),
        }


_predictor: PSLPredictor | None = None


def get_predictor() -> PSLPredictor:
    """
    Return or initialize the global predictor singleton.
    """
    global _predictor  # noqa: PLW0603
    if _predictor is None:
        _predictor = PSLPredictor()
        _predictor.load()
    return _predictor

