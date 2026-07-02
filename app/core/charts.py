"""Renderiza las especificaciones de grafico a PNG con estilo corporativo.

Usa matplotlib en modo headless (Agg). Cada grafico se guarda en disco y su
ruta queda en el ChartSpec para incrustarse en el reporte y en el dashboard.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # sin pantalla: render a archivo
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from app.models import ChartSpec  # noqa: E402

# Paleta corporativa azul-oscuro / gris.
_PRIMARY = "#1E3A5F"
_ACCENT = "#3B82C4"
_GRID = "#E5E9EF"
_TEXT = "#334155"


def _style(ax: plt.Axes, title: str) -> None:
    ax.set_title(title, color=_PRIMARY, fontsize=12, fontweight="bold", pad=12)
    ax.tick_params(colors=_TEXT, labelsize=8)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(_GRID)
    ax.grid(True, color=_GRID, linewidth=0.7, axis="y")
    ax.set_axisbelow(True)


def render_charts(df: pd.DataFrame, charts: list[ChartSpec], out_dir: Path) -> list[ChartSpec]:
    out_dir.mkdir(parents=True, exist_ok=True)
    rendered: list[ChartSpec] = []
    for i, spec in enumerate(charts):
        try:
            path = _render_one(df, spec, out_dir / f"chart_{i}.png")
            spec.image_path = str(path)
            rendered.append(spec)
        except Exception:  # noqa: BLE001  un grafico que falle no tumba el reporte
            continue
    return rendered


def _render_one(df: pd.DataFrame, spec: ChartSpec, path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(6.4, 3.6), dpi=130)

    if spec.chart_type == "line":
        x, y = spec.columns
        data = df[[x, y]].dropna().copy()
        data[x] = pd.to_datetime(data[x], errors="coerce", format="mixed")
        data = data.dropna().sort_values(x)
        ax.plot(data[x], data[y], color=_PRIMARY, linewidth=1.8)

    elif spec.chart_type == "bar":
        cat, num = spec.columns
        agg = df.groupby(cat)[num].sum().sort_values(ascending=False).head(12)
        ax.bar(agg.index.astype(str), agg.values, color=_ACCENT)
        ax.tick_params(axis="x", rotation=35)

    elif spec.chart_type == "hist":
        (col,) = spec.columns
        series = pd.to_numeric(df[col], errors="coerce").dropna()
        ax.hist(series, bins=20, color=_ACCENT, edgecolor="white", linewidth=0.5)

    elif spec.chart_type == "scatter":
        x, y = spec.columns
        data = df[[x, y]].dropna()
        ax.scatter(data[x], data[y], color=_PRIMARY, alpha=0.5, s=18)
        ax.set_xlabel(x, color=_TEXT, fontsize=8)
        ax.set_ylabel(y, color=_TEXT, fontsize=8)

    _style(ax, spec.title)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path
