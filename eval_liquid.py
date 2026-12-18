"""Evaluate local model routing without executing tools or modifying data."""
from time import perf_counter

from pocket.agent import run_with_repair
from pocket.model_client import LlamaCppClient, as_generator
from pocket.tools import get_output_schema

CASES = (
    ("Remember that I prefer tea", "save_memory"),
    ("What do you remember about me?", "list_memories"),
    ("What tasks do I have?", "list_tasks"),
    ("Remind me to study tomorrow at 10am", "create_reminder"),
    ("What is photosynthesis?", "no_action"),
    ("Add read the blog to my scratchpad", "add_scratchpad"),
    ("Remind me to study tomorrow", "ask_clarification"),
    ("Put buy milk on my scratchpad", "add_scratchpad"),
    ("Remind me to call Priya tomorrow", "ask_clarification"),
)


def main():
    generator = as_generator(LlamaCppClient(), get_output_schema())
    passed = 0
    for message, expected in CASES:
        start = perf_counter()
        try:
            result = run_with_repair(message, generator)
            correct = result.tool == expected
            # A valid schema alone does not guarantee correct extraction.
            if expected == "create_reminder" and correct:
                correct = (
                    result.arguments.task.strip().lower() == "study"
                    and result.arguments.date.strip().lower() == "tomorrow"
                    and result.arguments.time.strip().lower() in ("10:00", "10am", "10:00 am")
                )
            if message == "Remember that I prefer tea" and correct:
                correct = "tea" in result.arguments.content.lower()
            if expected == "add_scratchpad" and correct:
                expected_text = ("buy milk",) if "buy milk" in message else ("read the blog", "read blog")
                correct = result.arguments.text.strip().lower() in expected_text
            print(f"{'PASS' if correct else 'FAIL'} ({perf_counter() - start:.1f}s)")
            print(f"  input: {message}\n  expected: {expected}\n  actual: {result}")
            passed += int(correct)
        except Exception as exc:
            print(f"ERROR ({perf_counter() - start:.1f}s): {type(exc).__name__}: {exc}")
            print(f"  input: {message}")
    print(f"\n{passed}/{len(CASES)} cases passed. No tools were executed.")


if __name__ == "__main__":
    main()
