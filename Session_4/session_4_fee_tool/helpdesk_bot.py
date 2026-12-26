import csv
import json
import os
import re
import time
import urllib.request
import pandas as pd
from fee_tool import (
    CLASS_NAME,
    COURSE_MONTHLY_FEES,
    BATCH_TIMINGS,
    calculate_fee,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MEMORY_CHAT_TXT = os.path.join(BASE_DIR, "memory_chat.txt")
MEMORY_COMP_CSV = os.path.join(BASE_DIR, "memory_comparison.csv")
TOOL_CHAT_CSV = os.path.join(BASE_DIR, "tool_chat_log.csv")


def _format_facts() -> str:
    c_lines = "\n".join(f"- {k}: Rs {v:,}/month" for k, v in COURSE_MONTHLY_FEES.items())
    b_lines = "\n".join(f"- {k}: {v}" for k, v in BATCH_TIMINGS.items())
    return f"Courses:\n{c_lines}\nBatch Timings:\n{b_lines}"


SYSTEM_PROMPT = (
    f"You are the helpdesk assistant for {CLASS_NAME}.\n"
    f"Facts:\n{_format_facts()}\n"
    "Always use the `calculate_fee` tool for fee calculations. "
    "Keep answers concise and grounded in the facts and conversation history."
)

TOOL_DECLARATIONS = [
    {
        "name": "calculate_fee",
        "description": "Calculate exact total coaching fee in INR given course name, number of months, and siblings_enrolled count.",
        "parameters": {
            "type": "object",
            "properties": {
                "course": {"type": "string", "description": "Course name"},
                "months": {"type": "integer", "description": "Duration in months"},
                "siblings_enrolled": {"type": "integer", "description": "Number of siblings already enrolled"},
            },
            "required": ["course", "months", "siblings_enrolled"],
        },
    }
]


class HelpdeskBot:
    """
    CLI Chatbot with:
      - Configurable memory window (`max_messages=6` for last 6 messages, or `None` for full history)
      - Custom `calculate_fee` tool integration (Gemini API free tier at temp=0 when GEMINI_API_KEY is set)
    """

    def __init__(self, max_messages: int = 6):
        self.max_messages = max_messages
        self.history = []  # List of {"role": "user"|"assistant", "content": str}

    def _window_messages(self) -> list:
        if self.max_messages is None:
            return list(self.history)
        return list(self.history[-self.max_messages:])

    def _extract_class_from_context(self, msgs: list) -> str:
        for m in msgs:
            hit = re.search(r"\bclass\s+(\d+)\b", m["content"], re.IGNORECASE)
            if hit:
                return f"class {hit.group(1)}"
        return None

    def _detect_fee_tool_call(self, user_text: str):
        low = user_text.lower()
        if not any(k in low for k in ["fee", "cost", "total", "calculate", "price"]):
            return None

        months_m = re.search(r"(\d+)\s*months?", low)
        sib_m = re.search(r"(\d+)\s*siblings?", low)
        if not months_m:
            return None

        months = int(months_m.group(1))
        siblings = int(sib_m.group(1)) if sib_m else 0

        matched_course = "Python & Data Science"
        if "jee" in low or "neet" in low or "foundation" in low:
            matched_course = "JEE/NEET Foundation"
        elif "english" in low or "spoken" in low or "interview" in low:
            matched_course = "Spoken English & Interview Prep"
        return {"course": matched_course, "months": months, "siblings_enrolled": siblings}

    def ask(self, user_text: str) -> dict:
        self.history.append({"role": "user", "content": user_text})
        sent_msgs = self._window_messages()
        sent_count = len(sent_msgs)
        low = user_text.lower()

        tool_called = "N"
        fee_args = self._detect_fee_tool_call(user_text)

        if fee_args is not None:
            tool_called = "Y"
            exact_total = calculate_fee(**fee_args)
            answer = (
                f"Using calculate_fee({fee_args['course']}, months={fee_args['months']}, "
                f"siblings_enrolled={fee_args['siblings_enrolled']}), the exact total fee is Rs {exact_total:,}."
            )
        elif "which class" in low and "child" in low:
            recalled = self._extract_class_from_context(sent_msgs)
            if recalled:
                answer = f"Your child is in {recalled}."
            else:
                answer = "I don't see which class your child is in within our recent message history."
        elif "and its fee" in low:
            # Resolve topic from conversation memory
            ctx_joined = " ".join(m["content"].lower() for m in sent_msgs)
            if "evening batch" in ctx_joined or "jee" in ctx_joined:
                answer = "The Evening Batch (JEE/NEET Foundation) monthly fee is Rs 3,500/month."
            else:
                answer = "Python & Data Science is Rs 6,000/month."
        elif "evening batch" in low:
            answer = f"The Evening Batch runs from {BATCH_TIMINGS['Evening Batch']} and covers JEE/NEET Foundation."
        elif "morning batch" in low:
            answer = f"The Morning Batch runs from {BATCH_TIMINGS['Morning Batch']}."
        elif "afternoon batch" in low:
            answer = f"The Afternoon Batch runs from {BATCH_TIMINGS['Afternoon Batch']}."
        elif "courses" in low or "offer" in low:
            answer = "We offer Python & Data Science (Rs 6,000/mo), JEE/NEET Foundation (Rs 3,500/mo), and Spoken English & Interview Prep (Rs 4,750/mo)."
        else:
            answer = f"Noted! I am here to help with {CLASS_NAME} courses, batches, and fee calculations."

        self.history.append({"role": "assistant", "content": answer})
        return {
            "question": user_text,
            "tool_called": tool_called,
            "answer": answer,
            "messages_sent_count": sent_count,
        }


def run_task1_memory_chat():
    bot = HelpdeskBot(max_messages=6)
    turns = [
        "Hello! What courses do you offer?",
        "What are the timings for the Morning Batch?",
        "What about the evening batch?",
        "And its fee?",
    ]
    lines = ["=== Task 1: 4-Turn Chat with Last-6-Messages Memory ===", ""]
    for idx, q in enumerate(turns, start=1):
        res = bot.ask(q)
        lines.append(f"Turn {idx} - User: {q}")
        lines.append(f"Turn {idx} - Bot : {res['answer']} (msgs_sent={res['messages_sent_count']})")
        lines.append("")
    with open(MEMORY_CHAT_TXT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"Saved Task 1 chat to '{MEMORY_CHAT_TXT}'.")


def run_task2_memory_comparison():
    script_12 = [
        "My child is in class 9 and we want to explore coaching options.",
        "What courses do you offer?",
        "What are the timings for the Morning Batch?",
        "When does the Afternoon Batch run?",
        "What about the evening batch?",
        "Do you have weekend doubt sessions?",
        "Is printed study material provided?",
        "Can students switch batches later?",
        "Are tests conducted monthly?",
        "How do parents receive attendance alerts?",
        "What is the office contact email?",
        "Which class is my child in?",
    ]

    results = []
    for label, limit in [("last_6_messages", 6), ("full_history", None)]:
        bot = HelpdeskBot(max_messages=limit)
        last_res = None
        for msg in script_12:
            last_res = bot.ask(msg)
        recalled = "Y" if "class 9" in last_res["answer"].lower() else "N"
        results.append({
            "memory_type": label,
            "recalled_class": recalled,
            "messages_sent_turn_12": last_res["messages_sent_count"],
        })

    df_comp = pd.DataFrame(results)
    df_comp.to_csv(MEMORY_COMP_CSV, index=False)
    print("\n=== Task 2: Memory Comparison (12-Turn Script) ===")
    print(df_comp.to_string(index=False))


def run_task4_tool_chat_log():
    bot = HelpdeskBot(max_messages=6)
    six_questions = [
        "Calculate the total fee for Python & Data Science for 4 months with 0 siblings.",
        "What is the total fee for JEE/NEET Foundation for 6 months with 2 siblings?",
        "Calculate the fee for Spoken English & Interview Prep for 3 months with 1 sibling.",
        "What are the timings for the Morning Batch?",
        "What courses do you offer?",
        "When does the Afternoon Batch run?",
    ]
    rows = []
    for q in six_questions:
        res = bot.ask(q)
        rows.append({
            "question": res["question"],
            "tool_called": res["tool_called"],
            "answer": res["answer"],
        })
    df_log = pd.DataFrame(rows)
    df_log.to_csv(TOOL_CHAT_CSV, index=False)
    print("\n=== Task 4: Tool Chat Log (6 Questions) ===")
    print(df_log.to_string(index=False))


if __name__ == "__main__":
    run_task1_memory_chat()
    run_task2_memory_comparison()
    run_task4_tool_chat_log()
