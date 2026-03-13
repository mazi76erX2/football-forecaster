"""
Django management command to train the prediction ML model(s).
"""

from __future__ import annotations

import asyncio
from typing import Any

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Train prediction models (currently XGBoost tabular model)."

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument(
            "--min-matches",
            type=int,
            default=50,
            help="Minimum number of historical matches required to train.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        min_matches: int = options["min_matches"]

        async def _run() -> None:
            from apps.predictions.ml_model import PSLPredictor

            predictor = PSLPredictor()
            metrics = await predictor.train(min_matches=min_matches)
            self.stdout.write(self.style.SUCCESS(f"Training complete: {metrics}"))

        asyncio.run(_run())

