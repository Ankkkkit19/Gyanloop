from pathlib import Path
import re
import uuid
import boto3
from fastapi import HTTPException, UploadFile, status
from app.core.config import get_settings

ALLOWED_IMAGE_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}

ALLOWED_DOC_TYPES = {
    **ALLOWED_IMAGE_TYPES,
    "application/pdf": ".pdf",
    "text/plain": ".txt",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
}

SAFE_FILENAME_RE = re.compile(r"[^a-zA-Z0-9._-]+")


def sanitize_filename(filename: str) -> str:
    base = Path(filename).name
    cleaned = SAFE_FILENAME_RE.sub("_", base).strip("._")
    return cleaned[:100] or "file"


async def validate_and_read_upload(
    file: UploadFile,
    allowed_types: dict[str, str] | None = None,
    max_mb: int | None = None,
) -> tuple[bytes, str, str]:
    settings = get_settings()
    allowed = allowed_types or ALLOWED_DOC_TYPES
    limit_bytes = (max_mb or settings.MAX_UPLOAD_SIZE_MB) * 1024 * 1024

    content_type = (file.content_type or "").lower()
    if content_type not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{content_type}'. Allowed: {', '.join(allowed.keys())}",
        )

    data = await file.read()
    if len(data) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if len(data) > limit_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {max_mb or settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    ext = allowed[content_type]
    safe_name = sanitize_filename(file.filename or f"upload{ext}")
    if not safe_name.lower().endswith(ext):
        safe_name = f"{Path(safe_name).stem}{ext}"
    return data, content_type, safe_name


class StorageService:
    def __init__(self) -> None:
        self.settings = get_settings()

    async def save_file(self, folder: str, data: bytes, filename: str, content_type: str) -> str:
        key = f"{folder.strip('/')}/{uuid.uuid4().hex}_{filename}"
        if self.settings.STORAGE_BACKEND == "s3":
            client = boto3.client(
                "s3",
                endpoint_url=self.settings.S3_ENDPOINT_URL or None,
                aws_access_key_id=self.settings.S3_ACCESS_KEY,
                aws_secret_access_key=self.settings.S3_SECRET_KEY,
                region_name=self.settings.S3_REGION,
            )
            client.put_object(
                Bucket=self.settings.S3_BUCKET,
                Key=key,
                Body=data,
                ContentType=content_type,
            )
            return key

        root = Path(self.settings.LOCAL_UPLOAD_DIR).resolve()
        target = (root / key).resolve()
        if not str(target).startswith(str(root)):
            raise HTTPException(status_code=400, detail="Invalid storage path.")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return key

    async def read_file(self, key: str) -> bytes:
        if self.settings.STORAGE_BACKEND == "s3":
            client = boto3.client(
                "s3",
                endpoint_url=self.settings.S3_ENDPOINT_URL or None,
                aws_access_key_id=self.settings.S3_ACCESS_KEY,
                aws_secret_access_key=self.settings.S3_SECRET_KEY,
                region_name=self.settings.S3_REGION,
            )
            resp = client.get_object(Bucket=self.settings.S3_BUCKET, Key=key)
            return resp["Body"].read()

        root = Path(self.settings.LOCAL_UPLOAD_DIR).resolve()
        target = (root / key).resolve()
        if not str(target).startswith(str(root)) or not target.is_file():
            raise HTTPException(status_code=404, detail="File not found.")
        return target.read_bytes()


storage_service = StorageService()
