"""9. AI Property Copilot — Evidence-grounded Q&A with status tracking & streamed responses."""

from __future__ import annotations

import time
import streamlit as st

from legal_knowledge.assistant import answer_property_question


def _stream_words(text: str):
    """Yield chunks cleanly for Streamlit st.write_stream without artificial delay."""
    words = text.split(" ")
    for i in range(0, len(words), 6):
        yield " ".join(words[i : i + 6]) + " "


st.title("AI Property Assistant", icon=":material/smart_toy:")
st.caption(
    "Property-Mate AI Copilot · Grounded strictly in uploaded documents and statutory property references. "
    "No invented legal ownership or speculative claims."
)

preferred_lang = st.session_state.get("pm_preferred_language", "English")
session_res = st.session_state.get("pm_verification_session")
if not session_res or not session_res.documents:
    st.info(
        "No documents are loaded yet. Ask general property questions (e.g. 'Difference between Sale Deed and Agreement of Sale', 'What is A-Khata vs B-Khata?') or upload a document first."
    )

quick_q = st.pills(
    "Suggested Copilot actions",
    [
        "Summarize this document",
        "Who are Seller, Buyer, and Previous Owner?",
        "What are the survey numbers and extent?",
        "Are there any spelling errors or missing documents?",
        "What is EC Form 15 vs Form 16?",
        "Show transaction chronology and key dates",
    ],
    key="assistant_quick_pills",
)

history = st.session_state.setdefault("pm_assistant_history", [])
for msg in history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            with st.expander("Supporting document evidence"):
                for src in msg["sources"]:
                    st.caption(src)

typed_prompt = st.chat_input("Ask about Seller, Buyer, Survey numbers, Errors, Clauses, or property law...")
active_prompt = typed_prompt or quick_q
if active_prompt:
    history.append({"role": "user", "content": active_prompt})
    with st.chat_message("user"):
        st.markdown(active_prompt)

    with st.chat_message("assistant"):
        with st.status("Retrieving grounded evidence from workspace & legal knowledge base...", expanded=False) as status:
            reply = answer_property_question(
                active_prompt,
                session_res,
                preferred_language=preferred_lang,
            )
            status.update(label="Evidence retrieved", state="complete")
        st.write_stream(_stream_words(reply["answer"]))
        if reply["sources"]:
            with st.expander("Supporting document evidence"):
                for src in reply["sources"]:
                    st.caption(src)

    history.append(
        {
            "role": "assistant",
            "content": reply["answer"],
            "sources": reply["sources"],
        }
    )
