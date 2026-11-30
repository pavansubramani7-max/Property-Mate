"""OCR & Main-Event Multi-Color Bounding Box + Underline Renderer for Document Images.

Draws translucent boxes + bold colored underlines beneath every detected main event/entity:
- Green  (#10B981): Survey & subdivision numbers
- Gold   (#D4AF37): Parties & ownership (Sellers, Buyers, Prior Owners, Witnesses)
- Violet (#A855F7): Extracted dates & chronological events
- Cyan   (#06B6D4): Financial consideration, stamp duty & mortgage values
- Blue   (#3B82F6): Khata, PID, registration & boundary references
- Red    (#EF4444): Potential discrepancies & mismatches
- Amber  (#F59E0B): Uncertain OCR confidence fields
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable, Optional, Sequence, Tuple

from PIL import Image, ImageDraw

from database.models import BoundingBox

HIGHLIGHT_COLORS: Dict[str, Tuple[int, int, int]] = {
    "survey": (16, 185, 129),                # Emerald Green
    "parties": (212, 175, 55),               # Luxury Metallic Gold
    "dates_events": (168, 85, 247),          # Royal Violet
    "financial": (6, 182, 212),              # Electric Cyan
    "registration_location": (59, 130, 246), # Royal Blue
    "error": (239, 68, 68),                  # Crimson Red
    "uncertain": (245, 158, 11),             # Amber / Yellow
}


def render_annotated_page(
    image_path: Path,
    survey_boxes: Iterable[BoundingBox] = (),
    error_boxes: Iterable[BoundingBox] = (),
    uncertain_boxes: Iterable[BoundingBox] = (),
    selected_box: Optional[BoundingBox] = None,
    show_survey: bool = True,
    show_errors: bool = True,
    show_uncertain: bool = True,
    *,
    event_groups: Optional[Dict[str, Iterable[BoundingBox]]] = None,
    enabled_groups: Optional[Sequence[str]] = None,
) -> Image.Image:
    """Render colored boxes AND bold underlines on a copy of the page image.

    The original uploaded document image on disk is never altered.
    """
    with Image.open(image_path) as src:
        base = src.convert("RGBA")

    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")

    def _draw_group(boxes: Iterable[BoundingBox], rgb: Tuple[int, int, int], pad: int = 4) -> None:
        fill_rgba = (rgb[0], rgb[1], rgb[2], 42)
        border_rgba = (rgb[0], rgb[1], rgb[2], 215)
        underline_rgba = (rgb[0], rgb[1], rgb[2], 255)
        for box in boxes:
            x0 = max(0, box.x - pad)
            y0 = max(0, box.y - pad)
            x1 = min(base.width - 1, box.x + box.width + pad)
            y1 = min(base.height - 1, box.y + box.height + pad)
            # Translucent event box
            draw.rectangle([x0, y0, x1, y1], fill=fill_rgba, outline=border_rgba, width=2)
            # Distinct bold colored underline bar beneath each extracted event box
            u_top = max(0, min(base.height - 4, y1 - 2))
            u_bot = min(base.height - 1, u_top + 4)
            draw.rectangle([x0, u_top, x1, u_bot], fill=underline_rgba)

    enabled_set = set(enabled_groups) if enabled_groups is not None else None

    if event_groups:
        # Render in deterministic layered order so critical flags & surveys remain bright on top
        layer_order = (
            "registration_location",
            "financial",
            "dates_events",
            "parties",
            "uncertain",
            "error",
            "survey",
        )
        for grp in layer_order:
            if enabled_set is not None and grp not in enabled_set:
                continue
            if grp == "survey" and not show_survey:
                continue
            if grp == "error" and not show_errors:
                continue
            if grp == "uncertain" and not show_uncertain:
                continue
            boxes = event_groups.get(grp, ())
            _draw_group(boxes, HIGHLIGHT_COLORS.get(grp, (59, 130, 246)), pad=4)
    else:
        if show_uncertain:
            _draw_group(uncertain_boxes, HIGHLIGHT_COLORS["uncertain"], pad=3)
        if show_errors:
            _draw_group(error_boxes, HIGHLIGHT_COLORS["error"], pad=4)
        if show_survey:
            _draw_group(survey_boxes, HIGHLIGHT_COLORS["survey"], pad=5)

    if selected_box is not None:
        pad = 7
        x0 = max(0, selected_box.x - pad)
        y0 = max(0, selected_box.y - pad)
        x1 = min(base.width - 1, selected_box.x + selected_box.width + pad)
        y1 = min(base.height - 1, selected_box.y + selected_box.height + pad)
        draw.rectangle([x0, y0, x1, y1], outline=(246, 231, 180, 255), width=4)

    combined = Image.alpha_composite(base, overlay)
    return combined.convert("RGB")
