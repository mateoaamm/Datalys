"""Tests de deteccion de tipos y estadisticas."""

from app.core.profiling import profile_dataframe
from app.models import ColumnKind


def test_detects_column_kinds(sales_df):
    profiles = {p.name: p for p in profile_dataframe(sales_df)}
    assert profiles["fecha"].kind == ColumnKind.DATETIME
    assert profiles["ciudad"].kind == ColumnKind.CATEGORICAL
    assert profiles["unidades"].kind == ColumnKind.NUMERIC
    assert profiles["precio"].kind == ColumnKind.NUMERIC


def test_numeric_stats_present(sales_df):
    p = {p.name: p for p in profile_dataframe(sales_df)}["unidades"]
    assert "mean" in p.stats and "min" in p.stats and "max" in p.stats
    assert p.stats["min"] <= p.stats["mean"] <= p.stats["max"]


def test_categorical_top_values(sales_df):
    p = {p.name: p for p in profile_dataframe(sales_df)}["ciudad"]
    assert len(p.top_values) > 0
    assert p.top_values[0][1] >= p.top_values[-1][1]  # ordenado desc


def test_identifier_detection():
    import pandas as pd

    df = pd.DataFrame({"cliente_id": range(100), "x": [1] * 100})
    profiles = {p.name: p for p in profile_dataframe(df)}
    assert profiles["cliente_id"].kind == ColumnKind.IDENTIFIER
