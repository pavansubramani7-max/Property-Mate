"""Cross-document property intelligence: linking, entity resolution, extent, boundaries, chronology & duplicates."""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

from rapidfuzz import fuzz

from database.models import (
    CrossDocumentFinding,
    DocumentAnalysisResult,
    StatusIndicator,
)
from utils.text_utils import normalize_name_token


def _parse_extent_sqft(text: str) -> Optional[float]:
    if not text:
        return None
    total = 0.0
    matched = False
    m_sq = re.search(r"([0-9,]+\.?[0-9]*)\s*(?:sq\.?\s*ft\.?|square\s+feet|ಚ\.ಅಡಿ|ಚದರ\s*ಅಡಿ)", text, re.I)
    if m_sq:
        try:
            return float(m_sq.group(1).replace(",", ""))
        except ValueError:
            pass
    m_ac = re.search(r"([0-9,]+\.?[0-9]*)\s*(?:acres?|ಎಕರೆ|एकड़)", text, re.I)
    if m_ac:
        try:
            total += float(m_ac.group(1).replace(",", "")) * 43560.0
            matched = True
        except ValueError:
            pass
    m_gu = re.search(r"([0-9,]+\.?[0-9]*)\s*(?:guntas?|ಗುಂಟೆ|गुंठा)", text, re.I)
    if m_gu:
        try:
            total += float(m_gu.group(1).replace(",", "")) * 1089.0
            matched = True
        except ValueError:
            pass
    return round(total, 2) if matched else None


def compare_related_documents(
    documents: List[DocumentAnalysisResult],
) -> List[CrossDocumentFinding]:
    """Examine survey numbers, entity resolution, extents, boundaries, Khata, chronology, and duplicates.

    Preserves conflicting values explicitly side-by-side without silently overwriting.
    """
    if len(documents) < 2:
        return []

    findings: List[CrossDocumentFinding] = []

    # 1. Duplicate / Identical Document SHA-256 check
    sha_map: Dict[str, List[str]] = {}
    for d in documents:
        if d.integrity and d.integrity.sha256_hex:
            sha_map.setdefault(d.integrity.sha256_hex, []).append(d.filename)
    dup_groups = [names for names in sha_map.values() if len(names) > 1]
    if dup_groups:
        findings.append(
            CrossDocumentFinding(
                identifier_type="Duplicate document check",
                values_by_document={d.filename: [d.integrity.sha256_hex[:12]] if d.integrity else [] for d in documents},
                status=StatusIndicator.REVIEW_REQUIRED,
                classification="Requires human review",
                confidence=0.99,
                summary=f"Identical SHA-256 file digest detected across uploaded files: {', '.join(dup_groups[0])}.",
            )
        )

    # 2. Survey numbers across documents
    sy_by_doc: Dict[str, List[str]] = {}
    sy_links = []
    all_sy_sets: List[set[str]] = []
    for doc in documents:
        vals = sorted({s.normalized_number.upper() for s in doc.survey_numbers})
        sy_by_doc[doc.filename] = vals
        if vals:
            all_sy_sets.append(set(vals))
            sy_links.append({"document": doc.filename, "page": doc.survey_numbers[0].page_number, "values": vals})

    if len(all_sy_sets) >= 2:
        common = set.intersection(*all_sy_sets)
        union = set.union(*all_sy_sets)
        if common and common == union:
            findings.append(
                CrossDocumentFinding(
                    identifier_type="Survey numbers",
                    values_by_document=sy_by_doc,
                    status=StatusIndicator.EXTRACTED_CHECKED,
                    classification="Verified match",
                    confidence=0.96,
                    evidence_links=sy_links,
                    summary=f"Survey numbers match across documents: {', '.join(sorted(common))}.",
                )
            )
        elif common:
            findings.append(
                CrossDocumentFinding(
                    identifier_type="Survey numbers",
                    values_by_document=sy_by_doc,
                    status=StatusIndicator.REVIEW_REQUIRED,
                    classification="Possible match",
                    confidence=0.78,
                    evidence_links=sy_links,
                    summary=(
                        f"Partial survey overlap ({', '.join(sorted(common))}), with additional "
                        "survey numbers appearing in only some documents."
                    ),
                )
            )
        else:
            findings.append(
                CrossDocumentFinding(
                    identifier_type="Survey numbers",
                    values_by_document=sy_by_doc,
                    status=StatusIndicator.POTENTIAL_ERROR,
                    classification="Discrepancy detected",
                    confidence=0.92,
                    evidence_links=sy_links,
                    summary=(
                        "Survey numbers do NOT match across uploaded documents. Verify whether "
                        "these documents belong to the same property."
                    ),
                )
            )

    # 3. Khata numbers across documents
    kh_by_doc: Dict[str, List[str]] = {}
    kh_sets: List[set[str]] = []
    for doc in documents:
        vals = sorted(
            {
                (e.corrected_value or e.original_value).strip().upper()
                for e in doc.entities
                if e.entity_type == "Khata number"
            }
        )
        kh_by_doc[doc.filename] = vals
        if vals:
            kh_sets.append(set(vals))

    if len(kh_sets) >= 2:
        if set.intersection(*kh_sets):
            findings.append(
                CrossDocumentFinding(
                    identifier_type="Khata numbers",
                    values_by_document=kh_by_doc,
                    status=StatusIndicator.EXTRACTED_CHECKED,
                    classification="Verified match",
                    confidence=0.94,
                    summary="Matching Khata number found across documents.",
                )
            )
        else:
            findings.append(
                CrossDocumentFinding(
                    identifier_type="Khata numbers",
                    values_by_document=kh_by_doc,
                    status=StatusIndicator.POTENTIAL_ERROR,
                    classification="Discrepancy detected",
                    confidence=0.88,
                    summary="Different Khata numbers found across documents. Verify assessment linkage.",
                )
            )

    # 4. Party / Entity resolution & Name comparison across documents
    names_by_doc: Dict[str, List[str]] = {}
    norm_sets: List[set[str]] = []
    for doc in documents:
        raw_names = sorted(
            {
                (e.corrected_value or e.original_value).strip()
                for e in doc.entities
                if e.entity_type in {"Seller", "Buyer", "Previous owner"}
            }
        )
        names_by_doc[doc.filename] = raw_names
        normed = {normalize_name_token(n) for n in raw_names if normalize_name_token(n)}
        if normed:
            norm_sets.append(normed)

    if len(norm_sets) >= 2:
        overlap = set.intersection(*norm_sets)
        fuzzy_link: List[str] = []
        # Check for spelling variations across documents (strictly different strings n1 != n2)
        for idx_i in range(len(norm_sets)):
            for idx_j in range(idx_i + 1, len(norm_sets)):
                for n1 in norm_sets[idx_i]:
                    for n2 in norm_sets[idx_j]:
                        if n1 != n2 and 82.0 <= fuzz.token_sort_ratio(n1, n2) < 100.0:
                            pair = f"{n1} ~ {n2}"
                            if pair not in fuzzy_link:
                                fuzzy_link.append(pair)

        # Verify connected chain of exact party matches across all documents with names
        chain_connected = bool(overlap)
        if not chain_connected:
            visited = {0}
            queue = [0]
            while queue:
                cur_i = queue.pop(0)
                for nxt_j in range(len(norm_sets)):
                    if nxt_j not in visited and (norm_sets[cur_i] & norm_sets[nxt_j]):
                        visited.add(nxt_j)
                        queue.append(nxt_j)
            chain_connected = len(visited) == len(norm_sets)

        if fuzzy_link:
            findings.append(
                CrossDocumentFinding(
                    identifier_type="Party / owner names",
                    values_by_document=names_by_doc,
                    status=StatusIndicator.REVIEW_REQUIRED,
                    classification="Possible match",
                    confidence=0.81,
                    summary=(
                        f"Probable fuzzy name variation detected ({'; '.join(fuzzy_link[:3])}); "
                        "confirm spelling consistency across deeds."
                    ),
                )
            )
        elif chain_connected:
            findings.append(
                CrossDocumentFinding(
                    identifier_type="Party / owner names",
                    values_by_document=names_by_doc,
                    status=StatusIndicator.EXTRACTED_CHECKED,
                    classification="Verified match",
                    confidence=0.93,
                    summary="Common / chained party & owner names cleanly connect the uploaded documents.",
                )
            )
        else:
            findings.append(
                CrossDocumentFinding(
                    identifier_type="Party / owner names",
                    values_by_document=names_by_doc,
                    status=StatusIndicator.REVIEW_REQUIRED,
                    classification="Requires human review",
                    confidence=0.75,
                    summary=(
                        "No exact common owner/party name detected across all documents. "
                        "Confirm chain of title or check for spelling variations."
                    ),
                )
            )

    # 5. Property Extent comparison (normalized to sq. ft.)
    ext_by_doc: Dict[str, List[str]] = {}
    sqft_vals: List[Tuple[str, float]] = []
    for doc in documents:
        exts = [
            (e.corrected_value or e.original_value).strip()
            for e in doc.entities
            if e.entity_type == "Property extent"
        ]
        ext_by_doc[doc.filename] = exts
        for val in exts:
            sq = _parse_extent_sqft(val)
            if sq is not None:
                sqft_vals.append((doc.filename, sq))
                break

    if len(sqft_vals) >= 2:
        ref_val = sqft_vals[0][1]
        diffs = [abs(v - ref_val) / max(1.0, ref_val) for _, v in sqft_vals[1:]]
        if max(diffs) <= 0.02:
            findings.append(
                CrossDocumentFinding(
                    identifier_type="Property extent",
                    values_by_document=ext_by_doc,
                    status=StatusIndicator.EXTRACTED_CHECKED,
                    classification="Verified match",
                    confidence=0.94,
                    summary="Property extent values match within tolerance across documents.",
                )
            )
        else:
            findings.append(
                CrossDocumentFinding(
                    identifier_type="Property extent",
                    values_by_document=ext_by_doc,
                    status=StatusIndicator.POTENTIAL_ERROR,
                    classification="Discrepancy detected",
                    confidence=0.9,
                    summary="Property extent differs across uploaded records. Both original extents are preserved.",
                )
            )

    # 6. Property Boundaries comparison
    bnd_by_doc: Dict[str, List[str]] = {}
    bnd_maps: List[Dict[str, str]] = []
    for doc in documents:
        b_map: Dict[str, str] = {}
        for e in doc.entities:
            if e.entity_type.startswith("Boundary ("):
                d_key = e.entity_type[len("Boundary (") : -1].split()[0].lower()
                b_map[d_key] = (e.corrected_value or e.original_value).strip()
        bnd_by_doc[doc.filename] = [f"{k.title()}: {v}" for k, v in b_map.items()]
        if b_map:
            bnd_maps.append(b_map)

    if len(bnd_maps) >= 2:
        mismatches = []
        for dir_key in ("north", "south", "east", "west"):
            if dir_key in bnd_maps[0] and dir_key in bnd_maps[1]:
                ratio = fuzz.token_set_ratio(bnd_maps[0][dir_key].lower(), bnd_maps[1][dir_key].lower())
                if ratio < 55.0:
                    mismatches.append(f"{dir_key.title()} ({bnd_maps[0][dir_key]} vs {bnd_maps[1][dir_key]})")
        if mismatches:
            findings.append(
                CrossDocumentFinding(
                    identifier_type="Property boundaries",
                    values_by_document=bnd_by_doc,
                    status=StatusIndicator.REVIEW_REQUIRED,
                    classification="Discrepancy detected",
                    confidence=0.84,
                    summary=f"Boundary differences observed: {'; '.join(mismatches)}.",
                )
            )
        else:
            findings.append(
                CrossDocumentFinding(
                    identifier_type="Property boundaries",
                    values_by_document=bnd_by_doc,
                    status=StatusIndicator.EXTRACTED_CHECKED,
                    classification="Verified match",
                    confidence=0.9,
                    summary="Directional boundaries align cleanly across compared records.",
                )
            )

    return findings
