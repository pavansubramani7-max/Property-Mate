"""Evidence-grounded AI Property Assistant (fast, non-advisory, 6-language aware).

Answers both:
1. Uploaded-document questions (summary, parties, survey numbers, registration,
   boundaries, errors, clauses, missing records, lawyer questions, full page search).
2. Normal / general Indian property-law questions (Sale Deed vs Agreement of Sale,
   Mother Deed, A/B/E Khata, EC Form 15/16, RTC/Pahani, Mutation, Sections, Buying checklist).
"""

from __future__ import annotations

import re
from typing import Dict, List

from rapidfuzz import fuzz

from database.models import SessionVerificationResult
from legal_knowledge.act_reference import STATUTORY_PROVISIONS
from legal_knowledge.rag_engine import hybrid_retrieve_and_rerank
from legal_knowledge.terminology import DEED_EXPLANATIONS, LEGAL_GLOSSARY
from nlp.translator import translate_text

GENERAL_PROPERTY_FAQ: List[tuple[tuple[str, ...], str]] = [
    (
        ("difference", "sale deed", "agreement"),
        "**Sale Deed vs Agreement of Sale:** An *Agreement of Sale* records the agreed price and conditions before transfer; it does NOT transfer ownership. A registered *Sale Deed* legally transfers ownership from seller to buyer under Section 54 of the Transfer of Property Act, 1882.",
    ),
    (
        ("khata", "a-khata", "b-khata", "e-khata"),
        "**A-Khata vs B-Khata vs E-Khata:** A-Khata is a regular municipal tax assessment for properties compliant with planning/conversion rules. B-Khata is a separate register used to collect tax for properties awaiting regularisation. E-Khata is a digital Khata record. **Critical rule:** Khata only records municipal tax assessment—it does NOT prove legal ownership or title.",
    ),
    (
        ("ec", "encumbrance", "form 15", "form 16"),
        "**Encumbrance Certificate (EC — Form 15 vs Form 16):** Form 15 lists registered sales, mortgages, or charges recorded at the Sub-Registrar office during the search period. Form 16 is a Nil-EC stating no registered encumbrances were found during that period. An EC covers only registered instruments in the searched date range.",
    ),
    (
        ("rtc", "pahani", "mutation"),
        "**RTC / Pahani & Mutation:** RTC (Record of Rights, Tenancy and Crops / Pahani) is a revenue record showing survey number, land extent, cultivator, and owner (khatedar). Mutation Register (MR) tracks revenue ownership updates after a sale, inheritance, or partition.",
    ),
    (
        ("checklist", "before buying", "what documents", "buy", "verify"),
        "**Core Documents to Verify Before Buying Property:** (1) Registered Sale Deed, (2) Mother / Parent Deed chain of title, (3) Up-to-date EC (15–30 years), (4) Latest Khata Certificate & Extract + Property Tax Receipt, (5) RTC / Pahani & DC Land Conversion Order (if formerly agricultural), (6) Sanctioned Building Plan / OC / RERA Certificate where applicable.",
    ),
    (
        ("stamp duty", "registration fee", "charges"),
        "**Stamp Duty & Registration Fee:** Stamp duty is a state tax paid on property instruments (Sale Deed, Gift Deed, Agreement) based on property guidance value or consideration, and registration fee is paid at the Sub-Registrar office under the Registration Act, 1908.",
    ),
    (
        ("dc conversion", "conversion", "agricultural", "non-agricultural"),
        "**DC Land Conversion (Section 95 KLR Act):** Before developing or buying agricultural land for residential/commercial use in Karnataka, official Deputy Commissioner conversion order is required; without it, municipal A-Khata is typically not issued.",
    ),
    (
        ("11e", "tippani", "phodi", "durasti", "survey sketch"),
        "**Survey Records (11E Sketch / Tippani / Phodi):** 11E Sketch is needed when transferring part of a survey number; Tippani is the original field measurement sketch; Phodi/Durasti records official subdivision and boundary rectification.",
    ),
    (
        ("rera",),
        "**RERA Registration:** Under Section 3 of RERA 2016, eligible real-estate projects must register with the State RERA authority before marketing or selling units.",
    ),
]

_STOPWORDS = {
    "what", "is", "are", "the", "this", "that", "in", "of", "for", "and", "or",
    "to", "a", "an", "about", "tell", "me", "my", "please", "can", "you", "show",
    "who", "where", "when", "which", "how", "any", "there", "document", "property",
}


def answer_property_question(
    question: str,
    session_res: SessionVerificationResult | None,
    preferred_language: str = "English",
) -> Dict[str, object]:
    """Answer uploaded-document or general property questions quickly and accurately."""
    q = (question or "").strip()
    if not q:
        return {
            "answer": "Ask anything about your uploaded property documents or Indian property terms.",
            "facts": [],
            "legal_notes": [],
            "sources": [],
            "uncertainty_note": "",
        }

    q_lower = q.lower()
    # Allow user to request a target language directly inside their chat message
    effective_lang = preferred_language
    for lang_label, keywords in (
        ("ಕನ್ನಡ (Kannada)", ("kannada", "ಕನ್ನಡ")),
        ("हिन्दी (Hindi)", ("hindi", "हिन्दी")),
        ("தமிழ் (Tamil)", ("tamil", "தமிழ்")),
        ("తెలుగు (Telugu)", ("telugu", "తెలుగు")),
        ("മലയാളം (Malayalam)", ("malayalam", "മലയാളം")),
    ):
        if any(kw in q_lower for kw in keywords):
            effective_lang = lang_label
            break

    facts: List[str] = []
    sources: List[str] = []
    legal_notes: List[str] = []

    # 0. Greeting / help check
    if re.fullmatch(r"(?i)(?:hi|hello|hey|namaste|namaskara|vanakkam|help|who are you|what can you do\??)[!.\s]*", q):
        greeting = (
            "Hello! I am your Property-Mate AI Chatbot. "
            "Ask me about any uploaded document (Seller, Buyer, Survey numbers, Extent, Registration, Spelling errors, Clauses, Missing records) "
            "or general property questions (Sale Deed vs Agreement, A-Khata vs B-Khata, EC Form 15/16, RTC/Pahani, Stamp Duty, RERA, Legal Sections)."
        )
        if effective_lang != "English":
            translated, _ = translate_text(greeting, effective_lang, protect_identifiers=True, use_neural_translation=True)
            greeting = f"{translated}\n\n*English:* {greeting}"
        return {
            "answer": greeting,
            "facts": [],
            "legal_notes": [],
            "sources": [],
            "uncertainty_note": "",
        }

    # 1. Grounded extraction from uploaded documents
    if session_res and session_res.documents:
        is_summary = any(w in q_lower for w in ("summary", "summarize", "summarise", "overview", "about", "explain this", "what is in"))
        is_safety = any(w in q_lower for w in ("safe to buy", "can i buy", "should i buy", "risk", "valid", "clear title", "legally"))
        if is_safety:
            legal_notes.append(
                "**Preliminary Verification Scope:** Property-Mate checks extracted text and consistency across supplied documents only. "
                "A green check does NOT guarantee clear title—always have a qualified advocate verify original deeds, 15–30 year EC, Khata/RTC, and local approvals."
            )
            for doc in session_res.documents:
                if doc.findings:
                    for fd in doc.findings[:5]:
                        facts.append(f"**Flag in {doc.filename} (Page {fd.page_number}):** {fd.field_name} — {fd.explanation}")
                if doc.khata_analysis and doc.khata_analysis.khata_type_detected == "B-Khata":
                    facts.append(f"**Khata warning ({doc.filename}):** B-Khata detected; verify DC Conversion and layout/building approvals.")
            if session_res.knowledge_graph and session_res.knowledge_graph.missing_recommended_docs:
                facts.append(
                    "**Missing supporting records:** "
                    + "; ".join(session_res.knowledge_graph.missing_recommended_docs[:4])
                )
        for doc in session_res.documents:
            if is_summary:
                sellers = [e.corrected_value or e.original_value for e in doc.entities if e.entity_type == "Seller"]
                buyers = [e.corrected_value or e.original_value for e in doc.entities if e.entity_type == "Buyer"]
                surveys = [s.normalized_number for s in doc.survey_numbers]
                facts.append(
                    f"**{doc.filename}** ({doc.selected_category}, {doc.primary_language}, {doc.page_count} page(s)): "
                    f"Seller: `{', '.join(sellers) or 'Not detected'}`; Buyer: `{', '.join(buyers) or 'Not detected'}`; "
                    f"Survey No(s): `{', '.join(surveys) or 'Not detected'}`; Findings: `{len(doc.findings)}`."
                )

            if is_summary or any(w in q_lower for w in ("seller", "vendor", "buyer", "purchaser", "owner", "people", "party", "parties", "witness", "name")):
                for ent in doc.entities:
                    if ent.entity_type in {"Seller", "Buyer", "Previous owner", "Witness"}:
                        facts.append(
                            f"**{ent.entity_type}:** `{ent.corrected_value or ent.original_value}` ({doc.filename}, Page {ent.page_number})"
                        )

            if is_summary or any(w in q_lower for w in ("survey", "subdivision", "land", "extent", "area", "size", "boundary", "boundaries", "village", "taluk", "district", "location", "address", "north", "south", "east", "west")):
                for sy in doc.survey_numbers:
                    facts.append(
                        f"**Survey number:** `{sy.normalized_number}` ({doc.filename}, Page {sy.page_number})"
                    )
                for ent in doc.entities:
                    if ent.entity_type in {"Property extent", "Property location", "Village", "Taluk", "District"} or ent.entity_type.startswith("Boundary"):
                        facts.append(
                            f"**{ent.entity_type}:** `{ent.corrected_value or ent.original_value}` ({doc.filename}, Page {ent.page_number})"
                        )

            if is_summary or any(w in q_lower for w in ("date", "registration", "reg", "sub-registrar", "sro", "price", "amount", "consideration", "khata", "cost", "value")):
                for ent in doc.entities:
                    if ent.entity_type in {"Document date", "Registration date", "Registration number", "Sub-registrar office", "Sale consideration", "Khata number"}:
                        facts.append(
                            f"**{ent.entity_type}:** `{ent.corrected_value or ent.original_value}` ({doc.filename}, Page {ent.page_number})"
                        )

            if any(w in q_lower for w in ("error", "mistake", "typo", "spelling", "mismatch", "issue", "problem", "discrepancy", "flag", "warning", "review")):
                if doc.findings:
                    for fd in doc.findings[:8]:
                        facts.append(
                            f"**{fd.field_name}** (Page {fd.page_number}): `{fd.extracted_text}` — {fd.explanation}"
                        )
                else:
                    facts.append(f"**{doc.filename}:** No spelling or field discrepancies flagged.")

            if any(w in q_lower for w in ("clause", "clauses", "terms", "condition", "indemnity", "possession", "encumbrance")):
                for cl in doc.clauses:
                    facts.append(
                        f"**{cl.clause_type}** (Page {cl.page_number}): {cl.explanation}"
                    )
                    sources.append(f"[{doc.filename} · Page {cl.page_number}] {cl.snippet[:160]}")

            # Direct line search + fuzzy match across all pages
            raw_tokens = [
                tok
                for tok in re.findall(r"[A-Za-z0-9/\u0C80-\u0CFF\u0900-\u097F\u0B80-\u0BFF\u0C00-\u0C7F\u0D00-\u0D7F]{2,}", q_lower)
                if tok not in _STOPWORDS
            ]
            if raw_tokens:
                scored_lines: List[tuple[int, int, str]] = []
                for page in doc.pages:
                    for line in (page.raw_text or "").splitlines():
                        line_clean = line.strip()
                        if len(line_clean) < 4:
                            continue
                        low_line = line_clean.lower()
                        exact_hits = sum(1 for t in raw_tokens if t in low_line)
                        if exact_hits > 0:
                            scored_lines.append((exact_hits * 100, page.page_number, line_clean))
                        elif len(q_lower) >= 5 and fuzz.partial_ratio(q_lower, low_line) >= 75:
                            scored_lines.append((75, page.page_number, line_clean))
                scored_lines.sort(key=lambda item: item[0], reverse=True)
                for _, pnum, ltxt in scored_lines[:4]:
                    sources.append(f"[{doc.filename} · Page {pnum}] {ltxt[:180]}")

            for ls in doc.legal_sections:
                if ls.section_number in q_lower or is_summary or (ls.act_name and any(t in ls.act_name.lower() for t in raw_tokens)):
                    legal_notes.append(
                        f"**Section {ls.section_number}** ({ls.act_name or 'Act not specified'}): {ls.plain_english_meaning}"
                    )

        if session_res.knowledge_graph and any(w in q_lower for w in ("missing", "need", "extra", "checklist", "question", "lawyer", "ask", "next")):
            for md in session_res.knowledge_graph.missing_recommended_docs:
                facts.append(f"**Missing recommended document:** {md}")
            for bq in session_res.knowledge_graph.buyer_questions:
                facts.append(f"**Verify with lawyer/seller:** {bq}")

        # Hybrid BM25 + TF-IDF Cosine Vector + Knowledge Graph Reranking retrieval
        rag_hits = hybrid_retrieve_and_rerank(q, session_res, top_k=4)
        for rc in rag_hits:
            clean_excerpt = rc.text.replace("\n", " ")[:180]
            sources.append(f"[{rc.document_name} · Page {rc.page_number} | RAG={rc.score:.2f}] {clean_excerpt}")

    # 2. General Indian property law & terminology knowledge base
    for keywords, explanation in GENERAL_PROPERTY_FAQ:
        if any(kw in q_lower for kw in keywords):
            legal_notes.append(explanation)

    for deed_name, info in DEED_EXPLANATIONS.items():
        if deed_name.lower() in q_lower:
            legal_notes.append(f"**{deed_name}:** {info['en']}")

    for (_, sec_no), entry in STATUTORY_PROVISIONS.items():
        if f"section {sec_no.lower()}" in q_lower or f"sec {sec_no.lower()}" in q_lower:
            legal_notes.append(f"**{entry['act']} — Section {sec_no}:** {entry['meaning']}")

    for term in LEGAL_GLOSSARY:
        if term["term"].lower() in q_lower:
            legal_notes.append(f"**{term['term']}:** {term['en']}")

    uncertainty_note = ""
    if not facts and not sources and not legal_notes:
        uncertainty_note = (
            "I could not find matching details in the currently loaded document(s) or legal glossary. "
            "Try asking about Seller/Buyer, Survey numbers, Extent, Dates, Spelling errors, Clauses, Missing documents, "
            "or general terms like Sale Deed, Khata, EC, RTC, or Section 54."
        )

    facts = list(dict.fromkeys(facts))[:10]
    sources = list(dict.fromkeys(sources))[:6]
    legal_notes = list(dict.fromkeys(legal_notes))[:5]

    parts: List[str] = []
    if facts:
        facts_block = "\n".join(f"- {f}" for f in facts)
        if effective_lang != "English":
            translated_facts, _ = translate_text(
                facts_block,
                effective_lang,
                protect_identifiers=True,
                use_neural_translation=True,
            )
            parts.append(f"**Extracted document facts ({effective_lang}):**\n{translated_facts}\n\n*English facts:*\n{facts_block}")
        else:
            parts.append("**Extracted document facts:**\n" + facts_block)
    if legal_notes:
        notes_block = "\n".join(f"- {n}" for n in legal_notes)
        if effective_lang != "English":
            translated_notes, _ = translate_text(
                notes_block,
                effective_lang,
                protect_identifiers=True,
                use_neural_translation=True,
            )
            parts.append(f"**Legal explanation ({effective_lang}):**\n{translated_notes}\n\n*English reference:*\n{notes_block}")
        else:
            parts.append(f"**Legal terminology & guidance (informational):**\n{notes_block}")
    if uncertainty_note:
        if effective_lang != "English":
            t_unc, _ = translate_text(
                uncertainty_note,
                effective_lang,
                protect_identifiers=True,
                use_neural_translation=True,
            )
            parts.append(f"{t_unc}\n\n*English:* {uncertainty_note}")
        else:
            parts.append(uncertainty_note)

    return {
        "answer": "\n\n".join(parts) if parts else "See supporting document evidence below.",
        "facts": facts,
        "legal_notes": legal_notes,
        "sources": sources,
        "uncertainty_note": uncertainty_note,
    }
