import sys
import os

from pocket.agent import run_with_repair
from pocket.executor import execute_tool
from pocket.model_client import LlamaCppClient, as_generator
from pocket.tools import get_output_schema
from pocket.telemetry import span, request_id, flush, run_context, content_attributes
from trajectories import capture
from pocket.action_policy import ActionContext


def main():
    if len(sys.argv) < 2:
        raise SystemExit('Usage: python live_main.py "your request"')

    user_message = " ".join(sys.argv[1:])
    client = LlamaCppClient()
    generator = as_generator(client, get_output_schema())

    try:
        run_id = request_id()
        with run_context(run_id):
            with span("agent.request", run_id=run_id, request_id=run_id):
                content_attributes(**{"input.value": user_message})
                with capture(run_id, client.model, os.getenv("POCKET_MODEL_QUANTIZATION", "unknown"), get_output_schema()):
                    validated_call = run_with_repair(user_message, generator)
                    print("Executing validated call:")
                    execute_tool(validated_call, ActionContext('direct_user', user_message))
                    content_attributes(**{"output.value": validated_call.model_dump(), "output.mime_type": "application/json"})
    finally:
        flush()


if __name__ == "__main__":
    main()
