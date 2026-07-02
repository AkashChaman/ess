import datetime
import io

import boto3
from botocore.config import Config
from PIL import Image, UnidentifiedImageError

from app.core.config import settings

PAYSLIP_PRESIGN_SECONDS = 300  # 5-minute signed URL lifetime

MAX_DOCUMENT_BYTES = 5 * 1024 * 1024
ALLOWED_DOCUMENT_CONTENT_TYPES = {"application/pdf", "image/jpeg", "image/png"}

MAX_PHOTO_BYTES = 2 * 1024 * 1024
ALLOWED_PHOTO_CONTENT_TYPES = {"image/jpeg", "image/png"}
PHOTO_MAX_DIMENSION = 512


class InvalidPhotoError(ValueError):
    pass


def _s3_client():  # type: ignore[no-untyped-def]
    return boto3.client(
        "s3",
        endpoint_url=settings.s3_endpoint or None,
        aws_access_key_id=settings.s3_access_key_id or None,
        aws_secret_access_key=settings.s3_secret_access_key or None,
        region_name=settings.s3_region,
    )


def _resize_and_optimize(raw: bytes) -> tuple[bytes, str]:
    try:
        image = Image.open(io.BytesIO(raw))
        image.load()
    except UnidentifiedImageError as exc:
        raise InvalidPhotoError("File is not a valid JPG/PNG image") from exc

    image_format = "PNG" if image.format == "PNG" else "JPEG"
    if image_format == "JPEG":
        image = image.convert("RGB")
    image.thumbnail((PHOTO_MAX_DIMENSION, PHOTO_MAX_DIMENSION))

    buffer = io.BytesIO()
    save_kwargs = {"optimize": True, "quality": 85} if image_format == "JPEG" else {"optimize": True}
    image.save(buffer, format=image_format, **save_kwargs)
    extension = "jpg" if image_format == "JPEG" else "png"
    return buffer.getvalue(), extension


def upload_employee_photo(employee_id: str, raw: bytes, content_type: str) -> str:
    """Validates, resizes/optimizes, and uploads a profile photo. Returns the
    public URL to persist on Employee.photo_url. Raises InvalidPhotoError for
    anything the client did wrong (caller maps that to a 400)."""
    if content_type not in ALLOWED_PHOTO_CONTENT_TYPES:
        raise InvalidPhotoError("Only JPG and PNG images are accepted")
    if len(raw) > MAX_PHOTO_BYTES:
        raise InvalidPhotoError("Image must be 2MB or smaller")

    optimized, extension = _resize_and_optimize(raw)
    key = f"employee-photos/{employee_id}.{extension}"

    client = _s3_client()
    client.put_object(
        Bucket=settings.s3_bucket,
        Key=key,
        Body=optimized,
        ContentType=f"image/{extension if extension != 'jpg' else 'jpeg'}",
    )

    if settings.s3_endpoint:
        return f"{settings.s3_endpoint}/{settings.s3_bucket}/{key}"
    return f"https://{settings.s3_bucket}.s3.{settings.s3_region}.amazonaws.com/{key}"


class InvalidDocumentError(ValueError):
    pass


def upload_document(doc_id: str, filename: str, raw: bytes, content_type: str) -> str:
    """Validates and uploads a document. Returns the S3 key to store in file_url."""
    if content_type not in ALLOWED_DOCUMENT_CONTENT_TYPES:
        raise InvalidDocumentError("Only PDF, JPG, and PNG files are accepted")
    if len(raw) > MAX_DOCUMENT_BYTES:
        raise InvalidDocumentError("File must be 5MB or smaller")

    safe_name = "".join(c if c.isalnum() or c in "._-" else "_" for c in filename)
    key = f"documents/{doc_id}/{safe_name}"
    _s3_client().put_object(Bucket=settings.s3_bucket, Key=key, Body=raw, ContentType=content_type)
    return key


def upload_payslip_pdf(key: str, pdf_bytes: bytes) -> None:
    """Upload a payslip PDF to S3 under the given key (private, no public ACL)."""
    _s3_client().put_object(
        Bucket=settings.s3_bucket,
        Key=key,
        Body=pdf_bytes,
        ContentType="application/pdf",
    )


def generate_presigned_url(key: str) -> tuple[str, datetime.datetime]:
    """Return a short-lived presigned GET URL for a private S3 object."""
    client = boto3.client(
        "s3",
        endpoint_url=settings.s3_endpoint or None,
        aws_access_key_id=settings.s3_access_key_id or None,
        aws_secret_access_key=settings.s3_secret_access_key or None,
        region_name=settings.s3_region,
        config=Config(signature_version="s3v4"),
    )
    url = client.generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.s3_bucket, "Key": key},
        ExpiresIn=PAYSLIP_PRESIGN_SECONDS,
    )
    expires_at = datetime.datetime.utcnow() + datetime.timedelta(seconds=PAYSLIP_PRESIGN_SECONDS)
    return url, expires_at
