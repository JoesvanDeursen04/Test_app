"""
Local-disk image storage for admin uploads (tournament images, sponsor
logos, cosmetic item art).

This writes to ./static/<subfolder>/<uuid>.<ext> and returns a URL path
under /static, which main.py mounts as a StaticFiles route. Fine for
local dev and small deployments, but local disk doesn't survive most
container redeploys/scale-outs -- swap this for S3 (or Cloudinary,
etc.) before a real production deployment, keeping the same
save_image() signature so nothing calling it has to change.
"""
import uuid
from pathlib import Path
from typing import Optional

from fastapi import HTTPException, UploadFile, status

UPLOAD_ROOT = Path("static/uploads")
ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif"}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB


async def save_image(file: Optional[UploadFile], subfolder: str) -> Optional[str]:
    """Saves an uploaded image under static/uploads/<subfolder>/ and returns
    its public URL path, or None if no file was provided."""
    if file is None or not file.filename:
        return None

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Unsupported image type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    contents = await file.read()
    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Image too large (max {MAX_UPLOAD_BYTES // (1024 * 1024)} MB)")

    folder = UPLOAD_ROOT / subfolder
    folder.mkdir(parents=True, exist_ok=True)

    filename = f"{uuid.uuid4().hex}{ext}"
    (folder / filename).write_bytes(contents)

    return f"/static/uploads/{subfolder}/{filename}"
