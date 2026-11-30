"""Image enhancement for CPU-friendly multilingual OCR."""

from __future__ import annotations

import cv2
import numpy as np


def enhance_for_ocr(image_bgr: np.ndarray) -> np.ndarray:
    """Apply grayscale conversion, CLAHE contrast boost, and light denoising."""
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    contrasted = clahe.apply(gray)
    denoised = cv2.fastNlMeansDenoising(contrasted, h=8, templateWindowSize=7, searchWindowSize=21)
    # Upscale small images so Tesseract recognises Indic diacritics reliably
    h, w = denoised.shape[:2]
    if max(h, w) < 1400:
        scale = 1400.0 / float(max(h, w))
        denoised = cv2.resize(
            denoised,
            (int(w * scale), int(h * scale)),
            interpolation=cv2.INTER_CUBIC,
        )
    return denoised
