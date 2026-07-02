"""Perfilado: detecta el tipo de cada columna y calcula estadisticas por columna.

La deteccion de tipo va mas alla del dtype de pandas: distingue identificadores,
categorias, texto libre, fechas, booleanos y numericas, usando heuristicas de
cardinalidad y contenido.
"""

from __future__ import annotations

import pandas as pd
from pandas.api import types as ptypes

from app.models import ColumnKind, ColumnProfile


def profile_dataframe(df: pd.DataFrame) -> list[ColumnProfile]:
    return [_profile_column(df[col]) for col in df.columns]


def _profile_column(series: pd.Series) -> ColumnProfile:
    n = len(series)
    non_null = int(series.notna().sum())
    null_count = n - non_null
    null_pct = (null_count / n * 100) if n else 0.0
    unique = int(series.nunique(dropna=True))

    kind = _detect_kind(series, unique, non_null)
    stats: dict = {}
    top_values: list[tuple] = []

    if kind == ColumnKind.NUMERIC:
        num = pd.to_numeric(series, errors="coerce").dropna()
        if not num.empty:
            stats = {
                "min": _round(num.min()),
                "max": _round(num.max()),
                "mean": _round(num.mean()),
                "median": _round(num.median()),
                "std": _round(num.std()) if len(num) > 1 else 0.0,
                "sum": _round(num.sum()),
            }
    elif kind == ColumnKind.DATETIME:
        dt = pd.to_datetime(series, errors="coerce").dropna()
        if not dt.empty:
            stats = {"start": str(dt.min().date()), "end": str(dt.max().date())}
    elif kind in (ColumnKind.CATEGORICAL, ColumnKind.BOOLEAN):
        vc = series.value_counts(dropna=True).head(10)
        top_values = [(idx, int(cnt)) for idx, cnt in vc.items()]

    return ColumnProfile(
        name=str(series.name),
        kind=kind,
        dtype=str(series.dtype),
        non_null=non_null,
        null_count=null_count,
        null_pct=null_pct,
        unique=unique,
        stats=stats,
        top_values=top_values,
    )


def _detect_kind(series: pd.Series, unique: int, non_null: int) -> ColumnKind:
    name = str(series.name).lower()

    if ptypes.is_bool_dtype(series):
        return ColumnKind.BOOLEAN

    if ptypes.is_datetime64_any_dtype(series):
        return ColumnKind.DATETIME

    if ptypes.is_numeric_dtype(series):
        # Un numerico casi unico que parece id (por nombre o cardinalidad) es identificador.
        if non_null and unique / non_null > 0.95 and ("id" in name or "codigo" in name):
            return ColumnKind.IDENTIFIER
        return ColumnKind.NUMERIC

    # Objeto/texto: intentar fecha primero.
    if _looks_like_datetime(series):
        return ColumnKind.DATETIME

    # Booleano disfrazado de texto (si/no, true/false).
    lowered = series.dropna().astype(str).str.strip().str.lower()
    bool_values = {"si", "no", "true", "false", "yes", "0", "1"}
    if not lowered.empty and set(lowered.unique()) <= bool_values:
        return ColumnKind.BOOLEAN

    if non_null == 0:
        return ColumnKind.TEXT

    ratio = unique / non_null
    if ratio > 0.9 and ("id" in name or "codigo" in name or "email" in name):
        return ColumnKind.IDENTIFIER
    if ratio > 0.5:
        return ColumnKind.TEXT  # alta cardinalidad: texto libre
    return ColumnKind.CATEGORICAL


def _looks_like_datetime(series: pd.Series) -> bool:
    sample = series.dropna().astype(str).head(20)
    if sample.empty:
        return False
    parsed = pd.to_datetime(sample, errors="coerce", format="mixed")
    return parsed.notna().mean() >= 0.8


def _round(value: float) -> float:
    try:
        return round(float(value), 2)
    except (TypeError, ValueError):
        return 0.0
