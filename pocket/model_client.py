import json
import os
from collections.abc import Callable
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from pocket.telemetry import span, content_attributes, content_enabled


class ModelClient(Protocol):
    def generate(self, messages: list[dict[str, str]], output_schema: dict) -> Any:
        """Generate a model response from chat messages."""


class LlamaCppClient:
    """Client for a local llama-server OpenAI-compatible endpoint."""

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout_seconds: int = 120,
    ):
        self.base_url = (base_url or os.getenv(
            "LLAMA_SERVER_URL", "http://127.0.0.1:8080"
        )).rstrip("/")
        self.model = model or os.getenv("LLAMA_MODEL", "lfm2.5-1.2b")
        self.timeout_seconds = timeout_seconds
        self.usage_records = []

    def generate(self, messages: list[dict[str, str]], output_schema: dict) -> str:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.1,
            "max_tokens": 256,
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "tool_call",
                    "schema": output_schema,
                },
            },
        }

        request = Request(
            f"{self.base_url}/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with span("model.inference", **{"llm.model_name": self.model, "quantization": os.getenv("POCKET_MODEL_QUANTIZATION", "unknown")}) as inference:
                content_attributes(**{"input.value": messages, "input.mime_type": "application/json"})
                if content_enabled():
                    for index, message in enumerate(messages):
                        content_attributes(**{f"llm.input_messages.{index}.message.role": message["role"],
                                              f"llm.input_messages.{index}.message.content": message["content"]})
                with urlopen(request, timeout=self.timeout_seconds) as response:
                    result = json.load(response)
                usage = result.get("usage") or {}
                self.usage_records.append({key: usage[key] for key in ("prompt_tokens", "completion_tokens", "total_tokens")
                                           if isinstance(usage.get(key), int) and not isinstance(usage.get(key), bool)})
                if inference:
                    for source, target in (("prompt_tokens", "prompt"), ("completion_tokens", "completion"), ("total_tokens", "total")):
                        count = usage.get(source)
                        if isinstance(count, int) and not isinstance(count, bool) and count >= 0:
                            inference.set_attribute("llm.token_count." + target, count)
                choices = result.get("choices") or []
                message = choices[0].get("message", {}) if choices and isinstance(choices[0], dict) else {}
                output = message.get("content")
                if isinstance(output, str):
                    content_attributes(**{"output.value": output,
                                          "llm.output_messages.0.message.role": message.get("role", "assistant"),
                                          "llm.output_messages.0.message.content": output})
        except HTTPError as error:
            details = error.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"llama-server returned HTTP {error.code}: {details}"
            ) from error
        except URLError as error:
            raise RuntimeError(
                f"Could not connect to llama-server at {self.base_url}: {error.reason}"
            ) from error

        try:
            return result["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise RuntimeError(
                f"Unexpected llama-server response: {result}"
            ) from error


def as_generator(model_client: ModelClient, output_schema: dict) -> Callable:
    """Adapt a model client to the callback expected by the agent loop."""
    return lambda messages: model_client.generate(messages, output_schema)
