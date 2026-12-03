# Proyecto Integrador — Visión por Computador (Reinicio Limpio)

Sistema inteligente de reconocimiento de productos en imágenes y video para retail, acotado por indicación docente a **3 productos foco** (`aceite_oro`, `chocapic` y `galleta_amor`), complementado con el dataset público **Grocery Store Dataset** indicado en la guía de práctica.

## Estado Actual del Dataset (Limpio desde Cero)
- **Dataset propio (`data/propio/`):**
  - **48 imágenes limpias** en `data/propio/imagenes/` (0 duplicados SHA-256, orientación EXIF corregida y trazabilidad completa en [metadata/inventario_propio.csv](metadata/inventario_propio.csv)):
    - `aceite_oro`: **17 imágenes** (4 individuales propias, 6 en despensa, 7 web).
    - `chocapic`: **16 imágenes** (11 en estante de supermercado, 5 web).
    - `galleta_amor`: **15 imágenes** (11 en estante de supermercado, 4 web).
  - **2 videos `.mov`** en `data/propio/videos/` ([metadata/inventario_videos.csv](metadata/inventario_videos.csv)):
    - `chocapic_video_01.mov` (1080×1920, 30 fps, 128 frames, 4.27 s).
    - `galleta_amor_video_01.mov` (1080×1920, 30 fps, 212 frames, 7.07 s).
- **Dataset público (`data/publico/GroceryStoreDataset/`):**
  - Copia local del **Grocery Store Dataset** (5.421 imágenes en 81 clases finas / 43 grupos con particiones `train`, `val` y `test`).

## Estructura del Proyecto
- `PLAN_DE_TRABAJO.md`: hoja de ruta completa para Entrega 1 y Entrega 2 alineada con la guía de práctica.
- `data/propio/imagenes/` y `data/propio/videos/`: dataset propio limpio separado por clase.
- `data/publico/GroceryStoreDataset/`: dataset público de la guía de práctica.
- `data/anotaciones/`: carpeta lista para recibir las nuevas máscaras y cajas/polígonos de las 3 clases.
- `metadata/`: inventarios (`inventario_propio.csv`, `inventario_videos.csv`), registro de limpieza (`limpieza_registro.csv`), estado de datasets (`estado_datasets.csv`) y protocolo (`protocolo_captura.md`).
- `scripts/`, `notebooks/`, `resultados/`, `entrega1/`: carpetas limpias listas para desarrollar desde cero siguiendo [PLAN_DE_TRABAJO.md](PLAN_DE_TRABAJO.md).
