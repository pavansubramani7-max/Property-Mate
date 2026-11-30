"""Reusable Property-Mate AI Chatbot UI component for inline & full-page usage."""

from __future__ import annotations

import streamlit as st

from database.models import SessionVerificationResult
from legal_knowledge.assistant import answer_property_question


def render_property_mate_chatbot(
    session_res: SessionVerificationResult | None,
    preferred_lang: str,
    key_prefix: str = "pm_chat",
    max_visible_messages: int = 6,
) -> None:
    """Render the grounded Property-Mate Chatbot inline on any workspace page."""
    with st.container(border=True):
        st.subheader("Property-Mate AI Chatbot", icon=":material/smart_toy:")
        if session_res and session_res.documents:
            doc_names = ", ".join(d.filename for d in session_res.documents[:3])
            st.caption(
                f"Grounded in **{doc_names}** + Indian property law. Ask any doubt right here!"
            )
            quick_prompts = [
                "Summarize this document",
                "Who are Seller and Buyer?",
                "What are the survey numbers?",
                "Are there any errors or risks?",
                "Is this safe to buy?",
            ]
        else:
            st.caption(
                "Ask general Indian property questions (Sale Deed, Khata, EC, RTC, Stamp Duty, RERA) or upload a document to ask about its contents."
            )
            quick_prompts = [
                "Difference between Sale Deed and Agreement of Sale",
                "What is A-Khata vs B-Khata?",
                "What is EC Form 15 vs Form 16?",
                "What documents to check before buying?",
            ]

        chosen_pill = st.pills(
            "Quick questions",
            quick_prompts,
            label_visibility="collapsed",
            key=f"{key_prefix}_pills",
        )

        with st.form(f"{key_prefix}_form", border=False, clear_on_submit=True):
            q_col, b_col = st.columns([3.2, 1.0], vertical_alignment="bottom")
            typed_q = q_col.text_input(
                "Ask Property-Mate anything",
                placeholder="Ask about Seller, Buyer, Survey no., Clause 4, Errors, Khata, Stamp duty...",
                key=f"{key_prefix}_input",
            )
            asked = b_col.form_submit_button(
                "Ask",
                type="primary",
                icon=":material/send:",
                width="stretch",
            )

        history = st.session_state.setdefault("pm_assistant_history", [])
        last_pill_key = f"{key_prefix}_last_pill"
        question_to_run = ""
        if asked and typed_q.strip():
            question_to_run = typed_q.strip()
        elif chosen_pill and st.session_state.get(last_pill_key) != chosen_pill:
            st.session_state[last_pill_key] = chosen_pill
            question_to_run = chosen_pill

        if question_to_run:
            history.append({"role": "user", "content": question_to_run})
            reply = answer_property_question(
                question_to_run,
                session_res,
                preferred_language=preferred_lang,
            )
            history.append(
                {
                    "role": "assistant",
                    "content": reply["answer"],
                    "sources": reply["sources"],
                }
            )

        if history:
            for msg in history[-max_visible_messages:]:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])
                    if msg.get("sources"):
                        with st.expander("Supporting document evidence"):
                            for src in msg["sources"]:
                                st.caption(src)
