# Proyecto Integrador P1 — Visión por Computador

## Objetivo
Construir un flujo reproducible de análisis, preprocesamiento y segmentación de imágenes de productos y escenas de compra.

## Estado del dataset propio
El conjunto contiene **121 imágenes JPEG listas para OpenCV**: 50 fotos de productos individuales en 10 clases de productos y 71 escenas de estantes.

- `data/propio/imagenes/`: única carpeta de trabajo con las 121 imágenes. Los nombres indican tipo, categoría y número correlativo.
- `data/propio/fuentes_heic/`: conserva las 71 capturas HEIC originales de las escenas. Cada una comparte el mismo nombre base con su JPEG.
- Las fotos de productos ya están en JPEG y se usan directamente; no se mantienen copias duplicadas en otra carpeta.
- `metadata/registro_capturas.csv` registra las 50 fotos de productos individuales en 10 clases.
- `metadata/registro_escenas_supermercado.csv` relaciona cada fuente HEIC con su JPEG y conserva los metadatos EXIF (`Apple iPhone 12 Pro`, fechas y horas de captura).
- `metadata/anotaciones_fase0.csv` y `data/anotaciones/fase0/` reúnen las 20 máscaras binarias de referencia (10 de validación y 10 de prueba, una por clase).
- `metadata/split_fase0.csv` contiene la partición determinista `70 / 15 / 15` (`85 train / 18 val / 18 test`, `SEED=42`).

## Estructura
- `data/propio/imagenes/`: archivos `producto_<categoria>_<numero>.jpeg` y `escena_<categoria>_<numero>.jpg`.
- `data/propio/fuentes_heic/`: originales HEIC de las escenas.
- `data/publico/GroceryStoreDataset/`: copia local del Grocery Store Dataset (5.421 imágenes en 81 clases con particiones `train`, `val` y `test`).
- `data/publico/MVTec_D2S/`: ubicación reservada para el dataset público opcional pendiente de solicitar y descargar.
- `metadata/`: registros, protocolo de captura, split y estado de los datasets.
- `scripts/fase0_preparacion.py`: genera el split provisional, el baseline y el manifiesto inicial para anotar máscaras.
- `scripts/anotar_mascaras.py`: permite trazar manualmente los polígonos de referencia indicados en el manifiesto.
- `notebooks/`: cuadernos de preparación Fase 0, inventario y representación de color.
- `resultados/`: métricas de tiempo del baseline y figuras generadas por los cuadernos.

## Cuadernos y Entregables de la Entrega 1
1. `notebooks/01_fase1_inventario.ipynb` (`entrega1/01_fase1_inventario.html`): planteamiento del problema, actores, requisitos priorizados, restricciones, métricas de éxito, integración con **Grocery Store Dataset** (`data/publico/GroceryStoreDataset/dataset`) y auditoría cuantitativa de limpieza y nitidez (varianza del Laplaciano y duplicados SHA-256).
2. `notebooks/02_fase1_representacion_color.ipynb` (`entrega1/02_fase1_representacion_color.html`): análisis de resolución, profundidad de color, canales, histogramas y comparativa experimental **Escala de Grises vs. RGB vs. HSV** + **Spike Fase 1 (21 configuraciones)**.
3. `notebooks/03_fase0_preparacion.ipynb` (`entrega1/03_fase0_preparacion.html`): división `70/15/15`, comparativa de **Ecualización Global vs. Adaptativa (CLAHE)**, comparativa de filtros **Media vs. Mediana vs. Gaussiano** y **Data Augmentation (5 transformaciones sobre `train`)**.
4. `notebooks/04_entrega1_integracion.ipynb` (`entrega1/04_entrega1_integracion.html`): segmentación clásica (umbralización, morfología — **Spike Fase 3 con 36 configuraciones**, bordes **Canny** y **contornos** para recorte de productos), evaluación **Dice e IoU** en validación y prueba final (`test`), exploración en escenas de estantes y análisis crítico de fallos.
5. `entrega1/Informe_tecnico.html` y `entrega1/Presentacion.html`: informe técnico estructurado con referencias IEEE y presentación ejecutiva de la Entrega 1.

## Próximas capturas
La rúbrica solicita al menos 10 clases propias y capturas de imágenes y video de estantes. Registra producto/clase, dispositivo, resolución, iluminación, distancia y ángulo. Evita rostros y datos personales. Consulta metadata/protocolo_captura.md antes de añadir fotos.

## Dataset público y licencia
El dataset público MVTec D2S está pendiente de solicitar y descargar desde su [página oficial](https://www.mvtec.com/research-teaching/datasets/mvtec-d2s). Antes de distribuir datos o resultados, revisa sus condiciones; D2S se publica bajo CC BY-NC-SA 4.0 y no debe usarse con fines comerciales.
