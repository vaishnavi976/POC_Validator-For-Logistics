import cv2
import numpy as np

# Images with a Laplacian variance below this threshold are considered blurry.
BLUR_THRESHOLD = 100.0


def is_blurry(image_path: str, threshold: float = BLUR_THRESHOLD) -> tuple[bool, float]:
    """
    Determine whether an image is blurry using the Laplacian variance method.

    Args:
        image_path: Absolute or relative path to the image file.
        threshold:  Variance below this value is classified as blurry.

    Returns:
        A tuple of (is_blurry: bool, variance: float).
        is_blurry is True when the image is considered too blurry to process.

    Raises:
        ValueError: If the image cannot be read from disk.
    """
    image = cv2.imread(image_path)
    if image is None:
        raise ValueError(f"Cannot read image at path: {image_path}")

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    variance = cv2.Laplacian(gray, cv2.CV_64F).var()

    return variance < threshold, round(variance, 4)
