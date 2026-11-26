from .aggregate import aggregate
from .filter_summary import filter_summary
from .get_schema import get_schema
from .time_trend import time_trend

AVAILABLE_TOOLS = {
    "aggregate": aggregate,
    "filter_summary": filter_summary,
    "get_schema": get_schema,
    "time_trend": time_trend,
}

__all__ = ["aggregate", "filter_summary", "get_schema", "time_trend", "AVAILABLE_TOOLS"]