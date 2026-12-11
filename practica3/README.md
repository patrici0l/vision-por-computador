# Práctica 3: Extracción de características locales con SIFT

**Universidad:** Universidad Politécnica Salesiana — Carrera de Computación  
**Materia:** Visión por Computador  
**Docente:** Ing. Remigio Hurtado  
**Integrante:** Angel Lucero

## Contenido

El archivo principal es [`practica3.ipynb`](practica3.ipynb), basado en la tarea en clase de la Unidad 3 (`CLASES/U3_TareaenClase_LuceroAP.ipynb`):

1. Detección y descripción de puntos clave con SIFT (vectores de 128 valores).
2. Matching entre producto de referencia y escena con filtro de Lowe (0,75).
3. Localización del empaque mediante homografía y RANSAC.
4. Interpretación de resultados y análisis de un par de descriptores.

Cambia `CASO` (`"proyecto"` o `"guia"`) en la segunda celda para usar las imágenes del Proyecto Integrador o las del Grocery Store Dataset.

## Práctica 3.1 (Fase 3 del Proyecto Integrador)

[`practica3_1.ipynb`](practica3_1.ipynb) desarrolla los tres puntos de la Fase 3, cada uno con su introducción y su conclusión:

1. **3.1** Descriptores globales (Hu, Zernike, HOG) y locales (SIFT, LBP) de los recortes de productos.
2. **3.2** Clasificadores SVM y Random Forest: exactitud, precisión, recall y matriz de confusión.
3. **3.3** Emparejamiento contra un catálogo de referencia con puntos clave SIFT (Lowe + RANSAC).

Genera `recortes/` (48 recortes y máscaras) y `resultados/` (CSV de descriptores y métricas). Usa la misma partición `train/val/test` de la Fase 2.

## Ejecución

1. Instala las dependencias en el entorno raíz (`.venv`): `python -m pip install -r ..\requirements.txt`
2. Abre `practica3.ipynb` en VS Code (o Jupyter), selecciona el intérprete `.venv` y ejecuta las celdas en orden. El cuaderno localiza la raíz del repositorio automáticamente.

## Tareas

Las nuevas tareas de esta práctica se agregarán en este mismo cuaderno o en archivos dentro de esta carpeta.
