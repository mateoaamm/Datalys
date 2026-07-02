"""Orquestador del pipeline de analisis (sincrono, v0.1).

Flujo: ingestion -> perfilado -> limpieza -> analisis -> graficos -> narracion
-> reportes (PDF + Excel). Todo en memoria salvo los artefactos finales.
"""

from __future__ import annotations

from pathlib import Path

from app.config import get_settings
from app.core import analysis, charts, cleaning, ingestion, narration, profiling, report
from app.models import AnalysisResult, DatasetFacts


class PipelineError(Exception):
    """Error legible para el usuario durante el procesamiento."""


def run_pipeline(content: bytes, filename: str, work_dir: Path) -> AnalysisResult:
    settings = get_settings()
    work_dir.mkdir(parents=True, exist_ok=True)

    # Validacion de tamano (limite del MVP).
    if len(content) > settings.max_file_mb * 1024 * 1024:
        raise PipelineError(
            f"El archivo supera el limite de {settings.max_file_mb} MB del plan actual."
        )

    # 1. Ingestion
    try:
        df = ingestion.read_table(content, filename)
    except ingestion.IngestionError as exc:
        raise PipelineError(str(exc)) from exc

    # Validacion de filas (limite del MVP).
    if len(df) > settings.max_rows:
        raise PipelineError(
            f"El conjunto tiene {len(df):,} filas y supera el limite de "
            f"{settings.max_rows:,} del plan actual."
        )

    # 2. Limpieza (antes de perfilar, para que el perfil refleje los datos limpios)
    clean_df, cleaning_report = cleaning.clean_dataframe(df)

    # 3. Perfilado
    profiles = profiling.profile_dataframe(clean_df)

    # 4. Analisis (insights + recomendacion de graficos)
    insights, chart_specs = analysis.analyze(clean_df, profiles)

    # 5. Render de graficos
    rendered_charts = charts.render_charts(clean_df, chart_specs, work_dir / "charts")

    facts = DatasetFacts(
        source_name=filename,
        n_rows=len(clean_df),
        n_cols=clean_df.shape[1],
        columns=profiles,
        cleaning=cleaning_report,
        insights=insights,
        charts=rendered_charts,
    )

    # 6. Narracion (IA con fallback determinista)
    narrative = narration.narrate(facts)

    # 7. Reportes
    pdf_path = report.build_pdf(facts, narrative, work_dir / "informe.pdf")
    excel_path = report.build_excel(clean_df, facts, work_dir / "datos.xlsx")

    return AnalysisResult(
        facts=facts,
        narrative=narrative,
        pdf_path=str(pdf_path),
        excel_path=str(excel_path),
    )
