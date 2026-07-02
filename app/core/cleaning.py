"""Limpieza basica y conservadora.

Decisiones de diseno deliberadas:
- Eliminar duplicados EXACTOS es seguro -> se hace.
- Los nulos NO se imputan automaticamente (depende del caso de negocio);
  solo se reportan para que el usuario decida.
- Los outliers NO se eliminan: en datos de negocio un valor extremo suele ser
  legitimo (la venta atipica, el cliente gigante). Se MARCAN y se cuentan.
"""

from __future__ import annotations

import pandas as pd
from pandas.api import types as ptypes

from app.models import CleaningReport


def clean_dataframe(df: pd.DataFrame) -> tuple[pd.DataFrame, CleaningReport]:
    rows_before = len(df)

    # 1) Duplicados exactos (filas identicas en todas las columnas).
    deduped = df.drop_duplicates().reset_index(drop=True)
    duplicates_removed = rows_before - len(deduped)

    # 2) Reporte de nulos por columna (sin imputar).
    null_counts = {
        col: int(deduped[col].isna().sum()) for col in deduped.columns if deduped[col].isna().any()
    }

    # 3) Marcado de outliers en columnas numericas (regla IQR), sin eliminarlos.
    outliers = _flag_outliers(deduped)

    notes: list[str] = []
    if duplicates_removed:
        notes.append(f"Se eliminaron {duplicates_removed} filas duplicadas exactas.")
    if null_counts:
        notes.append(f"{len(null_counts)} columnas contienen valores faltantes (no se imputaron).")
    if outliers:
        notes.append(
            f"Se marcaron valores atipicos en {len(outliers)} columnas (no se eliminaron)."
        )

    report = CleaningReport(
        rows_before=rows_before,
        rows_after=len(deduped),
        duplicates_removed=duplicates_removed,
        columns_with_nulls=null_counts,
        outliers_flagged=outliers,
        notes=notes,
    )
    return deduped, report


def _flag_outliers(df: pd.DataFrame) -> dict[str, int]:
    """Cuenta outliers por el metodo del rango intercuartilico (IQR)."""
    flagged: dict[str, int] = {}
    for col in df.columns:
        if not ptypes.is_numeric_dtype(df[col]):
            continue
        series = df[col].dropna()
        if len(series) < 8:  # muy pocos datos para hablar de outliers
            continue
        q1, q3 = series.quantile(0.25), series.quantile(0.75)
        iqr = q3 - q1
        if iqr == 0:
            continue
        low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        count = int(((series < low) | (series > high)).sum())
        if count:
            flagged[col] = count
    return flagged
