from pocket.agent import run_with_repair
from pocket.executor import execute_tool
from pocket.action_policy import ActionContext


responses = [
    {
        "tool": "create_reminder",
        "arguments": {
            "time": "10am",
        },
    },
    {
        "tool": "create_reminder",
        "arguments": {
            "task": "Experiment with Liquid AI",
            "date": "tomorrow",
            "time": "10am",
        },
    },
]


def fake_model(messages):
    response = responses.pop(0)
    print("Model returned:", response)
    return response


validated_call = run_with_repair(
    "Remind me to experiment with Liquid AI tomorrow at 10am.",
    fake_model,
)

print("Executing validated call:")
execute_tool(validated_call, ActionContext('direct_user', 'Remind me to experiment with Liquid AI tomorrow at 10am.'))
