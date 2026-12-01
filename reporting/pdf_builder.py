"""Unicode-capable 6-language PDF builder with Executive Summary Sheet & PyMuPDF Story."""

from __future__ import annotations

import html
import io
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

import pymupdf

from core.model_registry import get_model_version
from core.summary_builder import build_executive_property_summary
from database.models import LawyerReviewRecord, SessionVerificationResult
from nlp.text_cleaner import reflow_pdf_paragraphs
from nlp.translator import resolve_lang_code, translate_text
from reporting.charts_svg import build_doc_coverage_svg, build_risk_bar_svg, build_timeline_svg
from validation.evidence_validator import validate_session_citations
from validation.risk_engine import compute_property_evidence_risk_index


def _find_font_archive() -> Optional[pymupdf.Archive]:
    for candidate in (Path(r"C:\Windows\Fonts"), Path("/usr/share/fonts")):
        if candidate.exists():
            return pymupdf.Archive(str(candidate))
    return None


def _esc(text: object) -> str:
    return html.escape(str(text or ""))


def _tr(
    text: str,
    target_language: str,
    report_mode: str,
    translate_numerals: bool = False,
    protected_values: List[str] | None = None,
    use_neural_translation: bool = True,
    translate_everything: bool = True,
) -> str:
    """Translate text cleanly according to report_mode and identifier policy."""
    if not text:
        return ""
    if report_mode == "Original-language" or (resolve_lang_code(target_language) == "en" and text.isascii()):
        return text

    protect = not translate_everything
    translated, _ = translate_text(
        text,
        target_language=target_language,
        protect_identifiers=protect,
        translate_numerals=translate_numerals or translate_everything,
        protected_values=protected_values if protect else None,
        use_neural_translation=use_neural_translation,
        transliterate_remaining_latin=translate_everything,
    )
    if report_mode == "Bilingual" and translated != text:
        return f"{translated} ({text})"
    return translated


def _pick_native_explanation(obj: object, lang_code: str, fallback_attr: str) -> str:
    """Prefer curated human legal translations stored directly on DeedAnalysis/KhataAnalysis."""
    attr_by_code = {
        "kn": "kannada_explanation",
        "hi": "hindi_explanation",
        "ta": "tamil_explanation",
        "te": "telugu_explanation",
        "ml": "malayalam_explanation",
    }
    target_attr = attr_by_code.get(lang_code)
    if target_attr:
        val = getattr(obj, target_attr, None)
        if val and str(val).strip():
            return str(val).strip()
    return str(getattr(obj, fallback_attr, "") or "").strip()


def build_pdf_report_bytes(
    session_res: SessionVerificationResult,
    report_mode: str = "Full Translated Report",
    report_version: int = 1,
    lawyer_reviews: Optional[List[LawyerReviewRecord]] = None,
    translate_numerals: bool = True,
    use_neural_translation: bool = True,
    translate_everything: bool = True,
    dossier: Optional[dict] = None,
    selected_sections: Optional[List[int]] = None,
) -> bytes:
    """Build Executive Property Summary + Chronology + Verification + Full Translated Document PDF."""
    validate_session_citations(session_res)
    lang = session_res.preferred_language or "English"
    lang_code = resolve_lang_code(lang)
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    full_mode = translate_everything and (lang_code != "en") and (report_mode != "Original-language")
    num_mode = translate_numerals or full_mode

    def t_lbl(s: str) -> str:
        return _esc(
            _tr(
                s,
                lang,
                report_mode,
                translate_numerals=num_mode,
                use_neural_translation=False,
                translate_everything=full_mode,
            )
        )

    def t_body(s: str, prot: List[str] | None = None) -> str:
        return _esc(
            _tr(
                s,
                lang,
                report_mode,
                translate_numerals=num_mode,
                protected_values=prot,
                use_neural_translation=use_neural_translation,
                translate_everything=full_mode,
            )
        )

    all_protected: List[str] = []
    if not full_mode:
        for d in session_res.documents:
            for e in d.entities:
                all_protected.append(e.corrected_value or e.original_value)
            for s in d.survey_numbers:
                all_protected.append(s.normalized_number)

    exec_sum = build_executive_property_summary(session_res)
    risk_idx = session_res.risk_index or compute_property_evidence_risk_index(session_res)

    parts: List[str] = [
        """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
        @page {
            margin: 18mm 14mm 18mm 14mm;
            @top-right { content: "PROPERTY-MATE ENTERPRISE · 7-SECTION MASTER DOSSIER"; font-family: "Times New Roman", serif; font-size: 7.5pt; color: #2F4A63; }
            @bottom-left { content: "Document-Evidence Intelligence · Not a Legal Title Guarantee"; font-family: "Times New Roman", serif; font-size: 7.5pt; color: #64748B; }
            @bottom-right { content: "Page " counter(page) " of " counter(pages); font-family: "Times New Roman", serif; font-size: 7.5pt; color: #131B2B; }
        }
        body { font-family: "Times New Roman", "Nirmala UI", "Noto Sans", serif; font-size: 9.2pt; color: #131B2B; line-height: 1.48; }
        .cover { border: 2px solid #2F4A63; border-top: 6px solid #131B2B; padding: 16px 20px; background: #CFEAE0; margin-bottom: 12px; border-radius: 6px; }
        .master-sec { border: 2px solid #2F4A63; border-left: 6px solid #131B2B; background: #F4F8FA; padding: 12px 15px; margin: 12px 0; border-radius: 4px; }
        .master-pill { background: #CFEAE0; border-left: 4px solid #2F4A63; padding: 7px 10px; margin: 6px 0 8px 0; font-weight: bold; color: #131B2B; }
        .toc-box { border: 1px solid #5B91A3; padding: 10px 14px; margin: 10px 0 14px 0; background: #FFFFFF; }
        h1 { color: #131B2B; font-size: 17pt; border-bottom: 2.5px solid #2F4A63; padding-bottom: 4px; margin-bottom: 5px; }
        h2 { color: #131B2B; font-size: 12pt; border-bottom: 1.5px solid #5B91A3; padding-bottom: 3px; margin-top: 14px; }
        h3 { color: #2F4A63; font-size: 10.5pt; margin-top: 10px; }
        table { width: 100%; border-spacing: 0; margin-top: 6px; margin-bottom: 10px; }
        th { color: #131B2B; background: #CFEAE0; border-top: 1.5px solid #2F4A63; border-bottom: 2px solid #2F4A63; text-align: left; padding: 5px 6px; font-size: 8.8pt; font-weight: bold; }
        td { border-bottom: 1px solid #C5D6DD; padding: 5px 6px; vertical-align: top; font-size: 8.6pt; }
        .green { color: #166534; font-weight: bold; }
        .notice { background: #F4F8FA; border-left: 4px solid #5B91A3; padding: 6px 10px; margin: 8px 0; color: #131B2B; }
        .pagebox { border-left: 3px solid #2F4A63; padding: 6px 10px; margin: 6px 0; font-size: 8.8pt; line-height: 1.55; }
        </style></head><body>"""
    ]

    # Cover Header, Investigation ID & 7-Section Master Dossier Table of Contents
    brand_title = t_lbl("Property-Mate") if full_mode else "PROPERTY-MATE ENTERPRISE"
    inv_id = (dossier or {}).get("investigation_id", f"INV-V{report_version}")
    suit_rec = str(((dossier or {}).get("suitability") or {}).get("recommendation") or risk_idx.risk_band)
    outcome_str = (dossier or {}).get("dossier_outcome", "DOCUMENTARY REVIEW COMPLETE — ISSUES REQUIRE VERIFICATION.")
    opt_secs = (dossier or {}).get("sections_optimized") or []
    canonical_secs = (dossier or {}).get("sections_15") or (dossier or {}).get("sections") or (dossier or {}).get("sections_10") or []
    master_sec_obj = next((s for s in opt_secs if s.get("is_master_section")), None)

    parts.append(
        f"<div class='cover'><h1>{brand_title} · 7-Section Master Intelligence Report</h1>"
        f"<p><strong>Investigation ID:</strong> {_esc(inv_id)} · <strong>Version:</strong> v{report_version} · <strong>Generated:</strong> {_esc(generated_at)}</p>"
        f"<p><strong>Master Recommendation:</strong> {_esc(suit_rec)} · <strong>Risk Band:</strong> {_esc(risk_idx.risk_band)}</p>"
        f"<p><strong>Outcome:</strong> {_esc(outcome_str)}</p></div>"
    )
    if master_sec_obj and master_sec_obj.get("master_highlight"):
        parts.append(
            f"<div class='master-sec'><h3>Section 7 Master Decision Headline</h3>"
            f"<div class='master-pill'>{t_body(str(master_sec_obj['master_highlight']).replace('**', ''), all_protected)}</div>"
            f"<p>{t_body(master_sec_obj.get('summary', ''), all_protected)}</p></div>"
        )
    parts.append(f"<h2>{t_lbl('Consolidated 7-Section Master Property Intelligence & Evidence Dossier')}</h2>")
    if opt_secs:
        opt_toc = "".join(f"<li><strong>Section {s['section_number']}:</strong> {_esc(s['title'])}</li>" for s in opt_secs)
        parts.append(
            f"<div class='toc-box'><strong>7 Core Intelligence Sections (Featuring Flagship Section 7 Master Synthesis)</strong>"
            f"<ul>{opt_toc}</ul></div>"
        )
    elif canonical_secs:
        keep_nums = set(selected_sections) if selected_sections else {s["section_number"] for s in canonical_secs}
        toc_items = "".join(f"<li>{_esc(s['title'])}</li>" for s in canonical_secs if s["section_number"] in keep_nums)
        parts.append(f"<div class='toc-box'><strong>Report Table of Contents ({len(keep_nums)} Sections Included)</strong><ul>{toc_items}</ul></div>")
    parts.append(
        "<table>"
        f"<tr><th>{t_lbl('Field')}</th><th>{t_lbl('Value')}</th></tr>"
        f"<tr><td>{t_lbl('Workspace')}</td><td>{t_body(session_res.workspace_name)}</td></tr>"
        f"<tr><td>{t_lbl('Report')}</td><td>{t_lbl(f'Version {report_version}')} · {t_lbl(generated_at)}</td></tr>"
        f"<tr><td>{t_lbl('Language')}</td><td>{t_lbl(report_mode)} · {_esc(lang)}</td></tr>"
        f"<tr><td>{t_lbl('Documents')}</td><td>{t_lbl(str(len(session_res.documents)))} · {t_lbl('Pages')}: {t_lbl(str(sum(d.page_count for d in session_res.documents)))}</td></tr>"
        f"<tr><td>Model / Risk Versions</td><td>{_esc(get_model_version('ner_extractor'))} · {_esc(risk_idx.model_version)} · {_esc(get_model_version('evidence_validator'))}</td></tr>"
        f"<tr><td>Evidence Risk Band</td><td><strong>{t_body(risk_idx.risk_band)}</strong></td></tr>"
        "</table>"
    )
    parts.append(
        f"<div class='notice'><strong>{t_lbl('Scope & Limitations Disclaimer')}:</strong> "
        f"{t_body('Property-Mate provides preliminary document intelligence, multilingual explanation, and cross-record consistency assistance. It does not certify clear ownership or replace legal due diligence.')}</div>"
    )

    # COMPLETE EXECUTIVE PROPERTY SUMMARY SHEET (Page 1 immediate fact sheet)
    parts.append(f"<h2>{t_lbl('Executive Property Summary Sheet')}</h2>")
    parts.append(
        "<table>"
        f"<tr><th>{t_lbl('Field')}</th><th>{t_lbl('Value')}</th></tr>"
        f"<tr><td><strong>{t_lbl('Category')}</strong></td><td>{t_body(exec_sum['document_types'])}</td></tr>"
        f"<tr><td><strong>{t_lbl('Language')}</strong></td><td>{t_body(exec_sum['source_languages'])}</td></tr>"
        f"<tr><td><strong>{t_lbl('Owner / Buyer / Declarant')}</strong></td><td><strong>{t_body(exec_sum['owners_buyers'], all_protected)}</strong></td></tr>"
        f"<tr><td><strong>{t_lbl('Seller / Previous Owner')}</strong></td><td><strong>{t_body(exec_sum['sellers_previous_owners'], all_protected)}</strong></td></tr>"
        f"<tr><td><strong>{t_lbl('Witnesses / Advocate / Notary')}</strong></td><td>{t_body(exec_sum['witnesses_officers'], all_protected)}</td></tr>"
        f"<tr><td><strong>{t_lbl('Survey number')}</strong></td><td class='green'>{t_lbl(exec_sum['survey_numbers']) if full_mode else _esc(exec_sum['survey_numbers'])}</td></tr>"
        f"<tr><td><strong>{t_lbl('Property extent')}</strong></td><td>{t_body(exec_sum['property_extent'], all_protected)}</td></tr>"
        f"<tr><td><strong>{t_lbl('Sale consideration')}</strong></td><td><strong>{t_body(exec_sum['consideration_amount'], all_protected)}</strong></td></tr>"
        f"<tr><td><strong>{t_lbl('Key Document & Registration Nos.')}</strong></td><td>{t_body(exec_sum['registration_refs'], all_protected)}</td></tr>"
        f"<tr><td><strong>{t_lbl('Khata / PID / Assessment')}</strong></td><td>{t_body(exec_sum['khata_pid'], all_protected)}</td></tr>"
        f"<tr><td><strong>{t_lbl('Full Location Address')}</strong></td><td>{t_body(exec_sum['full_location'], all_protected)}</td></tr>"
        f"<tr><td><strong>{t_lbl('Encumbrance & Dispute Status')}</strong></td><td>{t_body(exec_sum['encumbrance_status'], all_protected)}</td></tr>"
        "</table>"
    )

    # All Important Dates Table (with context roles!)
    if exec_sum["labeled_dates"]:
        parts.append(f"<h3>{t_lbl('All Important Dates Identified')}</h3>")
        parts.append(
            f"<table><tr><th>{t_lbl('Date Role / Meaning')}</th><th>{t_lbl('Date')}</th><th>{t_lbl('Page')}</th></tr>"
        )
        for d_role, d_val, d_pg in exec_sum["labeled_dates"]:
            parts.append(
                f"<tr><td>{t_lbl(d_role)}</td><td><strong>{t_lbl(d_val)}</strong></td>"
                f"<td>{t_lbl('Page')} {t_lbl(str(d_pg))}</td></tr>"
            )
        parts.append("</table>")

    # 4-Side Boundaries Summary
    if exec_sum["boundaries"]:
        parts.append(f"<h3>{t_lbl('Property Boundaries (Chakbandi)')}</h3>")
        parts.append(f"<table><tr><th>{t_lbl('Field')}</th><th>{t_lbl('Value')}</th></tr>")
        for b_dir, b_val in exec_sum["boundaries"].items():
            parts.append(f"<tr><td>{t_lbl(b_dir)}</td><td>{t_body(b_val, all_protected)}</td></tr>")
        parts.append("</table>")

    # Key Takeaways Bullet Summary
    parts.append(f"<h3>{t_lbl('Key Takeaways & Document Overview')}</h3><ul>")
    for tk in exec_sum["takeaways"]:
        parts.append(f"<li>{t_body(tk, all_protected)}</li>")
    parts.append("</ul>")

    # PRIMARY CORE REPORT: Complete 7-Section Master Intelligence Dossier (Front & Center)
    if opt_secs:
        parts.append("<h2>7-Section Master Intelligence &amp; Cross-Document Comparison Dossier</h2>")
        for s_opt in opt_secs:
            is_master = bool(s_opt.get("is_master_section"))
            sec_hdr = f"Section {s_opt['section_number']}: {s_opt['title']}"
            if is_master:
                parts.append(f"<div class='master-sec'><h3>{_esc(sec_hdr)}</h3>")
                if s_opt.get("master_highlight"):
                    parts.append(f"<div class='master-pill'>{t_body(str(s_opt['master_highlight']).replace('**', ''), all_protected)}</div>")
                parts.append(f"<p>{t_body(s_opt.get('summary', ''), all_protected)}</p></div>")
            else:
                parts.append(f"<h3>{_esc(sec_hdr)}</h3>")
                parts.append(f"<p>{t_body(s_opt.get('summary', ''), all_protected)}</p>")
            for tb in s_opt.get("tables") or []:
                tb_rows = tb.get("rows") or []
                if not tb_rows or not isinstance(tb_rows[0], dict):
                    continue
                tb_title = str(tb.get("title", ""))
                if tb_title:
                    parts.append(f"<p><strong>{_esc(tb_title)}</strong></p>")
                cols = list(tb_rows[0].keys())[:8]
                parts.append("<table><tr>" + "".join(f"<th>{_esc(c)}</th>" for c in cols) + "</tr>")
                for row in tb_rows[:55]:
                    parts.append("<tr>" + "".join(f"<td>{t_body(str(row.get(c, ''))[:480], all_protected)}</td>" for c in cols) + "</tr>")
                parts.append("</table>")

    # Statutory Closing Costs, Stamp Duty & Tax Outflow Schedule
    sc_pdf = (dossier or {}).get("statutory_costs") or {}
    if float(sc_pdf.get("consideration_inr", 0.0) or 0.0) > 0:
        parts.append("<h2>Statutory Stamp Duty, Registration Fee &amp; Sec. 194-IA TDS Schedule</h2>")
        parts.append("<table><tr><th>Statutory Component</th><th>Amount</th><th>Rate / Provision</th></tr>")
        parts.append(f"<tr><td>Declared Consideration</td><td>Rs. {float(sc_pdf.get('consideration_inr', 0.0)):,.0f}</td><td>Sec. 54 Transfer of Property Act</td></tr>")
        parts.append(f"<tr><td>Stamp Duty Estimate</td><td>Rs. {float(sc_pdf.get('stamp_duty_inr', 0.0)):,.0f}</td><td>{_esc(str(sc_pdf.get('stamp_duty_rate_label', 'State Rate')))}</td></tr>")
        parts.append(f"<tr><td>Registration Fee</td><td>Rs. {float(sc_pdf.get('registration_fee_inr', 0.0)):,.0f}</td><td>Registration Act</td></tr>")
        parts.append(f"<tr><td>Total Govt Closing Outflow</td><td><strong>Rs. {float(sc_pdf.get('estimated_total_govt_outflow_inr', 0.0)):,.0f}</strong></td><td>Combined Statutory Outflow</td></tr>")
        if sc_pdf.get("tds_applicable"):
            parts.append(f"<tr><td>Sec. 194-IA 1% TDS</td><td>Rs. {float(sc_pdf.get('tds_194ia_inr', 0.0)):,.0f}</td><td>Challan Form 26QB Mandatory (&gt;= Rs. 50L)</td></tr>")
        parts.append("</table>")

    # Formal Seller Legal Requisition Draft
    req_txt = (dossier or {}).get("legal_requisition_text") or ""
    if req_txt.strip():
        parts.append("<h2>Buyer Legal Requisition Notice Draft (For Advocate Review)</h2>")
        parts.append("<div class='pagebox'>" + "<br/>".join(_esc(ln) for ln in req_txt.splitlines()[:65]) + "</div>")

    # Verbatim Evidence Traceability Register
    ev_recs = (dossier or {}).get("evidence_records") or []
    if ev_recs:
        parts.append("<h2>Source-Linked Verbatim Evidence Register</h2>")
        parts.append("<table><tr><th>Evidence ID</th><th>Document &amp; Page</th><th>Entity / Event</th><th>Verbatim Source Passage</th><th>Verification Status</th></tr>")
        for ev in ev_recs[:65]:
            parts.append(
                f"<tr><td><code>{_esc(str(ev.get('evidence_id', '-')))}</code></td>"
                f"<td>{_esc(str(ev.get('source_document', '-')))} (p.{_esc(str(ev.get('page_number', 1)))})</td>"
                f"<td>{_esc(str(ev.get('related_entity', '-')))}</td>"
                f"<td>{t_body(str(ev.get('exact_passage', '-'))[:280], all_protected)}</td>"
                f"<td>{_esc(str(ev.get('verification_status', '-')))}</td></tr>"
            )
        parts.append("</table>")

    # 1. Forensic Document Inventory & Supporting Appendix
    parts.append(f"<h2>{t_lbl('1')}. {t_lbl('Executive Summary & Document Inventory')}</h2>")
    parts.append(
        "<table>"
        f"<tr><th>{t_lbl('Document')}</th><th>{t_lbl('Category')}</th><th>{t_lbl('Language')}</th><th>{t_lbl('Pages')}</th></tr>"
    )
    for d in session_res.documents:
        parts.append(
            f"<tr><td>{_esc(d.filename)}</td>"
            f"<td>{t_lbl(d.selected_category)} ({t_lbl(f'{d.category_confidence:.0%}')})</td>"
            f"<td>{t_lbl(d.primary_language)}</td>"
            f"<td>{t_lbl(str(d.page_count))}</td></tr>"
        )
    parts.append("</table>")

    # 2. Cross-Document Comparison
    if session_res.cross_document_findings:
        parts.append(f"<h2>{t_lbl('2')}. {t_lbl('Cross-Document Comparison')}</h2>")
        parts.append(
            f"<table><tr><th>{t_lbl('Field')}</th><th>{t_lbl('Status')}</th><th>{t_lbl('Summary')}</th></tr>"
        )
        for cf in session_res.cross_document_findings:
            parts.append(
                f"<tr><td>{t_lbl(cf.identifier_type)}</td>"
                f"<td>{t_lbl(cf.status.value)}</td>"
                f"<td>{t_body(cf.summary, all_protected)}</td></tr>"
            )
        parts.append("</table>")

    # 3. Chronology & Evidence Summary
    kg = session_res.knowledge_graph
    if kg and kg.chronology:
        parts.append(f"<h2>{t_lbl('3')}. {t_lbl('Ownership & Transaction Chronology')}</h2>")
        parts.append(
            f"<table><tr><th>{t_lbl('Date')}</th><th>{t_lbl('Document')}</th><th>{t_lbl('Parties')}</th><th>{t_lbl('Registration number')}</th><th>{t_lbl('Summary')}</th></tr>"
        )
        for ev in kg.chronology:
            parts.append(
                f"<tr><td>{t_body(ev.event_date)}</td>"
                f"<td>{_esc(ev.document_name)} ({t_lbl(ev.event_type)})</td>"
                f"<td>{t_body(ev.parties, all_protected)}</td>"
                f"<td>{t_body(ev.registration_ref or 'Unknown')}</td>"
                f"<td>{t_body(ev.summary + (' ' + ev.evidence_excerpt[:140] if ev.evidence_excerpt else ''), all_protected)}</td></tr>"
            )
        parts.append("</table>")

    # 4. Per-Document Detailed Intelligence
    for idx, d in enumerate(session_res.documents, start=1):
        doc_title = _esc(d.filename)
        parts.append(f"<h2>{t_lbl('Document')} {t_lbl(str(idx))}: {doc_title} ({t_lbl(d.selected_category)})</h2>")

        party_ents = [e for e in d.entities if e.entity_type in {"Seller", "Buyer", "Previous owner", "Witness"}]
        parts.append(f"<h3>{t_lbl('Extracted Parties')}</h3>")
        if party_ents:
            parts.append(
                f"<table><tr><th>{t_lbl('Role')}</th><th>{t_lbl('Original')}</th><th>{t_lbl('Active')}</th><th>{t_lbl('Page')}</th></tr>"
            )
            for e in party_ents:
                orig_disp = t_body(e.original_value) if full_mode else _esc(e.original_value)
                act_disp = t_body(e.corrected_value or e.original_value) if full_mode else _esc(e.corrected_value or e.original_value)
                parts.append(
                    f"<tr><td>{t_lbl(e.entity_type)}</td><td>{orig_disp}</td>"
                    f"<td>{act_disp}</td><td>{t_lbl('Page')} {t_lbl(str(e.page_number))}</td></tr>"
                )
            parts.append("</table>")
        else:
            parts.append(f"<p>{t_lbl('None')}</p>")

        parts.append(f"<h3>{t_lbl('Property Identity & Survey Numbers')}</h3>")
        if d.survey_numbers:
            parts.append(
                f"<table><tr><th>{t_lbl('Survey number')}</th><th>{t_lbl('Subdivision')}</th><th>{t_lbl('Page')}</th><th>{t_lbl('Evidence')}</th></tr>"
            )
            for sy in d.survey_numbers:
                sy_num = t_lbl(sy.normalized_number) if full_mode else _esc(sy.normalized_number)
                sy_sub = t_lbl(sy.subdivision) if (full_mode and sy.subdivision) else _esc(sy.subdivision or "-")
                parts.append(
                    f"<tr><td class='green'>{sy_num}</td>"
                    f"<td>{sy_sub}</td>"
                    f"<td>{t_lbl('Page')} {t_lbl(str(sy.page_number))}</td>"
                    f"<td>{t_body(sy.context_snippet[:140], all_protected)}</td></tr>"
                )
            parts.append("</table>")

        parts.append(f"<h3>{t_lbl('Deed, Khata, EC & Clause Intelligence')}</h3>")
        if d.deed_analysis:
            native_deed_exp = _pick_native_explanation(d.deed_analysis, lang_code, "purpose_explanation")
            if native_deed_exp == d.deed_analysis.purpose_explanation:
                parts.append(f"<p>{t_body(native_deed_exp, all_protected)}</p>")
            else:
                parts.append(f"<p>{t_lbl(native_deed_exp)}</p>")
        if d.khata_analysis:
            native_khata_exp = _pick_native_explanation(d.khata_analysis, lang_code, "explanation")
            khata_body = (
                t_body(native_khata_exp, all_protected)
                if native_khata_exp == d.khata_analysis.explanation
                else _esc(native_khata_exp)
            )
            parts.append(
                f"<p><strong>{t_lbl(d.khata_analysis.khata_type_detected or 'Khata')}:</strong> "
                f"{khata_body} {t_body(d.khata_analysis.critical_rule_note, all_protected)}</p>"
            )
        if d.clauses:
            parts.append(
                f"<table><tr><th>{t_lbl('Clause')}</th><th>{t_lbl('Page')}</th><th>{t_lbl('Summary')}</th></tr>"
            )
            for cl in d.clauses:
                parts.append(
                    f"<tr><td>{t_lbl(cl.clause_type)}</td><td>{t_lbl('Page')} {t_lbl(str(cl.page_number))}</td>"
                    f"<td>{t_body(cl.explanation, all_protected)}</td></tr>"
                )
            parts.append("</table>")

        parts.append(f"<h3>{t_lbl('Possible Discrepancies & Missing Information')}</h3>")
        if d.findings:
            parts.append(
                f"<table><tr><th>{t_lbl('Field')}</th><th>{t_lbl('Extracted')}</th><th>{t_lbl('Page')}</th><th>{t_lbl('Notes')}</th></tr>"
            )
            for fd in d.findings:
                if not fd.evidence_verified:
                    continue
                ext_disp = t_body(fd.extracted_text) if full_mode else _esc(fd.extracted_text)
                parts.append(
                    f"<tr><td>{t_lbl(fd.field_name)} ({t_lbl(fd.discrepancy_classification)})</td>"
                    f"<td>{ext_disp}</td>"
                    f"<td>{t_lbl('Page')} {t_lbl(str(fd.page_number))}</td>"
                    f"<td>{t_body(fd.explanation, all_protected)}</td></tr>"
                )
            parts.append("</table>")
        else:
            parts.append(f"<p>{t_lbl('None')}</p>")

    # Embedded real-data SVG charts: Risk Index + Coverage + Timeline
    parts.append(f"<h2>{t_lbl('Property')} Analytics &amp; Evidence Graphs</h2>")
    parts.append(f"<div style='margin:6px 0;'>{build_risk_bar_svg(risk_idx)}</div>")
    parts.append(f"<div style='margin:6px 0;'>{build_doc_coverage_svg(session_res.documents)}</div>")
    if kg and kg.chronology:
        parts.append(f"<div style='margin:6px 0;'>{build_timeline_svg(kg.chronology)}</div>")

    # Section: Mortgage & Loan + Encumbrance + Domain Intelligence (Sec. 58 TPA & 12 Domain Engines)
    parts.append("<h2>Mortgage, Encumbrance, Lease, Easement &amp; Litigation Intelligence</h2>")
    for d in session_res.documents:
        if d.mortgage_analysis:
            ma = d.mortgage_analysis
            parts.append(
                f"<p><strong>{_esc(d.filename)} — {t_lbl('Mortgage')}:</strong> "
                f"{t_body(', '.join(ma.mortgage_types_detected) if ma.is_mortgage_related else ma.closure_or_release_evidence, all_protected)} "
                f"({t_body(ma.status_note, all_protected)})</p>"
            )
        active_doms = [dom for dom in d.domain_engines if dom.applicable and dom.engine_name != "Mortgage Intelligence"]
        if active_doms:
            parts.append("<ul>")
            for dom in active_doms:
                parts.append(
                    f"<li><strong>{_esc(dom.engine_name)}:</strong> {t_body(dom.summary, all_protected)} "
                    f"[{_esc(', '.join(dom.statutory_references))}]</li>"
                )
            parts.append("</ul>")

    # Section: Document Integrity Screening & Risk Factors
    parts.append("<h2>Document Integrity Screening &amp; Property Evidence Risk Breakdown</h2>")
    parts.append("<table><tr><th>Document</th><th>SHA-256 Digest</th><th>Signature Screening</th><th>Visual Anomaly</th></tr>")
    for d in session_res.documents:
        if d.integrity:
            parts.append(
                f"<tr><td>{_esc(d.filename)}</td><td><code>{_esc(d.integrity.sha256_hex[:24])}...</code></td>"
                f"<td>{_esc(d.integrity.signature_validation_status)}</td>"
                f"<td>{_esc(str(d.integrity.visual_anomaly_score))}</td></tr>"
            )
    parts.append("</table>")
    parts.append(f"<div class='notice'><strong>Risk Index Disclaimer:</strong> {t_body(risk_idx.disclaimer)}</div>")
    if risk_idx.factors:
        parts.append("<table><tr><th>Category</th><th>Severity</th><th>Points</th><th>Finding</th><th>Reference</th></tr>")
        for rf in risk_idx.factors:
            parts.append(
                f"<tr><td>{t_lbl(rf.category)}</td><td>{_esc(rf.severity)}</td><td>{_esc(str(rf.score_contribution))}</td>"
                f"<td>{t_body(rf.finding, all_protected)}</td><td>{_esc(rf.evidence_reference)}</td></tr>"
            )
        parts.append("</table>")

    # 5. Missing docs & Buyer questions
    if kg and (kg.missing_recommended_docs or kg.buyer_questions):
        parts.append(f"<h2>{t_lbl('4')}. {t_lbl('Recommended Additional Records & Questions for Lawyer')}</h2><ul>")
        for rec in kg.missing_recommended_docs:
            parts.append(f"<li>{t_body(rec, all_protected)}</li>")
        for q in kg.buyer_questions:
            parts.append(f"<li>{t_body(q, all_protected)}</li>")
        parts.append("</ul>")

    # 6. Lawyer Reviews
    parts.append(f"<h2>{t_lbl('5')}. {t_lbl('Lawyer Review & Professional Comments')}</h2>")
    if lawyer_reviews:
        parts.append(
            f"<table><tr><th>{t_lbl('Reviewer')}</th><th>{t_lbl('Decision')}</th><th>{t_lbl('Comment')}</th><th>{t_lbl('Version')}</th></tr>"
        )
        for lr in lawyer_reviews:
            parts.append(
                f"<tr><td>{t_body(lr.reviewer_username)}</td><td>{t_lbl(lr.lawyer_decision)}</td>"
                f"<td>{t_body(lr.lawyer_comment, all_protected)}</td><td>{t_lbl(f'Version {lr.report_version}')}</td></tr>"
            )
        parts.append("</table>")
    else:
        parts.append(f"<p>{t_body('No human lawyer review entries have been recorded on this report version yet.')}</p>")

    # Render Complete Canonical 15-Section Property Intelligence Appendix when provided
    canonical_secs = (dossier or {}).get("sections_15") or (dossier or {}).get("sections") or (dossier or {}).get("sections_10") or []
    if canonical_secs:
        keep_nums = set(selected_sections) if selected_sections else {s["section_number"] for s in canonical_secs}
        parts.append("<h2>Complete 15-Section Reference Appendix</h2>")
        for sec in canonical_secs:
            if sec["section_number"] not in keep_nums:
                continue
            parts.append(f"<h3>{_esc(sec['title'])}</h3>")
            parts.append(f"<p>{t_body(sec.get('summary', ''), all_protected)}</p>")
            if sec.get("key_points"):
                parts.append("<ul>" + "".join(f"<li>{t_body(kp, all_protected)}</li>" for kp in sec["key_points"] if kp) + "</ul>")
            if sec.get("warnings"):
                parts.append(f"<div class='notice'><strong>Verification Alerts:</strong> {t_body('; '.join(sec['warnings']), all_protected)}</div>")
            t_rows = sec.get("table_rows") or []
            if t_rows and isinstance(t_rows[0], dict):
                hdrs = list(t_rows[0].keys())[:8]
                parts.append("<table><tr>" + "".join(f"<th>{_esc(h)}</th>" for h in hdrs) + "</tr>")
                for row in t_rows[:45]:
                    parts.append("<tr>" + "".join(f"<td>{t_body(str(row.get(h, ''))[:280], all_protected)}</td>" for h in hdrs) + "</tr>")
                parts.append("</table>")

    # 7. Full Reflowed & Translated Document Text (Page by Page)
    if report_mode != "Original-language" and (
        lang_code != "en" or any(not d.primary_language.startswith("English") for d in session_res.documents)
    ):
        parts.append(f"<h2>{t_lbl('6')}. {t_lbl('Full Translated Document Text')} ({_esc(lang)})</h2>")
        for d in session_res.documents:
            parts.append(f"<h3>{_esc(d.filename)}</h3>")
            for pg in d.pages:
                raw_txt = reflow_pdf_paragraphs(pg.raw_text or "")
                if not raw_txt:
                    continue
                translated_page, _ = translate_text(
                    raw_txt,
                    target_language=lang,
                    protect_identifiers=not full_mode,
                    translate_numerals=num_mode,
                    protected_values=all_protected if not full_mode else None,
                    use_neural_translation=use_neural_translation,
                    transliterate_remaining_latin=full_mode,
                )
                parts.append(f"<p><strong>{t_lbl('Page')} {t_lbl(str(pg.page_number))}</strong></p>")
                page_html = "<br/>".join(_esc(line) for line in translated_page.splitlines())
                parts.append(f"<div class='pagebox'>{page_html}</div>")

    parts.append("</body></html>")
    html_doc = "\n".join(parts)

    archive = _find_font_archive()
    story = pymupdf.Story(html=html_doc, archive=archive)
    buf = io.BytesIO()
    writer = pymupdf.DocumentWriter(buf)
    mediabox = pymupdf.paper_rect("a4")
    where = mediabox + (36, 36, -36, -36)
    more = True
    while more:
        dev = writer.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(dev, None)
        writer.end_page()
    writer.close()
    return buf.getvalue()
