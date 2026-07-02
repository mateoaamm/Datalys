"""Tests de ingestion (lectura de archivos)."""

import pytest

from app.core.ingestion import IngestionError, read_table


def test_reads_csv():
    content = b"a,b,c\n1,2,3\n4,5,6\n"
    df = read_table(content, "datos.csv")
    assert df.shape == (2, 3)
    assert list(df.columns) == ["a", "b", "c"]


def test_strips_column_whitespace():
    content = b" nombre , valor \nx,1\n"
    df = read_table(content, "x.csv")
    assert list(df.columns) == ["nombre", "valor"]


def test_rejects_unsupported_format():
    with pytest.raises(IngestionError, match="no soportado"):
        read_table(b"...", "archivo.pdf")


def test_rejects_empty_file():
    with pytest.raises(IngestionError):
        read_table(b"", "vacio.csv")
