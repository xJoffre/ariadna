import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from typing import Any

import litellm
from opentelemetry import metrics, trace
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from ariadna.config import (
    CHAT_MODEL,
    EMBEDDING_MODEL,
    JUDGE_MODEL,
    OTEL_ENDPOINT,
    RERANK_MODEL,
)

SECONDS_BUCKETS = (0.05, 0.1, 0.25, 0.5, 1, 1.5, 2, 3, 5, 10, 20, 30, 60)
METRICS_INTERVAL_MS = 10_000

tracer = trace.get_tracer("ariadna")
meter = metrics.get_meter("ariadna")
stage_seconds = meter.create_histogram(
    "ariadna.stage.duration",
    unit="s",
    description="Time spent in each stage of a query, job or tool call.",
    explicit_bucket_boundaries_advisory=SECONDS_BUCKETS,
)
llm_cost = meter.create_counter(
    "ariadna.llm.cost_usd",
    description="Cost of the model calls, as LiteLLM reports it.",
)
provider_errors = meter.create_counter(
    "ariadna.provider.errors", description="Failed calls to a model provider."
)


def record_stage(name: str, seconds: float) -> None:
    stage_seconds.record(seconds, {"stage": name})


@contextmanager
def stage(name: str, **attributes: str | int) -> Iterator[trace.Span]:
    started = time.perf_counter()
    with tracer.start_as_current_span(name, attributes=attributes) as span:
        try:
            yield span
        finally:
            record_stage(name, time.perf_counter() - started)


def trace_id() -> str:
    context = trace.get_current_span().get_span_context()
    return trace.format_trace_id(context.trace_id) if context.is_valid else ""


def labels(model: str) -> dict[str, str]:
    name, provider, _, _ = litellm.get_llm_provider(model)
    return {"provider": provider, "model": name}


def provider(call: dict[str, Any]) -> dict[str, str]:
    params = call.get("litellm_params") or {}
    return {
        "provider": str(params.get("custom_llm_provider") or "unknown"),
        "model": str(call.get("model") or "unknown"),
    }


def on_success(
    call: dict[str, Any], response: Any, started: datetime, ended: datetime
) -> None:
    llm_cost.add(float(call.get("response_cost") or 0), provider(call))


def on_failure(
    call: dict[str, Any], response: Any, started: datetime, ended: datetime
) -> None:
    provider_errors.add(1, provider(call))


def start(service: str) -> bool:
    if not OTEL_ENDPOINT:
        return False
    resource = Resource.create({"service.name": service})
    traces = TracerProvider(resource=resource)
    traces.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(traces)
    reader = PeriodicExportingMetricReader(
        OTLPMetricExporter(), export_interval_millis=METRICS_INTERVAL_MS
    )
    metrics.set_meter_provider(
        MeterProvider(resource=resource, metric_readers=[reader])
    )
    for model in {CHAT_MODEL, EMBEDDING_MODEL, RERANK_MODEL, JUDGE_MODEL}:
        llm_cost.add(0, labels(model))
        provider_errors.add(0, labels(model))
    litellm.success_callback.append(on_success)
    litellm.failure_callback.append(on_failure)
    return True
