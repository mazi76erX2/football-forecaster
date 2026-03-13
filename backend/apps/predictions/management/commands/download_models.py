"""
Download model artifacts from Azure Blob Storage.
"""

from __future__ import annotations

from typing import Any

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Download trained model artifacts from Azure Blob Storage."

    def handle(self, *args: Any, **options: Any) -> None:
        from apps.predictions.model_storage import download_model_artifacts

        self.stdout.write("Downloading model artifacts...")
        results = download_model_artifacts()

        for name, success in results.items():
            status = self.style.SUCCESS("✓") if success else self.style.ERROR("✗")
            self.stdout.write(f"  {status} {name}")

        self.stdout.write(self.style.SUCCESS("Done."))

