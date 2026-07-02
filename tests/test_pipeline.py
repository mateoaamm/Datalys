"""Test de integracion: el pipeline completo de punta a punta."""

from pathlib import Path

import pytest

from app.pipeline import PipelineError, run_pipeline


def _csv_bytes(df) -> bytes:
    return df.to_csv(index=False).encode()


def test_full_pipeline_generates_artifacts(sales_df, tmp_path):
    result = run_pipeline(_csv_bytes(sales_df), "ventas.csv", tmp_path)
    assert result.facts.n_rows == len(sales_df)
    assert result.pdf_path and Path(result.pdf_path).exists()
    assert result.excel_path and Path(result.excel_path).exists()
    assert Path(result.pdf_path).stat().st_size > 1000  # PDF real, no vacio
    assert result.narrative["summary"]


def test_pipeline_narration_fallback_without_key(sales_df, tmp_path):
    # Sin clave de API, debe usar el motor de plantilla (no fallar).
    result = run_pipeline(_csv_bytes(sales_df), "ventas.csv", tmp_path)
    assert result.narrative["engine"] == "template"


def test_pipeline_rejects_oversized_rows(sales_df, tmp_path, monkeypatch):
    from app.config import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("MAX_ROWS", "10")
    get_settings.cache_clear()
    with pytest.raises(PipelineError, match="limite"):
        run_pipeline(_csv_bytes(sales_df), "ventas.csv", tmp_path)
    get_settings.cache_clear()
