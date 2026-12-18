from pocket.storage import add_memory, add_reminder, add_scratchpad_item, get_memories, get_reminders, get_scratchpad_items
from pocket.datetime_utils import normalize_reminder
from scratchpad_bridge import MAX_ITEMS, snapshot_messages
from pocket.telemetry import span, attributes, content_attributes
from trajectories import event
from contextlib import redirect_stdout
import sys
from pocket.action_policy import authorize
from pocket.tools import validate_tool_call


def create_reminder(arguments):
    scheduled_for, normalized_date, normalized_time = normalize_reminder(
        arguments.date,
        arguments.time,
    )
    created = add_reminder(arguments.task, normalized_date, normalized_time)
    if not created:
        print(
            f"Reminder already exists: {arguments.task} "
            f"on {normalized_date} at {normalized_time}"
        )
        return

    print(
        f"Reminder created: {arguments.task} "
        f"for {scheduled_for}"
    )


def save_memory(arguments):
    add_memory(arguments.content)
    print(f"Memory saved: {arguments.content}")


def add_scratchpad(arguments):
    items = get_scratchpad_items()
    if len(items) >= MAX_ITEMS:
        attributes(**{"tool.outcome": "rejected_capacity"})
        print(f"Scratchpad is full for the current Pocket sync limit ({MAX_ITEMS} items).")
        return
    try:
        snapshot_messages([*items, {"id": 1, "text": arguments.text, "done": 0}])
    except ValueError as error:
        attributes(**{"tool.outcome": "rejected_invalid_item"})
        print(f"Cannot add this item to Pocket yet: {error}")
        return
    item_id = add_scratchpad_item(arguments.text)
    attributes(**{"tool.outcome": "saved", "scratchpad.item_id": item_id})
    print(f"Scratchpad item {item_id} saved: {arguments.text}")


def list_tasks(arguments):
    reminders = get_reminders()
    if not reminders:
        print("No saved reminders")
        return

    print("Saved reminders:")
    for reminder in reminders:
        print(f"- {reminder['task']} on {reminder['date']} at {reminder['time']}")


def list_memories(arguments):
    memories = get_memories()
    if not memories:
        print("No saved memories")
        return

    print("Saved memories:")
    for memory in memories:
        print(f"- {memory['content']}")


def handle_no_action(arguments):
    print(f"No action taken: {arguments.reason}")


def execute_tool(tool_call, context=None):
    tool_call = validate_tool_call(tool_call.model_dump())
    with span("tool.execute", **{"tool.name": tool_call.tool}):
        allowed, reason = authorize(tool_call, context)
        if context is not None:
            context.policy_allowed, context.policy_reason = allowed, reason
        if not allowed:
            attributes(**{'tool.execution_outcome': 'denied', 'policy.reason': reason})
            event('tool_rejected', reason=reason)
            print('Please clarify what action you want me to take.')
            return
        content_attributes(**{"input.value": tool_call.model_dump(), "input.mime_type": "application/json"})
        event("tool_started", tool_call=tool_call.model_dump())
        class OutputTee:
            def __init__(self, stream):
                self.stream = stream
                self.parts = []

            def write(self, text):
                self.parts.append(text)
                return self.stream.write(text)

            def flush(self):
                self.stream.flush()
        output = OutputTee(sys.stdout)
        try:
            with redirect_stdout(output):
                result = _execute_tool(tool_call)
        except Exception as error:
            event("tool_error", error_type=type(error).__name__, message=str(error), observation="".join(output.parts))
            raise
        observation = "".join(output.parts)
        kind = "tool_rejected" if observation.startswith(("Cannot add", "Scratchpad is full")) else "tool_result"
        attributes(**{"tool.execution_outcome": "rejected" if kind == "tool_rejected" else "completed"})
        content_attributes(**{"output.value": observation})
        event(kind, result=result, observation=observation)
        return result


def _execute_tool(tool_call):
    if tool_call.tool == "create_reminder":
        return create_reminder(tool_call.arguments)

    if tool_call.tool == "save_memory":
        return save_memory(tool_call.arguments)

    if tool_call.tool == "add_scratchpad":
        return add_scratchpad(tool_call.arguments)

    if tool_call.tool == "ask_clarification":
        print(tool_call.arguments.question)
        return

    if tool_call.tool == "list_tasks":
        return list_tasks(tool_call.arguments)

    if tool_call.tool == "list_memories":
        return list_memories(tool_call.arguments)

    if tool_call.tool == "no_action":
        return handle_no_action(tool_call.arguments)

    raise ValueError(f"Unsupported tool: {tool_call.tool}")
