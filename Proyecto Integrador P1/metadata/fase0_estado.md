# Fase 0 — estado de preparación

## Ejecutado
- Inventario revalidado: 121 imágenes propias legibles por OpenCV.
- Split determinista (`SEED=42`): train 85, val 18, test 18.
- Baseline de preprocesamiento y segmentación exploratoria ejecutado en las 121 imágenes: redimensionamiento con aspecto conservado a 224×224, padding reflectante, CLAHE `clipLimit=2.0` en `V` con rejilla 8×8, Gaussiano 3×3 (`sigma=0.8`), Otsu en `S/V` y morfología elíptica 7×7 (apertura + cierre).
- Latencia local por imagen: mediana de las medianas por archivo 10.573 ms; media 8.551 ms. Es una medición de referencia de este equipo, no una métrica de GPU ni inferencia de un modelo.
- Salidas: `metadata/split_fase0.csv`, `resultados/fase0_baseline_preprocesamiento.csv` y `resultados/figuras/fase0_baseline_preprocesamiento.png`.

## Limitaciones que impiden declarar cerrada la Fase 0
- Los registros no contienen identificadores de sesión de captura. El split actual es estratificado por tipo y clase a nivel de imagen y está marcado como provisional; no demuestra independencia entre sesiones.
- El CSV de anotación contiene una imagen de validación y una de prueba por cada clase de producto (20 en total). Las máscaras siguen pendientes de delineación y revisión humana: `metadata/anotaciones_fase0.csv`.
- Las máscaras Otsu guardadas son predicciones iniciales, no referencias. Por lo anterior, no se calcula ni se reporta Dice. El Dice debe calcularse solo después de aprobar máscaras de referencia independientes.
- El subconjunto inicial evalúa producto individual sobre fondo; no representa todavía segmentación de productos dentro de estantes.

## Decisiones antes del split final
1. Añadir a los registros `sesion_captura` y asignar una sesión a cada foto usando evidencia real; no inferir sesiones desde la clase.
2. Anotar y revisar las 20 máscaras indicadas en `metadata/anotaciones_fase0.csv`.
3. Regenerar el split agrupando por sesión y calcular Dice macro en validación; consultar las diez máscaras de prueba solo después de congelar los parámetros.

La distribución por clase y partición está en el propio CSV del split. Las clases con pocas imágenes pueden no aparecer en todas las particiones.
