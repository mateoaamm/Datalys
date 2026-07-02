"""Generacion de entregables: reporte PDF corporativo y exportacion a Excel.

El PDF se construye como HTML + CSS (plantilla Jinja2) y se renderiza con
WeasyPrint. Esto da control total del diseno formal (portada, indice, secciones,
conclusiones) y es mucho mas mantenible que dibujar el PDF a mano.
"""

from __future__ import annotations

import base64
from datetime import datetime
from pathlib import Path

import pandas as pd
from jinja2 import Environment, FileSystemLoader, select_autoescape
from weasyprint import HTML

from app.config import get_settings
from app.models import DatasetFacts

_TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
_env = Environment(
    loader=FileSystemLoader(str(_TEMPLATES_DIR)),
    autoescape=select_autoescape(["html"]),
)


def _img_data_uri(path: str | None) -> str | None:
    if not path or not Path(path).exists():
        return None
    data = Path(path).read_bytes()
    return "data:image/png;base64," + base64.b64encode(data).decode()


def build_pdf(facts: DatasetFacts, narrative: dict, out_path: Path) -> Path:
    settings = get_settings()
    template = _env.get_template("report.html")
    css_text = (_TEMPLATES_DIR / "report.css").read_text(encoding="utf-8")

    charts = [
        {"title": c.title, "img": _img_data_uri(c.image_path)} for c in facts.charts if c.image_path
    ]

    html = template.render(
        brand=settings.brand_name,
        primary=settings.brand_primary,
        generated_at=datetime.now().strftime("%d/%m/%Y %H:%M"),
        facts=facts,
        narrative=narrative,
        charts=charts,
        css=css_text,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    HTML(string=html).write_pdf(str(out_path))
    return out_path


def build_excel(df: pd.DataFrame, facts: DatasetFacts, out_path: Path) -> Path:
    """Exporta los datos limpios + una hoja de perfil de columnas."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(out_path, engine="xlsxwriter") as writer:
        df.to_excel(writer, sheet_name="Datos", index=False)

        profile_rows = [
            {
                "Columna": p.name,
                "Tipo": p.kind.value,
                "No nulos": p.non_null,
                "Nulos": p.null_count,
                "% nulos": round(p.null_pct, 1),
                "Unicos": p.unique,
            }
            for p in facts.columns
        ]
        pd.DataFrame(profile_rows).to_excel(writer, sheet_name="Perfil", index=False)

        # Formato de encabezado corporativo.
        workbook = writer.book
        header_fmt = workbook.add_format(
            {"bold": True, "bg_color": "#1E3A5F", "font_color": "white", "border": 1}
        )
        for sheet_name, frame in (("Datos", df), ("Perfil", pd.DataFrame(profile_rows))):
            ws = writer.sheets[sheet_name]
            for col_idx, col_name in enumerate(frame.columns):
                ws.write(0, col_idx, str(col_name), header_fmt)
                ws.set_column(col_idx, col_idx, max(12, len(str(col_name)) + 2))
    return out_path
