"""Evidence-backed Property Knowledge Graph, missing-doc checklist, and buyer questions."""

from __future__ import annotations

from typing import Dict, List

from database.models import (
    DocumentAnalysisResult,
    KnowledgeGraphEdge,
    KnowledgeGraphNode,
    PropertyKnowledgeGraph,
)
from utils.text_utils import detect_present_categories
from validation.chronology_builder import build_chronology


def build_property_knowledge_graph(
    documents: List[DocumentAnalysisResult],
    workspace_name: str = "Active Property",
) -> PropertyKnowledgeGraph:
    """Build a traceable Property Knowledge Graph without speculative entity merging."""
    nodes: Dict[str, KnowledgeGraphNode] = {}
    edges: List[KnowledgeGraphEdge] = []

    prop_id = "prop_root"
    nodes[prop_id] = KnowledgeGraphNode(
        node_id=prop_id,
        node_type="Property",
        label=workspace_name,
        source_document=documents[0].filename if documents else "Workspace",
        page_number=1,
    )

    present_categories = detect_present_categories(documents)

    for doc in documents:
        doc_node_id = f"doc_{doc.doc_id}"
        nodes[doc_node_id] = KnowledgeGraphNode(
            node_id=doc_node_id,
            node_type="Document",
            label=f"{doc.filename} ({doc.selected_category})",
            source_document=doc.filename,
            page_number=1,
        )
        edges.append(
            KnowledgeGraphEdge(
                source_id=doc_node_id,
                target_id=prop_id,
                relation="CONCERNS_PROPERTY",
                source_document=doc.filename,
                page_number=1,
                evidence_snippet=f"Uploaded as {doc.selected_category}",
            )
        )

        for sy in doc.survey_numbers:
            sy_id = f"sy_{sy.normalized_number.upper()}"
            if sy_id not in nodes:
                nodes[sy_id] = KnowledgeGraphNode(
                    node_id=sy_id,
                    node_type="SurveyNumber",
                    label=f"Survey {sy.normalized_number}",
                    source_document=doc.filename,
                    page_number=sy.page_number,
                )
            edges.append(
                KnowledgeGraphEdge(
                    source_id=doc_node_id,
                    target_id=sy_id,
                    relation="REFERS_TO_SURVEY",
                    source_document=doc.filename,
                    page_number=sy.page_number,
                    evidence_snippet=sy.context_snippet[:120],
                )
            )

        for ent in doc.entities:
            val = (ent.corrected_value or ent.original_value).strip()
            if ent.entity_type in {"Seller", "Buyer", "Previous owner", "Witness"}:
                p_id = f"person_{doc.doc_id}_{ent.entity_id}"
                nodes[p_id] = KnowledgeGraphNode(
                    node_id=p_id,
                    node_type="Person",
                    label=f"{val} ({ent.entity_type})",
                    source_document=doc.filename,
                    page_number=ent.page_number,
                )
                rel_map = {
                    "Seller": "SELLER_IN",
                    "Buyer": "BUYER_IN",
                    "Previous owner": "PREVIOUS_OWNER_IN",
                    "Witness": "WITNESS_IN",
                }
                edges.append(
                    KnowledgeGraphEdge(
                        source_id=p_id,
                        target_id=doc_node_id,
                        relation=rel_map[ent.entity_type],
                        source_document=doc.filename,
                        page_number=ent.page_number,
                        evidence_snippet=ent.context_snippet[:120],
                    )
                )
            elif ent.entity_type == "Khata number":
                k_id = f"khata_{val.upper()}"
                if k_id not in nodes:
                    nodes[k_id] = KnowledgeGraphNode(
                        node_id=k_id,
                        node_type="KhataRecord",
                        label=f"Khata {val}",
                        source_document=doc.filename,
                        page_number=ent.page_number,
                    )
                edges.append(
                    KnowledgeGraphEdge(
                        source_id=doc_node_id,
                        target_id=k_id,
                        relation="HAS_KHATA",
                        source_document=doc.filename,
                        page_number=ent.page_number,
                        evidence_snippet=ent.context_snippet[:120],
                    )
                )
            elif ent.entity_type == "Registration number":
                r_id = f"reg_{val.upper()}"
                if r_id not in nodes:
                    nodes[r_id] = KnowledgeGraphNode(
                        node_id=r_id,
                        node_type="RegistrationRef",
                        label=f"Reg. {val}",
                        source_document=doc.filename,
                        page_number=ent.page_number,
                    )
                edges.append(
                    KnowledgeGraphEdge(
                        source_id=doc_node_id,
                        target_id=r_id,
                        relation="REGISTERED_AS",
                        source_document=doc.filename,
                        page_number=ent.page_number,
                        evidence_snippet=ent.context_snippet[:120],
                    )
                )

    # Recommended missing documents checklist
    missing_docs: List[str] = []
    if not any("mother" in c or "parent" in c for c in present_categories):
        missing_docs.append("Mother Deed / Parent Deed (to verify historical chain of title prior to current sale)")
    if not any("encumbrance" in c or "ec" in c for c in present_categories):
        missing_docs.append("Encumbrance Certificate — Form 15 / Form 16 (covering 15–30 years up to date)")
    if not any("khata" in c for c in present_categories):
        missing_docs.append("Latest Khata Certificate & Khata Extract (A-Khata / E-Khata verification)")
    if not any("tax" in c for c in present_categories):
        missing_docs.append("Latest Property Tax Paid Receipt")
    if not any("rtc" in c or "pahani" in c or "conversion" in c for c in present_categories):
        missing_docs.append("RTC / Pahani & DC Land Conversion Order (if originally agricultural land)")

    # Actionable buyer questions derived strictly from observed findings
    questions: List[str] = []
    for doc in documents:
        for fd in doc.findings:
            if fd.finding_type == "spelling_mismatch":
                questions.append(
                    f"Ask seller/advocate to clarify the name variation '{fd.extracted_text}' vs '{fd.reference_text}' "
                    f"found in {doc.filename} (Page {fd.page_number})."
                )
        if doc.khata_analysis and doc.khata_analysis.khata_type_detected == "B-Khata":
            questions.append(
                f"{doc.filename} mentions B-Khata: ask for DC Conversion Order (Sec. 95 KLR Act) and sanctioned layout/building approval."
            )
        if not doc.category_match:
            questions.append(
                f"Verify why {doc.filename} was uploaded as '{doc.selected_category}' while its contents resemble '{doc.detected_category}'."
            )
    if missing_docs:
        questions.append(
            "Request certified copies of the missing supporting records listed in the Missing Document Checklist before paying an advance."
        )

    return PropertyKnowledgeGraph(
        nodes=list(nodes.values()),
        edges=edges,
        chronology=build_chronology(documents),
        missing_recommended_docs=missing_docs,
        buyer_questions=list(dict.fromkeys(questions)),
    )
