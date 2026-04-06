import easyocr
import logging
from functools import lru_cache

logger = logging.getLogger(__name__)

# Supported languages for OCR — English only for this POC.
OCR_LANGUAGES = ["en"]


@lru_cache(maxsize=1)
def _get_reader() -> easyocr.Reader:
    """
    Return a cached EasyOCR Reader instance.
    Initialisation is expensive so we only do it once per process lifetime.
    GPU is disabled to keep the POC dependency-light; set gpu=True if a
    CUDA-enabled environment is available.
    """
    logger.info("Initialising EasyOCR reader (this may take a moment on first run)…")
    return easyocr.Reader(OCR_LANGUAGES, gpu=False)


def extract_text(image_path: str) -> str:
    """
    Run EasyOCR on the image at *image_path* and return all detected text
    joined into a single string.

    Args:
        image_path: Path to the image file on disk.

    Returns:
        A string containing every text segment found in the image,
        separated by spaces.  Returns an empty string when nothing is detected.

    Raises:
        ValueError: If image_path is empty or None.
    """
    if not image_path:
        raise ValueError("image_path must not be empty.")

    reader = _get_reader()
    results = reader.readtext(image_path, detail=0, paragraph=False)

    combined = " ".join(str(segment) for segment in results)
    logger.debug("OCR extracted %d segment(s): %s", len(results), combined)
    return combined
