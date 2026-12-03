# Protocolo de Captura y Curación — 3 Clases Foco

## Alcance del Dataset Propio
Por indicación del docente, el proyecto se concentra en **3 clases de productos**:
1. `aceite_oro` — Aceite Palma de Oro (botella 900 ml / 485 ml).
2. `chocapic` — Cereal Nestlé Chocapic (cajas Original / Trocitos / Mix en estante y catálogo).
3. `galleta_amor` — Galleta wafer Nestlé Amor (paquetes en estante y catálogo).

## Reglas de Organización y Nomenclatura
- **Imágenes (`data/propio/imagenes/<clase>/`):**
  - `<clase>_individual_<nn>.jpg`: foto propia del envase individual sin estante complejo.
  - `<clase>_despensa_<nn>.jpg`: foto propia en entorno doméstico/despensa.
  - `<clase>_estante_<nn>.jpg`: foto propia en góndola de supermercado.
  - `<clase>_web_<nn>.jpg`: imagen de referencia descargada de internet (uso complementario para clasificación/catálogo, manteniendo trazabilidad separada en `origen=web`).
- **Videos (`data/propio/videos/<clase>/`):**
  - `<clase>_video_<nn>.mov`: paneo corto de estante (5–10 s) evitando rostros, placas o datos personales.

## Control de Calidad al Añadir Nuevas Capturas
1. **Orientación EXIF:** normalizar la orientación (`exif_transpose`) antes de anotar para evitar cajas/máscaras rotadas.
2. **Deduplicación:** verificar hash SHA-256 (duplicados exactos) y dHash (ráfagas idénticas separadas por 1–2 s).
3. **Granularidad consistente:** al anotar escenas multiclase (`aceite_oro_despensa_*` que contienen también Aceite Criollo, o `chocapic_estante_*` con otros cereales), etiquetar **únicamente** las instancias de las 3 clases foco.
4. **División sin fuga (`70 / 15 / 15`):** agrupar por `sesion` (por ejemplo, `coral_2026-11-20`, `supermaxi_2026-11-30`, `despensa_2026-11-30`, `web_descarga`) antes de asignar `train`, `val` y `test`.
5. **Privacidad:** no capturar rostros ni información personal identificable.
