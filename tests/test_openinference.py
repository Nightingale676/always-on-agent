import json
import os
import unittest
from unittest.mock import patch

from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from pocket import telemetry
from pocket.model_client import LlamaCppClient


class Response:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def read(self, *args):
        return json.dumps(self.body).encode()


class OpenInferenceTests(unittest.TestCase):
    def run_model(self, content, usage):
        exporter = InMemorySpanExporter()
        provider = TracerProvider()
        provider.add_span_processor(SimpleSpanProcessor(exporter))
        body = {"choices": [{"message": {"role": "assistant", "content": "synthetic output"}}]}
        if usage is not None:
            body["usage"] = usage
        messages = [{"role": "user", "content": "synthetic private input"}]
        with patch.object(telemetry, "_tracer", provider.get_tracer("test")), patch.dict(
                os.environ, {"POCKET_SYNTHETIC_PHOENIX_CONTENT": content}), patch(
                "pocket.model_client.urlopen", return_value=Response(body)):
            self.assertEqual(LlamaCppClient().generate(messages, {}), "synthetic output")
        return dict(exporter.get_finished_spans()[0].attributes)

    def test_content_disabled_and_missing_usage(self):
        attributes = self.run_model("0", None)
        self.assertEqual(attributes["openinference.span.kind"], "LLM")
        self.assertEqual(attributes["llm.model_name"], "lfm2.5-1.2b")
        self.assertNotIn("input.value", attributes)
        self.assertNotIn("output.value", attributes)
        self.assertNotIn("llm.token_count.total", attributes)
        self.assertFalse(any("synthetic private input" in str(value) for value in attributes.values()))

    def test_synthetic_content_and_provider_usage(self):
        attributes = self.run_model("1", {"prompt_tokens": 12, "completion_tokens": 4, "total_tokens": 16})
        self.assertEqual(attributes["llm.token_count.total"], 16)
        self.assertEqual(attributes["llm.token_count.prompt"], 12)
        self.assertEqual(attributes["llm.token_count.completion"], 4)
        self.assertEqual(attributes["llm.input_messages.0.message.content"], "synthetic private input")
        self.assertEqual(attributes["llm.output_messages.0.message.content"], "synthetic output")


if __name__ == "__main__":
    unittest.main()
