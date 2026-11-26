import json
from utils import DATA_PATH, read_data

def filter_summary(column: str, value: str) -> str:
    """
    Filter sales records by a specific column value (case-insensitive) and return orders_count, quantity_sum, and revenue_sum.
    PREREQUISITE: Call `get_schema` first to verify exact column names and values. Do not guess them.
    Args:
        column: Exact name of an existing column in the dataset (e.g., 'product', 'category', 'region').
        value: Value to match in the specified column (e.g., 'Laptop', 'Wroclaw').
    """

    DATA = read_data(DATA_PATH)

    if column not in DATA.columns:
        return json.dumps({'error':'Unknown column'})
    
    subset = DATA[DATA[column].astype(str).str.lower() == str(value).lower()]
    
    return json.dumps({'orders_count': len(subset), "quantity_sum": int(subset['quantity'].sum()), 'revenue_sum': float(subset['revenue'].sum())}, ensure_ascii=False)