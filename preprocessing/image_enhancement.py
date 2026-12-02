"""Image enhancement for CPU-friendly multilingual OCR."""

from __future__ import annotations

import cv2
import numpy as np


def enhance_for_ocr(image_bgr: np.ndarray) -> np.ndarray:
    """Apply upscaling, illumination shadow removal, CLAHE contrast boost, denoising, and crisp sharpening."""
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    # Upscale low-resolution scans first so small Indic diacritics and decimals are preserved
    h, w = gray.shape[:2]
    if max(h, w) < 1800:
        scale = 1800.0 / float(max(h, w))
        gray = cv2.resize(
            gray,
            (int(w * scale), int(h * scale)),
            interpolation=cv2.INTER_CUBIC,
        )
    # Normalize uneven illumination / yellowed shadows / crease gradients via division
    bg = cv2.GaussianBlur(gray, (51, 51), 0)
    norm_gray = cv2.divide(gray, np.maximum(bg, 1), scale=255)
    clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
    contrasted = clahe.apply(norm_gray)
    denoised = cv2.fastNlMeansDenoising(contrasted, h=10, templateWindowSize=7, searchWindowSize=21)
    # Light unsharp mask for faded ink clarity
    soft = cv2.GaussianBlur(denoised, (0, 0), sigmaX=1.0)
    sharpened = cv2.addWeighted(denoised, 1.32, soft, -0.32, 0)
    return sharpened
