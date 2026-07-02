"""API de Datalys.

v0.1: procesamiento sincrono. Cada analisis genera artefactos en un directorio
temporal por 'job' y se sirven por id. Para escalar (concurrencia, archivos
grandes, persistencia) se introduce una cola (RQ/Redis) y object storage; la
abstraccion de 'job' ya esta pensada para ese salto.
"""

from __future__ import annotations

import tempfile
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse

from app.config import get_settings
from app.models import AnalysisResult
from app.pipeline import PipelineError, run_pipeline

settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0")

# Almacen temporal en memoria de los jobs (id -> resultado + rutas).
# Limitacion conocida de v0.1: no sobrevive reinicios ni multiples workers.
_JOBS: dict[str, AnalysisResult] = {}
_WORK_ROOT = Path(tempfile.gettempdir()) / "datalys_jobs"
_WORK_ROOT.mkdir(parents=True, exist_ok=True)

_INDEX = Path(__file__).resolve().parent / "templates" / "index.html"


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return _INDEX.read_text(encoding="utf-8")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/analyze")
async def analyze(file: UploadFile = File(...)) -> dict:
    content = await file.read()
    job_id = uuid.uuid4().hex
    work_dir = _WORK_ROOT / job_id

    try:
        result = run_pipeline(content, file.filename or "archivo", work_dir)
    except PipelineError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Error procesando: {exc}") from exc

    _JOBS[job_id] = result
    return _result_payload(job_id, result)


@app.get("/api/jobs/{job_id}/report.pdf")
def download_pdf(job_id: str) -> FileResponse:
    result = _get_job(job_id)
    if not result.pdf_path:
        raise HTTPException(404, "Reporte no disponible")
    return FileResponse(result.pdf_path, media_type="application/pdf", filename="informe.pdf")


@app.get("/api/jobs/{job_id}/datos.xlsx")
def download_excel(job_id: str) -> FileResponse:
    result = _get_job(job_id)
    if not result.excel_path:
        raise HTTPException(404, "Excel no disponible")
    return FileResponse(
        result.excel_path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename="datos.xlsx",
    )


@app.get("/api/jobs/{job_id}/charts/{idx}")
def chart_image(job_id: str, idx: int) -> FileResponse:
    result = _get_job(job_id)
    if idx < 0 or idx >= len(result.facts.charts):
        raise HTTPException(404, "Grafico no encontrado")
    path = result.facts.charts[idx].image_path
    if not path or not Path(path).exists():
        raise HTTPException(404, "Imagen no disponible")
    return FileResponse(path, media_type="image/png")


def _get_job(job_id: str) -> AnalysisResult:
    result = _JOBS.get(job_id)
    if result is None:
        raise HTTPException(404, "Analisis no encontrado o expirado")
    return result


def _result_payload(job_id: str, result: AnalysisResult) -> dict:
    f = result.facts
    return {
        "job_id": job_id,
        "source": f.source_name,
        "rows": f.n_rows,
        "cols": f.n_cols,
        "cleaning": {
            "rows_before": f.cleaning.rows_before,
            "rows_after": f.cleaning.rows_after,
            "duplicates_removed": f.cleaning.duplicates_removed,
            "columns_with_nulls": f.cleaning.columns_with_nulls,
            "outliers_flagged": f.cleaning.outliers_flagged,
            "notes": f.cleaning.notes,
        },
        "columns": [
            {
                "name": c.name,
                "kind": c.kind.value,
                "non_null": c.non_null,
                "null_pct": round(c.null_pct, 1),
                "unique": c.unique,
                "stats": c.stats,
            }
            for c in f.columns
        ],
        "insights": [
            {"title": i.title, "detail": i.detail, "severity": i.severity} for i in f.insights
        ],
        "charts": [
            {"title": c.title, "url": f"/api/jobs/{job_id}/charts/{i}"}
            for i, c in enumerate(f.charts)
            if c.image_path
        ],
        "narrative": result.narrative,
        "downloads": {
            "pdf": f"/api/jobs/{job_id}/report.pdf",
            "excel": f"/api/jobs/{job_id}/datos.xlsx",
        },
    }
