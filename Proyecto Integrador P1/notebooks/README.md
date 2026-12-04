# Documentación Detallada de Cuadernos — Proyecto Integrador (Entrega 1)

Este directorio contiene los cuadernos ejecutables entregables del proyecto. Con el objetivo de mantener cada `.ipynb` y su exportación `.html` claros, concisos y centrados en lo solicitado por la guía de práctica oficial, las **tablas extensas, inventarios imagen por imagen, matrices completas y notas técnicas en profundidad** se documentan aquí.

---

## Índice de Cuadernos y Exportación

| Cuaderno | Fase / Contenido | Exportación HTML |
|---|---|---|
| [01_fase1_planteamiento_adquisicion.ipynb](01_fase1_planteamiento_adquisicion.ipynb) | **Fase 1:** Planteamiento del problema, dataset público, dataset propio y representación/espacios de color | [01_fase1_planteamiento_adquisicion.html](../entrega1/01_fase1_planteamiento_adquisicion.html) |
| [02_fase2_preprocesamiento_segmentacion.ipynb](02_fase2_preprocesamiento_segmentacion.ipynb) | **Fase 2:** Anotaciones, preprocesamiento, división 70/15/15, augmentation y segmentación clásica (`Dice`/`IoU`) | [02_fase2_preprocesamiento_segmentacion.html](../entrega1/02_fase2_preprocesamiento_segmentacion.html) |

### Cómo ejecutar y exportar los cuadernos
1. Abre los cuadernos `.ipynb` en VS Code, JupyterLab o Google Colab (seleccionando el entorno `.venv` del espacio de trabajo cuando se ejecuten en local).
2. Ejecuta todas las celdas en orden para reproducir las salidas y métricas.
3. Para exportar a HTML autocontenido en `entrega1/` desde la raíz del repositorio:

```powershell
.\.venv\Scripts\jupyter.exe nbconvert --to html --output-dir "Proyecto Integrador P1/entrega1" "Proyecto Integrador P1/notebooks/01_fase1_planteamiento_adquisicion.ipynb"
.\.venv\Scripts\jupyter.exe nbconvert --to html --output-dir "Proyecto Integrador P1/entrega1" "Proyecto Integrador P1/notebooks/02_fase2_preprocesamiento_segmentacion.ipynb"
```

---

# Parte I — Documentación Detallada del Cuaderno 1 (Fase 1)

---

## Detalle del Apartado 1.1 — Planteamiento del Problema, Actores, Requisitos y Métricas

### Contexto y alcance acotado
En supermercados y bodegas de retail, la auditoría de góndolas (verificar presencia de producto, conteo de unidades, reposición y correspondencia de precios) suele realizarse manualmente. Por indicación del docente (Ing. Remigio Hurtado), este proyecto acota el dominio de análisis principal a **3 productos foco de alta rotación y características visuales diferenciadas**:
1. **Chocapic** (`chocapic`): cajas de cereal Nestlé con predominancia de tonos marrón oscuro, rojo y tipografía blanca/amarilla.
2. **Aceite Palma de Oro** (`aceite_oro`): botellas transparentes con líquido dorado y etiqueta amarilla/verde.
3. **Galleta Amor** (`galleta_amor`): empaques flexibles tipo wafer con colores rojo, fucsia, verde o azul según variante y brillo plástico.

### Análisis de causas y consecuencias
* **Causas:** registro visual manual de estantes; alta similitud cromática entre marcas vecinas (p. ej., *Aceite Palma de Oro* frente a *Aceite Criollo*, o *Chocapic* junto a *Choco Krispis*); condiciones no controladas de captura en pasillos (sombras, reflejos de luces fluorescentes, ángulos oblicuos y oclusión parcial).
* **Consecuencias:** quiebres de stock no detectados a tiempo, errores de conteo en inventario, pérdida de ventas en góndola y desactualización entre el producto exhibido y el sistema de precios/stock.

### Actores involucrados
| Actor | Rol en el sistema | Necesidad principal |
|---|---|---|
| **Reponedor de góndola** | Captura fotos o videos cortos del pasillo | Detectar rápidamente qué producto falta o está mal ubicado |
| **Administrador de inventario** | Consulta reportes consolidados y alertas | Conteo fiable por SKU, control de stock y trazabilidad |
| **Operador / Cajero** | Revisa casos marcados para verificación | Confirmar identidad y precio cuando el empaque o etiqueta está dañado |
| **Sistema Backend (Fase 5)** | Recibe detecciones y responde con precio/stock | Integración estructurada y tolerancia a fallos parciales de OCR |

### Matriz de requisitos priorizados
| ID | Tipo | Requisito | Prioridad | Justificación |
|---|---|---|---|---|
| **RF-01** | Funcional | Cargar y auditar el dataset propio (3 productos foco) y el dataset público (`Grocery Store Dataset`) | **Alta** | Base reproducible para todo el pipeline de visión |
| **RF-02** | Funcional | Estandarizar resolución, orientación EXIF, contraste e iluminación mediante preprocesamiento | **Alta** | Las capturas móviles tienen orientación EXIF rotada y tomas subexpuestas |
| **RF-03** | Funcional | Segmentar y recortar regiones de producto mediante técnicas clásicas (Fase 2) y profundas (Fase 4) | **Alta** | Necesario para aislar cada envase en góndolas con múltiples productos |
| **RF-04** | Funcional | Clasificar los 3 productos y procesar los videos `.mov` de estante | **Alta** | Cumple el objetivo central de reconocimiento en imagen y video |
| **RF-05** | Funcional | Aplicar OCR de apoyo para leer gramaje/precio/código y consultar backend (Fase 5) | **Media** | Complementa la confirmación del producto sin depender solo de texto |
| **RNF-01** | No funcional | Reproducibilidad y trazabilidad total (rutas relativas, inventarios CSV, registro de limpieza) | **Alta** | Exigido por la rúbrica y trabajo colaborativo en Git |
| **RNF-02** | No funcional | Latencia controlada en inferencia y procesamiento de video (reporte de ms/imagen y FPS) | **Media** | Permite escalar el monitoreo de pasillos en tiempo casi real |
| **RNF-03** | No funcional | Privacidad en capturas (sin rostros, placas ni datos personales) | **Alta** | Restricción ética y normativa en establecimientos comerciales |

### Restricciones técnicas y métricas verificables de éxito
* **Restricciones:** iluminación artificial heterogénea (tomas subexpuestas con `luma < 40/255`), reflejos especulares en empaques metalizados/plásticos (`galleta_amor`) y botellas (`aceite_oro`), oclusión parcial en estantes apilados, variación de resolución (`184×275` web hasta `4032×3024` móvil) y entrenamiento pesado reservado para GPU en Fase 4.
* **Métricas verificables de éxito:**
  * **Calidad de datos (Fase 1):** `0` duplicados exactos (SHA-256), `100 %` de imágenes legibles con OpenCV y orientación EXIF normalizada.
  * **Segmentación clásica y profunda (Fases 2 y 4):** **Dice ≥ 0.70** e **IoU** reportados sobre máscaras anotadas de validación y prueba.
  * **Clasificación y detección (Fases 3 y 4):** **Accuracy / Precision / Recall / F1** en clasificación clásica, **mAP** y **FPS** en video.

---

## Detalle del Apartado 1.2 — Selección y Particiones del Dataset Público

### Comparativa de datasets públicos propuestos en la guía
| Dataset público | Dominio y contenido | Anotaciones | Resolución típica | Decisión para el proyecto |
|---|---|---|---|---|
| **Grocery Store Dataset** | Productos reales de supermercado (frutas, verduras, lácteos, envases y cartones en estante) | **81 clases finas** y **43 grupos** con particiones `train / val / test` | ~`348×348` px a `1024+` px | **SELECCIONADO (Principal):** dominio idéntico de supermercado, disponible localmente (`5.421` imágenes) e ideal para representación de color, preprocesamiento, augmentation y descriptores clásicos. |
| **SKU-110K** | Fotografías de estantes densamente poblados de supermercado | **Bounding boxes** de una sola clase genérica (`object`) | Alta resolución (~2–4 MP) | **Complemento opcional (Fase 4):** útil para preentrenar localización genérica en góndola, pero no distingue entre `Chocapic`, `Aceite Oro` y `Galleta Amor`. |
| **CIFAR-10 / CIFAR-100** | Objetos generales (aviones, gatos, autos, etc.) | Etiquetas de clase general (sin productos de retail) | `32×32` px | **Descartado:** resolución muy baja que destruye etiquetas/logos y dominio ajeno al supermercado. |

### Distribución de particiones en Grocery Store Dataset
| Partición | Imágenes | Porcentaje (%) | Clases finas | Clases gruesas |
|---|---:|---:|---:|---:|
| `train` | 2.640 | 48.70 % | 81 | 43 |
| `val` | 296 | 5.46 % | 60 | 37 |
| `test` | 2.485 | 45.84 % | 81 | 43 |
| **Total** | **5.421** | **100.00 %** | **81** | **43** |

---

## Detalle del Apartado 1.3 — Dataset Propio, Videos y Auditoría de Limpieza

### Resumen estadístico por clase y origen
Fuente: [`metadata/inventario_propio.csv`](../metadata/inventario_propio.csv) (`48` imágenes limpias, `48` hashes SHA-256 únicos).

| Clase | Origen | Cantidad | Luma promedio (0–255) | Varianza Laplaciano (mediana) |
|---|---|---:|---:|---:|
| `aceite_oro` | `captura_propia_despensa` | 6 | 100.2 | 154.2 |
| `aceite_oro` | `captura_propia_individual` | 4 | 100.8 | 287.6 |
| `aceite_oro` | `web` | 7 | 167.0 | 326.9 |
| `chocapic` | `captura_propia_supermercado` | 11 | 107.8 | 334.4 |
| `chocapic` | `web` | 5 | 168.8 | 2189.8 |
| `galleta_amor` | `captura_propia_supermercado` | 11 | 108.1 | 423.8 |
| `galleta_amor` | `web` | 4 | 200.0 | 976.9 |

### Tomas identificadas con baja luminancia (`luma_media < 60`)
| ID | Clase | Origen | Luma media | Var. Laplaciano | Observaciones |
|---|---|---|---:|---:|---|
| `aceite_oro_despensa_04` | `aceite_oro` | `captura_propia_despensa` | 23.80 | 129.87 | Toma subexpuesta útil para evaluar contraste/CLAHE. |
| `aceite_oro_web_02` | `aceite_oro` | `web` | 33.26 | 326.87 | Imagen descargada de internet (vista frontal 900 ml, fondo oscuro). |
| `aceite_oro_web_05` | `aceite_oro` | `web` | 33.61 | 272.11 | Imagen descargada de internet (vista reverso nutricional, fondo oscuro). |
| `chocapic_estante_10` | `chocapic` | `captura_propia_supermercado` | 26.47 | 21.89 | Toma subexpuesta de Chocapic Original 640 g útil para contraste. |
| `galleta_amor_estante_08` | `galleta_amor` | `captura_propia_supermercado` | 38.59 | 22.92 | Toma subexpuesta de Galleta Amor Fresa 166 g en mano. |

### Inventario técnico de videos propios (`.mov`)
Fuente: [`metadata/inventario_videos.csv`](../metadata/inventario_videos.csv).

| ID | Clase | Archivo | Dispositivo | Ancho (px) | Alto (px) | FPS | Frames | Duración (s) | Tamaño (KB) | Observaciones |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `chocapic_video_01` | `chocapic` | `chocapic_video_01.mov` | Apple iPhone 14 Pro Max | 1080 | 1920 | 30.0 | 128 | 4.27 | 8322.6 | Paneo vertical de estante de cereales incluyendo Chocapic. |
| `galleta_amor_video_01` | `galleta_amor` | `galleta_amor_video_01.mov` | Apple iPhone 14 Pro Max | 1080 | 1920 | 30.0 | 212 | 7.07 | 13608.5 | Rescatado de carpeta LecheCondensada; paneo de góndola de Galleta Amor. |

### Registro completo de auditoría de limpieza
Fuente: [`metadata/limpieza_registro.csv`](../metadata/limpieza_registro.csv).

| Archivo original | Acción | Motivo | Destino |
|---|---|---|---|
| `data/Imagenes_actualizado/Chocapic/images3.jpg` | `eliminado` | Duplicado exacto (mismo SHA-256) que `Chocapic/images.jpg` | `ninguno` |
| `data/Imagenes_actualizado/Chocapic/escena_abarrotes_cereales_05.jpg` | `eliminado` | Imagen mal clasificada: no contiene Chocapic (muestra Crokitos, Flaps, Frosted Flakes, Mamma Quinoa y Cocoa Pebbles) | `ninguno` |
| `data/Imagenes_actualizado/Chocapic/escena_abarrotes_cereales_09.jpg` | `eliminado` | Cuasi-duplicado de ráfaga (1 s después de `escena_abarrotes_cereales_08.jpg`, `dHash=4`, encuadre casi idéntico) | `ninguno` |
| `data/Imagenes_actualizado/Chocapic/IMG_5048.jpeg` | `eliminado` | Cuasi-duplicado de ráfaga (2 s después de `IMG_5047.jpeg`, `dHash=4`, encuadre casi idéntico) | `ninguno` |
| `data/Imagenes_actualizado/LecheCondensada/IMG_5039.mov` | `reubicado` | Video mal clasificado en LecheCondensada; muestra góndola completa de Galleta Amor | `data/propio/videos/galleta_amor/galleta_amor_video_01.mov` |
| `data/Imagenes_actualizado/LecheCondensada/ (12 imagenes)` | `eliminado` | Clase fuera del alcance foco de 3 productos (`aceite_oro`, `chocapic`, `galleta_amor`) al reiniciar desde cero | `ninguno` |
| `data/propio/ (112 imagenes y 71 HEIC previos), data/anotaciones/fase0/, notebooks/, entrega1/, resultados/, scripts/, SPIKE_DISENO.md` | `eliminado` | Reinicio limpio desde cero centrado en 3 clases foco (respaldado en historial Git) | `ninguno` |
| `data/publico/MVTec_D2S/` | `eliminado` | Dataset no contemplado en la guía de práctica (se conserva únicamente `GroceryStoreDataset` de la guía) | `ninguno` |

### Brechas de captura pendientes antes de anotar en Fase 2
* `aceite_oro`: capturar `1` video corto de estante (5–10 s) y `5–10` fotos en estante de supermercado.
* `chocapic`: capturar `5–8` fotos individuales del envase aislado sobre fondo simple.
* `galleta_amor`: capturar `5–8` fotos individuales del paquete aislado y confirmar si la etiqueta agrupa todas las variantes o solo `Fresa`.

---

## Detalle del Apartado 1.4 — Representación, Inventario Completo de Resoluciones y Color

### Imágenes representativas seleccionadas
| Producto | Archivo | Resolución (Ancho × Alto) | Megapíxeles | Relación aspecto (W/H) | Tamaño (KB) | Descripción |
|---|---|---|---:|---:|---:|---|
| Aceite Palma de Oro | `aceite_oro_despensa_01.jpg` | `4032 x 3024 px` | 12.19 | 1.33 | 2448.4 | Botellas de Aceite Palma de Oro 900 ml en estante/despensa con luz interior. |
| Chocapic | `chocapic_estante_04.jpg` | `3024 x 4032 px` | 12.19 | 0.75 | 4288.5 | Caja de cereal Chocapic Original 640 g en góndola de supermercado. |
| Galleta Amor | `galleta_amor_estante_06.jpg` | `4032 x 3024 px` | 12.19 | 1.33 | 2669.7 | Paquete de Galleta Amor Fresa 166 g frente a góndola de supermercado. |

### Resumen comparativo de resoluciones por producto (48 imágenes)
| Clase | Total imágenes | Ancho mín. (px) | Ancho máx. (px) | Alto mín. (px) | Alto máx. (px) | MP mediana |
|---|---:|---:|---:|---:|---:|---:|
| `aceite_oro` | 17 | 307 | 4032 | 447 | 4032 | 1.92 |
| `chocapic` | 16 | 184 | 4032 | 225 | 4032 | 12.19 |
| `galleta_amor` | 15 | 447 | 4032 | 270 | 4032 | 12.19 |

### Inventario completo de resoluciones por imagen

#### Aceite Palma de Oro (`aceite_oro`, 17 imágenes)
| ID | Archivo | Origen | Ancho (px) | Alto (px) | MP | Rel. W/H | Orientación | Luma media | Var. Laplaciano |
|---|---|---|---:|---:|---:|---:|---|---:|---:|
| `aceite_oro_individual_01` | `aceite_oro_individual_01.jpg` | `captura_propia_individual` | 1200 | 1600 | 1.92 | 0.75 | Vertical | 99.43 | 399.95 |
| `aceite_oro_individual_02` | `aceite_oro_individual_02.jpg` | `captura_propia_individual` | 1200 | 1600 | 1.92 | 0.75 | Vertical | 80.53 | 80.79 |
| `aceite_oro_individual_03` | `aceite_oro_individual_03.jpg` | `captura_propia_individual` | 1200 | 1600 | 1.92 | 0.75 | Vertical | 104.27 | 534.40 |
| `aceite_oro_individual_04` | `aceite_oro_individual_04.jpg` | `captura_propia_individual` | 1200 | 1600 | 1.92 | 0.75 | Vertical | 119.12 | 175.27 |
| `aceite_oro_despensa_01` | `aceite_oro_despensa_01.jpg` | `captura_propia_despensa` | 4032 | 3024 | 12.19 | 1.33 | Horizontal | 108.21 | 238.00 |
| `aceite_oro_despensa_02` | `aceite_oro_despensa_02.jpg` | `captura_propia_despensa` | 4032 | 3024 | 12.19 | 1.33 | Horizontal | 106.69 | 67.64 |
| `aceite_oro_despensa_03` | `aceite_oro_despensa_03.jpg` | `captura_propia_despensa` | 4032 | 3024 | 12.19 | 1.33 | Horizontal | 114.81 | 80.32 |
| `aceite_oro_despensa_04` | `aceite_oro_despensa_04.jpg` | `captura_propia_despensa` | 4032 | 3024 | 12.19 | 1.33 | Horizontal | 23.80 | 129.87 |
| `aceite_oro_despensa_05` | `aceite_oro_despensa_05.jpg` | `captura_propia_despensa` | 4032 | 3024 | 12.19 | 1.33 | Horizontal | 138.59 | 195.69 |
| `aceite_oro_despensa_06` | `aceite_oro_despensa_06.jpg` | `captura_propia_despensa` | 3024 | 4032 | 12.19 | 0.75 | Vertical | 109.01 | 178.57 |
| `aceite_oro_web_01` | `aceite_oro_web_01.jpg` | `web` | 415 | 739 | 0.31 | 0.56 | Vertical | 174.29 | 398.81 |
| `aceite_oro_web_02` | `aceite_oro_web_02.jpg` | `web` | 447 | 447 | 0.20 | 1.00 | Cuadrada | 33.26 | 326.87 |
| `aceite_oro_web_03` | `aceite_oro_web_03.jpg` | `web` | 447 | 447 | 0.20 | 1.00 | Cuadrada | 241.26 | 295.23 |
| `aceite_oro_web_04` | `aceite_oro_web_04.jpg` | `web` | 500 | 500 | 0.25 | 1.00 | Cuadrada | 249.06 | 223.20 |
| `aceite_oro_web_05` | `aceite_oro_web_05.jpg` | `web` | 447 | 447 | 0.20 | 1.00 | Cuadrada | 33.61 | 272.11 |
| `aceite_oro_web_06` | `aceite_oro_web_06.jpg` | `web` | 447 | 447 | 0.20 | 1.00 | Cuadrada | 227.54 | 405.13 |
| `aceite_oro_web_07` | `aceite_oro_web_07.jpg` | `web` | 307 | 614 | 0.19 | 0.50 | Vertical | 210.07 | 707.79 |

#### Cereal Chocapic (`chocapic`, 16 imágenes)
| ID | Archivo | Origen | Ancho (px) | Alto (px) | MP | Rel. W/H | Orientación | Luma media | Var. Laplaciano |
|---|---|---|---:|---:|---:|---:|---|---:|---:|
| `chocapic_estante_01` | `chocapic_estante_01.jpg` | `captura_propia_supermercado` | 3024 | 4032 | 12.19 | 0.75 | Vertical | 120.31 | 228.49 |
| `chocapic_estante_02` | `chocapic_estante_02.jpg` | `captura_propia_supermercado` | 3024 | 4032 | 12.19 | 0.75 | Vertical | 114.23 | 886.72 |
| `chocapic_estante_03` | `chocapic_estante_03.jpg` | `captura_propia_supermercado` | 3024 | 4032 | 12.19 | 0.75 | Vertical | 109.08 | 403.69 |
| `chocapic_estante_04` | `chocapic_estante_04.jpg` | `captura_propia_supermercado` | 3024 | 4032 | 12.19 | 0.75 | Vertical | 107.77 | 363.28 |
| `chocapic_estante_05` | `chocapic_estante_05.jpg` | `captura_propia_supermercado` | 3024 | 4032 | 12.19 | 0.75 | Vertical | 125.11 | 59.62 |
| `chocapic_estante_06` | `chocapic_estante_06.jpg` | `captura_propia_supermercado` | 3024 | 4032 | 12.19 | 0.75 | Vertical | 125.19 | 246.64 |
| `chocapic_estante_07` | `chocapic_estante_07.jpg` | `captura_propia_supermercado` | 3024 | 4032 | 12.19 | 0.75 | Vertical | 113.75 | 215.75 |
| `chocapic_estante_08` | `chocapic_estante_08.jpg` | `captura_propia_supermercado` | 3024 | 4032 | 12.19 | 0.75 | Vertical | 100.91 | 334.36 |
| `chocapic_estante_09` | `chocapic_estante_09.jpg` | `captura_propia_supermercado` | 4032 | 3024 | 12.19 | 1.33 | Horizontal | 97.45 | 2206.43 |
| `chocapic_estante_10` | `chocapic_estante_10.jpg` | `captura_propia_supermercado` | 3024 | 4032 | 12.19 | 0.75 | Vertical | 26.47 | 21.89 |
| `chocapic_estante_11` | `chocapic_estante_11.jpg` | `captura_propia_supermercado` | 3024 | 4032 | 12.19 | 0.75 | Vertical | 145.32 | 465.93 |
| `chocapic_web_01` | `chocapic_web_01.jpg` | `web` | 358 | 500 | 0.18 | 0.72 | Vertical | 114.65 | 2189.84 |
| `chocapic_web_02` | `chocapic_web_02.jpg` | `web` | 353 | 499 | 0.18 | 0.71 | Vertical | 121.13 | 2420.89 |
| `chocapic_web_03` | `chocapic_web_03.jpg` | `web` | 447 | 447 | 0.20 | 1.00 | Cuadrada | 180.06 | 920.93 |
| `chocapic_web_04` | `chocapic_web_04.jpg` | `web` | 184 | 275 | 0.05 | 0.67 | Vertical | 193.78 | 5573.27 |
| `chocapic_web_05` | `chocapic_web_05.jpg` | `web` | 225 | 225 | 0.05 | 1.00 | Cuadrada | 234.14 | 1112.49 |

#### Galleta Amor (`galleta_amor`, 15 imágenes)
| ID | Archivo | Origen | Ancho (px) | Alto (px) | MP | Rel. W/H | Orientación | Luma media | Var. Laplaciano |
|---|---|---|---:|---:|---:|---:|---|---:|---:|
| `galleta_amor_estante_01` | `galleta_amor_estante_01.jpg` | `captura_propia_supermercado` | 3024 | 4032 | 12.19 | 0.75 | Vertical | 114.66 | 830.37 |
| `galleta_amor_estante_02` | `galleta_amor_estante_02.jpg` | `captura_propia_supermercado` | 3024 | 4032 | 12.19 | 0.75 | Vertical | 109.51 | 575.13 |
| `galleta_amor_estante_03` | `galleta_amor_estante_03.jpg` | `captura_propia_supermercado` | 3024 | 4032 | 12.19 | 0.75 | Vertical | 122.12 | 423.85 |
| `galleta_amor_estante_04` | `galleta_amor_estante_04.jpg` | `captura_propia_supermercado` | 3024 | 4032 | 12.19 | 0.75 | Vertical | 124.34 | 467.40 |
| `galleta_amor_estante_05` | `galleta_amor_estante_05.jpg` | `captura_propia_supermercado` | 4032 | 3024 | 12.19 | 1.33 | Horizontal | 102.28 | 925.90 |
| `galleta_amor_estante_06` | `galleta_amor_estante_06.jpg` | `captura_propia_supermercado` | 4032 | 3024 | 12.19 | 1.33 | Horizontal | 114.07 | 82.29 |
| `galleta_amor_estante_07` | `galleta_amor_estante_07.jpg` | `captura_propia_supermercado` | 3024 | 4032 | 12.19 | 0.75 | Vertical | 107.61 | 72.30 |
| `galleta_amor_estante_08` | `galleta_amor_estante_08.jpg` | `captura_propia_supermercado` | 3024 | 4032 | 12.19 | 0.75 | Vertical | 38.59 | 22.92 |
| `galleta_amor_estante_09` | `galleta_amor_estante_09.jpg` | `captura_propia_supermercado` | 3024 | 4032 | 12.19 | 0.75 | Vertical | 152.89 | 76.31 |
| `galleta_amor_estante_10` | `galleta_amor_estante_10.jpg` | `captura_propia_supermercado` | 4032 | 3024 | 12.19 | 1.33 | Horizontal | 103.15 | 356.79 |
| `galleta_amor_estante_11` | `galleta_amor_estante_11.jpg` | `captura_propia_supermercado` | 4032 | 3024 | 12.19 | 1.33 | Horizontal | 99.80 | 1265.53 |
| `galleta_amor_web_01` | `galleta_amor_web_01.jpg` | `web` | 447 | 447 | 0.20 | 1.00 | Cuadrada | 200.95 | 1153.27 |
| `galleta_amor_web_02` | `galleta_amor_web_02.jpg` | `web` | 447 | 447 | 0.20 | 1.00 | Cuadrada | 219.56 | 800.52 |
| `galleta_amor_web_03` | `galleta_amor_web_03.jpg` | `web` | 447 | 447 | 0.20 | 1.00 | Cuadrada | 215.33 | 553.94 |
| `galleta_amor_web_04` | `galleta_amor_web_04.jpg` | `web` | 499 | 270 | 0.13 | 1.85 | Horizontal | 164.18 | 1757.42 |

### Profundidad de color y estadísticas RGB (imágenes representativas)
| Producto | Forma `(H, W, C)` | Dtype | Bits/canal | Profundidad total | Media R | Media G | Media B | Rango dinámico |
|---|---|---|---:|---|---:|---:|---:|---|
| Aceite Palma de Oro | `(3024, 4032, 3)` | `uint8` | 8 | 24 bpp | 124.9 | 108.7 | 62.1 | `[0, 255]` |
| Chocapic | `(4032, 3024, 3)` | `uint8` | 8 | 24 bpp | 134.3 | 99.6 | 80.0 | `[0, 255]` |
| Galleta Amor | `(3024, 4032, 3)` | `uint8` | 8 | 24 bpp | 136.9 | 106.7 | 92.3 | `[0, 255]` |

### Comparativa cuantitativa Escala de Grises vs. HSV
| Producto | Gris media | Gris std | H media (0–179) | H std | S media (0–255) | V media (0–255) | % Píx. saturados (`S>80`) | % Amarillo en `S>80` (`H∈[15,38]`) | % Rojo/Fucsia en `S>80` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Aceite Palma de Oro | 108.2 | 52.6 | 26.9 | 24.9 | 131.4 | 127.0 | 83.3 % | **91.5 %** | 5.6 % |
| Chocapic | 107.8 | 69.4 | 18.7 | 32.6 | 114.3 | 134.8 | 70.5 % | 13.1 % | **86.5 %** |
| Galleta Amor | 114.1 | 49.9 | 50.0 | 63.3 | 97.4 | 137.4 | 54.5 % | 31.0 % | **67.4 %** |

#### Justificación técnica del espacio de color
1. **Limitación de Escala de Grises:** las medias de luminancia (`107.8–114.1`) se solapan fuertemente y destruyen la discriminación cromática entre amarillo (*Aceite Palma de Oro*) y rojo/marrón (*Chocapic*, *Galleta Amor*), aunque sigue siendo útil para detección de bordes (`Canny`), varianza del Laplaciano y descriptores de textura (`LBP`/`HOG`).
2. **Limitación de RGB:** los canales `R`, `G` y `B` acoplan crominancia y brillo; una sombra o reflejo fluorescente altera los tres valores simultáneamente, desplazando los umbrales de segmentación.
3. **Ventaja de HSV:** separa el brillo en `V` (permitiendo aplicar **CLAHE** sobre `V` en Fase 2 sin distorsionar el matiz), filtra fondos metálicos o neutros mediante saturación `S` y separa claramente las firmas cromáticas en `H` sobre píxeles saturados (`S > 80`).

---

# Parte II — Documentación Detallada del Cuaderno 2 (Fase 2: Preprocesamiento y Segmentación Clásica)

## Detalle del Apartado 2.1 — Auditoría de Nitidez y Máscaras Anotadas

### Top 3 imágenes con menor varianza del Laplaciano (`inventario_propio.csv`)
En las capturas móviles oscuras (`luma < 40/255`), la varianza del Laplaciano cae por bajo contraste (subexposición recuperable), no por desenfoque severo de movimiento.

| ID | Clase | Ancho (px) | Alto (px) | Luma media | Var. Laplaciano | Observaciones |
|---|---|---:|---:|---:|---:|---|
| `chocapic_estante_10` | `chocapic` | 3024 | 4032 | 26.47 | 21.89 | Toma subexpuesta de Chocapic Original 640 g útil para contraste. |
| `galleta_amor_estante_08` | `galleta_amor` | 3024 | 4032 | 38.59 | 22.92 | Toma subexpuesta de Galleta Amor Fresa 166 g en mano. |
| `chocapic_estante_05` | `chocapic` | 3024 | 4032 | 125.11 | 59.62 | Chocapic en estante. |

### Inventario completo de las 14 máscaras de referencia verificadas (`7 val + 7 test`)
Fuente: [`metadata/anotaciones_fase2.csv`](../metadata/anotaciones_fase2.csv).

| ID | Clase | Partición | `bbox_x` | `bbox_y` | `bbox_w` | `bbox_h` | Área máscara (%) | Método de anotación |
|---|---|---|---:|---:|---:|---:|---:|---|
| `aceite_oro_individual_03` | `aceite_oro` | `test` | 450 | 210 | 331 | 1131 | 15.60 % | `poligono_manual_rescatado_git` |
| `aceite_oro_web_03` | `aceite_oro` | `test` | 174 | 49 | 98 | 349 | 14.42 % | `catalogo_fondo_uniforme_floodfill` |
| `chocapic_estante_02` | `chocapic` | `test` | 1173 | 524 | 1846 | 2904 | 24.79 % | `poligono_manual_escena` |
| `chocapic_estante_03` | `chocapic` | `test` | 853 | 1484 | 1422 | 1831 | 20.44 % | `poligono_manual_escena` |
| `chocapic_web_03` | `chocapic` | `test` | 103 | 34 | 240 | 381 | 45.72 % | `catalogo_fondo_uniforme_floodfill` |
| `galleta_amor_estante_01` | `galleta_amor` | `test` | 348 | 706 | 1966 | 3166 | 37.93 % | `poligono_manual_escena` |
| `galleta_amor_web_04` | `galleta_amor` | `test` | 22 | 13 | 455 | 245 | 78.24 % | `catalogo_fondo_uniforme_floodfill` |
| `aceite_oro_despensa_01` | `aceite_oro` | `val` | 766 | 514 | 2602 | 2360 | 34.01 % | `poligono_manual_escena` |
| `aceite_oro_individual_01` | `aceite_oro` | `val` | 398 | 210 | 285 | 1081 | 13.22 % | `poligono_manual_rescatado_git` |
| `aceite_oro_web_02` | `aceite_oro` | `val` | 170 | 31 | 107 | 385 | 16.77 % | `catalogo_fondo_uniforme_floodfill` |
| `chocapic_estante_04` | `chocapic` | `val` | 584 | 847 | 1791 | 2319 | 33.66 % | `poligono_manual_escena` |
| `chocapic_web_02` | `chocapic` | `val` | 16 | 22 | 321 | 457 | 82.88 % | `catalogo_fondo_uniforme_floodfill` |
| `galleta_amor_estante_06` | `galleta_amor` | `val` | 988 | 635 | 2553 | 1731 | 17.90 % | `poligono_manual_escena` |
| `galleta_amor_web_01` | `galleta_amor` | `val` | 0 | 96 | 447 | 254 | 48.31 % | `catalogo_fondo_uniforme_floodfill` |

---

## Detalle del Apartado 2.2 — Preprocesamiento: Ecualización, Filtros y Tiempos

### Comparativa numérica de ecualización (`384×384` letterbox)
| Imagen | Método | Luma media | Contraste (std) | Entropía (bits) | % Saturado (`>245`) |
|---|---|---:|---:|---:|---:|
| Aceite Palma de Oro | Original | 105.6 | 48.6 | 7.34 | 0.02 % |
| Aceite Palma de Oro | Eq. Global (`YCrCb`) | 128.2 | 72.5 | 7.15 | 2.11 % |
| Aceite Palma de Oro | **CLAHE en `V` (HSV)** | 103.7 | 53.1 | **7.61** | **0.07 %** |
| Chocapic | Original | 107.6 | 64.8 | 7.54 | 0.33 % |
| Chocapic | Eq. Global (`YCrCb`) | 128.2 | 73.1 | 7.27 | 4.38 % |
| Chocapic | **CLAHE en `V` (HSV)** | 103.3 | 64.9 | **7.71** | **0.50 %** |
| Galleta Amor | Original | 115.1 | 49.3 | 7.50 | 0.04 % |
| Galleta Amor | Eq. Global (`YCrCb`) | 128.3 | 73.1 | 7.40 | 2.95 % |
| Galleta Amor | **CLAHE en `V` (HSV)** | 116.9 | 58.2 | **7.75** | **0.07 %** |
| Chocapic (Subexpuesta) | Original | 26.0 | 30.3 | 5.81 | 0.00 % |
| Chocapic (Subexpuesta) | Eq. Global (`YCrCb`) | 131.9 | 70.3 | 5.66 | 3.63 % |
| Chocapic (Subexpuesta) | **CLAHE en `V` (HSV)** | 46.3 | 48.9 | **6.67** | **0.00 %** |

### Comparativa cuantitativa de filtros reductores de ruido (por producto y promedio global)
| Producto | Filtro | PSNR Ruido Gauss (dB) | SSIM Ruido Gauss | PSNR Sal y Pimienta (dB) | Retención de bordes (%) |
|---|---|---:|---:|---:|---:|
| Aceite Palma de Oro | Media `3×3` | 24.25 | 0.8014 | 23.68 | 6.7 % |
| Aceite Palma de Oro | Mediana `3×3` | 24.65 | 0.8130 | 25.22 | 26.4 % |
| Aceite Palma de Oro | **Gaussiano `3×3` (`σ=0.8`)** | **26.25** | **0.8665** | 25.13 | 9.4 % |
| Chocapic | Media `3×3` | 22.27 | 0.7973 | 21.88 | 7.4 % |
| Chocapic | Mediana `3×3` | 23.34 | 0.8330 | 23.71 | 36.8 % |
| Chocapic | **Gaussiano `3×3` (`σ=0.8`)** | **24.45** | **0.8690** | 23.64 | 11.0 % |
| Galleta Amor | Media `3×3` | 25.83 | 0.8661 | 25.01 | 11.4 % |
| Galleta Amor | Mediana `3×3` | 26.75 | 0.8813 | 27.94 | 46.0 % |
| Galleta Amor | **Gaussiano `3×3` (`σ=0.8`)** | **27.66** | **0.9109** | 26.18 | 17.6 % |

**Promedio global por filtro:**

| Filtro | PSNR Ruido Gauss (dB) | SSIM Ruido Gauss | PSNR Sal y Pimienta (dB) | Retención bordes (%) |
|---|---:|---:|---:|---:|
| **Gaussiano `3×3` (`σ=0.8`)** | **26.12** | **0.882** | 24.98 | 12.7 % |
| Media `3×3` | 24.12 | 0.822 | 23.52 | 8.5 % |
| Mediana `3×3` | 24.91 | 0.842 | **25.63** | **36.4 %** |

### Latencia del pipeline de preprocesamiento (`48` imágenes)
Fuente: [`resultados/fase2_tiempos_preprocesamiento.csv`](../resultados/fase2_tiempos_preprocesamiento.csv). Mediana global: **`241.85 ms`** · Media global: **`224.18 ms`** (incluyendo decodificación desde disco de archivos móviles de `12.19 MP`).

| Clase | Imágenes | Mediana (ms) | Media (ms) | Mínimo (ms) | Máximo (ms) |
|---|---:|---:|---:|---:|---:|
| `aceite_oro` | 17 | 69.55 | 131.31 | 9.88 | 367.44 |
| `chocapic` | 16 | 276.08 | 267.17 | 13.85 | 705.97 |
| `galleta_amor` | 15 | 318.41 | 283.58 | 18.99 | 687.06 |

---

## Detalle de los Apartados 2.4 y 2.3 — Split `70/15/15` y Expansión por Data Augmentation

### Distribución por clase (`metadata/split_fase2.csv`)
| Clase | `train` | `val` | `test` | Total |
|---|---:|---:|---:|---:|
| `aceite_oro` | 12 | 3 | 2 | 17 |
| `chocapic` | 11 | 2 | 3 | 16 |
| `galleta_amor` | 11 | 2 | 2 | 15 |
| **TOTAL** | **34 (70.8 %)** | **7 (14.6 %)** | **7 (14.6 %)** | **48** |

### Cobertura por sesión de captura
| Sesión | `train` | `val` | `test` | Total |
|---|---:|---:|---:|---:|
| `coral_2026-11-20` | 4 | 0 | 3 | 7 |
| `despensa_2026-11-30` | 5 | 1 | 0 | 6 |
| `propio_individual_2026-10-16` | 2 | 1 | 1 | 4 |
| `supermaxi_2026-11-30` | 13 | 2 | 0 | 15 |
| `web_descarga` | 10 | 3 | 3 | 16 |

### Expansión de `train` con 5 transformaciones de Data Augmentation
Transformaciones aplicadas **exclusivamente sobre `train`**: (1) iluminación `γ=0.72`, (2) rotación `+11°`, (3) escalado `1.14×`, (4) oclusión parcial `22 %` y (5) desenfoque Gaussiano `5×5` (`σ=1.3`).

| Clase | `train` original | Aumentadas (`5×`) | `train` total | `val` intacto | `test` intacto |
|---|---:|---:|---:|---:|---:|
| `aceite_oro` | 12 | 60 | **72** | 3 | 2 |
| `chocapic` | 11 | 55 | **66** | 2 | 3 |
| `galleta_amor` | 11 | 55 | **66** | 2 | 2 |
| **TOTAL** | **34** | **170** | **204** | **7** | **7** |

---

## Detalle del Apartado 2.5 — Evaluación de Segmentación Clásica (`Dice` e `IoU`)

Fuente: [`resultados/fase2_metricas_segmentacion.csv`](../resultados/fase2_metricas_segmentacion.csv). Recortes exportados en `resultados/recortes/`.

### Resultados en Validación (`val`, `n=7`)
| ID | Clase | Dice Baseline | IoU Baseline | Dice Optimizado | IoU Optimizado | Mejora Dice |
|---|---|---:|---:|---:|---:|---:|
| `aceite_oro_despensa_01` | `aceite_oro` | 0.4737 | 0.3103 | 0.4199 | 0.2657 | -0.0538 |
| `aceite_oro_individual_01` | `aceite_oro` | 0.4412 | 0.2831 | 0.4730 | 0.3098 | +0.0318 |
| `aceite_oro_web_02` | `aceite_oro` | 0.9891 | 0.9785 | 0.9894 | 0.9790 | +0.0003 |
| `chocapic_estante_04` | `chocapic` | 0.0155 | 0.0078 | 0.3952 | 0.2463 | +0.3797 |
| `chocapic_web_02` | `chocapic` | 0.9934 | 0.9869 | 0.9850 | 0.9705 | -0.0084 |
| `galleta_amor_estante_06` | `galleta_amor` | 0.0001 | 0.0000 | 0.4007 | 0.2506 | +0.4006 |
| `galleta_amor_web_01` | `galleta_amor` | 0.9045 | 0.8257 | 0.9852 | 0.9708 | +0.0807 |
| **Promedio `val`** | — | **0.5454** | **0.4846** | **0.6641** | **0.5704** | **+0.1187** |

### Resultados en Prueba Final (`test`, `n=7`)
| ID | Clase | Dice Baseline | IoU Baseline | Dice Optimizado | IoU Optimizado | Mejora Dice |
|---|---|---:|---:|---:|---:|---:|
| `aceite_oro_individual_03` | `aceite_oro` | 0.4301 | 0.2740 | 0.5725 | 0.4010 | +0.1424 |
| `aceite_oro_web_03` | `aceite_oro` | 0.9775 | 0.9559 | 0.9469 | 0.8991 | -0.0306 |
| `chocapic_estante_02` | `chocapic` | 0.5119 | 0.3440 | 0.5496 | 0.3789 | +0.0377 |
| `chocapic_estante_03` | `chocapic` | 0.3287 | 0.1966 | 0.3407 | 0.2053 | +0.0120 |
| `chocapic_web_03` | `chocapic` | 0.9808 | 0.9624 | 0.9840 | 0.9685 | +0.0032 |
| `galleta_amor_estante_01` | `galleta_amor` | 0.5118 | 0.3439 | 0.3791 | 0.2338 | -0.1327 |
| `galleta_amor_web_04` | `galleta_amor` | 0.9210 | 0.8536 | 0.9760 | 0.9532 | +0.0550 |
| **Promedio `test`** | — | **0.6660** | **0.5615** | **0.6784** | **0.5771** | **+0.0124** |

### Promedio por partición y producto
| Partición | Clase | Dice Baseline | Dice Optimizado | IoU Optimizado |
|---|---|---:|---:|---:|
| `val` | `aceite_oro` | 0.6347 | 0.6274 | 0.5182 |
| `val` | `chocapic` | 0.5044 | 0.6901 | 0.6084 |
| `val` | `galleta_amor` | 0.4523 | 0.6930 | 0.6107 |
| `test` | `aceite_oro` | 0.7038 | 0.7597 | 0.6500 |
| `test` | `chocapic` | 0.6071 | 0.6248 | 0.5176 |
| `test` | `galleta_amor` | 0.7164 | 0.6776 | 0.5935 |

### Análisis crítico de fallos y propuestas de mejora
1. **Escenas densas de góndola (`chocapic_estante_02`, `galleta_amor_estante_01`):** los métodos basados en color, bordes `Canny` y umbralización no distinguen semánticamente entre marcas vecinas (*Choco Krispis*, *Crokitos*), provocando sobre-segmentación o fusión de múltiples envases.
2. **Transparencia y botellas vecinas (`aceite_oro_despensa_01`):** la botella adyacente de *Aceite Criollo* comparte líquido dorado y se agrupa con *Palma de Oro* cuando sus contornos se tocan.
3. **Reflejos especulares y manos (`galleta_amor_estante_06`, `chocapic_estante_03`):** los brillos de luces fluorescentes sobre empaques laminados rompen la saturación y generan huecos o cortes en los bordes.
4. **Propuestas de mejora:** completar capturas individuales despejadas (`chocapic` y `galleta_amor`), aplicar **Watershed con marcadores** para separar envases en contacto, e integrar en Entrega 2 descriptores locales (**HOG, SIFT, LBP**), clasificadores clásicos (**SVM / Random Forest**) y modelos supervisados de segmentación (**YOLOv8-seg**).
