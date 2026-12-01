import json
from pathlib import Path
from tools import aggregate, create_plot, detect_anomalies, filter_summary, get_schema, time_trend


def test_get_schema():
    data = json.loads(get_schema())
    assert data["rows"] == 1500
    assert "Wroclaw" in data["columns"]["region"]["unique_values"]


def test_aggregate_global_grouped_and_filtered():
    g = json.loads(aggregate("revenue", "sum"))
    assert g["result"] > 0

    by_prod = json.loads(aggregate("revenue", "sum", group_by="product"))
    assert "Laptop" in by_prod["results"]

    filtered = json.loads(aggregate("revenue", "sum", group_by="product", filter_column="region", filter_value="Wroclaw"))
    assert len(filtered["results"]) == 5


def test_aggregate_validation():
    err_col = json.loads(aggregate("nieistniejaca", "sum"))
    assert "error" in err_col
    err_op = json.loads(aggregate("revenue", "median_invalid"))
    assert "error" in err_op


def test_filter_summary_operators():
    eq_res = json.loads(filter_summary("region", "wroclaw", "=="))
    assert eq_res["orders_count"] == 386

    gt_res = json.loads(filter_summary("revenue", "15000", ">"))
    assert gt_res["orders_count"] > 0


def test_time_trend():
    res = json.loads(time_trend("revenue", "sum", "month"))
    assert len(res["results"]) == 12
    assert res["biggest_drop"] is not None
    assert res["biggest_growth"] is not None


def test_detect_anomalies():
    res = json.loads(detect_anomalies("revenue", z_threshold=2.0))
    assert res["anomalies_count"] > 0


def test_create_plot_and_security():
    res = json.loads(create_plot("monthly_line", filename="../../evil_name.png"))
    assert res["status"] == "saved"
    p = Path(res["file_path"])
    assert p.parent.name == "plots"
    assert p.exists()
