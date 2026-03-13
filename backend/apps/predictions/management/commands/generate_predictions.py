"""
Generate ensemble predictions for matches from the command line.
"""

from __future__ import annotations

import asyncio
from typing import Any

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Generate ensemble predictions for upcoming or specific matches."

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument(
            "--match-id",
            type=int,
            default=None,
            help="Generate prediction for a specific match ID.",
        )
        parser.add_argument(
            "--force",
            action="store_true",
            help="Regenerate even if prediction already exists.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        match_id: int | None = options["match_id"]
        force: bool = options["force"]

        async def _run() -> None:
            from datetime import datetime, timezone

            from apps.matches.models import Match
            from apps.predictions.engine import generate_ensemble_prediction
            from apps.predictions.models import GeneratedPrediction

            if match_id:
                qs = Match.objects.filter(id=match_id).select_related(
                    "home_team",
                    "away_team",
                )
            else:
                now = datetime.now(tz=timezone.utc)
                qs = Match.objects.filter(
                    status="Scheduled",
                    date__gte=now,
                ).select_related("home_team", "away_team")

            count = 0
            async for match in qs:
                if not force:
                    exists = await GeneratedPrediction.objects.filter(
                        match=match,
                    ).aexists()
                    if exists:
                        self.stdout.write(
                            f"Skipping existing prediction for {match}",
                        )
                        continue

                self.stdout.write(f"Generating prediction for {match}...")
                try:
                    result = await generate_ensemble_prediction(match)
                    self.stdout.write(
                        self.style.SUCCESS(
                            f"  → {result.predicted_outcome} "
                            f"(H:{result.home_win_prob:.0%} "
                            f"D:{result.draw_prob:.0%} "
                            f"A:{result.away_win_prob:.0%})",
                        ),
                    )
                    count += 1
                except Exception as exc:  # noqa: BLE001
                    self.stderr.write(self.style.ERROR(f"  Failed: {exc}"))

            self.stdout.write(
                self.style.SUCCESS(f"Generated {count} prediction(s)."),
            )

        asyncio.run(_run())

