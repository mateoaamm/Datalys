# Datalys ⬛

Sube una tabla (Excel o CSV) y obtén automáticamente un **dashboard**, **insights
con IA** y un **informe PDF corporativo**. Pensado para usarse desde el celular:
cliente ligero, todo el músculo en el servidor.

Esta es la **v0.1 — el esqueleto que camina**: cierra el ciclo completo de punta
a punta (subir → perfilar → limpiar → analizar → narrar → reportar) de forma
síncrona y con límites. Las fases siguientes (cola para archivos grandes,
exportación a Word, branding configurable, app nativa) están en el roadmap.

---

## Qué hace

1. **Ingestión** — lee `.xlsx` y `.csv` (detecta separador y codificación).
2. **Limpieza conservadora** — elimina duplicados exactos; reporta nulos sin
   imputarlos; marca outliers sin eliminarlos (un valor extremo en datos de
   negocio suele ser legítimo).
3. **Perfilado** — detecta el tipo de cada columna (numérica, fecha, categórica,
   booleana, texto, identificador) y calcula estadísticas por columna.
4. **Análisis** — deriva hallazgos por reglas: visión general, correlaciones
   fuertes, categorías dominantes, columnas con muchos faltantes.
5. **Visualización** — recomienda y renderiza hasta 4 gráficos según el tipo y
   la cardinalidad de las columnas (línea, barras, histograma, dispersión).
6. **Narración con IA** — redacta el informe en prosa formal.
7. **Reportes** — genera un **PDF corporativo** (portada, índice, secciones,
   conclusiones) y un **Excel** con los datos limpios y el perfil de columnas.

---

## El principio rector: "calcular, luego narrar"

La regla más importante del diseño: **la IA nunca calcula ni inventa cifras**.

Python calcula todo y produce un objeto de "hechos" (agregados, sin filas
crudas). La IA solo recibe ese resumen y lo redacta en prosa formal, con la
instrucción explícita de no inventar números. Esto da tres beneficios:

- **Confiable**: las cifras salen de pandas, no del modelo. En una herramienta
  cuyo valor es la credibilidad del informe, una estadística alucinada destruye
  la confianza.
- **Privado**: no se envían los datos crudos del negocio del cliente a un
  proveedor de IA externo, solo agregados anónimos.
- **Barato**: el payload a la IA es un resumen pequeño, no el dataset completo.

Si no hay clave de API configurada, la narración usa un **fallback determinista
por plantilla**: produce un texto correcto (menos fluido), y el sistema funciona
de punta a punta sin depender de un servicio externo.

---

## Arranque rápido

### Opción A — local (requiere libs de sistema de WeasyPrint)

```bash
# Dependencias de sistema (Debian/Ubuntu)
sudo apt-get install -y libpango-1.0-0 libpangocairo-1.0-0 \
  libgdk-pixbuf-2.0-0 libffi-dev libcairo2

# Proyecto
pip install -e ".[dev]"
cp .env.example .env          # opcional: pon tu ANTHROPIC_API_KEY
uvicorn app.main:app --reload
```

Abre http://localhost:8000 — verás la interfaz de carga (responsive, lista para
el celular). Sube `sample_data/ventas.csv` para probar.

### Opción B — Docker (recomendada, sin instalar libs a mano)

```bash
docker build -t datalys .
docker run -p 8000:8000 --env-file .env datalys
```

El `Dockerfile` ya incluye las librerías de sistema que WeasyPrint necesita, así
que funciona igual en tu máquina, en Render, Railway o Fly.io.

---

## Arquitectura

```
[ Cliente (web/PWA) ]  -- sube archivo, ve dashboard, descarga
        |  HTTPS
        v
[ FastAPI ]  -- valida, ejecuta el pipeline, sirve artefactos
        |
        v
[ Pipeline ]  ingestion -> cleaning -> profiling -> analysis
        |                 -> charts -> narration -> report (PDF/Excel)
        v
[ Hechos calculados ]  --(solo agregados)-->  [ IA: narración ]
```

```
app/
├── main.py            # API FastAPI + UI de carga
├── config.py          # límites y branding desde el entorno
├── models.py          # estructuras: ColumnProfile, DatasetFacts, ...
├── pipeline.py        # orquesta el flujo completo
├── core/
│   ├── ingestion.py   # leer xlsx/csv
│   ├── profiling.py   # detección de tipos + estadística
│   ├── cleaning.py    # duplicados, nulos, outliers
│   ├── analysis.py    # insights + recomendación de gráficos (reglas)
│   ├── charts.py      # render de gráficos (matplotlib)
│   ├── narration.py   # IA con fallback de plantilla
│   └── report.py      # HTML→PDF (WeasyPrint) + Excel (xlsxwriter)
└── templates/
    ├── index.html     # UI móvil de carga + dashboard
    ├── report.html    # plantilla del PDF corporativo
    └── report.css     # estilo del PDF
```

---

## API

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/` | Interfaz de carga (móvil) |
| POST | `/api/analyze` | Sube un archivo → análisis completo (JSON) |
| GET | `/api/jobs/{id}/report.pdf` | Descarga el informe PDF |
| GET | `/api/jobs/{id}/datos.xlsx` | Descarga el Excel |
| GET | `/api/jobs/{id}/charts/{i}` | Imagen de un gráfico |
| GET | `/health` | Health check |

Documentación interactiva en `/docs` (Swagger, generado por FastAPI).

---

## Tests

```bash
make cov
```

17 tests cubren ingestión, detección de tipos, limpieza (duplicados, nulos,
outliers), generación de insights y el pipeline completo de punta a punta
(incluida la verificación de que se genera un PDF real). Cobertura ~91%.

---

## Limitaciones conocidas de la v0.1 (y cómo se resuelven)

- **Procesamiento síncrono**: cada análisis bloquea el request. Para archivos
  grandes o muchos usuarios concurrentes → cola **RQ + Redis** y workers
  (la abstracción de "job" ya está pensada para ese salto).
- **Artefactos en memoria/disco temporal**: no sobreviven reinicios ni
  múltiples workers. Para producción → **object storage** (S3/R2) cifrado.
- **Dashboard con gráficos estáticos (PNG)**: para interactividad real →
  especificaciones Vega-Lite/ECharts renderizadas en el cliente.
- **Solo `.xlsx`/`.csv`**: `.xls` heredado y otros formatos llegan después.

---

## Roadmap

- **v0.2** — correlaciones y tendencias más profundas, series temporales,
  más tipos de gráfico, gráficos interactivos en el dashboard.
- **v0.3** — exportación a Word, plantillas de reporte, branding configurable
  (logo y colores del cliente).
- **v0.4** — cola RQ/Redis + object storage; soporte de datasets grandes con
  Polars; cuentas y planes (freemium con límite de filas).
- **v1.0+** — app nativa (React Native), pasarela de pagos, multiusuario.
