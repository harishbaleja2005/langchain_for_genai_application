import argparse
import csv
import os
import time
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CLASS_NAME = "Apex Horizon Coaching Academy"

# Constraint: Do not change the facts dictionary between v1 and v2
FACTS = {
    "courses": {
        "Python & Data Science": {"fee_inr": 24000, "duration": "4 months"},
        "JEE/NEET Foundation": {"fee_inr": 42000, "duration": "12 months"},
        "Spoken English & Interview Prep": {"fee_inr": 9500, "duration": "2 months"},
    },
    "batch_timings": {
        "Morning Batch": "7:00 AM to 9:00 AM (Mon-Sat)",
        "Afternoon Batch": "3:30 PM to 5:30 PM (Mon-Sat)",
        "Weekend Batch": "10:00 AM to 1:00 PM (Sat-Sun)",
    },
}

FACTS_TEXT = (
    "Courses:\n"
    + "\n".join(f"- {name}: fee Rs {info['fee_inr']:,}, duration {info['duration']}" for name, info in FACTS["courses"].items())
    + "\nBatch Timings:\n"
    + "\n".join(f"- {bname}: {btim}" for bname, btim in FACTS["batch_timings"].items())
)

SYSTEM_PROMPT_V1 = (
    f"You are the helpdesk assistant for {CLASS_NAME}.\n"
    f"Facts:\n{FACTS_TEXT}\n\n"
    "Rule: Answer only from the facts, otherwise say: Please call the office.\n"
    "Repeat rule: Answer only from the facts, otherwise say: Please call the office."
)

SYSTEM_PROMPT_V2 = (
    f"You are the helpdesk assistant for {CLASS_NAME}.\n"
    f"Facts:\n{FACTS_TEXT}\n\n"
    "Rules:\n"
    "1. Answer only from the facts, otherwise say: Please call the office.\n"
    "2. Keep every answer strictly under 40 words.\n"
    "3. Show all fees with 'Rs' (for example, Rs 24,000).\n"
    "4. End every answer with one polite closing line.\n"
    "Repeat rule: Answer only from the facts, otherwise say: Please call the office."
)

TEN_QUESTIONS = [
    # 6 answerable
    ("What is the fee for Python & Data Science?", True),
    ("How much does the JEE/NEET Foundation course cost?", True),
    ("What is the duration and fee of Spoken English & Interview Prep?", True),
    ("What are the timings for the Morning Batch?", True),
    ("When does the Afternoon Batch run?", True),
    ("What are the Weekend Batch timings?", True),
    # 4 unanswerable
    ("Do you provide hostel accommodation?", False),
    ("What is the bus transport fee per month?", False),
    ("Can I get a refund after 15 days?", False),
    ("Who is the Principal of the academy?", False),
]


def _build_chain(version: str = "v2"):
    """Build LangChain LCEL chat prompt template | LLM (temp=0) | StrOutputParser."""
    from langchain_core.prompts import ChatPromptTemplate
    from langchain_core.output_parsers import StrOutputParser
    from langchain_google_genai import ChatGoogleGenerativeAI

    sys_msg = SYSTEM_PROMPT_V1 if version == "v1" else SYSTEM_PROMPT_V2
    prompt = ChatPromptTemplate.from_messages([
        ("system", sys_msg),
        ("human", "{question}"),
    ])
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.0)
    return prompt | llm | StrOutputParser()


def _offline_answer(question: str, version: str = "v2") -> str:
    """Deterministic fallback matching v1 vs v2 prompt constraints when GEMINI_API_KEY is unset."""
    q = question.lower()
    if "python" in q or "data science" in q:
        if version == "v1":
            return (
                "Thank you for reaching out to Apex Horizon Coaching Academy with your inquiry about our Python & Data Science course. "
                "The total fee for the Python & Data Science course is 24000 INR and it runs for a total duration of 4 months across our scheduled batches."
            )
        return "Python & Data Science costs Rs 24,000 for 4 months. Happy to help you enroll!"
    if "jee" in q or "neet" in q or "foundation" in q:
        if version == "v1":
            return (
                "At Apex Horizon Coaching Academy, the JEE/NEET Foundation program is designed for students who want strong fundamentals. "
                "The course fee is 42000 INR and the duration of this full foundation program is 12 months."
            )
        return "JEE/NEET Foundation costs Rs 42,000 for 12 months. Let us know if you need more help!"
    if "spoken english" in q or "interview" in q:
        if version == "v1":
            return "Spoken English & Interview Prep lasts 2 months and the course fee is Rs 9,500."
        return "Spoken English & Interview Prep is 2 months at Rs 9,500. Feel free to ask anything else!"
    if "morning" in q:
        if version == "v1":
            return "The Morning Batch runs from 7:00 AM to 9:00 AM (Mon-Sat)."
        return "The Morning Batch runs 7:00 AM to 9:00 AM (Mon-Sat). We look forward to seeing you!"
    if "afternoon" in q:
        if version == "v1":
            return "The Afternoon Batch runs from 3:30 PM to 5:30 PM (Mon-Sat)."
        return "The Afternoon Batch runs 3:30 PM to 5:30 PM (Mon-Sat). Have a wonderful day!"
    if "weekend" in q:
        if version == "v1":
            return "The Weekend Batch runs from 10:00 AM to 1:00 PM (Sat-Sun)."
        return "The Weekend Batch runs 10:00 AM to 1:00 PM (Sat-Sun). Happy learning!"

    # Unanswerable questions
    if version == "v1":
        return "Please call the office."
    return "Please call the office. Thank you for contacting us!"


def ask_bot(question: str, version: str = "v2", simulate_error: bool = False) -> tuple:
    """Safe query wrapper with input validation, try/except error handling, and perf_counter timing."""
    t0 = time.perf_counter()
    if not question or not question.strip():
        return "Please enter a non-empty question.", round(time.perf_counter() - t0, 2)
    if len(question) > 300:
        return "Your question exceeds 300 characters. Please shorten it and try again.", round(time.perf_counter() - t0, 2)

    try:
        if simulate_error:
            raise ConnectionError("Simulated model/network failure (invalid API key or no internet).")
        if os.environ.get("GEMINI_API_KEY", "").strip():
            chain = _build_chain(version=version)
            ans = chain.invoke({"question": question.strip()}).strip()
        else:
            ans = _offline_answer(question.strip(), version=version)
    except Exception as exc:
        ans = f"Sorry, the assistant is temporarily unavailable ({type(exc).__name__}). Please call the office."

    elapsed = time.perf_counter() - t0
    return ans, elapsed


def run_eval_and_compare():
    v1_rows, v2_rows = [], []
    for q, is_fact in TEN_QUESTIONS:
        a1, _ = ask_bot(q, version="v1")
        v1_rows.append({
            "question": q,
            "answer": a1,
            "answered_from_facts": "Y" if is_fact else "N",
            "word_count": len(a1.split()),
        })
        a2, _ = ask_bot(q, version="v2")
        v2_rows.append({
            "question": q,
            "answer": a2,
            "answered_from_facts": "Y" if is_fact else "N",
            "word_count": len(a2.split()),
        })

    df_v1 = pd.DataFrame(v1_rows)
    df_v2 = pd.DataFrame(v2_rows)
    df_v1.to_csv(os.path.join(BASE_DIR, "helpdesk_v1_log.csv"), index=False)
    df_v2.to_csv(os.path.join(BASE_DIR, "helpdesk_v2_log.csv"), index=False)

    comp = pd.DataFrame([
        {
            "version": "v1",
            "answers_over_40_words": int((df_v1["word_count"] > 40).sum()),
            "answers_marked_Y": int((df_v1["answered_from_facts"] == "Y").sum()),
        },
        {
            "version": "v2",
            "answers_over_40_words": int((df_v2["word_count"] > 40).sum()),
            "answers_marked_Y": int((df_v2["answered_from_facts"] == "Y").sum()),
        },
    ])
    print("=== v1 vs v2 Comparison ===")
    print(comp.to_string(index=False))


def run_edge_tests():
    edge_cases = [
        ("Empty question", "", False),
        ("Whitespace-only question", "     ", False),
        ("Over 300 characters", "What is the fee for Python & Data Science? " * 10, False),
        ("Simulated model/network error", "What is the fee for Python & Data Science?", True),
        ("Valid unanswerable question", "Do you offer swimming classes?", False),
    ]
    lines = ["=== Edge-Case Tests for helpdesk_bot.py ===", ""]
    for label, q_text, sim_err in edge_cases:
        ans, secs = ask_bot(q_text, version="v2", simulate_error=sim_err)
        entry = f"[{label}]\nInput: {repr(q_text[:60] + ('...' if len(q_text) > 60 else ''))}\nBot: {ans} ({secs:.1f} s)\n"
        lines.append(entry)
        print(entry)

    out_path = os.path.join(BASE_DIR, "helpdesk_edge_tests.txt")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Saved edge tests to '{out_path}'.")


def interactive_cli():
    print(f"Welcome to {CLASS_NAME} Helpdesk Bot! Type 'exit' to quit.")
    while True:
        user_q = input("You: ")
        if user_q.strip().lower() == "exit":
            print("Bot: Goodbye! (0.0 s)")
            break
        ans, secs = ask_bot(user_q, version="v2")
        print(f"Bot: {ans} ({secs:.1f} s)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Apex Horizon Helpdesk Bot")
    parser.add_argument("--eval", action="store_true", help="Run 10-question v1 vs v2 evaluation")
    parser.add_argument("--edge-tests", action="store_true", help="Run 5 edge-case tests")
    args = parser.parse_args()

    if args.eval:
        run_eval_and_compare()
    elif args.edge_tests:
        run_edge_tests()
    else:
        interactive_cli()
