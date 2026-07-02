"""Tests de limpieza: duplicados, nulos y outliers."""

import numpy as np
import pandas as pd

from app.core.cleaning import clean_dataframe


def test_removes_exact_duplicates(df_with_issues):
    cleaned, report = clean_dataframe(df_with_issues)
    assert report.duplicates_removed == 1
    assert report.rows_after == report.rows_before - 1


def test_reports_nulls_without_imputing(df_with_issues):
    cleaned, report = clean_dataframe(df_with_issues)
    # El nulo en 'monto' se reporta, NO se rellena.
    assert "monto" in report.columns_with_nulls
    assert cleaned["monto"].isna().any()


def test_flags_outliers_without_removing():
    # Valores con dispersion real (IQR > 0) + un extremo claro.
    rng = np.random.default_rng(1)
    data = pd.DataFrame({"v": list(rng.normal(100, 15, 60)) + [100000.0]})
    cleaned, report = clean_dataframe(data)
    assert "v" in report.outliers_flagged
    assert report.outliers_flagged["v"] >= 1
    # El outlier sigue en los datos (no se elimina).
    assert cleaned["v"].max() == 100000.0
