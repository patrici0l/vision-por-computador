# Fase 0 — estado de preparación

## Ejecutado
- Inventario revalidado: 121 imágenes propias legibles por OpenCV.
- Split determinista (`SEED=42`): train 85, val 18, test 18.
- Baseline de preprocesamiento y segmentación exploratoria ejecutado en las 121 imágenes: redimensionamiento con aspecto conservado a 224×224, padding reflectante, CLAHE `clipLimit=2.0` en `V` con rejilla 8×8, Gaussiano 3×3 (`sigma=0.8`), Otsu en `S/V` y morfología elíptica 7×7 (apertura + cierre).
- Latencia local por imagen: mediana de las medianas por archivo 43.335 ms; media 42.919 ms. Es una medición de referencia de este equipo, no una métrica de GPU ni inferencia de un modelo.
- Salidas: `metadata/split_fase0.csv`, `resultados/fase0_baseline_preprocesamiento.csv` y `resultados/figuras/fase0_baseline_preprocesamiento.png`.

## Estado de cierre para Entrega 1
- **Metadatos EXIF y registros:** extraídos los metadatos reales `Apple iPhone 12 Pro` y fecha/hora (`2026-11-20`) en las 71 escenas (`metadata/registro_escenas_supermercado.csv`) y marcas de tiempo (`2026-10-16`) en las fotos de productos (`metadata/registro_capturas.csv`).
- **Máscaras de referencia verificadas:** las 20 máscaras binarias (`10 val` + `10 test`, una por clase de producto individual) están sincronizadas a resolución nativa en `data/anotaciones/fase0/` y `resultados/entrega1/referencias_asistente/`.
- **Evaluación Dice e IoU completada:**
  - Baseline (`224×224`, `HSV + CLAHE + Gauss 3×3 + Otsu S/V + Elipse 7×7`): **Dice macro en validación = `0.4279` (`IoU = 0.3034`)**.
  - Pipeline optimizado tras las 73 corridas del Spike (`Otsu diferencia perimetral + Canny 70,180 + Morfología + Contorno central`): **Dice macro en validación = `0.5677` (`IoU = 0.4158`)** y **Dice macro en prueba final única (`test`) = `0.7354` (`IoU = 0.6193`)**.

La distribución por clase y partición está en el propio CSV del split. Las clases con pocas imágenes pueden no aparecer en todas las particiones.
