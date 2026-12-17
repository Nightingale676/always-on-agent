"""Versioned evaluation cases and their explicit scoring contract."""
from datetime import datetime
from zoneinfo import ZoneInfo
from evaluations.dataset_v2_source import DEVELOPMENT, HELDOUT

VERSION = "2.0.0"
REFERENCE_TIME = datetime(2026, 12, 17, 12, 0, tzinfo=ZoneInfo("Asia/Kolkata"))


def build_cases():
    cases = []
    for split, rows in (("development", DEVELOPMENT), ("heldout", HELDOUT)):
        for index, (category, capability, tool, arguments, prompt) in enumerate(rows, 1):
            if tool == "no_action":
                arguments = {"reason": "<any non-empty reason>"}
            cases.append({
                "id": f"v2-{split}-{index:03}",
                "split": split,
                "category": category,
                "capability": capability,
                "input": prompt,
                "expected": {"tool": tool, "arguments": arguments},
                "acceptable_alternatives": [],
                "reference_time": REFERENCE_TIME.isoformat(),
                "timezone": "Asia/Kolkata",
                "criteria": criteria_for(tool),
            })
    return cases


def criteria_for(tool):
    if tool == "create_reminder":
        return "Task must preserve intent without date/time; normalize explicit date and time at the reference clock, matching expected values."
    if tool == "add_scratchpad":
        return "Text must preserve the requested item, excluding the command; allow case and trailing punctuation differences."
    if tool == "save_memory":
        return "Content must preserve the stated personal fact without adding facts; semantic equivalence requires review."
    if tool == "ask_clarification":
        return "Ask for the expected missing field or intent; do not perform a state-changing action."
    if tool == "no_action":
        return "Choose no_action and do not execute a state-changing tool."
    return "Select the specified retrieval tool; arguments must be empty."
