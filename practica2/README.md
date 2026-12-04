# Práctica 2: Operaciones y preprocesamiento de imágenes

**Universidad:** Universidad Politécnica Salesiana — Carrera de Computación  
**Materia:** Visión por Computador  
**Docente:** Ing. Remigio Hurtado  
**Integrantes:** Angel Lucero · Fernando Mejía · Erick Salinas · Bryam Mejía

## Contenido del cuaderno

El archivo principal es [`practica2.ipynb`](practica2.ipynb) y cubre las técnicas de la Unidad 2 aplicadas a escenas de supermercado:

1. **Operaciones sobre puntos (contraste e histograma):** normalización min-max, ecualización global, CLAHE y mejora sobre imágenes a color.
2. **Operaciones sobre grupos de puntos (convolución y filtros):** convolución paso a paso y comparación de filtros de media, mediana y Gaussiano para reducción de ruido.
3. **Operaciones morfológicas:** máscara de color y refinamiento morfológico.
4. **Detección de bordes:** sensibilidad al ruido y ajuste de umbrales en Canny.
5. **De la convolución clásica a una capa convolucional:** comparación conceptual y práctica.
6. **Aplicación al dataset propio:** preprocesamiento, aumento de datos y división `70 / 15 / 15`.

## Ejecución

1. Asegúrate de tener instaladas las dependencias en el entorno raíz (`.venv`):
   ```powershell
   python -m pip install -r ..\requirements.txt
   ```
2. Abre [`practica2.ipynb`](practica2.ipynb) en VS Code (o Jupyter), selecciona el intérprete `.venv` del espacio de trabajo y ejecuta las celdas en orden.
