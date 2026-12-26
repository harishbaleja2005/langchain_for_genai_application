import os
from langchain_core.tools import tool

SOCIETY_NAME = "Surya Kiran Residency Co-op Housing Society"

SOCIETY_RULES = {
    "parking_guest": "Guest vehicles must be parked only in the designated visitor bay near Gate 2 and cannot stay overnight without committee approval.",
    "parking_ev": "EV charging slots in Basement B1 require prior registration with the society office and carry a flat meter-based charge.",
    "water_timing": "Municipal water supply runs twice daily from 6:00 AM to 8:30 AM and from 6:00 PM to 8:00 PM across Blocks A to D.",
    "water_tanker": "Overhead tank cleaning happens on the first Sunday of every quarter; inform the supervisor 24 hours ahead for extra tanker requests.",
    "visitors_entry": "All non-resident visitors and delivery riders must log their name, flat number, and vehicle number at Gate 1 security.",
    "visitors_night": "Late-night visitor entry after 11:00 PM requires direct intercom confirmation from the host flat resident.",
    "noise_hours": "Quiet hours are observed from 10:30 PM to 7:00 AM daily; loudspeaker music is prohibited without society committee permission.",
    "maintenance_dues": "Monthly maintenance dues are payable by the 10th of each month via UPI or NEFT; late payments incur a Rs 100 penalty.",
}


@tool
def calculator(operation: str, a: float, b: float) -> str:
    """Add or multiply two numbers for housing society maintenance-dues calculations (no eval)."""
    op = str(operation).strip().lower()
    if op in ("add", "plus", "+"):
        result = a + b
    elif op in ("multiply", "mul", "times", "*"):
        result = a * b
    else:
        return f"Unsupported operation '{operation}'. Use 'add' or 'multiply'."
    if float(result).is_integer():
        return str(int(result))
    return f"{result:.2f}"


@tool
def rule_lookup(keyword: str) -> str:
    """Search the 8 Surya Kiran Residency housing society rules (parking, water, visitors) by keyword."""
    q = str(keyword).strip().lower()
    matches = [
        f"[{rule_id}] {rule_text}"
        for rule_id, rule_text in SOCIETY_RULES.items()
        if q in rule_id.lower() or q in rule_text.lower()
    ]
    if not matches:
        return f"No society rule found matching keyword '{keyword}'."
    return " | ".join(matches)


def run_direct_tool_tests():
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tool_tests.txt")
    lines = [f"=== Direct Tool Tests for {SOCIETY_NAME} ===", ""]

    calc_cases = [
        {"operation": "multiply", "a": 40, "b": 1500},
        {"operation": "multiply", "a": 40, "b": 1800},
        {"operation": "add", "a": 60000, "b": 5000},
    ]
    lines.append("--- calculator tool (3 inputs) ---")
    for idx, args in enumerate(calc_cases, start=1):
        res = calculator.invoke(args)
        entry = f"{idx}. calculator({args}) -> {res}"
        lines.append(entry)
        print(entry)

    rule_cases = [
        {"keyword": "parking"},
        {"keyword": "water"},
        {"keyword": "visitors"},
    ]
    lines.append("")
    lines.append("--- rule_lookup tool (3 inputs) ---")
    for idx, args in enumerate(rule_cases, start=1):
        res = rule_lookup.invoke(args)
        entry = f"{idx}. rule_lookup({args}) -> {res}"
        lines.append(entry)
        print(entry)

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"\nSaved direct tool test results to '{out_path}'.")


if __name__ == "__main__":
    run_direct_tool_tests()
