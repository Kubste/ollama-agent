import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from utils import DATA_PATH, PLOTS_DIR, read_data

def create_plot(
    plot_type: str = "monthly_line",
    group_by: str = "product",
    metric: str = "revenue",
    filename: str = "sales_plot.png",
    ) -> str:

    """
    Generate a chart from sales data and save it as a PNG file in the plots/ directory.
    Args:
        plot_type: Chart type. Either 'monthly_line' (monthly revenue trend) or 'bar' (grouped sum bar chart).
        group_by: Categorical column for 'bar' chart (e.g., 'product', 'region', 'category').
        metric: Numeric column to plot (default: 'revenue').
        filename: Output PNG filename (e.g., 'monthly_revenue.png').
    """
    DATA = read_data(DATA_PATH)
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)

    safe_name = Path(filename).name
    if not safe_name.endswith(".png"):
        safe_name += ".png"
    output_path = PLOTS_DIR / safe_name

    if metric not in DATA.columns or not pd.api.types.is_numeric_dtype(DATA[metric]):
        return json.dumps({"error": f"Invalid numeric metric: {metric}"})

    fig, ax = plt.subplots(figsize=(10, 5))

    if plot_type == "monthly_line":
        df = DATA.copy()
        df["month"] = pd.to_datetime(df["date"]).dt.to_period("M").astype(str)
        monthly = df.groupby("month")[metric].sum().sort_index()
        ax.plot(monthly.index, monthly.values, marker="o", linewidth=2, color="#1f77b4")
        ax.set_title(f"Miesięczny trend: {metric}")
        ax.set_xlabel("Miesiąc")
        ax.set_ylabel(metric)
        plt.xticks(rotation=45)

    elif plot_type == "bar":
        if group_by not in DATA.columns:
            plt.close(fig)
            return json.dumps({"error": f"Unknown group_by column: {group_by}"})
        grouped = DATA.groupby(group_by)[metric].sum().sort_values(ascending=False)
        ax.bar(grouped.index.astype(str), grouped.values, color="#2ca02c")
        ax.set_title(f"Suma '{metric}' według '{group_by}'")
        ax.set_xlabel(group_by)
        ax.set_ylabel(metric)
        
    else:
        plt.close(fig)
        return json.dumps({"error": "Invalid plot_type. Use 'monthly_line' or 'bar'"})

    ax.grid(True, linestyle="--", alpha=0.6)
    plt.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)

    return json.dumps({"status": "saved", "file_path": str(output_path)}, ensure_ascii=False)
