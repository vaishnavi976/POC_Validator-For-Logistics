import os
import uuid
import logging
from pathlib import Path

from fastapi import APIRouter, File, UploadFile, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config.settings import settings
from app.database.db import get_db
from app.database.crud import is_valid_docket, create_poc_record
from app.services.blur import is_blurry
from app.services.ocr import extract_text
from app.services.extractor import extract_docket_number

logger = logging.getLogger(__name__)

router = APIRouter()

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/jpg", "image/webp", "image/bmp"}


def _save_upload(file: UploadFile) -> str:
    """
    Persist the uploaded file to the configured upload directory with a unique
    filename to avoid collisions.  Returns the full path to the saved file.
    """
    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)

    extension = Path(file.filename).suffix if file.filename else ".jpg"
    unique_name = f"{uuid.uuid4().hex}{extension}"
    file_path = upload_dir / unique_name

    with open(file_path, "wb") as dest:
        dest.write(file.file.read())

    return str(file_path)


@router.post("/upload-poc")
async def upload_poc(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """
    POC Validation endpoint.

    Processing pipeline:
      1. Validate content type.
      2. Save image to disk.
      3. Blur detection  → reject if blurry.
      4. OCR             → extract text.
      5. Docket extract  → reject if no docket found.
      6. DB lookup       → reject if docket not in valid_dockets.
      7. Persist record  → store accepted submission.

    Returns JSON: { "status": "Accepted" | "Rejected", "reason": "..." }
    """
    # ── 1. Content-type guard ──────────────────────────────────────────────
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type '{file.content_type}'. "
                   f"Allowed: {', '.join(ALLOWED_CONTENT_TYPES)}",
        )

    # ── 2. Persist to disk ────────────────────────────────────────────────
    try:
        image_path = _save_upload(file)
    except OSError as exc:
        logger.error("Failed to save uploaded file: %s", exc)
        raise HTTPException(status_code=500, detail="Could not save uploaded file.")

    logger.info("Image saved to %s", image_path)

    # ── 3. Blur detection ─────────────────────────────────────────────────
    try:
        blurry, variance = is_blurry(image_path)
    except ValueError as exc:
        logger.error("Blur check failed: %s", exc)
        raise HTTPException(status_code=422, detail=str(exc))

    if blurry:
        logger.info("Image rejected (blurry). Variance=%.4f", variance)
        # Remove blurry image — no point keeping it.
        _safe_remove(image_path)
        return {
            "status": "Rejected",
            "reason": "Blurry Image",
            "blur_variance": variance,
        }

    # ── 4. OCR ────────────────────────────────────────────────────────────
    try:
        ocr_text = extract_text(image_path)
    except Exception as exc:
        logger.error("OCR failed: %s", exc)
        raise HTTPException(status_code=500, detail="OCR processing failed.")

    logger.info("OCR text: %s", ocr_text)

    # ── 5. Docket extraction ──────────────────────────────────────────────
    docket_number = extract_docket_number(ocr_text)
    if not docket_number:
        _safe_remove(image_path)
        return {"status": "Rejected", "reason": "No Docket Found"}

    logger.info("Extracted docket: %s", docket_number)

    # ── 6. Database validation ────────────────────────────────────────────
    if not is_valid_docket(db, docket_number):
        _safe_remove(image_path)
        return {
            "status": "Rejected",
            "reason": "Invalid Docket",
            "docket_id": docket_number,
        }

    # ── 7. Persist accepted record ────────────────────────────────────────
    poc_record = create_poc_record(db, docket_id=docket_number, image_url=image_path)
    logger.info("POC record created: id=%s docket=%s", poc_record.id, docket_number)

    return {
        "status": "Accepted",
        "reason": "Docket validated successfully",
        "docket_id": docket_number,
        "record_id": poc_record.id,
        "image_path": image_path,
        "created_at": poc_record.created_at.isoformat() if poc_record.created_at else None,
    }


def _safe_remove(path: str) -> None:
    """Delete a file from disk, silently ignoring errors."""
    try:
        os.remove(path)
    except OSError:
        pass
