"""AWS S3 service for document upload, download, and presigned URL generation."""

import asyncio
from typing import Any
from functools import lru_cache

import boto3
from botocore.exceptions import ClientError

from core.config import get_settings
from core.logging import get_logger
from core.exceptions import StorageError

logger = get_logger("s3_service")


@lru_cache()
def _get_s3_client() -> Any:
    """Return a cached S3 boto3 client."""
    settings = get_settings()
    return boto3.client(
        "s3",
        region_name=settings.AWS_REGION,
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
    )


async def upload_file(
    file_content: bytes, s3_key: str, content_type: str = "application/octet-stream"
) -> str:
    """Upload a file to S3.

    Args:
        file_content: Raw file bytes.
        s3_key: Target S3 object key.
        content_type: MIME type of the file.

    Returns:
        The S3 key of the uploaded object.

    Raises:
        StorageError: If the upload fails.
    """
    settings = get_settings()
    client = _get_s3_client()
    try:
        await asyncio.to_thread(
            client.put_object,
            Bucket=settings.S3_BUCKET_NAME,
            Key=s3_key,
            Body=file_content,
            ContentType=content_type,
        )
        logger.info(f"Uploaded to S3: {s3_key}")
        return s3_key
    except ClientError as exc:
        raise StorageError(
            message=f"S3 upload failed for {s3_key}", detail=str(exc)
        )


async def download_file(s3_key: str) -> bytes:
    """Download a file from S3.

    Args:
        s3_key: S3 object key to download.

    Returns:
        Raw file bytes.

    Raises:
        StorageError: If the download fails.
    """
    settings = get_settings()
    client = _get_s3_client()
    try:
        response = await asyncio.to_thread(
            client.get_object,
            Bucket=settings.S3_BUCKET_NAME,
            Key=s3_key,
        )
        body = await asyncio.to_thread(response["Body"].read)
        logger.info(f"Downloaded from S3: {s3_key}")
        return body
    except ClientError as exc:
        raise StorageError(
            message=f"S3 download failed for {s3_key}", detail=str(exc)
        )


async def generate_presigned_url(s3_key: str, expiry: int = 3600) -> str:
    """Generate a presigned URL for temporary access to an S3 object.

    Args:
        s3_key: S3 object key.
        expiry: URL expiry in seconds (default 1 hour).

    Returns:
        Presigned URL string.

    Raises:
        StorageError: If URL generation fails.
    """
    settings = get_settings()
    client = _get_s3_client()
    try:
        url = await asyncio.to_thread(
            client.generate_presigned_url,
            "get_object",
            Params={"Bucket": settings.S3_BUCKET_NAME, "Key": s3_key},
            ExpiresIn=expiry,
        )
        return url
    except ClientError as exc:
        raise StorageError(
            message=f"Presigned URL generation failed for {s3_key}",
            detail=str(exc),
        )


async def check_health() -> dict[str, Any]:
    """Verify S3 connectivity by listing bucket metadata."""
    settings = get_settings()
    client = _get_s3_client()
    try:
        await asyncio.to_thread(
            client.head_bucket, Bucket=settings.S3_BUCKET_NAME
        )
        return {"status": "healthy"}
    except ClientError:
        return {"status": "unhealthy"}
