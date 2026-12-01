"""PDF page rendering and digital text/bounding-box extraction via PyMuPDF."""

from __future__ import annotations

from pathlib import Path
import re
from typing import List, Tuple

import pymupdf

from database.models import BoundingBox, WordToken


def extract_pdf_pages(
    pdf_path: Path,
    output_dir: Path,
    dpi: int = 180,
) -> List[Tuple[int, Path, int, int, str, List[WordToken]]]:
    """Render each PDF page to PNG and extract embedded digital words with pixel boxes.

    Returns a list of tuples:
        (page_number, image_path, img_width, img_height, page_text, word_tokens)
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    results: List[Tuple[int, Path, int, int, str, List[WordToken]]] = []
    scale = dpi / 72.0

    doc = pymupdf.open(str(pdf_path))
    try:
        for idx, page in enumerate(doc, start=1):
            matrix = pymupdf.Matrix(scale, scale)
            pix = page.get_pixmap(matrix=matrix, alpha=False)
            img_path = output_dir / f"page_{idx:03d}.png"
            pix.save(str(img_path))

            raw_text = page.get_text("text") or ""
            # Join wrapped mid-sentence lines starting with continuation lowercase/punctuation while preserving labelled lines
            raw_text = re.sub(r"(?<![.:;?!\n])\r?\n(?=[a-z(,])", " ", raw_text)
            raw_words = page.get_text("words") or []
            tokens: List[WordToken] = []
            for w_item in raw_words:
                x0, y0, x1, y1, word_text, *_ = w_item
                cleaned = str(word_text).strip()
                if not cleaned:
                    continue
                px_x = max(0, int(round(x0 * scale)))
                px_y = max(0, int(round(y0 * scale)))
                px_w = max(1, int(round((x1 - x0) * scale)))
                px_h = max(1, int(round((y1 - y0) * scale)))
                tokens.append(
                    WordToken(
                        text=cleaned,
                        page_number=idx,
                        bbox=BoundingBox(
                            x=px_x,
                            y=px_y,
                            width=px_w,
                            height=px_h,
                            page_number=idx,
                        ),
                        confidence=100.0,
                        source="pdf_text",
                    )
                )

            results.append((idx, img_path, pix.width, pix.height, raw_text, tokens))
    finally:
        doc.close()
    return results
