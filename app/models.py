"""Estructuras de datos del analisis.

El principio rector es "calcular, luego narrar": Python produce estos objetos
con TODOS los numeros, y la capa de IA solo los redacta en prosa. La IA nunca
calcula ni inventa cifras.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ColumnKind(str, Enum):
    NUMERIC = "numeric"
    DATETIME = "datetime"
    CATEGORICAL = "categorical"
    BOOLEAN = "boolean"
    TEXT = "text"
    IDENTIFIER = "identifier"


@dataclass
class ColumnProfile:
    name: str
    kind: ColumnKind
    dtype: str
    non_null: int
    null_count: int
    null_pct: float
    unique: int
    # Estadisticas segun el tipo (numerica o categorica). Solo se llenan las que aplican.
    stats: dict[str, Any] = field(default_factory=dict)
    top_values: list[tuple[Any, int]] = field(default_factory=list)


@dataclass
class Insight:
    """Un hallazgo concreto, ya calculado, listo para narrar."""

    kind: str  # "correlation" | "trend" | "dominance" | "missing" | "outlier" | "overview"
    title: str
    detail: str  # descripcion factual generada por reglas (sin IA)
    severity: str = "info"  # "info" | "notice" | "warning"


@dataclass
class ChartSpec:
    """Especificacion de un grafico recomendado por reglas."""

    chart_type: str  # "bar" | "line" | "hist" | "scatter"
    title: str
    columns: list[str]
    image_path: str | None = None  # se rellena al renderizar


@dataclass
class CleaningReport:
    rows_before: int
    rows_after: int
    duplicates_removed: int
    columns_with_nulls: dict[str, int] = field(default_factory=dict)
    outliers_flagged: dict[str, int] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)


@dataclass
class DatasetFacts:
    """El objeto de 'hechos' que resume todo el analisis. Es lo unico que ve la IA."""

    source_name: str
    n_rows: int
    n_cols: int
    columns: list[ColumnProfile]
    cleaning: CleaningReport
    insights: list[Insight]
    charts: list[ChartSpec]

    def to_narration_payload(self) -> dict[str, Any]:
        """Resumen compacto y SIN datos crudos para enviar a la IA.

        Solo agregados: nada de filas individuales del negocio del cliente.
        """
        return {
            "source": self.source_name,
            "rows": self.n_rows,
            "cols": self.n_cols,
            "columns": [
                {
                    "name": c.name,
                    "kind": c.kind.value,
                    "null_pct": round(c.null_pct, 1),
                    "unique": c.unique,
                    "stats": c.stats,
                    "top_values": [{"value": str(v), "count": n} for v, n in c.top_values[:5]],
                }
                for c in self.columns
            ],
            "cleaning": {
                "rows_before": self.cleaning.rows_before,
                "rows_after": self.cleaning.rows_after,
                "duplicates_removed": self.cleaning.duplicates_removed,
                "columns_with_nulls": self.cleaning.columns_with_nulls,
                "outliers_flagged": self.cleaning.outliers_flagged,
            },
            "insights": [
                {"kind": i.kind, "title": i.title, "detail": i.detail, "severity": i.severity}
                for i in self.insights
            ],
        }


@dataclass
class AnalysisResult:
    facts: DatasetFacts
    narrative: dict[str, str]  # {"summary": ..., "sections": {col/insight: text}}
    pdf_path: str | None = None
    excel_path: str | None = None
