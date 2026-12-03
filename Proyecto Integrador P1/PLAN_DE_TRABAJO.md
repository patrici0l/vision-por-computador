# Plan de Trabajo — Proyecto Integrador de Visión por Computador (Desde Cero)

## 1. Objetivo y Alcance
Desarrollar de forma incremental el sistema de reconocimiento de productos en imágenes y video para retail (`Supermercado`) siguiendo la guía de práctica (`tmp/guia.txt`), acotado por indicación del docente a **3 productos foco**:
1. **`aceite_oro`** — Aceite Palma de Oro (900 ml / 485 ml).
2. **`chocapic`** — Cereal Nestlé Chocapic.
3. **`galleta_amor`** — Galleta wafer Nestlé Amor.

Como complemento público exigido por la guía se utiliza **Grocery Store Dataset** (ya disponible en `data/publico/GroceryStoreDataset/dataset`, con 5.421 imágenes en `train`/`val`/`test`), y se contempla **SKU-110K** como recurso opcional de apoyo para detección en estantes densos en Fase 4.

---

## 2. Inventario Limpio Actual y Brechas por Cubrir

| Clase | Imágenes propias | Imágenes web | Total imágenes | Videos | Qué falta capturar/definir |
|---|---:|---:|---:|---:|---|
| `aceite_oro` | 10 (4 indiv. + 6 despensa) | 7 | **17** | **0** | 1 video corto de estante (5–10 s) + 5–10 fotos en estante de supermercado. |
| `chocapic` | 11 (estante) | 5 | **16** | **1** (`4.27 s`) | 5–8 fotos individuales del envase aislado sobre fondo simple. |
| `galleta_amor` | 11 (estante) | 4 | **15** | **1** (`7.07 s`) | 5–8 fotos individuales del paquete aislado; definir si agrupa todos los sabores o un sabor foco. |

> **Decisión previa obligatoria (antes de anotar):** cerrar el criterio de etiqueta por clase:
> - `aceite_oro`: etiquetar únicamente botellas *Palma de Oro* (excluir *Aceite Criollo* que aparece en las tomas de despensa).
> - `chocapic`: definir si la clase cubre todas las variantes (`Original`, `Trocitos`, `Mix`) o solo `Original`.
> - `galleta_amor`: definir si la clase cubre toda la línea `Amor` (`Fresa`, `Classic`, `Vainilla`, `Chocolate`, `Leche`, `Limón`, `Dúo`) o solo `Amor Fresa`.

---

## 3. Fases de Ejecución Paso a Paso

### Fase 0 — Captura complementaria, anotación y split limpio
1. **Capturas faltantes (opcional pero muy recomendable antes de anotar):**
   - Grabar 1 video de estante con `aceite_oro` (5–10 s) y tomar 5–10 fotos en estante de supermercado.
   - Tomar 5–8 fotos individuales de `chocapic` y `galleta_amor` (frente, ángulo lateral, oclusión parcial).
2. **Anotación desde cero (`data/anotaciones/`):**
   - **Máscaras binarias** en subconjunto de validación y prueba de las 3 clases (para evaluar Dice/IoU en segmentación clásica).
   - **Polígonos / Bounding boxes de instancia (formato YOLO-seg o COCO)** sobre las fotos de estante donde aparecen múltiples unidades por imagen.
3. **División determinista `70 / 15 / 15` (`metadata/split.csv`):**
   - Estratificada por clase y **agrupada por `sesion`**, evitando fuga de datos entre tomas consecutivas de la misma sesión (`coral_2026-11-20`, `supermaxi_2026-11-30`, `despensa_2026-11-30`, `propio_individual_2026-10-16`, `web_descarga`).

---

### Entrega 1 — Primer Interciclo (20 puntos: Fases 1 y 2)

| Actividad Guía | Qué implementar desde cero | Entregable / Cuaderno |
|---|---|---|
| **1.1 Contexto y requisitos** (3 pts) | Problema en retail, actores, requisitos funcionales/no funcionales priorizados, restricciones (iluminación, reflejos, oclusión, latencia) y métricas de éxito. Justificar el recorte a 3 clases foco por indicación docente. | `notebooks/01_fase1_inventario.ipynb` |
| **1.2–1.3 Dataset público + propio** (4 pts) | Cargar `data/publico/GroceryStoreDataset/dataset` y `data/propio/` (`inventario_propio.csv` + `inventario_videos.csv`), analizar distribución por clase/origen, nitidez (varianza del Laplaciano), luminancia, duplicados SHA-256 y documentar la limpieza (`limpieza_registro.csv`). | `notebooks/01_fase1_inventario.ipynb` |
| **1.4 Representación y color** (3 pts) | Analizar resolución, profundidad, canales e histogramas; comparar **Escala de Grises vs. RGB vs. HSV** para separar `aceite_oro` (amarillo/dorado), `chocapic` (marrón/rojo) y `galleta_amor` (rojo/fucsia/verde) con evidencia cuantitativa. | `notebooks/02_fase1_representacion_color.ipynb` |
| **2.1–2.4 Anotación, preprocesamiento, augmentation y split** (4 pts) | Verificar máscaras/cajas, comparar **ecualización global vs. CLAHE** (útil en las 4 tomas subexpuestas `luma < 40`), comparar filtros **Media vs. Mediana vs. Gaussiano**, aplicar **5 transformaciones de augmentation** solo sobre `train` (iluminación, rotación, escala, oclusión parcial, desenfoque) y consolidar el split `70/15/15`. | `notebooks/03_fase2_preprocesamiento_augmentation.ipynb` |
| **2.5 Segmentación clásica** (4 pts) | Combinar umbralización (Otsu/adaptativa en HSV), morfología, bordes **Canny** y extracción de contornos para recortar productos; medir **Dice e IoU** en `val` y `test` contra las máscaras anotadas; analizar fallos (reflejos de empaques plásticos, oclusión en estante). | `notebooks/04_fase2_segmentacion_clasica.ipynb` |
| **Documentación y comunicación** (2 pts) | Exportar los 4 cuadernos a `.ipynb` y `.html` en `entrega1/`, generar informe técnico con referencias IEEE y presentación ejecutiva. | `entrega1/*.html`, `Informe_tecnico.html`, `Presentacion.html` |

---

### Entrega 2 — Segundo Interciclo (20 puntos: Fases 3, 4 y 5)

| Actividad Guía | Qué implementar | Entregable / Cuaderno |
|---|---|---|
| **3.1–3.3 Reconocimiento clásico** (4 pts) | Extraer descriptores globales (**momentos de Hu, Zernike, HOG**) y locales (**SIFT, LBP**) sobre recortes de las 3 clases; entrenar **SVM y Random Forest**; reportar accuracy, precision, recall, F1 y matriz de confusión; emparejar contra catálogo de referencia (usando fotos individuales/web limpias) con SIFT. | `notebooks/05_fase3_clasificacion_clasica.ipynb` |
| **4.1 Espacio y frecuencia** (2 pts) | Aplicar **Template Matching** para localizar logos/productos (`Aceite Oro`, `Chocapic`, `Amor`) y **Transformada de Hough** para detectar líneas horizontales de los estantes; analizar limitaciones frente a escala, rotación y oclusión. | `notebooks/06_fase4_template_hough.ipynb` |
| **4.2–4.4 Detección y segmentación profunda + Video** (7 pts) | Fine-tuning de **YOLOv8-seg** (y comparativa de configuraciones / Mask R-CNN o segunda variante) en Google Colab con GPU usando el dataset anotado + `GroceryStoreDataset`; alcanzar **Dice ≥ 0.7**, reportar **mAP** y **FPS** ejecutando inferencia sobre `chocapic_video_01.mov`, `galleta_amor_video_01.mov` y el futuro video de `aceite_oro`; exportar a **ONNX / TorchScript**. | `notebooks/07_fase4_yolov8_seg_video.ipynb` + `modelos/` |
| **5.1–5.4 Integración OCR + Backend + Análisis** (7 pts) | Aplicar **EasyOCR** sobre detecciones para leer código, precio o peso; consultar backend (**PostgreSQL o Firebase**) por clase/código y generar la lista JSON estructurada (`codigo`, `nombre`, `precio`, `stock`, `fecha_vencimiento`, `estado: completo | revisar_ocr`); comparar enfoque clásico vs. aprendizaje profundo; analizar ética, privacidad e impacto en el negocio; grabar video demo e informe final. | `notebooks/08_fase5_integracion_ocr_backend.ipynb` + `entrega2/` |

---

## 4. Orden Recomendado de Trabajo (Checklist)
- [ ] **Paso 1:** Confirmar alcance de variantes en `chocapic` y `galleta_amor`, y completar las capturas faltantes (`aceite_oro` video + estante; fotos individuales de `chocapic` y `galleta_amor`).
- [ ] **Paso 2:** Anotar máscaras de referencia (Entrega 1) y polígonos/cajas de instancia (Entrega 2) en `data/anotaciones/`.
- [ ] **Paso 3:** Crear `scripts/split_dataset.py` para generar `metadata/split.csv` (`70/15/15` agrupado por sesión) y verificar 0 fuga de datos.
- [ ] **Paso 4:** Desarrollar y ejecutar los cuadernos `01` al `04` de la **Entrega 1**, exportar a HTML y redactar el informe técnico + presentación.
- [ ] **Paso 5:** Desarrollar la **Entrega 2** (`05` al `08`), entrenar `YOLOv8-seg` en Colab GPU, probar en los `.mov`, conectar OCR + backend y preparar el video demo final.
