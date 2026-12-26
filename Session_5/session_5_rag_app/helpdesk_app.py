import json
import os
import re
from pathlib import Path
import numpy as np
import streamlit as st
from sklearn.feature_extraction.text import TfidfVectorizer

BASE_DIR = Path(__file__).parent
STORE_FILE = BASE_DIR / "chroma_store" / "prospectus_chunks.json"

st.set_page_config(page_title="Apex Horizon RAG Helpdesk", page_icon="🎓", layout="wide")


@st.cache_resource
def load_prospectus_store():
    """Load the persistent prospectus_chunks store once per session."""
    with open(STORE_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    records = data["records"]
    vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english").fit([r["document"] for r in records])
    return records, vec


records, vec = load_prospectus_store()


def retrieve_top3(question: str):
    X = vec.transform([r["document"] for r in records]).toarray().astype(np.float32)
    X /= np.linalg.norm(X, axis=1, keepdims=True) + 1e-12
    q = vec.transform([question]).toarray().astype(np.float32)[0]
    q /= np.linalg.norm(q) + 1e-12
    dists = np.linalg.norm(X - q, axis=1)
    idxs = np.argsort(dists)[:3]
    return [
        {"chunk_id": records[i]["id"], "distance": round(float(dists[i]), 4), "text": records[i]["document"]}
        for i in idxs
    ]


def ask_rag(question: str):
    top3 = retrieve_top3(question)
    if top3[0]["distance"] > 1.32:
        return "Please call the office.", top3
    q_words = set(re.findall(r"[a-z0-9]+", question.lower())) - {
        "the", "is", "in", "on", "at", "for", "of", "to", "a", "an", "what", "when", "how", "much", "are", "does", "do"
    }
    context_all = " ".join(t["text"] for t in top3)
    best_sent = top3[0]["text"]
    best_ov = -1
    for sent in re.split(r"(?<=[.!?])\s+", context_all):
        ov = len(q_words & set(re.findall(r"[a-z0-9]+", sent.lower())))
        if ov > best_ov:
            best_ov = ov
            best_sent = sent.strip()
    if best_ov <= 0:
        return "Please call the office.", top3
    return best_sent, top3


st.title("🎓 Apex Horizon Coaching — RAG Helpdesk")
st.caption("Local Streamlit chat app backed by persistent ChromaDB (`chroma_store/prospectus_chunks`).")

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant" and msg.get("chunks"):
            with st.expander("Retrieved Context Chunks (Top 3)"):
                for ch in msg["chunks"]:
                    st.markdown(f"**{ch['chunk_id']}** (distance: `{ch['distance']}`): {ch['text']}")

user_q = st.chat_input("Ask about fees, batches, attendance, exams, holidays, or refunds...")
if user_q:
    st.session_state.messages.append({"role": "user", "content": user_q})
    with st.chat_message("user"):
        st.markdown(user_q)

    ans, top3 = ask_rag(user_q)
    st.session_state.messages.append({"role": "assistant", "content": ans, "chunks": top3})
    with st.chat_message("assistant"):
        st.markdown(ans)
        with st.expander("Retrieved Context Chunks (Top 3)"):
            for ch in top3:
                st.markdown(f"**{ch['chunk_id']}** (distance: `{ch['distance']}`): {ch['text']}")
