"""Advanced Document Vision: quality, orientation, layout reading order, tables, stamps/seals/signatures, handwriting, and duplicate detection."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple

import cv2
import numpy as np

from database.models import BoundingBox, PageResult, PageVisionSummary, VisualRegion, WordToken
from preprocessing.image_processor import load_image_bgr

_NON_AUTHENTICITY_NOTE = (
    "Visual detection only — does not establish signature, stamp, or seal authenticity."
)


def compute_dhash_64(image_bgr: np.ndarray) -> str:
    """Compute a 64-bit difference hash (dHash) hex string for near-duplicate page matching."""
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    resized = cv2.resize(gray, (9, 8), interpolation=cv2.INTER_AREA)
    diff = resized[:, 1:] > resized[:, :-1]
    bits = "".join("1" if val else "0" for val in diff.flatten())
    return f"{int(bits, 2):016x}"


def dhash_similarity(hex_a: str, hex_b: str) -> float:
    """Normalized similarity in [0.0, 1.0] between two 64-bit dHash hex digests."""
    if not hex_a or not hex_b:
        return 0.0
    xor_val = int(hex_a, 16) ^ int(hex_b, 16)
    hamming = xor_val.bit_count()
    return round(1.0 - (hamming / 64.0), 4)


def assess_image_quality(image_bgr: np.ndarray) -> Tuple[float, float, float, float, bool]:
    """Return (quality_score_0_100, blur_variance, brightness, contrast, is_low_quality)."""
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    blur_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(np.mean(gray))
    contrast = float(np.std(gray))

    sharp_score = min(1.0, blur_var / 140.0) * 50.0
    contrast_score = min(1.0, contrast / 45.0) * 30.0
    bright_penalty = abs(brightness - 175.0) / 175.0
    bright_score = max(0.0, 1.0 - bright_penalty) * 20.0
    quality = round(min(100.0, sharp_score + contrast_score + bright_score), 2)
    is_low = quality < 45.0 or blur_var < 25.0 or contrast < 15.0
    return quality, round(blur_var, 2), round(brightness, 2), round(contrast, 2), is_low


def estimate_orientation_angle(image_bgr: np.ndarray) -> float:
    """Estimate page skew angle in degrees using foreground coordinate minimum area rect."""
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    inv = cv2.bitwise_not(gray)
    thresh = cv2.threshold(inv, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
    coords = np.column_stack(np.where(thresh > 0))
    if len(coords) < 200:
        return 0.0
    angle = float(cv2.minAreaRect(coords)[-1])
    if angle < -45.0:
        angle = -(90.0 + angle)
    else:
        angle = -angle
    return round(angle, 2) if 0.4 <= abs(angle) <= 15.0 else 0.0


def detect_stamps_seals_and_signatures(
    image_bgr: np.ndarray,
    page_number: int,
) -> Tuple[List[VisualRegion], float]:
    """Locate colored ink stamps/seals and handwritten/signature regions heuristically.

    Always attaches non-authenticity disclaimers to visual detections.
    """
    regions: List[VisualRegion] = []
    h, w = image_bgr.shape[:2]
    page_area = float(max(1, h * w))

    # 1. Colored ink stamp / seal detection via HSV saturation & value
    hsv = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2HSV)
    ink_mask = cv2.inRange(hsv, np.array([0, 48, 35]), np.array([179, 255, 245]))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    closed_ink = cv2.morphologyEx(ink_mask, cv2.MORPH_CLOSE, kernel)
    contours, _ = cv2.findContours(closed_ink, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for cnt in contours:
        x, y, bw, bh = cv2.boundingRect(cnt)
        area = bw * bh
        if area < 0.0012 * page_area or area > 0.18 * page_area:
            continue
        aspect = bw / float(max(1, bh))
        if not (0.35 <= aspect <= 3.2):
            continue
        perim = cv2.arcLength(cnt, True) or 1.0
        circularity = 4.0 * np.pi * cv2.contourArea(cnt) / (perim * perim)
        r_type = "seal" if circularity >= 0.45 else "stamp"
        regions.append(
            VisualRegion(
                region_type=r_type,
                page_number=page_number,
                bbox=BoundingBox(x=int(x), y=int(y), width=int(bw), height=int(bh), page_number=page_number),
                confidence=round(min(0.92, 0.58 + 0.3 * circularity), 2),
                note=_NON_AUTHENTICITY_NOTE,
            )
        )
        if len(regions) >= 6:
            break

    # 2. Handwriting / signature candidate strokes via lower-half connected contour density
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    bin_inv = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 25, 15)
    sig_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (19, 5))
    dilated = cv2.dilate(bin_inv, sig_kernel, iterations=1)
    s_contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    handwriting_pixels = 0
    sig_count = 0
    for cnt in s_contours:
        x, y, bw, bh = cv2.boundingRect(cnt)
        if bw < max(45, int(w * 0.06)) or bh < 14 or bh > int(h * 0.14):
            continue
        roi = bin_inv[y : y + bh, x : x + bw]
        ink_ratio = float(np.count_nonzero(roi)) / float(max(1, bw * bh))
        aspect = bw / float(max(1, bh))
        # Cursive / handwritten strokes have moderate ink density (0.06..0.42) vs solid bars
        if 0.06 <= ink_ratio <= 0.42 and aspect >= 2.2:
            handwriting_pixels += int(bw * bh)
            # Signature candidates tend to sit in the bottom 40% or near witness/party margins
            if y >= int(h * 0.58) and sig_count < 4:
                sig_count += 1
                regions.append(
                    VisualRegion(
                        region_type="signature",
                        page_number=page_number,
                        bbox=BoundingBox(x=int(x), y=int(y), width=int(bw), height=int(bh), page_number=page_number),
                        confidence=0.68,
                        note=_NON_AUTHENTICITY_NOTE,
                    )
                )

    hw_density = round(min(1.0, handwriting_pixels / page_area), 4)
    if hw_density >= 0.08:
        regions.append(
            VisualRegion(
                region_type="handwriting_candidate",
                page_number=page_number,
                bbox=BoundingBox(x=0, y=0, width=int(w), height=int(h), page_number=page_number),
                confidence=round(min(0.9, 0.5 + hw_density), 2),
                note="Handwritten region density signal — OCR accuracy on cursive scripts requires review.",
            )
        )
    return regions, hw_density


def extract_tables_from_tokens_and_pdf(
    tokens: List[WordToken],
    pdf_path: Optional[Path] = None,
    page_number: int = 1,
) -> List[List[List[str]]]:
    """Extract structured tables/property schedules using PyMuPDF tables and token column alignment."""
    tables: List[List[List[str]]] = []
    if pdf_path is not None and pdf_path.exists():
        try:
            import pymupdf

            with pymupdf.open(str(pdf_path)) as doc:
                if 1 <= page_number <= len(doc):
                    finder = doc[page_number - 1].find_tables()
                    for tb in getattr(finder, "tables", []) or []:
                        extracted = tb.extract()
                        if extracted and len(extracted) >= 2:
                            cleaned = [
                                [str(cell or "").strip() for cell in row]
                                for row in extracted
                                if any(str(cell or "").strip() for cell in row)
                            ]
                            if cleaned:
                                tables.append(cleaned)
        except Exception:
            pass

    if not tables and tokens:
        # Column-split tabular heuristic: group by Y band, look for wide X gaps >= 80 px
        sorted_toks = sorted(tokens, key=lambda t: (t.bbox.y, t.bbox.x))
        rows_toks: List[List[WordToken]] = []
        for tok in sorted_toks:
            mid_y = tok.bbox.y + tok.bbox.height // 2
            placed = False
            for r in rows_toks:
                if abs(mid_y - (r[0].bbox.y + r[0].bbox.height // 2)) <= 12:
                    r.append(tok)
                    placed = True
                    break
            if not placed:
                rows_toks.append([tok])

        grid_rows: List[List[str]] = []
        for r in rows_toks:
            r_sorted = sorted(r, key=lambda t: t.bbox.x)
            cols: List[str] = []
            cur_words = [r_sorted[0].text]
            for prev, cur in zip(r_sorted, r_sorted[1:]):
                gap = cur.bbox.x - (prev.bbox.x + prev.bbox.width)
                if gap >= 65:
                    cols.append(" ".join(cur_words))
                    cur_words = [cur.text]
                else:
                    cur_words.append(cur.text)
            cols.append(" ".join(cur_words))
            if len(cols) >= 2:
                grid_rows.append(cols)
        if len(grid_rows) >= 2:
            tables.append(grid_rows)

    return tables


def analyze_layout_reading_order(tokens: List[WordToken]) -> List[str]:
    """Group tokens into reading-order visual blocks (top-to-bottom, multi-column aware)."""
    if not tokens:
        return []
    # Split lines cleanly while sorting top-to-bottom then left-to-right within tolerance
    sorted_toks = sorted(tokens, key=lambda t: (t.bbox.y // 14, t.bbox.x))
    lines: List[List[WordToken]] = []
    for tok in sorted_toks:
        mid_y = tok.bbox.y + tok.bbox.height // 2
        if lines and abs(mid_y - (lines[-1][0].bbox.y + lines[-1][0].bbox.height // 2)) <= 12:
            lines[-1].append(tok)
        else:
            lines.append([tok])
    blocks: List[str] = []
    cur_block: List[str] = []
    prev_y: Optional[int] = None
    for ln in lines:
        ln_sorted = sorted(ln, key=lambda t: t.bbox.x)
        ln_y = ln_sorted[0].bbox.y
        txt = " ".join(t.text for t in ln_sorted).strip()
        if prev_y is not None and (ln_y - prev_y) > 28 and cur_block:
            blocks.append("\n".join(cur_block))
            cur_block = [txt]
        else:
            cur_block.append(txt)
        prev_y = ln_y
    if cur_block:
        blocks.append("\n".join(cur_block))
    return blocks


def analyze_page_vision(
    image_path: Path,
    tokens: List[WordToken],
    page_number: int,
    pdf_path: Optional[Path] = None,
) -> PageVisionSummary:
    """Run complete Document Vision analysis for one rendered page."""
    try:
        img = load_image_bgr(image_path)
    except Exception:
        return PageVisionSummary(reading_order_blocks=analyze_layout_reading_order(tokens))

    q_score, blur_v, bright, contrast, is_low = assess_image_quality(img)
    angle = estimate_orientation_angle(img)
    p_hash = compute_dhash_64(img)
    regions, hw_density = detect_stamps_seals_and_signatures(img, page_number=page_number)
    tables = extract_tables_from_tokens_and_pdf(tokens, pdf_path=pdf_path, page_number=page_number)
    blocks = analyze_layout_reading_order(tokens)

    return PageVisionSummary(
        quality_score=q_score,
        blur_variance=blur_v,
        brightness=bright,
        contrast=contrast,
        orientation_angle_deg=angle,
        is_low_quality=is_low,
        perceptual_hash=p_hash,
        reading_order_blocks=blocks,
        extracted_tables=tables,
        regions=regions,
        handwriting_density=hw_density,
    )


def detect_duplicate_pages(pages: List[PageResult], threshold: float = 0.92) -> List[Tuple[int, int, float]]:
    """Compare page perceptual hashes to detect exact and near-duplicate pages."""
    dups: List[Tuple[int, int, float]] = []
    for i in range(len(pages)):
        vi = pages[i].vision
        if not vi or not vi.perceptual_hash:
            continue
        for j in range(i + 1, len(pages)):
            vj = pages[j].vision
            if not vj or not vj.perceptual_hash:
                continue
            sim = dhash_similarity(vi.perceptual_hash, vj.perceptual_hash)
            if sim >= threshold:
                dups.append((pages[i].page_number, pages[j].page_number, sim))
                if vj.duplicate_of_page is None:
                    vj.duplicate_of_page = pages[i].page_number
                    vj.duplicate_similarity = sim
    return dups
