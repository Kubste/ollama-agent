import json
import pandas as pd
from utils import DATA_PATH, read_data

ALLOWED_OPS = {"==", "!=", ">", "<", ">=", "<="}

def filter_summary(column: str, value: str, operator: str = "==") -> str:
    """
    Filter sales records by a condition and return orders_count, quantity_sum, revenue_sum, and revenue_mean.
    PREREQUISITE: Call `get_schema` first to verify exact column names and values.
    Args:
        column: Exact name of an existing column (e.g., 'product', 'category', 'region', 'revenue', 'quantity').
        value: Value to compare against (e.g., 'Laptop', 'Wroclaw', '10000').
        operator: Comparison operator. One of: '==', '!=', '>', '<', '>=', '<='. Default is '=='.
    """

    DATA = read_data(DATA_PATH)

    if column not in DATA.columns:
        return json.dumps({"error": f"Unknown column: {column}"})
    if operator not in ALLOWED_OPS:
        return json.dumps({"error": f"Invalid operator. Allowed: {sorted(ALLOWED_OPS)}"})

    series = DATA[column]
    if pd.api.types.is_numeric_dtype(series):
        try:
            num_val = float(value)
        except ValueError:
            return json.dumps({"error": f"Expected numeric value for column '{column}', got '{value}'"})
        
        ops_map = {
            "==": series == num_val,
            "!=": series != num_val,
            ">": series > num_val,
            "<": series < num_val,
            ">=": series >= num_val,
            "<=": series <= num_val,
        }
        mask = ops_map[operator]

    else:
        s_lower = series.astype(str).str.lower()
        v_lower = str(value).lower()
        if operator == "==":
            mask = s_lower == v_lower
        elif operator == "!=":
            mask = s_lower != v_lower
        else:
            return json.dumps({"error": "Only '==' and '!=' are supported for text columns"})

    subset = DATA[mask]
    return json.dumps({
        "column": column,
        "operator": operator,
        "value": value,
        "orders_count": int(len(subset)),
        "quantity_sum": int(subset["quantity"].sum()),
        "revenue_sum": round(float(subset["revenue"].sum()), 2),
        "revenue_mean": round(float(subset["revenue"].mean()), 2) if len(subset) > 0 else 0.0,
    }, ensure_ascii=False)
