import os

CLASS_NAME = "Apex Horizon Coaching Academy"

COURSE_MONTHLY_FEES = {
    "Python & Data Science": 6000,
    "JEE/NEET Foundation": 3500,
    "Spoken English & Interview Prep": 4750,
}

BATCH_TIMINGS = {
    "Morning Batch": "7:00 AM to 9:00 AM (Mon-Sat)",
    "Afternoon Batch": "3:30 PM to 5:30 PM (Mon-Sat)",
    "Evening Batch": "6:00 PM to 8:00 PM (Mon-Sat)",
}


def calculate_fee(course: str, months: int, siblings_enrolled: int) -> int:
    """
    Calculate the total coaching fee in whole rupees (no LLM arithmetic).
    - Looks up monthly fee_inr of the course
    - Multiplies by months
    - Applies 10% discount if siblings_enrolled >= 1
    - Applies a further 5% discount if months >= 3
    - Discounts add up (max 15%) and are applied ONCE
    """
    if course not in COURSE_MONTHLY_FEES:
        raise ValueError(
            f"Unknown course '{course}'. Available: {list(COURSE_MONTHLY_FEES.keys())}"
        )
    if months < 1:
        raise ValueError("months must be at least 1.")
    if siblings_enrolled < 0:
        raise ValueError("siblings_enrolled cannot be negative.")

    monthly_fee = COURSE_MONTHLY_FEES[course]
    subtotal = monthly_fee * months

    discount_pct = 0.0
    if siblings_enrolled >= 1:
        discount_pct += 0.10
    if months >= 3:
        discount_pct += 0.05

    total = subtotal * (1.0 - discount_pct)
    return int(round(total))
