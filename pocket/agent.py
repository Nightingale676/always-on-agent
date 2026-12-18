import json
import re
import hashlib
from collections.abc import Callable
from typing import Any

from pydantic import ValidationError

from pocket.prompts import build_system_prompt
from pocket.tools import validate_tool_call, get_output_schema
from pocket.datetime_utils import _parse_time
from pocket.telemetry import span, traced, attributes, request_id, current_run_id
from trajectories import event


def ground_reminder_in_request(user_message, call):
    """Require date and time evidence before a proposed reminder can execute.

    This conservative check supports explicit dates/times. Ambiguous formats are
    clarified rather than guessed, even when the model supplies valid JSON.
    """
    if call.tool != "create_reminder":
        return call
    request = user_message.lower()
    date_text = call.arguments.date.strip().lower()
    date_present = (
        date_text in ("today", "tomorrow")
        and re.search(r"\b" + date_text + r"\b", request) is not None
    ) or (
        re.fullmatch(r"\d{4}-\d{2}-\d{2}", date_text) is not None
        and date_text in request
    )
    time_candidates = re.findall(
        r"(?<![\w\d])(?:\d{1,2}[:.]\d{2}\s*(?:am|pm)?|\d{1,2}\s*(?:am|pm)\b)(?!\w)",
        request,
    )
    try:
        proposed_time = _parse_time(call.arguments.time)
        time_present = any(_parse_time(candidate) == proposed_time for candidate in time_candidates)
    except ValueError:
        time_present = False
    if not date_present or not time_present:
        missing = "date and time" if not date_present and not time_present else ("date" if not date_present else "time")
        return validate_tool_call({
            "tool": "ask_clarification",
            "arguments": {"question": f"What {missing} should I use for this reminder?"},
        })
    return call


def parse_model_response(response: Any) -> dict:
    """Convert a model response into a JSON object for Pydantic validation."""
    if isinstance(response, str):
        parsed = json.loads(response)
    else:
        parsed = response

    if not isinstance(parsed, dict):
        raise TypeError("Model response must be a JSON object")

    return parsed


@traced("agent.run")
def run_with_repair(
    user_message: str,
    generate_response: Callable,
    max_attempts: int = 3,
):
    """Generate a tool call and retry when the response fails validation."""
    system_prompt = build_system_prompt()
    schema = json.dumps(get_output_schema(), sort_keys=True, separators=(",", ":"))
    attributes(run_id=current_run_id() or request_id(), prompt_sha256=hashlib.sha256(system_prompt.encode()).hexdigest(),
               tool_schema_sha256=hashlib.sha256(schema.encode()).hexdigest())
    messages = [
        {
            "role": "system",
            "content": system_prompt,
        },
        {
            "role": "user",
            "content": user_message,
        }
    ]

    for attempt in range(1, max_attempts + 1):
        event("model_attempt_started", attempt=attempt, messages=messages)
        try:
            with span("agent.attempt", attempt=attempt):
                response = generate_response(messages)
                event("model_attempt", attempt=attempt, messages=messages, response=response)
                with span("agent.validation", attempt=attempt) as validation:
                    parsed_response = parse_model_response(response)
                    proposed = validate_tool_call(parsed_response)
                    validated_call = ground_reminder_in_request(user_message, proposed)
                    event("validation", attempt=attempt, proposed=proposed.model_dump(), accepted=validated_call.model_dump())
                    if validation:
                        validation.set_attribute("tool.selected", validated_call.tool)
                        validation.set_attribute("validation.grounded", proposed.tool == validated_call.tool)
                        validation.set_attribute("repair.success", attempt > 1)
            attributes(**{"tool.selected": validated_call.tool, "attempt.count": attempt})
            print(f"Valid response received on attempt {attempt}")
            return validated_call
        except (ValidationError, ValueError, TypeError, KeyError) as error:
            event("validation_error", attempt=attempt, error_type=type(error).__name__, message=str(error))
            print(f"Attempt {attempt} failed validation")

            if attempt == max_attempts:
                raise RuntimeError(
                    "Model failed to produce a valid tool call"
                ) from error

            messages.append(
                {
                    "role": "assistant",
                        "content": str(response),
                }
            )
            messages.append(
                {
                    "role": "user",
                    "content": (
                        "Your previous response was invalid. "
                        "Return corrected JSON only.\n\n"
                        f"Validation error:\n{error}"
                    ),
                }
            )

