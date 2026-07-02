"""Analisis: deriva hallazgos (insights) y recomienda graficos por reglas.

Todo es deterministico y basado en los datos ya perfilados/limpios. La IA no
participa aqui: solo redacta despues lo que estas reglas calcularon.
"""

from __future__ import annotations

import pandas as pd

from app.models import ChartSpec, ColumnKind, ColumnProfile, Insight


def analyze(
    df: pd.DataFrame, profiles: list[ColumnProfile]
) -> tuple[list[Insight], list[ChartSpec]]:
    insights: list[Insight] = []
    charts: list[ChartSpec] = []

    by_kind: dict[ColumnKind, list[ColumnProfile]] = {}
    for p in profiles:
        by_kind.setdefault(p.kind, []).append(p)

    numeric = by_kind.get(ColumnKind.NUMERIC, [])
    categorical = by_kind.get(ColumnKind.CATEGORICAL, [])
    datetime_cols = by_kind.get(ColumnKind.DATETIME, [])

    insights.append(_overview_insight(df, profiles))
    insights.extend(_missing_insights(profiles))
    insights.extend(_dominance_insights(categorical))
    corr_insight = _correlation_insight(df, numeric)
    if corr_insight:
        insights.append(corr_insight)

    charts.extend(_recommend_charts(numeric, categorical, datetime_cols))
    return insights, charts


def _overview_insight(df: pd.DataFrame, profiles: list[ColumnProfile]) -> Insight:
    kinds = [p.kind.value for p in profiles]
    counts = {k: kinds.count(k) for k in set(kinds)}
    parts = ", ".join(f"{v} {k}" for k, v in sorted(counts.items()))
    return Insight(
        kind="overview",
        title="Vision general",
        detail=(
            f"El conjunto contiene {len(df):,} registros y {len(profiles)} columnas ({parts})."
        ),
    )


def _missing_insights(profiles: list[ColumnProfile]) -> list[Insight]:
    out: list[Insight] = []
    for p in profiles:
        if p.null_pct >= 20:
            out.append(
                Insight(
                    kind="missing",
                    title=f"Datos faltantes en '{p.name}'",
                    detail=(
                        f"La columna '{p.name}' tiene {p.null_pct:.0f}% de valores "
                        f"faltantes ({p.null_count} de {p.null_count + p.non_null})."
                    ),
                    severity="warning" if p.null_pct >= 50 else "notice",
                )
            )
    return out


def _dominance_insights(categorical: list[ColumnProfile]) -> list[Insight]:
    out: list[Insight] = []
    for p in categorical:
        if not p.top_values:
            continue
        top_value, top_count = p.top_values[0]
        total = sum(c for _, c in p.top_values)
        if total and top_count / total >= 0.5:
            pct = top_count / total * 100
            out.append(
                Insight(
                    kind="dominance",
                    title=f"Categoria dominante en '{p.name}'",
                    detail=(
                        f"En '{p.name}', el valor '{top_value}' concentra el "
                        f"{pct:.0f}% de los registros observados."
                    ),
                )
            )
    return out


def _correlation_insight(df: pd.DataFrame, numeric: list[ColumnProfile]) -> Insight | None:
    if len(numeric) < 2:
        return None
    cols = [p.name for p in numeric]
    corr = df[cols].corr(numeric_only=True)
    best: tuple[str, str, float] | None = None
    for i, a in enumerate(cols):
        for b in cols[i + 1 :]:
            val = corr.loc[a, b]
            if pd.isna(val):
                continue
            if best is None or abs(val) > abs(best[2]):
                best = (a, b, float(val))
    if best is None or abs(best[2]) < 0.5:
        return None
    a, b, val = best
    strength = "fuerte" if abs(val) >= 0.7 else "moderada"
    direction = "positiva" if val > 0 else "negativa"
    return Insight(
        kind="correlation",
        title=f"Correlacion entre '{a}' y '{b}'",
        detail=(
            f"Existe una correlacion {strength} {direction} (r = {val:.2f}) entre '{a}' y '{b}'."
        ),
    )


def _recommend_charts(
    numeric: list[ColumnProfile],
    categorical: list[ColumnProfile],
    datetime_cols: list[ColumnProfile],
) -> list[ChartSpec]:
    """Recomendador por reglas: el tipo y la cardinalidad deciden el grafico."""
    charts: list[ChartSpec] = []

    # Serie temporal: fecha + primera numerica -> linea.
    if datetime_cols and numeric:
        charts.append(
            ChartSpec(
                chart_type="line",
                title=f"Evolucion de '{numeric[0].name}' en el tiempo",
                columns=[datetime_cols[0].name, numeric[0].name],
            )
        )

    # Categorica de baja cardinalidad + numerica -> barras (suma por categoria).
    low_card = [c for c in categorical if c.unique <= 15]
    if low_card and numeric:
        charts.append(
            ChartSpec(
                chart_type="bar",
                title=f"'{numeric[0].name}' por '{low_card[0].name}'",
                columns=[low_card[0].name, numeric[0].name],
            )
        )

    # Distribucion de la primera numerica -> histograma.
    if numeric:
        charts.append(
            ChartSpec(
                chart_type="hist",
                title=f"Distribucion de '{numeric[0].name}'",
                columns=[numeric[0].name],
            )
        )

    # Dos numericas -> dispersion.
    if len(numeric) >= 2:
        charts.append(
            ChartSpec(
                chart_type="scatter",
                title=f"Relacion entre '{numeric[0].name}' y '{numeric[1].name}'",
                columns=[numeric[0].name, numeric[1].name],
            )
        )

    return charts[:4]  # MVP: maximo 4 graficos
