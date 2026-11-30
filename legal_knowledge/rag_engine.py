"""Hybrid Lexical (BM25) + Vector (TF-IDF Cosine) + Knowledge Graph Reranker RAG Engine."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Set

from database.models import PropertyKnowledgeGraph, SessionVerificationResult

_STOPWORDS: Set[str] = {
    "what", "is", "are", "the", "this", "that", "in", "of", "for", "and", "or",
    "to", "a", "an", "about", "tell", "me", "my", "please", "can", "you", "show",
    "who", "where", "when", "which", "how", "any", "there", "document", "property",
}


@dataclass
class EvidenceChunk:
    chunk_id: str
    document_name: str
    page_number: int
    text: str
    tags: Set[str] = field(default_factory=set)
    score: float = 0.0


def _tokenize(text: str) -> List[str]:
    return [
        w
        for w in re.findall(r"[A-Za-z0-9/\u0900-\u0D7F]+", (text or "").lower())
        if len(w) >= 2 and w not in _STOPWORDS
    ]


def build_evidence_chunks(
    session_res: SessionVerificationResult,
    max_chunk_chars: int = 480,
) -> List[EvidenceChunk]:
    """Chunk pages into evidence-aware passages retaining page, entity, and survey tags."""
    chunks: List[EvidenceChunk] = []
    for doc in session_res.documents:
        for pg in doc.pages:
            raw = (pg.raw_text or "").strip()
            if not raw:
                continue
            page_tags: Set[str] = {doc.selected_category.lower()}
            for sy in doc.survey_numbers:
                if sy.page_number == pg.page_number:
                    page_tags.add(sy.normalized_number.lower())
            for ent in doc.entities:
                if ent.page_number == pg.page_number:
                    page_tags.add((ent.corrected_value or ent.original_value).lower())

            lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
            buf: List[str] = []
            buf_len = 0
            idx = 0
            for ln in lines:
                if buf and buf_len + len(ln) > max_chunk_chars:
                    chunks.append(
                        EvidenceChunk(
                            chunk_id=f"{doc.doc_id}_p{pg.page_number}_c{idx}",
                            document_name=doc.filename,
                            page_number=pg.page_number,
                            text="\n".join(buf),
                            tags=set(page_tags),
                        )
                    )
                    idx += 1
                    buf = [ln]
                    buf_len = len(ln)
                else:
                    buf.append(ln)
                    buf_len += len(ln) + 1
            if buf:
                chunks.append(
                    EvidenceChunk(
                        chunk_id=f"{doc.doc_id}_p{pg.page_number}_c{idx}",
                        document_name=doc.filename,
                        page_number=pg.page_number,
                        text="\n".join(buf),
                        tags=set(page_tags),
                    )
                )
    return chunks


def hybrid_retrieve_and_rerank(
    query: str,
    session_res: SessionVerificationResult,
    top_k: int = 4,
    kg: PropertyKnowledgeGraph | None = None,
) -> List[EvidenceChunk]:
    """Rank evidence chunks using BM25 + TF-IDF Cosine Vector + Knowledge Graph overlap reranking."""
    chunks = build_evidence_chunks(session_res)
    if not chunks or not query.strip():
        return []

    q_tokens = _tokenize(query)
    if not q_tokens:
        return chunks[:top_k]

    n_docs = len(chunks)
    tokenized_docs = [_tokenize(c.text) for c in chunks]
    avg_dl = sum(len(d) for d in tokenized_docs) / float(max(1, n_docs))

    df: Counter[str] = Counter()
    for d in tokenized_docs:
        for tok in set(d):
            df[tok] += 1
    idf = {tok: math.log(1.0 + (n_docs - freq + 0.5) / (freq + 0.5)) for tok, freq in df.items()}

    # Query vector (TF-IDF)
    q_tf = Counter(q_tokens)
    q_vec = {t: (1.0 + math.log(cnt)) * idf.get(t, 1.0) for t, cnt in q_tf.items()}
    q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

    # Knowledge graph entity labels for rerank signal
    kg_obj = kg or session_res.knowledge_graph
    kg_terms: Set[str] = set()
    if kg_obj:
        for node in kg_obj.nodes:
            kg_terms.update(_tokenize(node.label))

    k1, b = 1.5, 0.75
    scored: List[EvidenceChunk] = []
    for chunk, d_tokens in zip(chunks, tokenized_docs):
        tf = Counter(d_tokens)
        dl = len(d_tokens) or 1

        # 1. BM25 score
        bm25 = 0.0
        for qt in q_tokens:
            if qt in tf:
                f = tf[qt]
                bm25 += idf.get(qt, 0.5) * ((f * (k1 + 1.0)) / (f + k1 * (1.0 - b + b * dl / avg_dl)))

        # 2. Vector cosine score
        d_vec = {t: (1.0 + math.log(cnt)) * idf.get(t, 1.0) for t, cnt in tf.items()}
        d_norm = math.sqrt(sum(v * v for v in d_vec.values())) or 1.0
        cos = sum(q_vec[t] * d_vec.get(t, 0.0) for t in q_vec) / (q_norm * d_norm)

        # 3. Knowledge Graph & tag boost
        q_set = set(q_tokens)
        tag_hits = len(q_set & chunk.tags)
        kg_hits = len(q_set & kg_terms & set(d_tokens))
        kg_boost = min(1.0, 0.25 * tag_hits + 0.2 * kg_hits)

        norm_bm25 = min(1.0, bm25 / 8.0)
        final_score = round((0.45 * norm_bm25) + (0.35 * cos) + (0.20 * kg_boost), 4)
        if final_score > 0.04:
            chunk.score = final_score
            scored.append(chunk)

    scored.sort(key=lambda c: c.score, reverse=True)
    return scored[:top_k]
