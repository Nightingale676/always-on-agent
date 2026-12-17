from typing import Annotated, Literal, Union

from pydantic import BaseModel, Field, TypeAdapter


class ReminderArguments(BaseModel):
    task: str = Field(
        min_length=1,
        max_length=300,
        description="Only the activity to remember; exclude date and time.",
    )
    date: str = Field(
        min_length=1,
        max_length=50,
        description="Only the requested date, such as 'tomorrow' or '2026-12-01'.",
    )
    time: str = Field(
        min_length=1,
        max_length=30,
        description="Only the requested time, preferably in HH:MM format.",
    )


class MemoryArguments(BaseModel):
    content: str = Field(min_length=1, max_length=1000)

class ScratchpadArguments(BaseModel):
    text: str = Field(min_length=1, max_length=120, description="Only the task or note itself, without the instruction to add it.")

class ClarificationArguments(BaseModel):
    question: str = Field(min_length=1, max_length=300)


class ListTasksArguments(BaseModel):
    pass


class ListMemoriesArguments(BaseModel):
    pass


class NoActionArguments(BaseModel):
    reason: str = Field(min_length=1, max_length=300)

TOOL_REGISTRY = {
    "create_reminder": ReminderArguments,
    "save_memory": MemoryArguments,
    "add_scratchpad": ScratchpadArguments,
    "ask_clarification": ClarificationArguments,
    "list_tasks": ListTasksArguments,
    "list_memories": ListMemoriesArguments,
    "no_action": NoActionArguments,
}

TOOL_DESCRIPTIONS = {
    "create_reminder": (
        "Create a reminder for a future date and time. "
        "Use when the user says remind me, schedule, or don't let me forget."
    ),
    "save_memory": (
        "Save a personal fact or preference. "
        "Use when the user says remember, I prefer, or don't forget that I."
    ),
    "add_scratchpad": "Add a task or note to the scratchpad when the user asks to add it there.",
    "ask_clarification": "Ask for missing details without changing any data.",
    "list_tasks": (
        "List saved reminders and tasks. "
        "Use when the user asks what tasks or reminders they have."
    ),
    "list_memories": (
        "List saved personal facts and preferences. "
        "Use when the user asks what you remember about them."
    ),
    "no_action": "Respond without changing anything.",
}


class ReminderCall(BaseModel):
    tool: Literal["create_reminder"]
    arguments: ReminderArguments


class MemoryCall(BaseModel):
    tool: Literal["save_memory"]
    arguments: MemoryArguments

class ScratchpadCall(BaseModel):
    tool: Literal["add_scratchpad"]
    arguments: ScratchpadArguments

class ClarificationCall(BaseModel):
    tool: Literal["ask_clarification"]
    arguments: ClarificationArguments


class ListTasksCall(BaseModel):
    tool: Literal["list_tasks"]
    arguments: ListTasksArguments


class ListMemoriesCall(BaseModel):
    tool: Literal["list_memories"]
    arguments: ListMemoriesArguments


class NoActionCall(BaseModel):
    tool: Literal["no_action"]
    arguments: NoActionArguments


ToolCall = Annotated[
    Union[
        ReminderCall,
        MemoryCall,
        ScratchpadCall,
        ClarificationCall,
        ListTasksCall,
        ListMemoriesCall,
        NoActionCall,
    ],
    Field(discriminator="tool"),
]

TOOL_CALL_ADAPTER = TypeAdapter(ToolCall)


def validate_tool_call(response):
    return TOOL_CALL_ADAPTER.validate_python(response)


def get_tool_schemas():
    return [
        {
            "name": name,
            "parameters": schema.model_json_schema(),
        }
        for name, schema in TOOL_REGISTRY.items()
    ]


def get_output_schema():
    return TOOL_CALL_ADAPTER.json_schema()
