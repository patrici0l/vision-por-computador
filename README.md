# Proyecto Integrador — Visión por Computador (Entrega 1)

Sistema inteligente de reconocimiento de productos en imágenes y video para retail, acotado por indicación docente a **3 productos foco** (`aceite_oro`, `chocapic` y `galleta_amor`), complementado con el dataset público **Grocery Store Dataset** indicado en la guía de práctica.

## Estado Actual del Dataset
- **Dataset propio (`data/propio/`):**
  - **48 imágenes limpias** en `data/propio/imagenes/` (0 duplicados SHA-256, orientación EXIF corregida y trazabilidad completa en [metadata/inventario_propio.csv](Proyecto%20Integrador%20P1/metadata/inventario_propio.csv)):
    - `aceite_oro`: **17 imágenes** (4 individuales propias, 6 en despensa, 7 web).
    - `chocapic`: **16 imágenes** (11 en estante de supermercado, 5 web).
    - `galleta_amor`: **15 imágenes** (11 en estante de supermercado, 4 web).
  - **2 videos `.mov`** en `data/propio/videos/` ([metadata/inventario_videos.csv](Proyecto%20Integrador%20P1/metadata/inventario_videos.csv)):
    - `chocapic_video_01.mov` (1080×1920, 30 fps, 128 frames, 4.27 s).
    - `galleta_amor_video_01.mov` (1080×1920, 30 fps, 212 frames, 7.07 s).
- **Dataset público (`data/publico/GroceryStoreDataset/`):**
  - Copia local del **Grocery Store Dataset** (5.421 imágenes en 81 clases finas / 43 grupos con particiones `train`, `val` y `test`).
- **Anotaciones y partición Fase 2:**
  - **14 máscaras binarias verificadas** (`7 val + 7 test`) y sus bounding boxes en `data/anotaciones/mascaras/` y [metadata/anotaciones_fase2.csv](Proyecto%20Integrador%20P1/metadata/anotaciones_fase2.csv).
  - División determinista `70 / 15 / 15` sin fuga por sesión (`34 train / 7 val / 7 test`) en [metadata/split_fase2.csv](Proyecto%20Integrador%20P1/metadata/split_fase2.csv).

## Entregables de la Entrega 1 (`entrega1/`)
- **Cuadernos ejecutables (`.ipynb` y `.html`):**
  - [notebooks/01_fase1_planteamiento_adquisicion.ipynb](Proyecto%20Integrador%20P1/notebooks/01_fase1_planteamiento_adquisicion.ipynb) → [entrega1/01_fase1_planteamiento_adquisicion.html](Proyecto%20Integrador%20P1/entrega1/01_fase1_planteamiento_adquisicion.html)
  - [notebooks/02_fase2_preprocesamiento_segmentacion.ipynb](Proyecto%20Integrador%20P1/notebooks/02_fase2_preprocesamiento_segmentacion.ipynb) → [entrega1/02_fase2_preprocesamiento_segmentacion.html](Proyecto%20Integrador%20P1/entrega1/02_fase2_preprocesamiento_segmentacion.html)
- **Informe Técnico de Avance:**
  - [Informe técnico en Word](Proyecto%20Integrador%20P1/entrega1/Informe_Tecnico_Entrega1.docx) y [PDF](Proyecto%20Integrador%20P1/entrega1/Informe_Tecnico_Entrega1.pdf)
- **Presentación:**
  - [entrega1/Presentacion.pptx](Proyecto%20Integrador%20P1/entrega1/Presentacion.pptx) y [entrega1/Presentacion.html](Proyecto%20Integrador%20P1/entrega1/Presentacion.html)

## Estructura del Proyecto
- [notebooks/README.md](Proyecto%20Integrador%20P1/notebooks/README.md): documentación extendida con tablas completas de inventarios, métricas y comparativas numéricas.
- `data/propio/`, `data/publico/`, `data/anotaciones/`: imágenes, videos, dataset público y máscaras binarias de referencia.
- `metadata/`: inventarios (`inventario_propio.csv`, `inventario_videos.csv`), limpieza (`limpieza_registro.csv`), split (`split_fase2.csv`), anotaciones (`anotaciones_fase2.csv`), estado y protocolo (`protocolo_captura.md`).
- `scripts/`: script de preparación de datos (`preparar_fase2.py` para el split `70/15/15` y máscaras de referencia).
- `resultados/`: figuras (`resultados/figuras/`), recortes ROI (`resultados/recortes/`) y métricas CSV (`fase2_tiempos_preprocesamiento.csv`, `fase2_metricas_segmentacion.csv`).
