"""Optional, content-free OpenTelemetry spans for Pocket."""
import os
from contextlib import contextmanager
from uuid import uuid4
from functools import wraps
import inspect
import json
from contextvars import ContextVar

_tracer = None
_evaluation_tracer = None
_evaluation_provider = None
_run_id = ContextVar("pocket_run_id", default=None)
_project = ContextVar("pocket_trace_project", default="Pocket")


@contextmanager
def evaluation_project():
    token = _project.set("Pocket-Evaluations")
    try:
        yield
    finally:
        _project.reset(token)


@contextmanager
def run_context(run_id):
    token = _run_id.set(run_id)
    try:
        yield
    finally:
        _run_id.reset(token)


def current_run_id():
    return _run_id.get()


def configure():
    global _tracer, _evaluation_tracer, _evaluation_provider
    if os.getenv("POCKET_TRACING", "0") != "1":
        return
    if (_project.get() == "Pocket" and _tracer is not None or
            _project.get() == "Pocket-Evaluations" and _evaluation_tracer is not None):
        return
    try:
        from opentelemetry import trace
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.sdk.resources import Resource
        project = _project.get()
        provider = TracerProvider(resource=Resource.create({"openinference.project.name": project}))
        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(
            endpoint=os.getenv("POCKET_OTLP_ENDPOINT", "http://127.0.0.1:6006/v1/traces"),
            headers={"x-project-name": project},
            timeout=1,
        )))
        if project == "Pocket-Evaluations":
            _evaluation_provider = provider
            _evaluation_tracer = provider.get_tracer("pocket.evaluation", "0.1.0")
        else:
            trace.set_tracer_provider(provider)
            _tracer = trace.get_tracer("pocket", "0.1.0")
    except Exception:
        return


@contextmanager
def span(name, **attributes):
    configure()
    tracer = _evaluation_tracer if _project.get() == "Pocket-Evaluations" else _tracer
    if tracer is None:
        yield None
        return
    # Disable exception recording because exception text may contain private data.
    with tracer.start_as_current_span(name, record_exception=False, set_status_on_exception=False) as active:
        kind = {"agent.request": "AGENT", "agent.run": "AGENT",
                "model.inference": "LLM", "tool.execute": "TOOL"}.get(name, "CHAIN")
        active.set_attribute("openinference.span.kind", kind)
        if current_run_id():
            active.set_attribute("run_id", current_run_id())
        for key, value in attributes.items():
            active.set_attribute(key, value)
        try:
            yield active
        except Exception as error:
            active.set_attribute("error.type", type(error).__name__)
            from opentelemetry.trace import Status, StatusCode
            active.set_status(Status(StatusCode.ERROR))
            raise


def request_id():
    return uuid4().hex


def attributes(**values):
    if _tracer is not None or _evaluation_tracer is not None:
        from opentelemetry import trace
        current = trace.get_current_span()
        for key, value in values.items():
            current.set_attribute(key, value)


def content_enabled():
    return os.getenv("POCKET_SYNTHETIC_PHOENIX_CONTENT") == "1"


def content_attributes(**values):
    if not content_enabled():
        return
    from trajectories import sanitize
    attributes(**{key: (value if isinstance(value, str) else json.dumps(value, ensure_ascii=False))
                  for key, value in sanitize(values).items()})


def flush():
    if _tracer is not None:
        from opentelemetry import trace
        trace.get_tracer_provider().force_flush(timeout_millis=100)
    if _evaluation_provider is not None:
        _evaluation_provider.force_flush(timeout_millis=1000)


def traced(name):
    def decorate(function):
        if inspect.iscoroutinefunction(function):
            @wraps(function)
            async def async_wrapper(*args, **kwargs):
                with span(name):
                    return await function(*args, **kwargs)
            return async_wrapper
        @wraps(function)
        def wrapper(*args, **kwargs):
            with span(name):
                return function(*args, **kwargs)
        return wrapper
    return decorate
