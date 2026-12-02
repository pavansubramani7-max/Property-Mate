"""Image loading and basic geometric preprocessing using OpenCV and Pillow."""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

import cv2
import numpy as np
from PIL import Image


def load_image_bgr(path: Path) -> np.ndarray:
    """Load an image file into OpenCV BGR format safely (supports Unicode paths)."""
    data = np.fromfile(str(path), dtype=np.uint8)
    img = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if img is None:
        with Image.open(path) as pil_img:
            rgb = np.array(pil_img.convert("RGB"))
            return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    return img


def get_image_dimensions(path: Path) -> Tuple[int, int]:
    with Image.open(path) as img:
        return img.size  # (width, height)


def auto_rotate_upright(image_bgr: np.ndarray) -> np.ndarray:
    """Apply noise-resistant deskew correction for tilted scanned pages (up to 16 deg)."""
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    gray = cv2.medianBlur(gray, 3)
    gray = cv2.bitwise_not(gray)
    thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
    coords = np.column_stack(np.where(thresh > 0))
    if len(coords) < 200:
        return image_bgr
    angle = cv2.minAreaRect(coords)[-1]
    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle
    # Only correct small-to-moderate skew angles (0.4..16 deg) to avoid false 90-deg flips
    if abs(angle) < 0.4 or abs(angle) > 16.0:
        return image_bgr
    h, w = image_bgr.shape[:2]
    center = (w // 2, h // 2)
    matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
    return cv2.warpAffine(
        image_bgr,
        matrix,
        (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )
