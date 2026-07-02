"""Narracion profesional de los hallazgos.

Principio: la IA NUNCA calcula ni inventa cifras. Recibe el objeto de "hechos"
(ya calculado por Python, solo agregados, sin datos crudos) y lo redacta en
prosa formal. Si no hay clave de API, se usa un fallback determinista por
plantilla que produce un texto correcto, solo que menos fluido.
"""

from __future__ import annotations

import json

from app.config import get_settings
from app.models import DatasetFacts

_SYSTEM = (
    "Eres un analista de datos senior que redacta informes ejecutivos formales "
    "en espanol. Recibes un objeto JSON con hechos ya calculados sobre un "
    "conjunto de datos. Reglas estrictas:\n"
    "1) NO inventes ni recalcules cifras: usa solo los numeros presentes en los "
    "hechos.\n"
    "2) Tono formal, corporativo, claro y conciso.\n"
    "3) No uses primera persona.\n"
    "Devuelve EXCLUSIVAMENTE un JSON con esta forma: "
    '{"summary": "<2-3 parrafos de resumen ejecutivo>", '
    '"conclusions": ["<conclusion 1>", "<conclusion 2>", "<conclusion 3>"]}'
)


def narrate(facts: DatasetFacts) -> dict:
    settings = get_settings()
    payload = facts.to_narration_payload()

    if settings.anthropic_api_key:
        try:
            return _narrate_with_ai(payload, settings)
        except Exception:  # noqa: BLE001  ante cualquier fallo, caemos al fallback
            pass
    return _narrate_fallback(facts)


def _narrate_with_ai(payload: dict, settings) -> dict:  # noqa: ANN001
    import anthropic

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    msg = client.messages.create(
        model=settings.narration_model,
        max_tokens=1200,
        system=_SYSTEM,
        messages=[
            {
                "role": "user",
                "content": (
                    "Hechos del analisis (JSON):\n"
                    + json.dumps(payload, ensure_ascii=False)
                    + "\n\nRedacta el informe siguiendo las reglas."
                ),
            }
        ],
    )
    text = "".join(block.text for block in msg.content if block.type == "text")
    data = json.loads(text)
    return {
        "summary": str(data.get("summary", "")),
        "conclusions": [str(c) for c in data.get("conclusions", [])],
        "engine": "ai",
    }


def _narrate_fallback(facts: DatasetFacts) -> dict:
    """Narrativa determinista a partir de los hechos, sin IA."""
    c = facts.cleaning
    summary_parts = [
        f"El presente informe analiza el conjunto de datos '{facts.source_name}', "
        f"compuesto por {facts.n_rows:,} registros y {facts.n_cols} columnas. "
        f"Tras el proceso de depuracion se conservaron {c.rows_after:,} registros "
        f"validos.",
    ]
    if c.duplicates_removed:
        summary_parts.append(
            f"Se identificaron y eliminaron {c.duplicates_removed} registros duplicados exactos."
        )
    if c.columns_with_nulls:
        summary_parts.append(
            f"Se detectaron valores faltantes en {len(c.columns_with_nulls)} "
            f"columnas, los cuales se reportan sin alterar para preservar la "
            f"integridad de la fuente."
        )

    conclusions = [i.detail for i in facts.insights[:5]]
    if not conclusions:
        conclusions = ["No se identificaron patrones destacables en los datos provistos."]

    return {"summary": " ".join(summary_parts), "conclusions": conclusions, "engine": "template"}
