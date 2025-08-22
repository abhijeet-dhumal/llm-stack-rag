"""
Telemetry Middleware for RAG Pipeline
Provides request tracing, metrics collection, and performance monitoring
"""

import json
import logging
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class MetricEvent(BaseModel):
    """A metric measurement event"""

    metric_name: str = Field(..., description="Name of the metric")
    value: float = Field(..., description="Metric value")
    unit: str = Field(..., description="Unit of measurement")
    timestamp: datetime = Field(default_factory=datetime.now)
    labels: Dict[str, str] = Field(default_factory=dict, description="Metric labels")


class SpanEvent(BaseModel):
    """A span event for distributed tracing"""

    span_id: str = Field(..., description="Unique span identifier")
    trace_id: str = Field(..., description="Trace identifier")
    parent_span_id: Optional[str] = Field(None, description="Parent span ID")
    operation_name: str = Field(..., description="Name of the operation")
    start_time: datetime = Field(..., description="When the operation started")
    end_time: Optional[datetime] = Field(None, description="When the operation ended")
    duration_ms: Optional[float] = Field(
        None, description="Operation duration in milliseconds"
    )
    status: str = Field(default="ok", description="Span status: ok, error")
    tags: Dict[str, Any] = Field(default_factory=dict, description="Span tags")
    logs: List[Dict[str, Any]] = Field(default_factory=list, description="Span logs")


class TelemetryMiddleware:
    """
    Telemetry middleware for comprehensive monitoring and observability
    """

    def __init__(self):
        self.active_traces: Dict[str, Dict[str, Any]] = {}
        self.completed_traces: List[SpanEvent] = []
        self.metrics: List[MetricEvent] = []
        self.performance_stats: Dict[str, List[float]] = {}

        logger.info("✅ TelemetryMiddleware initialized")

    def start_trace(self, operation_name: str, **tags) -> str:
        """
        Start a new trace

        Args:
            operation_name: Name of the operation being traced
            **tags: Additional tags for the trace

        Returns:
            Trace ID
        """
        trace_id = str(uuid.uuid4())
        span_id = str(uuid.uuid4())

        span = SpanEvent(
            span_id=span_id,
            trace_id=trace_id,
            operation_name=operation_name,
            start_time=datetime.now(),
            tags=tags,
        )

        self.active_traces[trace_id] = {
            "root_span": span,
            "spans": {span_id: span},
            "metrics": [],
        }

        logger.debug(f"🔍 Started trace {trace_id} for operation: {operation_name}")
        return trace_id

    def start_span(
        self,
        trace_id: str,
        operation_name: str,
        parent_span_id: Optional[str] = None,
        **tags,
    ) -> str:
        """
        Start a new span within an existing trace

        Args:
            trace_id: ID of the parent trace
            operation_name: Name of the operation
            parent_span_id: ID of the parent span
            **tags: Additional tags

        Returns:
            Span ID
        """
        if trace_id not in self.active_traces:
            logger.warning(f"⚠️ Trace {trace_id} not found, creating new trace")
            return self.start_trace(operation_name, **tags)

        span_id = str(uuid.uuid4())

        span = SpanEvent(
            span_id=span_id,
            trace_id=trace_id,
            parent_span_id=parent_span_id,
            operation_name=operation_name,
            start_time=datetime.now(),
            tags=tags,
        )

        self.active_traces[trace_id]["spans"][span_id] = span

        logger.debug(f"🔍 Started span {span_id} for operation: {operation_name}")
        return span_id

    def end_span(self, trace_id: str, span_id: str, status: str = "ok", **tags) -> None:
        """
        End a span

        Args:
            trace_id: ID of the trace
            span_id: ID of the span to end
            status: Final status of the span
            **tags: Additional tags to add
        """
        if trace_id not in self.active_traces:
            logger.warning(f"⚠️ Trace {trace_id} not found")
            return

        if span_id not in self.active_traces[trace_id]["spans"]:
            logger.warning(f"⚠️ Span {span_id} not found in trace {trace_id}")
            return

        span = self.active_traces[trace_id]["spans"][span_id]
        span.end_time = datetime.now()
        span.duration_ms = (span.end_time - span.start_time).total_seconds() * 1000
        span.status = status
        span.tags.update(tags)

        logger.debug(f"🏁 Ended span {span_id}, duration: {span.duration_ms:.2f}ms")

    def end_trace(self, trace_id: str, status: str = "ok") -> None:
        """
        End a trace and move it to completed traces

        Args:
            trace_id: ID of the trace to end
            status: Final status of the trace
        """
        if trace_id not in self.active_traces:
            logger.warning(f"⚠️ Trace {trace_id} not found")
            return

        trace_data = self.active_traces[trace_id]

        # End the root span if not already ended
        root_span = trace_data["root_span"]
        if root_span.end_time is None:
            self.end_span(trace_id, root_span.span_id, status)

        # Move all spans to completed traces
        for span in trace_data["spans"].values():
            self.completed_traces.append(span)

        # Clean up active trace
        del self.active_traces[trace_id]

        # Keep only last 1000 completed traces
        if len(self.completed_traces) > 1000:
            self.completed_traces = self.completed_traces[-1000:]

        logger.debug(f"🏁 Completed trace {trace_id}")

    def add_span_log(
        self, trace_id: str, span_id: str, message: str, level: str = "info", **fields
    ) -> None:
        """
        Add a log entry to a span

        Args:
            trace_id: ID of the trace
            span_id: ID of the span
            message: Log message
            level: Log level
            **fields: Additional fields
        """
        if trace_id not in self.active_traces:
            return

        if span_id not in self.active_traces[trace_id]["spans"]:
            return

        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "level": level,
            "message": message,
            **fields,
        }

        self.active_traces[trace_id]["spans"][span_id].logs.append(log_entry)

    def record_metric(
        self, metric_name: str, value: float, unit: str = "", **labels
    ) -> None:
        """
        Record a metric measurement

        Args:
            metric_name: Name of the metric
            value: Metric value
            unit: Unit of measurement
            **labels: Metric labels
        """
        metric = MetricEvent(
            metric_name=metric_name, value=value, unit=unit, labels=labels
        )

        self.metrics.append(metric)

        # Keep only last 10000 metrics
        if len(self.metrics) > 10000:
            self.metrics = self.metrics[-10000:]

        # Update performance stats
        if metric_name not in self.performance_stats:
            self.performance_stats[metric_name] = []

        self.performance_stats[metric_name].append(value)

        # Keep only last 1000 values per metric
        if len(self.performance_stats[metric_name]) > 1000:
            self.performance_stats[metric_name] = self.performance_stats[metric_name][
                -1000:
            ]

        logger.debug(f"📊 Recorded metric {metric_name}: {value} {unit}")

    @asynccontextmanager
    async def trace_operation(
        self, operation_name: str, trace_id: Optional[str] = None, **tags
    ):
        """
        Context manager for tracing an operation

        Args:
            operation_name: Name of the operation
            trace_id: Existing trace ID, or None to create new trace
            **tags: Additional tags
        """
        if trace_id is None:
            trace_id = self.start_trace(operation_name, **tags)
            span_id = self.active_traces[trace_id]["root_span"].span_id
            is_root = True
        else:
            span_id = self.start_span(trace_id, operation_name, **tags)
            is_root = False

        start_time = time.time()

        try:
            yield trace_id, span_id

            # Record success metrics
            duration_ms = (time.time() - start_time) * 1000
            self.record_metric(
                f"{operation_name}_duration", duration_ms, "ms", status="success"
            )
            self.record_metric(f"{operation_name}_count", 1, "count", status="success")

            self.end_span(trace_id, span_id, "ok", duration_ms=duration_ms)

        except Exception as e:
            # Record error metrics
            duration_ms = (time.time() - start_time) * 1000
            self.record_metric(
                f"{operation_name}_duration", duration_ms, "ms", status="error"
            )
            self.record_metric(f"{operation_name}_count", 1, "count", status="error")
            self.record_metric(f"{operation_name}_errors", 1, "count")

            self.add_span_log(trace_id, span_id, f"Operation failed: {str(e)}", "error")
            self.end_span(
                trace_id, span_id, "error", error=str(e), duration_ms=duration_ms
            )

            raise
        finally:
            if is_root:
                self.end_trace(trace_id)

    def get_performance_summary(self, hours: int = 24) -> Dict[str, Any]:
        """
        Get performance summary for the last N hours

        Args:
            hours: Number of hours to look back

        Returns:
            Performance summary
        """
        cutoff_time = datetime.now().timestamp() - (hours * 3600)

        # Filter recent metrics
        recent_metrics = [
            m for m in self.metrics if m.timestamp.timestamp() > cutoff_time
        ]

        # Calculate statistics
        total_requests = len(
            [m for m in recent_metrics if m.metric_name.endswith("_count")]
        )

        # Calculate average response times
        response_times = {}
        for metric in recent_metrics:
            if metric.metric_name.endswith("_duration"):
                operation = metric.metric_name.replace("_duration", "")
                if operation not in response_times:
                    response_times[operation] = []
                response_times[operation].append(metric.value)

        avg_response_times = {
            op: sum(times) / len(times) if times else 0
            for op, times in response_times.items()
        }

        # Calculate error rates
        error_counts = {}
        success_counts = {}

        for metric in recent_metrics:
            if metric.metric_name.endswith("_count"):
                operation = metric.metric_name.replace("_count", "")
                status = metric.labels.get("status", "unknown")

                if status == "error":
                    error_counts[operation] = (
                        error_counts.get(operation, 0) + metric.value
                    )
                elif status == "success":
                    success_counts[operation] = (
                        success_counts.get(operation, 0) + metric.value
                    )

        error_rates = {}
        for operation in set(list(error_counts.keys()) + list(success_counts.keys())):
            errors = error_counts.get(operation, 0)
            successes = success_counts.get(operation, 0)
            total = errors + successes
            error_rates[operation] = (errors / total * 100) if total > 0 else 0

        return {
            "time_range_hours": hours,
            "total_requests": total_requests,
            "active_traces": len(self.active_traces),
            "completed_traces": len(self.completed_traces),
            "average_response_times_ms": avg_response_times,
            "error_rates_percent": error_rates,
            "total_metrics_recorded": len(recent_metrics),
        }

    def get_trace_details(self, trace_id: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed information about a specific trace

        Args:
            trace_id: ID of the trace

        Returns:
            Trace details or None if not found
        """
        # Check active traces first
        if trace_id in self.active_traces:
            trace_data = self.active_traces[trace_id]
            return {
                "trace_id": trace_id,
                "status": "active",
                "root_span": trace_data["root_span"].dict(),
                "spans": [span.dict() for span in trace_data["spans"].values()],
                "metrics": trace_data["metrics"],
            }

        # Check completed traces
        completed_spans = [
            span for span in self.completed_traces if span.trace_id == trace_id
        ]
        if completed_spans:
            root_span = next(
                (span for span in completed_spans if span.parent_span_id is None), None
            )
            return {
                "trace_id": trace_id,
                "status": "completed",
                "root_span": root_span.dict() if root_span else None,
                "spans": [span.dict() for span in completed_spans],
                "total_duration_ms": root_span.duration_ms if root_span else None,
            }

        return None

    def get_recent_activity(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get recent telemetry activity

        Args:
            limit: Maximum number of activities to return

        Returns:
            List of recent activities
        """
        activities = []

        # Add recent completed traces
        for span in sorted(
            self.completed_traces, key=lambda x: x.start_time, reverse=True
        )[: limit // 2]:
            if span.parent_span_id is None:  # Root spans only
                activities.append(
                    {
                        "timestamp": span.start_time,
                        "type": "trace_completed",
                        "message": f"Completed {span.operation_name} in {span.duration_ms:.1f}ms",
                        "status": span.status,
                        "trace_id": span.trace_id,
                    }
                )

        # Add recent metrics
        for metric in sorted(self.metrics, key=lambda x: x.timestamp, reverse=True)[
            : limit // 2
        ]:
            activities.append(
                {
                    "timestamp": metric.timestamp,
                    "type": "metric_recorded",
                    "message": f"Recorded {metric.metric_name}: {metric.value} {metric.unit}",
                    "metric_name": metric.metric_name,
                    "value": metric.value,
                }
            )

        # Sort by timestamp and return limited results
        activities.sort(key=lambda x: x["timestamp"], reverse=True)
        return activities[:limit]

    def clear_old_data(self, hours: int = 24) -> Dict[str, int]:
        """
        Clear old telemetry data to prevent memory issues

        Args:
            hours: Age threshold in hours

        Returns:
            Count of cleared items
        """
        cutoff_time = datetime.now().timestamp() - (hours * 3600)

        # Clear old metrics
        old_metrics_count = len(self.metrics)
        self.metrics = [
            m for m in self.metrics if m.timestamp.timestamp() > cutoff_time
        ]
        cleared_metrics = old_metrics_count - len(self.metrics)

        # Clear old completed traces
        old_traces_count = len(self.completed_traces)
        self.completed_traces = [
            t for t in self.completed_traces if t.start_time.timestamp() > cutoff_time
        ]
        cleared_traces = old_traces_count - len(self.completed_traces)

        logger.info(
            f"🧹 Cleared {cleared_metrics} old metrics and {cleared_traces} old traces"
        )

        return {"cleared_metrics": cleared_metrics, "cleared_traces": cleared_traces}
