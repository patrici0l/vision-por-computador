# Spike — Fase 1: resolución y espacio de color

`Nov 25, 2026` · `@PatricioLucero` (PM) · **Equipo:** Patricio Lucero, Fernando Mejia, Bryam Mejia, Erick Salinas

**Pregunta de esta fase:** ¿qué combinación de resolución y espacio de color ofrece la mejor segmentación de productos con menor costo de procesamiento? **Métricas:** Dice macro sobre máscaras manuales aprobadas de validación, tiempo (`ms/img`) y memoria. *Match Shape* queda fuera del criterio de selección hasta definir su fórmula y uso. **Dataset:** 121 imágenes propias — 50 productos en 10 clases y 71 escenas. El split `85/18/18` actual es provisional y por imagen porque faltan IDs de sesión; no demuestra independencia entre conjuntos. **Time-box:** hasta el `Nov 28, 2026`.

## Alcance actual del Spike — Fase 1

En esta etapa se comparan únicamente dos variables: resolución y espacio de color. Se ejecutan las 21 combinaciones de `7 resoluciones × 3 espacios de color` sobre los mismos ejemplos, manteniendo fijos el método de redimensionamiento con aspecto conservado y padding reflectante, CLAHE (`clipLimit=2.0`, rejilla `8×8`) y filtro Gaussiano `3×3` (`sigma=0.8`). Se registran tiempo por imagen y memoria de la matriz; cuando existan máscaras manuales aprobadas, también Dice macro en las fotos de productos individuales de validación.

**Criterio de salida:** seleccionar una combinación `(resolución, espacio de color)` por mayor Dice macro; si la diferencia entre opciones es menor que `0.02`, preferir la de menor costo. Esa combinación se fija como entrada para la Fase 2. El conjunto `test` no se usa para esta decisión.

**Estado actual:** la Fase 1 es el alcance vigente del Spike, pero todavía no se puede declarar una configuración ganadora: las máscaras de referencia siguen pendientes y el split por imagen es provisional. Hasta resolverlo, reportar las corridas como exploratorias, con tiempos, memoria y ejemplos visuales; no atribuirles un Dice ni una conclusión generalizable. La preparación pendiente está documentada en `metadata/fase0_estado.md`.

## Fase 0 — preparación y baseline

El script reproducible está en `scripts/fase0_preparacion.py` y se ejecuta desde cualquier directorio. Inventaría y valida las 121 imágenes, genera el split provisional con `SEED=42`, aplica el pipeline base de `224×224` (mantener aspecto + padding reflectante + CLAHE en `V` + Gaussiano `3×3`) y una máscara predictiva inicial (Otsu en `S/V` + morfología elíptica `7×7`). Guarda tiempos, área de máscara y ejemplos visuales; las máscaras Otsu son predicciones, no anotaciones de referencia.

El objetivo inicial de segmentación se limita a **producto individual frente al fondo**. `metadata/anotaciones_fase0.csv` selecciona una imagen de validación y una de prueba por clase para anotar. Esas veinte máscaras siguen pendientes de trazado y revisión humana; por eso no hay un Dice válido todavía. Las escenas de estantes requieren un conjunto separado de máscaras de productos visibles y no se deben mezclar en el Dice del subconjunto de productos individuales.

**Estado:** pipeline base y salidas ejecutados; split provisional creado; anotaciones pendientes; Fase 0 todavía abierta. Ver `metadata/fase0_estado.md`.

## Espacio de búsqueda

| Parámetro / Operación | Valores a evaluar | Cantidad | Fase |
| :--- | :--- | :--- | :--- |
| Tamaño de imagen (resolución) | 8×8, 24×24, 64×64, 128×128, 224×224, 512×512, 1024×1024 | 7 | 1 |
| Espacio de color | Escala de grises (1 canal), RGB, HSV | 3 | 1 |
| Contraste / Ecualización | Sin ecualizar, Global, CLAHE (2.0, 8×8), CLAHE (3.0, 16×16) | 4 | 2 |
| Filtro de reducción de ruido | Sin filtro, Media 3×3, Mediana 3×3, Mediana 5×5, Gaussiano 3×3, Gaussiano 5×5 | 6 | 2 |
| Segmentación y bordes | Umbral HSV, Otsu (canal S/V), HSV + Canny (50,150), Otsu + Canny (70,180) | 4 | 2 |
| Morfología (kernel × tamaño × op.) | `{Elipse, Rectángulo, Cruz}` × `{3×3, 5×5, 7×7, 9×9}` × `{Apertura, Cierre, Apertura+Cierre}` | 36 | 3 |

Se cierra la adquisición con las 121 imágenes actuales (10 clases de productos y 10 categorías de estantes) para concentrar el tiempo en la optimización de recursos y operaciones.

## Reparto por fases

| Fase | Responsable | Estrategia y qué varía | Corridas |
| :--- | :--- | :--- | :--- |
| 0. Preparación | Patricio Lucero (PM) | Inventario, split provisional, pipeline base y preparación de máscaras manuales | 1 |
| 1. Recursos (Tamaño y Color) | Fernando Mejia | 7 tamaños (`8×8` a `1024×1024`) × 3 espacios (`Grises, RGB, HSV`) con operación base fija | 21 |
| 2. Operaciones (en tamaño/color ganador) | Bryam Mejia | En rondas sucesivas cambia solo una familia: contraste (4), filtro (6), segmentación/bordes (4); cada ganadora queda fija para la ronda siguiente | 14 |
| 3. Morfología y confirmación | Erick Salinas | Evalúa morfología (36) con parámetros anteriores fijos; compara en validación la configuración ganadora a tamaño completo y al tamaño reducido ganador; prueba final en `test` una sola vez | 36 + 2 |

Las fases son secuenciales: cada una usa los mismos archivos de validación y parte de las decisiones ganadoras de la anterior. Así se puede atribuir el cambio observado a la familia de parámetros evaluada. Total previsto: **73 configuraciones** más la ejecución del baseline. El test permanece intacto y se evalúa una sola vez al final.

* **Selección y optimización de recursos:** gana el mayor Dice macro en las máscaras manuales de validación; si dos opciones difieren menos de `0.02`, se elige la más simple/rápida. No se selecciona por área de máscara ni por apariencia de una máscara automática.
* **Decisión de partida:** el baseline fija `224×224`, RGB de entrada, CLAHE sobre `V` y Gaussiano 3×3. Cada resultado se compara con esa referencia usando exactamente las mismas imágenes.
* **Cierre:** si no se completan las máscaras manuales o el split por sesión, se reporta el Spike como exploratorio, sin afirmar un Dice generalizable. No se consulta el conjunto `test` para elegir parámetros.
