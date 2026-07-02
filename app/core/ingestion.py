"""Ingestion: lee archivos Excel (.xlsx) y CSV a un DataFrame de pandas."""

from __future__ import annotations

import io
from pathlib import Path

import pandas as pd


class IngestionError(Exception):
    """Error legible para el usuario al cargar un archivo."""


SUPPORTED = {".xlsx", ".xls", ".csv", ".tsv"}


def read_table(content: bytes, filename: str) -> pd.DataFrame:
    """Convierte los bytes de un archivo en un DataFrame, segun su extension.

    No confia solo en la extension para el tipo final, pero la usa como pista
    inicial. Lanza IngestionError con un mensaje claro si algo falla.
    """
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED:
        raise IngestionError(f"Formato no soportado: '{ext}'. Usa Excel (.xlsx) o CSV (.csv).")

    try:
        if ext in {".xlsx", ".xls"}:
            df = pd.read_excel(io.BytesIO(content))
        elif ext == ".tsv":
            df = pd.read_csv(io.BytesIO(content), sep="\t")
        else:
            df = _read_csv_robust(content)
    except Exception as exc:  # noqa: BLE001
        raise IngestionError(f"No se pudo leer el archivo: {exc}") from exc

    if df.empty:
        raise IngestionError("El archivo no contiene filas de datos.")
    if df.shape[1] == 0:
        raise IngestionError("El archivo no contiene columnas.")

    # Normaliza nombres de columna (espacios sobrantes).
    df.columns = [str(c).strip() for c in df.columns]
    return df


def _read_csv_robust(content: bytes) -> pd.DataFrame:
    """Intenta leer un CSV probando codificaciones y separadores comunes."""
    encodings = ["utf-8", "latin-1"]
    last_error: Exception | None = None
    for enc in encodings:
        try:
            # sep=None + engine='python' deja que pandas infiera el delimitador.
            return pd.read_csv(io.BytesIO(content), sep=None, engine="python", encoding=enc)
        except Exception as exc:  # noqa: BLE001
            last_error = exc
    raise IngestionError(f"No se pudo interpretar el CSV: {last_error}")
