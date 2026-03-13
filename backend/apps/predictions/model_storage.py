"""
Upload and download trained model artifacts to Azure Blob Storage.

This is a simplified version of the design from the earlier conversation,
focused on the XGBoost predictor artifact.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient, ContentSettings
from django.conf import settings

logger = logging.getLogger(__name__)

MODEL_CONTAINER = "psl-models"
MODEL_DIR = Path(settings.BASE_DIR) / "ml_models"
MODEL_DIR.mkdir(exist_ok=True)

MODEL_ARTIFACTS: list[str] = [
    "psl_xgb.joblib",
]


def _get_blob_client() -> BlobServiceClient:
    """
    Get Azure Blob Storage client.
    """
    account_name = getattr(settings, "AZURE_STORAGE_ACCOUNT_NAME", "")
    if not account_name:
        raise RuntimeError("AZURE_STORAGE_ACCOUNT_NAME not configured")

    account_key = getattr(settings, "AZURE_STORAGE_ACCOUNT_KEY", "")
    if account_key:
        conn_str = (
            "DefaultEndpointsProtocol=https;"
            f"AccountName={account_name};"
            f"AccountKey={account_key};"
            "EndpointSuffix=core.windows.net"
        )
        return BlobServiceClient.from_connection_string(conn_str)

    credential = DefaultAzureCredential()
    account_url = f"https://{account_name}.blob.core.windows.net"
    return BlobServiceClient(account_url, credential=credential)


def upload_model_artifacts() -> dict[str, bool]:
    """
    Upload all trained model artifacts to Azure Blob Storage.
    """
    client = _get_blob_client()
    container = client.get_container_client(MODEL_CONTAINER)

    try:
        container.create_container()
    except Exception:
        pass

    results: dict[str, bool] = {}

    for filename in MODEL_ARTIFACTS:
        local_path = MODEL_DIR / filename
        if not local_path.exists():
            logger.warning("Model artifact missing locally: %s", filename)
            results[filename] = False
            continue

        try:
            blob = container.get_blob_client(filename)
            with open(local_path, "rb") as f:
                blob.upload_blob(
                    f,
                    overwrite=True,
                    content_settings=ContentSettings(
                        content_type="application/octet-stream",
                    ),
                )
            logger.info(
                "Uploaded model artifact %s (%d bytes)",
                filename,
                local_path.stat().st_size,
            )
            results[filename] = True
        except Exception:
            logger.exception("Failed to upload %s", filename)
            results[filename] = False

    return results


def download_model_artifacts() -> dict[str, bool]:
    """
    Download model artifacts from Azure Blob Storage to local disk.
    """
    client = _get_blob_client()
    container = client.get_container_client(MODEL_CONTAINER)

    results: dict[str, bool] = {}

    for filename in MODEL_ARTIFACTS:
        local_path = MODEL_DIR / filename
        try:
            blob = container.get_blob_client(filename)
            data = blob.download_blob().readall()
            local_path.write_bytes(data)
            logger.info("Downloaded model artifact %s (%d bytes)", filename, len(data))
            results[filename] = True
        except Exception:
            logger.warning("Model artifact not found in blob: %s", filename)
            results[filename] = False

    return results

