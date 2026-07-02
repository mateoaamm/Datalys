"""Fixtures compartidas para los tests."""

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def sales_df() -> pd.DataFrame:
    rng = np.random.default_rng(7)
    n = 120
    df = pd.DataFrame(
        {
            "fecha": pd.date_range("2025-01-01", periods=n, freq="D").astype(str),
            "ciudad": rng.choice(["Pereira", "Cali", "Bogota"], n),
            "categoria": rng.choice(["A", "B"], n),
            "unidades": rng.integers(1, 10, n),
            "precio": rng.normal(100, 20, n).round(2),
        }
    )
    return df


@pytest.fixture
def df_with_issues() -> pd.DataFrame:
    df = pd.DataFrame(
        {
            "id": [1, 2, 3, 4, 4],  # un duplicado al final
            "monto": [10.0, 20.0, None, 40.0, 40.0],  # un nulo
            "tipo": ["x", "x", "x", "y", "y"],
        }
    )
    return df
