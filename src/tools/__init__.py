from .aggregate import aggregate
from .create_plot import create_plot
from .detect_anomalies import detect_anomalies
from .filter_summary import filter_summary
from .get_schema import get_schema
from .time_trend import time_trend

AVAILABLE_TOOLS = {
    "get_schema": get_schema,
    "aggregate": aggregate,
    "filter_summary": filter_summary,
    "time_trend": time_trend,
    "detect_anomalies": detect_anomalies,
    "create_plot": create_plot,
}

__all__ = [
    "get_schema",
    "aggregate",
    "filter_summary",
    "time_trend",
    "detect_anomalies",
    "create_plot",
    "AVAILABLE_TOOLS",
]
