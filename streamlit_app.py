"""Minimal local Streamlit chat. Run: uv run --extra ui streamlit run streamlit_app.py

Each answer is grounded in a deterministic coverage lookup and CITES the policy clause. When the
assistant cannot ground an affirmative answer (interpretive / conditional / policy not in force /
over the payout cap / unknown), it ABSTAINS or ESCALATES rather than guessing. This is an
AI-generated explanation, not a coverage decision.
"""

from __future__ import annotations

import streamlit as st

from policyholder_qa.app import answer_question
from policyholder_qa.domain.models import Answer, PolicyQuestion

st.set_page_config(page_title="Policyholder Q&A", page_icon=None)
st.title("Policyholder Q&A")
st.caption("AI-generated explanation grounded in your policy. Not a coverage decision.")

with st.sidebar:
    st.header("Your policy")
    policy_id = st.text_input("Policy ID", value="HOME-001")
    claim_raw = st.text_input("Claim amount (optional)", value="")
    claim_amount = int(claim_raw) if claim_raw.strip().isdigit() else None
    if st.button("Clear conversation"):
        st.session_state.pop("history", None)

history: list[dict[str, object]] = st.session_state.setdefault("history", [])

_BADGE = {
    "covered": "COVERED",
    "not_covered": "NOT COVERED",
    "conditional": "CONDITIONAL",
    "abstain": "ABSTAINED (need more information)",
    "escalate": "ESCALATED TO A HUMAN",
}


def render_answer(answer: Answer) -> None:
    st.markdown(f"**{_BADGE.get(answer.verdict, answer.verdict)}**")
    if answer.answer_text:
        st.write(answer.answer_text)
    if answer.reason:
        st.info(answer.reason)
    for citation in answer.citations:
        st.caption(f"Source: policy {citation.policy_id}, clause {citation.clause}")


for turn in history:
    with st.chat_message("user"):
        st.write(turn["question"])
    with st.chat_message("assistant"):
        render_answer(turn["answer"])  # type: ignore[arg-type]

if prompt := st.chat_input("Ask about your coverage..."):
    with st.chat_message("user"):
        st.write(prompt)
    question = PolicyQuestion(text=prompt, policy_id=policy_id.strip(), claim_amount=claim_amount)
    with st.chat_message("assistant"), st.spinner("Checking your policy..."):
        answer = answer_question(question)
        render_answer(answer)
    history.append({"question": prompt, "answer": answer})
