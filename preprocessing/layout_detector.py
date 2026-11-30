"""Layout grouping helpers for reconstructing lines and blocks from tokens."""

from __future__ import annotations

from typing import List

from database.models import WordToken


def reconstruct_lines_from_tokens(tokens: List[WordToken], y_tolerance: int = 12) -> List[str]:
    """Group word tokens into ordered text lines using vertical midpoint proximity."""
    if not tokens:
        return []
    sorted_tokens = sorted(tokens, key=lambda t: (t.bbox.y, t.bbox.x))
    lines: List[List[WordToken]] = []
    for tok in sorted_tokens:
        mid_y = tok.bbox.y + tok.bbox.height // 2
        placed = False
        for line in lines:
            ref_mid = line[0].bbox.y + line[0].bbox.height // 2
            if abs(mid_y - ref_mid) <= y_tolerance:
                line.append(tok)
                placed = True
                break
        if not placed:
            lines.append([tok])

    output: List[str] = []
    for line in lines:
        line_sorted = sorted(line, key=lambda t: t.bbox.x)
        output.append(" ".join(t.text for t in line_sorted))
    return output
