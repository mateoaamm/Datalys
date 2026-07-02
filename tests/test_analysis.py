"""Tests de generacion de insights y recomendacion de graficos."""

import numpy as np
import pandas as pd

from app.core.analysis import analyze
from app.core.profiling import profile_dataframe


def test_detects_strong_correlation():
    x = np.arange(100.0)
    df = pd.DataFrame({"a": x, "b": x * 2 + 1})  # correlacion perfecta
    insights, _ = analyze(df, profile_dataframe(df))
    assert any(i.kind == "correlation" for i in insights)


def test_recommends_charts(sales_df):
    profiles = profile_dataframe(sales_df)
    _, charts = analyze(sales_df, profiles)
    assert len(charts) > 0
    types = {c.chart_type for c in charts}
    # Con fecha+numerica deberia recomendar una linea; con numericas, histograma.
    assert "line" in types or "hist" in types


def test_overview_always_present(sales_df):
    insights, _ = analyze(sales_df, profile_dataframe(sales_df))
    assert any(i.kind == "overview" for i in insights)
