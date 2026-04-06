import re
import logging

logger = logging.getLogger(__name__)

# Pattern: "SSK" followed by 4 or more digits (real dockets are long numbers).
# Minimum 4 digits avoids grabbing noise fragments like "SSK7" or "SSK12".
DOCKET_PATTERN = re.compile(r"SSK\d{4,}", re.IGNORECASE)


def extract_docket_number(ocr_text: str) -> str | None:
    """
    Search *ocr_text* for a docket number matching the pattern SSK\\d{4,}.

    Strategy:
      - Find ALL matches in the OCR text (OCR noise can produce short
        fragments like "SSK7" before the real "SSK7000348741").
      - Return the LONGEST match — real docket numbers are long (10+ chars),
        so the longest match is almost always the correct one.
      - Normalise to uppercase for consistent DB lookups.

    Args:
        ocr_text: Raw text string returned by the OCR service.

    Returns:
        The longest matching docket number in uppercase, or None if no match.
    """
    if not ocr_text:
        logger.debug("OCR text is empty; no docket to extract.")
        return None

    matches = DOCKET_PATTERN.findall(ocr_text)
    if not matches:
        logger.debug("No docket number found in OCR text.")
        return None

    # Pick the longest match — short fragments are OCR noise
    docket = max(matches, key=len).upper()
    logger.info("All docket candidates found: %s → selected: %s", matches, docket)
    return docket