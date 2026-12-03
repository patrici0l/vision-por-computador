"""Genera, ejecuta (kernel .venv) y exporta a HTML el Cuaderno 1 (Fase 1).

Ejecucion:
    .\\.venv\\Scripts\\python.exe "Proyecto Integrador P1/scripts/generar_cuaderno1.py"
"""

from __future__ import annotations

import html
import json
import queue
import re
import sys
import uuid
from pathlib import Path

from jupyter_client import KernelManager
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer


ROOT = Path(__file__).resolve().parents[1]
NB_PATH = ROOT / "notebooks" / "01_fase1_planteamiento_adquisicion.ipynb"
HTML_PATH = ROOT / "entrega1" / "01_fase1_planteamiento_adquisicion.html"


def md_cell(source: str) -> dict:
    return {
        "cell_type": "markdown",
        "id": uuid.uuid4().hex[:8],
        "metadata": {},
        "source": source.strip("\n").splitlines(keepends=True),
    }


def code_cell(source: str) -> dict:
    return {
        "cell_type": "code",
        "id": uuid.uuid4().hex[:8],
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": source.strip("\n").splitlines(keepends=True),
    }


def build_cells() -> list[dict]:
    cells: list[dict] = []

    # ------------------------------------------------------------------
    # CARATULA
    # ------------------------------------------------------------------
    cells.append(md_cell("""
<div style="border: 2px solid #1b365d; border-radius: 10px; padding: 28px 32px; background: linear-gradient(135deg, #f8fafc 0%, #eef4fb 100%);">
  <p style="margin: 0; font-size: 13px; letter-spacing: 1.5px; color: #1b365d; font-weight: 700; text-transform: uppercase;">
    Universidad Politécnica Salesiana — Carrera de Computación
  </p>
  <h1 style="margin: 10px 0 6px 0; color: #0f2744; font-size: 26px;">
    Proyecto Integrador — Sistema Inteligente de Reconocimiento de Productos en Retail
  </h1>
  <h2 style="margin: 0 0 18px 0; color: #2b547e; font-size: 18px; font-weight: 600;">
    Cuaderno 1 · Fase 1: Planteamiento y Adquisición de Imágenes (Entrega 1)
  </h2>
  <table style="width: 100%; border-collapse: collapse; font-size: 14px; background: #ffffff;">
    <tbody>
      <tr>
        <td style="padding: 8px 12px; border: 1px solid #d5dfec; width: 28%;"><strong>Materia</strong></td>
        <td style="padding: 8px 12px; border: 1px solid #d5dfec;">Visión por Computador</td>
      </tr>
      <tr>
        <td style="padding: 8px 12px; border: 1px solid #d5dfec;"><strong>Periodo Académico</strong></td>
        <td style="padding: 8px 12px; border: 1px solid #d5dfec;">69 (2026–2027)</td>
      </tr>
      <tr>
        <td style="padding: 8px 12px; border: 1px solid #d5dfec;"><strong>Docente</strong></td>
        <td style="padding: 8px 12px; border: 1px solid #d5dfec;">Ing. Remigio Hurtado</td>
      </tr>
      <tr>
        <td style="padding: 8px 12px; border: 1px solid #d5dfec;"><strong>Integrantes</strong></td>
        <td style="padding: 8px 12px; border: 1px solid #d5dfec;">Patricio Lucero · Bryam Mejía · Fernando Mejía · Erick Salinas</td>
      </tr>
      <tr>
        <td style="padding: 8px 12px; border: 1px solid #d5dfec;"><strong>Productos foco</strong></td>
        <td style="padding: 8px 12px; border: 1px solid #d5dfec;">Chocapic · Aceite Palma de Oro · Galleta Amor</td>
      </tr>
      <tr>
        <td style="padding: 8px 12px; border: 1px solid #d5dfec;"><strong>Dataset público</strong></td>
        <td style="padding: 8px 12px; border: 1px solid #d5dfec;">Grocery Store Dataset (complementado con referencia a SKU-110K para estantes)</td>
      </tr>
    </tbody>
  </table>
</div>
"""))

    # ------------------------------------------------------------------
    # CONFIGURACION DEL ENTORNO
    # ------------------------------------------------------------------
    cells.append(md_cell("""
## Configuración del entorno e imágenes de referencia

**Qué se hace en esta sección:** Se importan las librerías de visión por computador y análisis de datos (`OpenCV`, `NumPy`, `Pandas`, `Matplotlib`, `PIL`), se detecta automáticamente la raíz del proyecto y se fijan las **tres imágenes representativas** (una por cada producto foco).

**Para qué sirve:** Garantizar que todas las pruebas de resolución, profundidad de color, canales, histogramas y espacios de color (`Gris`, `RGB`, `HSV`) se ejecuten **exactamente sobre las mismas tres imágenes**, permitiendo comparar sus transformaciones paso a paso sin sesgos.
"""))

    cells.append(code_cell("""
from pathlib import Path
import cv2
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from PIL import Image
from IPython.display import display

# Deteccion robusta de la raiz del proyecto (funciona desde notebooks/ o desde la raiz)
cwd = Path.cwd().resolve()
if (cwd / "metadata" / "inventario_propio.csv").exists():
    ROOT = cwd
elif (cwd.parent / "metadata" / "inventario_propio.csv").exists():
    ROOT = cwd.parent
elif (cwd / "Proyecto Integrador P1" / "metadata" / "inventario_propio.csv").exists():
    ROOT = cwd / "Proyecto Integrador P1"
else:
    raise FileNotFoundError("No se encontro la raiz de 'Proyecto Integrador P1'.")

plt.rcParams["figure.dpi"] = 110
plt.rcParams["axes.titlesize"] = 11
plt.rcParams["axes.labelsize"] = 9
pd.set_option("display.max_columns", 20)
pd.set_option("display.max_rows", 60)
pd.set_option("display.width", 140)

# Mismas 3 imagenes representativas usadas en toda la Fase 1
IMAGENES_REF = {
    "aceite_oro": {
        "nombre": "Aceite Palma de Oro",
        "ruta": ROOT / "data/propio/imagenes/aceite_oro/aceite_oro_despensa_01.jpg",
        "descripcion": "Botellas de Aceite Palma de Oro 900 ml en estante/despensa con luz interior.",
    },
    "chocapic": {
        "nombre": "Chocapic",
        "ruta": ROOT / "data/propio/imagenes/chocapic/chocapic_estante_04.jpg",
        "descripcion": "Caja de cereal Chocapic Original 640 g en gondola de supermercado.",
    },
    "galleta_amor": {
        "nombre": "Galleta Amor",
        "ruta": ROOT / "data/propio/imagenes/galleta_amor/galleta_amor_estante_06.jpg",
        "descripcion": "Paquete de Galleta Amor Fresa 166 g frente a gondola de supermercado.",
    },
}

for clave, info in IMAGENES_REF.items():
    assert info["ruta"].is_file(), f"No existe: {info['ruta']}"
    img_test = cv2.imread(str(info["ruta"]))
    assert img_test is not None, f"OpenCV no pudo leer: {info['ruta']}"

print(f"Raiz del proyecto: {ROOT}")
print("Imagenes representativas verificadas correctamente:")
for clave, info in IMAGENES_REF.items():
    print(f"  - {info['nombre']}: {info['ruta'].relative_to(ROOT)}")
"""))

    # ------------------------------------------------------------------
    # SECCION 1.1
    # ------------------------------------------------------------------
    cells.append(md_cell("""
---
## 1.1 Planteamiento del problema, actores, requisitos, restricciones y métricas

**Qué se hace en esta sección:** Se define el contexto real del proyecto en el sector retail (supermercado), se analizan las causas y consecuencias del problema, se identifican los actores involucrados, se priorizan los requisitos funcionales y no funcionales, y se establecen restricciones técnicas y métricas verificables de éxito.

**Para qué sirve:** Alinear todo el flujo técnico (adquisición, preprocesamiento, segmentación, reconocimiento y futura integración con OCR/backend) a necesidades medibles del negocio antes de procesar imágenes.

### Contexto y alcance acotado
En supermercados y bodegas de retail, la auditoría de góndolas (verificar presencia de producto, conteo de unidades, reposición y correspondencia de precios) suele realizarse manualmente. Por indicación del docente, este proyecto acota el dominio de análisis principal a **tres productos foco de alta rotación y características visuales diferenciadas**:
1. **Chocapic** (`chocapic`): cajas de cereal Nestlé con predominancia de tonos marrón oscuro, rojo y tipografía blanca/amarilla.
2. **Aceite Palma de Oro** (`aceite_oro`): botellas transparentes con líquido dorado y etiqueta amarilla/verde.
3. **Galleta Amor** (`galleta_amor`): empaques flexibles tipo wafer con colores rojo, fucsia, verde o azul según variante y brillo plástico.

### Análisis de causas y consecuencias
* **Causas:** registro visual manual de estantes; alta similitud cromática entre marcas vecinas (p. ej., Aceite Palma de Oro frente a Aceite Criollo, o Chocapic junto a Choco Krispis); condiciones no controladas de captura en pasillos (sombras, reflejos de luces fluorescentes, ángulos oblicuos y oclusión parcial).
* **Consecuencias:** quiebres de stock no detectados a tiempo, errores de conteo en inventario, pérdida de ventas en góndola y desactualización entre el producto exhibido y el sistema de precios/stock.

### Actores involucrados
| Actor | Rol en el sistema | Necesidad principal |
|---|---|---|
| **Reponedor de góndola** | Captura fotos o videos cortos del pasillo | Detectar rápidamente qué producto falta o está mal ubicado |
| **Administrador de inventario** | Consulta reportes consolidados y alertas | Conteo fiable por SKU, control de stock y trazabilidad |
| **Operador / Cajero** | Revisa casos marcados para verificación | Confirmar identidad y precio cuando el empaque o etiqueta está dañado |
| **Sistema Backend (Fase 5)** | Recibe detecciones y responde con precio/stock | Integración estructurada y tolerancia a fallos parciales de OCR |

### Requisitos priorizados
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
* **Restricciones:** iluminación artificial heterogénea (zonas subexpuestas con luma < 40/255), reflejos especulares en empaques metalizados/plásticos (`galleta_amor`) y botellas (`aceite_oro`), oclusión parcial en estantes apilados, variación de resolución (`184×275` web hasta `4032×3024` móvil) y entrenamiento pesado reservado para GPU en Fase 4.
* **Métricas verificables de éxito:**
  * **Calidad de datos (Fase 1):** `0` duplicados exactos (SHA-256), `100 %` de imágenes legibles con OpenCV y orientación EXIF normalizada.
  * **Segmentación clásica y profunda (Fases 2 y 4):** **Dice ≥ 0.70** e **IoU** reportados sobre máscaras anotadas de validación y prueba.
  * **Clasificación y detección (Fases 3 y 4):** **Accuracy / Precision / Recall / F1** en clasificación clásica, **mAP** y **FPS** en video.
"""))

    # ------------------------------------------------------------------
    # SECCION 1.2 DATASET PUBLICO
    # ------------------------------------------------------------------
    cells.append(md_cell("""
---
## 1.2 Selección y análisis del dataset público

**Qué se hace en esta sección:** Se evalúan los datasets públicos propuestos en la guía de práctica (`SKU-110K`, `Grocery Store Dataset` y `CIFAR-10 / CIFAR-100`), se justifica la selección del más adecuado para nuestro problema y se carga su estructura real desde disco para inspeccionar clases, particiones y ejemplos visuales.

**Qué se analiza y para qué sirve:** Se compara la utilidad de cada dataset según dominio (retail vs. genérico), resolución, tipo de anotación y disponibilidad local. Esto permite respaldar con evidencia por qué **Grocery Store Dataset** es el dataset público base de la Entrega 1.

### Comparativa de datasets públicos propuestos en la guía
| Dataset público | Dominio y contenido | Anotaciones | Resolución típica | Decisión para el proyecto |
|---|---|---|---|---|
| **Grocery Store Dataset** | Productos reales de supermercado (frutas, verduras, lácteos, envases y cartones en estante) | **81 clases finas** y **43 grupos** con particiones `train / val / test` | ~`348×348` px a `1024+` px | **SELECCIONADO (Principal):** dominio idéntico de supermercado, ya descargado localmente (`5.421` imágenes) e ideal para representación de color, preprocesamiento, augmentation y descriptores clásicos. |
| **SKU-110K** | Fotografías de estantes densamente poblados de supermercado | **Bounding boxes** de una sola clase genérica (`object`) | Alta resolución (~2–4 MP) | **Complemento opcional (Fase 4):** útil para preentrenar localización genérica en góndola, pero no distingue entre `Chocapic`, `Aceite Oro` y `Galleta Amor`. |
| **CIFAR-10 / CIFAR-100** | Objetos generales (aviones, gatos, autos, etc.) | Etiquetas de clase general (sin productos de retail) | `32×32` px | **Descartado:** resolución muy baja que destruye etiquetas/logos y dominio ajeno al supermercado. |
"""))

    cells.append(code_cell("""
PUB_DIR = ROOT / "data" / "publico" / "GroceryStoreDataset" / "dataset"
assert PUB_DIR.is_dir(), f"No se encontro GroceryStoreDataset en {PUB_DIR}"

classes_df = pd.read_csv(PUB_DIR / "classes.csv")

def leer_split_publico(nombre_txt: str, particion: str) -> pd.DataFrame:
    registros = []
    with (PUB_DIR / nombre_txt).open(encoding="utf-8") as f:
        for linea in f:
            linea = linea.strip()
            if not linea:
                continue
            rel_path, fine_id, coarse_id = [x.strip() for x in linea.split(",")]
            registros.append({
                "particion": particion,
                "ruta_rel": rel_path,
                "fine_id": int(fine_id),
                "coarse_id": int(coarse_id),
            })
    return pd.DataFrame(registros)

pub_df = pd.concat([
    leer_split_publico("train.txt", "train"),
    leer_split_publico("val.txt", "val"),
    leer_split_publico("test.txt", "test"),
], ignore_index=True)

pub_df = pub_df.merge(
    classes_df[["Class ID (int)", "Class Name (str)", "Coarse Class Name (str)"]],
    left_on="fine_id",
    right_on="Class ID (int)",
    how="left",
)

resumen_pub = (
    pub_df.groupby("particion", sort=False)
    .agg(
        imagenes=("ruta_rel", "count"),
        clases_finas=("fine_id", "nunique"),
        clases_gruesas=("coarse_id", "nunique"),
    )
    .reset_index()
)
resumen_pub["porcentaje_%"] = (resumen_pub["imagenes"] / len(pub_df) * 100).round(2)

print(f"Total de imagenes en Grocery Store Dataset: {len(pub_df)}")
print(f"Clases finas: {classes_df['Class ID (int)'].nunique()} | Clases gruesas: {classes_df['Coarse Class ID (int)'].nunique()}")
display(resumen_pub)

# Top 8 categorias gruesas con mayor cantidad de imagenes
top_coarse = (
    pub_df["Coarse Class Name (str)"]
    .value_counts()
    .head(8)
    .rename_axis("categoria_gruesa")
    .reset_index(name="imagenes")
)

fig, axes = plt.subplots(1, 2, figsize=(12, 4))
axes[0].bar(resumen_pub["particion"], resumen_pub["imagenes"], color=["#1b4965", "#5fa8d3", "#62b6cb"])
axes[0].set_title("Distribución por partición (Grocery Store Dataset)")
axes[0].set_ylabel("Número de imágenes")
for i, v in enumerate(resumen_pub["imagenes"]):
    axes[0].text(i, v + 40, str(v), ha="center", fontweight="bold")

axes[1].barh(top_coarse["categoria_gruesa"][::-1], top_coarse["imagenes"][::-1], color="#2c7da0")
axes[1].set_title("Top 8 categorías gruesas por cantidad de imágenes")
axes[1].set_xlabel("Número de imágenes")
plt.tight_layout()
plt.show()

# Visualizacion de 6 ejemplos reales del dataset publico (verificando lectura y resolucion)
muestras = (
    pub_df[pub_df["particion"] == "train"]
    .drop_duplicates(subset=["Coarse Class Name (str)"])
    .iloc[[0, 6, 12, 18, 24, 30]]
)

fig, axes = plt.subplots(2, 3, figsize=(12, 7))
for ax, (_, row) in zip(axes.flat, muestras.iterrows()):
    img_path = PUB_DIR / row["ruta_rel"]
    bgr = cv2.imread(str(img_path))
    assert bgr is not None, f"No se pudo leer {img_path}"
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    h, w = rgb.shape[:2]
    ax.imshow(rgb)
    ax.set_title(f"{row['Coarse Class Name (str)']} / {row['Class Name (str)']}\\n{w}x{h} px", fontsize=9)
    ax.axis("off")
fig.suptitle("Ejemplos reales del dataset público: Grocery Store Dataset", fontsize=13, fontweight="bold")
plt.tight_layout()
plt.show()
"""))

    # ------------------------------------------------------------------
    # SECCION 1.3 DATASET PROPIO Y LIMPIEZA
    # ------------------------------------------------------------------
    cells.append(md_cell("""
---
## 1.3 Dataset propio: inventario, condiciones de captura, videos y auditoría de limpieza

**Qué se hace en esta sección:** Se carga el inventario completo del dataset propio curado (`48` imágenes únicas y `2` videos `.mov`), se analizan las condiciones de captura (origen propio vs. descarga web, sesiones, dispositivos, luminancia y nitidez medida por varianza del Laplaciano), se visualizan fotogramas reales de los videos y se documenta la auditoría de limpieza realizada.

**Para qué sirve:** Demostrar la trazabilidad y calidad del dataset propio tras eliminar duplicados exactos, ráfagas redundantes, archivos mal clasificados y corregir la orientación EXIF, dejando explícito qué brechas faltan antes de anotar y entrenar.
"""))

    cells.append(code_cell("""
inv_df = pd.read_csv(ROOT / "metadata" / "inventario_propio.csv")
vid_df = pd.read_csv(ROOT / "metadata" / "inventario_videos.csv")
limp_df = pd.read_csv(ROOT / "metadata" / "limpieza_registro.csv")

print(f"Total imágenes limpias en dataset propio: {len(inv_df)} | SHA-256 únicos: {inv_df['sha256'].nunique()}")
print(f"Total videos en dataset propio: {len(vid_df)}")

resumen_propio = (
    inv_df.groupby(["clase", "origen"], as_index=False)
    .agg(
        cantidad=("archivo", "count"),
        luma_prom=("luma_media", "mean"),
        laplaciano_med=("var_laplaciano", "median"),
    )
)
resumen_propio["luma_prom"] = resumen_propio["luma_prom"].round(1)
resumen_propio["laplaciano_med"] = resumen_propio["laplaciano_med"].round(1)
display(resumen_propio)

print("Tabla de auditoria de limpieza aplicada (reinicio limpio):")
display(limp_df)

# Grafico de distribucion por clase y origen + distribucion de luminancia/nitidez
pivot_origen = inv_df.pivot_table(index="clase", columns="origen", values="archivo", aggfunc="count", fill_value=0)
fig, axes = plt.subplots(1, 2, figsize=(13, 4.2))
pivot_origen.plot(kind="bar", stacked=True, ax=axes[0], colormap="Set2")
axes[0].set_title("Distribución del dataset propio por clase y origen")
axes[0].set_ylabel("Número de imágenes")
axes[0].set_xlabel("Producto")
axes[0].tick_params(axis="x", rotation=0)

colores_clase = {"aceite_oro": "#e09f3e", "chocapic": "#6f1d1b", "galleta_amor": "#d90429"}
for cls, grp in inv_df.groupby("clase"):
    axes[1].scatter(grp["luma_media"], grp["var_laplaciano"], label=cls, color=colores_clase[cls], alpha=0.85, s=55)
axes[1].axvline(60, color="gray", linestyle="--", linewidth=1, label="Umbral baja luz (luma=60)")
axes[1].set_title("Calidad visual: Luminancia media vs. Nitidez (Laplaciano)")
axes[1].set_xlabel("Luminancia media (0–255)")
axes[1].set_ylabel("Varianza del Laplaciano")
axes[1].set_yscale("log")
axes[1].legend(fontsize=8)
plt.tight_layout()
plt.show()

# Tabla tecnica y fotogramas de los 2 videos .mov
print("Inventario técnico de videos propios (.mov):")
display(vid_df[["id", "clase", "archivo", "dispositivo", "ancho_px", "alto_px", "fps", "frames", "duracion_s", "tamano_kb"]])

fig, axes = plt.subplots(len(vid_df), 3, figsize=(12, 7))
for r_idx, (_, vrow) in enumerate(vid_df.iterrows()):
    vpath = ROOT / vrow["ruta_relativa"]
    cap = cv2.VideoCapture(str(vpath))
    assert cap.isOpened(), f"No se pudo abrir {vpath}"
    total_f = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    idxs = [0, total_f // 2, max(0, total_f - 2)]
    for c_idx, f_idx in enumerate(idxs):
        cap.set(cv2.CAP_PROP_POS_FRAMES, f_idx)
        ok, frame = cap.read()
        assert ok, f"Fallo al leer frame {f_idx} de {vpath}"
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        ax = axes[r_idx, c_idx]
        ax.imshow(rgb)
        ax.set_title(f"{vrow['clase']} · frame {f_idx}/{total_f}", fontsize=9)
        ax.axis("off")
    cap.release()
fig.suptitle("Muestras de fotogramas extraídos de los videos propios (.mov)", fontsize=13, fontweight="bold")
plt.tight_layout()
plt.show()
"""))

    # ------------------------------------------------------------------
    # SECCION 1.4.1 ANALISIS DE RESOLUCION
    # ------------------------------------------------------------------
    cells.append(md_cell("""
---
## 1.4 Representación de la imagen y espacios de color

### 1.4.1 Análisis de resolución espacial

**Qué se hace en esta sección:** Se muestran visualmente las **tres imágenes representativas** indicando la resolución espacial de cada una (`ancho × alto` en píxeles, megapíxeles, relación de aspecto y tamaño en KB) y, a continuación, se construye el inventario tabular completo de las resoluciones de **todas las 48 imágenes del dataset propio separadas por producto** (`Aceite Palma de Oro`, `Chocapic` y `Galleta Amor`).

**Qué se analiza y para qué sirve:** La resolución determina el nivel de detalle legible (logos, códigos de barras, precios en etiqueta) y el costo de memoria/tiempo. Detectar mezclas entre fotografías de alta resolución (`4032×3024` / `3024×4032`) e imágenes web de baja resolución (`184×275` a `500×500`) permite definir en la Fase 2 una estrategia homogénea de redimensionamiento y padding sin distorsionar la geometría de los envases.
"""))

    cells.append(code_cell("""
# 1) Presentacion de las 3 imagenes representativas con descripcion y resolucion
fig, axes = plt.subplots(1, 3, figsize=(15, 5))
desc_filas = []

for ax, (clave, info) in zip(axes, IMAGENES_REF.items()):
    ruta = info["ruta"]
    bgr = cv2.imread(str(ruta))
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    h, w, ch = rgb.shape
    mpix = round((w * h) / 1_000_000, 2)
    aspecto = round(w / h, 2)
    tam_kb = round(ruta.stat().st_size / 1024, 1)

    ax.imshow(rgb)
    ax.set_title(f"{info['nombre']}\\n{w} × {h} px ({mpix} MP) | Rel. {aspecto}:1", fontsize=10, fontweight="bold")
    ax.set_xlabel(f"{ruta.name} · {tam_kb} KB", fontsize=8)
    ax.set_xticks([])
    ax.set_yticks([])

    desc_filas.append({
        "Producto": info["nombre"],
        "Archivo": ruta.name,
        "Resolucion (Ancho x Alto)": f"{w} x {h} px",
        "Megapixeles": mpix,
        "Relacion aspecto (W/H)": aspecto,
        "Tamano (KB)": tam_kb,
        "Descripcion": info["descripcion"],
    })

fig.suptitle("Imágenes representativas seleccionadas — Análisis de resolución", fontsize=13, fontweight="bold")
plt.tight_layout()
plt.show()

display(pd.DataFrame(desc_filas))
"""))

    cells.append(code_cell("""
# 2) Tablas completas de resoluciones de TODAS las imagenes del dataset propio separadas por producto
inv_res = inv_df.copy()
inv_res["resolucion_px"] = inv_res["ancho_px"].astype(str) + " x " + inv_res["alto_px"].astype(str)
inv_res["megapixeles"] = ((inv_res["ancho_px"] * inv_res["alto_px"]) / 1_000_000).round(2)
inv_res["relacion_aspecto"] = (inv_res["ancho_px"] / inv_res["alto_px"]).round(2)
inv_res["orientacion"] = np.where(
    inv_res["ancho_px"] > inv_res["alto_px"], "Horizontal",
    np.where(inv_res["ancho_px"] < inv_res["alto_px"], "Vertical", "Cuadrada")
)

nombres_legibles = {
    "aceite_oro": "Aceite Palma de Oro (aceite_oro)",
    "chocapic": "Cereal Chocapic (chocapic)",
    "galleta_amor": "Galleta Amor (galleta_amor)",
}

cols_tabla = ["id", "archivo", "origen", "ancho_px", "alto_px", "resolucion_px", "megapixeles", "relacion_aspecto", "orientacion"]

for cls_key, cls_titulo in nombres_legibles.items():
    sub = inv_res[inv_res["clase"] == cls_key][cols_tabla].reset_index(drop=True)
    print(f"=== Resoluciones — {cls_titulo} ({len(sub)} imágenes) ===")
    display(sub)

# Resumen estadistico de resoluciones por producto + grafico comparativo
resumen_res = (
    inv_res.groupby("clase", as_index=False)
    .agg(
        total_imagenes=("archivo", "count"),
        ancho_min=("ancho_px", "min"),
        ancho_max=("ancho_px", "max"),
        alto_min=("alto_px", "min"),
        alto_max=("alto_px", "max"),
        mp_mediana=("megapixeles", "median"),
    )
)
resumen_res["mp_mediana"] = resumen_res["mp_mediana"].round(2)
print("=== Resumen comparativo de resoluciones por producto ===")
display(resumen_res)

fig, ax = plt.subplots(figsize=(9, 4.5))
colores_clase = {"aceite_oro": "#e09f3e", "chocapic": "#6f1d1b", "galleta_amor": "#d90429"}
for cls_key, grp in inv_res.groupby("clase"):
    ax.scatter(grp["ancho_px"], grp["alto_px"], label=f"{cls_key} (n={len(grp)})", color=colores_clase[cls_key], s=70, alpha=0.8)
ax.set_title("Distribución de resoluciones (Ancho vs. Alto) por producto")
ax.set_xlabel("Ancho (px)")
ax.set_ylabel("Alto (px)")
ax.grid(True, linestyle="--", alpha=0.4)
ax.legend()
plt.tight_layout()
plt.show()
"""))

    # ------------------------------------------------------------------
    # SECCION 1.4.2 PROFUNDIDAD DE COLOR, CANALES E HISTOGRAMAS
    # ------------------------------------------------------------------
    cells.append(md_cell("""
### 1.4.2 Profundidad de color, separación de canales e histogramas

**Qué se hace en esta sección:** Utilizando **las mismas tres imágenes representativas**, se inspecciona su profundidad de color (tipo numérico, bits por canal y bits por píxel), se descomponen los canales individuales **R (Rojo)**, **G (Verde)** y **B (Azul)**, y se grafican sus histogramas de frecuencia de intensidad (`0–255`).

**Qué se analiza y para qué sirve:** Verificar la profundidad de bits (`uint8`, `8 bits/canal`, `24 bpp`) confirma que cada canal dispone de `256` niveles discretos. Separar los canales e inspeccionar los histogramas permite identificar dominancia cromática (p. ej., canal rojo/verde alto en el amarillo de *Aceite Palma de Oro*, picos en rojo para *Galleta Amor*, valores medios-bajos en el marrón de *Chocapic*) y detectar recorte de luces o subexposición antes de ecualizar en la Fase 2.
"""))

    cells.append(code_cell("""
filas_profundidad = []

for clave, info in IMAGENES_REF.items():
    bgr = cv2.imread(str(info["ruta"]), cv2.IMREAD_UNCHANGED)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    h, w, ch = rgb.shape
    bits_canal = rgb.dtype.itemsize * 8
    bits_pixel = bits_canal * ch

    r_ch, g_ch, b_ch = cv2.split(rgb)
    filas_profundidad.append({
        "Producto": info["nombre"],
        "Archivo": info["ruta"].name,
        "Forma (H, W, C)": f"({h}, {w}, {ch})",
        "Dtype": str(rgb.dtype),
        "Bits/canal": bits_canal,
        "Profundidad total": f"{bits_pixel} bpp",
        "Media R": round(float(r_ch.mean()), 1),
        "Media G": round(float(g_ch.mean()), 1),
        "Media B": round(float(b_ch.mean()), 1),
        "Rango dinamico": f"[{int(rgb.min())}, {int(rgb.max())}]",
    })

    # Figura por imagen: Original + Canal R + Canal G + Canal B + Histograma RGB
    fig, axes = plt.subplots(1, 5, figsize=(18, 3.6))
    axes[0].imshow(rgb)
    axes[0].set_title(f"{info['nombre']}\\nOriginal RGB ({bits_pixel} bpp)")
    axes[0].axis("off")

    # Mostrar canales tintados para facilitar lectura visual
    zeros = np.zeros_like(r_ch)
    r_vis = np.stack([r_ch, zeros, zeros], axis=-1)
    g_vis = np.stack([zeros, g_ch, zeros], axis=-1)
    b_vis = np.stack([zeros, zeros, b_ch], axis=-1)

    for ax, vis, titulo in zip(
        axes[1:4],
        [r_vis, g_vis, b_vis],
        [f"Canal R (μ={r_ch.mean():.1f})", f"Canal G (μ={g_ch.mean():.1f})", f"Canal B (μ={b_ch.mean():.1f})"],
    ):
        ax.imshow(vis)
        ax.set_title(titulo)
        ax.axis("off")

    for col_idx, (color_name, line_color) in enumerate([("R", "#d62828"), ("G", "#2a9d8f"), ("B", "#1d3557")]):
        hist = cv2.calcHist([rgb], [col_idx], None, [256], [0, 256]).ravel()
        axes[4].plot(hist / hist.sum() * 100.0, color=line_color, label=color_name, linewidth=1.3)
    axes[4].set_title("Histograma RGB normalizado")
    axes[4].set_xlabel("Intensidad (0–255)")
    axes[4].set_ylabel("% píxeles")
    axes[4].set_xlim(0, 255)
    axes[4].legend(fontsize=8)
    axes[4].grid(True, alpha=0.25)

    plt.tight_layout()
    plt.show()

print("Resumen técnico de profundidad de color y estadísticas RGB:")
display(pd.DataFrame(filas_profundidad))
"""))

    # ------------------------------------------------------------------
    # SECCION 1.4.3 COMPARATIVA GRISES VS RGB VS HSV
    # ------------------------------------------------------------------
    cells.append(md_cell("""
### 1.4.3 Comparación de espacios de color: Escala de Grises vs. RGB vs. HSV

**Qué se hace en esta sección:** Sobre **las mismas tres imágenes representativas**, se comparan tres representaciones fundamentales:
1. **Escala de Grises:** combina los canales en una sola banda de luminancia (`Y`), descartando el color.
2. **RGB:** representa el color mezclando Rojo, Verde y Azul; la intensidad lumínica está acoplada en los tres canales.
3. **HSV (`Hue, Saturation, Value`):** desacopla el **Matiz (`H`, tono puro `0–179` en OpenCV)** y la **Saturación (`S`, pureza `0–255`)** del **Valor (`V`, brillo `0–255`)**.

**Qué se analiza y para qué sirve:** Se comparan tanto los mapas visuales como las métricas estadísticas de los canales para determinar **qué espacio de color separa mejor los tres productos** en góndolas reales con sombras y brillos.
"""))

    cells.append(code_cell("""
metricas_espacios = []

fig, axes = plt.subplots(3, 5, figsize=(18, 10))
titulos_col = ["Original RGB", "Escala de Grises", "HSV — Matiz (H)", "HSV — Saturación (S)", "HSV — Valor/Brillo (V)"]

for r_idx, (clave, info) in enumerate(IMAGENES_REF.items()):
    bgr = cv2.imread(str(info["ruta"]))
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    h_ch, s_ch, v_ch = cv2.split(hsv)

    # Visualizacion por fila
    axes[r_idx, 0].imshow(rgb)
    axes[r_idx, 1].imshow(gray, cmap="gray")
    axes[r_idx, 2].imshow(h_ch, cmap="hsv", vmin=0, vmax=179)
    axes[r_idx, 3].imshow(s_ch, cmap="magma", vmin=0, vmax=255)
    axes[r_idx, 4].imshow(v_ch, cmap="gray", vmin=0, vmax=255)

    for c_idx in range(5):
        ax = axes[r_idx, c_idx]
        if r_idx == 0:
            ax.set_title(titulos_col[c_idx], fontsize=10, fontweight="bold")
        if c_idx == 0:
            ax.set_ylabel(info["nombre"], fontsize=10, fontweight="bold")
        ax.set_xticks([])
        ax.set_yticks([])

    # Metricas cuantitativas para justificar espacio de color
    pct_sat = float((s_ch > 80).mean() * 100.0)
    # Proporcion de pixeles amarillos (H 15-38) vs rojos/fucsia (H <= 14 o H >= 155) dentro de pixeles saturados
    mask_sat = s_ch > 80
    if mask_sat.any():
        h_sat = h_ch[mask_sat]
        pct_amarillo = float(((h_sat >= 15) & (h_sat <= 38)).mean() * 100.0)
        pct_rojo_fucsia = float(((h_sat <= 14) | (h_sat >= 155)).mean() * 100.0)
    else:
        pct_amarillo, pct_rojo_fucsia = 0.0, 0.0

    metricas_espacios.append({
        "Producto": info["nombre"],
        "Gris_media": round(float(gray.mean()), 1),
        "Gris_std": round(float(gray.std()), 1),
        "H_media (0-179)": round(float(h_ch.mean()), 1),
        "H_std": round(float(h_ch.std()), 1),
        "S_media (0-255)": round(float(s_ch.mean()), 1),
        "V_media (0-255)": round(float(v_ch.mean()), 1),
        "% Pix. Saturados (S>80)": round(pct_sat, 1),
        "% Amarillo en S>80 (H 15-38)": round(pct_amarillo, 1),
        "% Rojo/Fucsia en S>80": round(pct_rojo_fucsia, 1),
    })

fig.suptitle("Comparación visual de espacios de color: RGB vs. Escala de Grises vs. HSV", fontsize=13, fontweight="bold")
plt.tight_layout()
plt.show()

# Histogramas comparativos de Matiz (H) y Saturacion (S) entre los 3 productos
fig, axes = plt.subplots(1, 3, figsize=(16, 4))
colores_clase = {"aceite_oro": "#e09f3e", "chocapic": "#6f1d1b", "galleta_amor": "#d90429"}

for clave, info in IMAGENES_REF.items():
    bgr = cv2.imread(str(info["ruta"]))
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)

    h_gray = cv2.calcHist([gray], [0], None, [256], [0, 256]).ravel()
    h_hue = cv2.calcHist([hsv], [0], None, [180], [0, 180]).ravel()
    h_sat = cv2.calcHist([hsv], [1], None, [256], [0, 256]).ravel()

    axes[0].plot(h_gray / h_gray.sum() * 100, label=info["nombre"], color=colores_clase[clave], linewidth=1.4)
    axes[1].plot(h_hue / h_hue.sum() * 100, label=info["nombre"], color=colores_clase[clave], linewidth=1.4)
    axes[2].plot(h_sat / h_sat.sum() * 100, label=info["nombre"], color=colores_clase[clave], linewidth=1.4)

axes[0].set_title("Histograma en Escala de Grises")
axes[0].set_xlabel("Luminancia (0–255)")
axes[0].set_ylabel("% píxeles")
axes[1].set_title("Histograma de Matiz H (HSV)")
axes[1].set_xlabel("Matiz H (0–179)")
axes[2].set_title("Histograma de Saturación S (HSV)")
axes[2].set_xlabel("Saturación S (0–255)")
for ax in axes:
    ax.legend(fontsize=8)
    ax.grid(True, alpha=0.25)
plt.tight_layout()
plt.show()

print("Comparativa cuantitativa Escala de Grises vs. HSV:")
display(pd.DataFrame(metricas_espacios))
"""))

    cells.append(md_cell("""
### Interpretación de la comparativa de espacios de color
* **Por qué Escala de Grises es insuficiente por sí sola:** En los histogramas de luminancia se observa fuerte solapamiento entre los tres productos (`Gris_media` cercana a `102–114`), además de perder la identidad cromática que distingue el amarillo de *Aceite Palma de Oro* frente al rojo/marrón de *Chocapic* y *Galleta Amor*. Sin embargo, sigue siendo útil para cálculo de bordes (`Canny`), nitidez (Laplaciano) y textura (`LBP`/`HOG`).
* **Por qué RGB presenta sensibilidad a la iluminación:** Un cambio de brillo en el pasillo altera simultáneamente `R`, `G` y `B`, desplazando los umbrales de segmentación cuando hay sombras o reflejos de luces fluorescentes.
* **Por qué HSV es el espacio más adecuado para separar nuestros productos en supermercado:**
  1. Desacopla la iluminación en el canal **`V`**, permitiendo normalizar contraste (`CLAHE` sobre `V` en Fase 2) sin distorsionar el color real del envase.
  2. Permite aislar fondos neutros/grises (estantes metálicos, piso, carteles blancos) mediante el canal de saturación **`S`**.
  3. Sobre los píxeles cromáticos saturados (`S > 80`), el canal **`H`** concentra a **Aceite Palma de Oro** en la banda amarilla (`H ∈ [15, 38]`), mientras **Chocapic** y **Galleta Amor** muestran mayor peso en bandas rojas/fucsia (`H ≤ 14` o `H ≥ 155`), facilitando umbrales e histogramas de color robustos.

---
## 1.5 Conclusiones de la Fase 1 y transición a la Fase 2

1. **Alcance y dataset público justificado:** Se seleccionó **Grocery Store Dataset** (`5.421` imágenes en `81` clases finas / `43` gruesas) por coincidir directamente con productos de supermercado y proveer particiones `train/val/test`, reservando **SKU-110K** como apoyo opcional para estantes densos en la Fase 4.
2. **Dataset propio limpio y trazable:** Tras la auditoría de limpieza quedaron **48 imágenes únicas** (`17 aceite_oro`, `16 chocapic`, `15 galleta_amor`) y **2 videos `.mov`** (`chocapic_video_01.mov` y `galleta_amor_video_01.mov`), con `0` duplicados SHA-256 y orientación EXIF corregida.
3. **Heterogeneidad espacial y condiciones de luz:** Las resoluciones varían desde `184×275` px (referencias web) hasta `4032×3024` px (capturas móviles), y existen tomas subexpuestas (`luma < 40/255`), lo que justifica estandarizar tamaño con preservación de aspecto y aplicar mejora de contraste adaptativa (**CLAHE**) en la Fase 2.
4. **Ventaja de HSV:** La evidencia visual y estadística confirma a **HSV** como el espacio más favorable para separar empaques de retail bajo iluminación variable, complementado con escala de grises para detección de bordes y descriptores de forma.
5. **Próximos pasos (Fase 2):** Completar capturas brecha (`aceite_oro` en estante + video; fotos individuales de `chocapic` y `galleta_amor`), anotar máscaras/polígonos de referencia, generar el split `70/15/15` agrupado por sesión, evaluar filtros + CLAHE + augmentation y medir segmentación clásica (`Dice` e `IoU`).
"""))

    return cells


def build_notebook(cells: list[dict]) -> dict:
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3 (.venv)",
                "language": "python",
                "name": "python3",
            },
            "language_info": {
                "name": "python",
                "version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            },
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def execute_notebook(nb: dict, cwd: Path) -> dict:
    km = KernelManager(kernel_name="python3")
    # Ensure the kernel runs using the exact .venv Python interpreter
    km.kernel_cmd = [
        sys.executable,
        "-m",
        "ipykernel_launcher",
        "-f",
        "{connection_file}",
    ]
    km.start_kernel(cwd=str(cwd))
    kc = km.client()
    kc.start_channels()
    try:
        kc.wait_for_ready(timeout=60)
        exec_count = 0
        for idx, cell in enumerate(nb["cells"]):
            if cell["cell_type"] != "code":
                continue
            exec_count += 1
            code = "".join(cell["source"])
            msg_id = kc.execute(code)
            outputs: list[dict] = []
            while True:
                try:
                    msg = kc.get_iopub_msg(timeout=120)
                except queue.Empty as exc:
                    raise TimeoutError(f"Timeout ejecutando celda {idx}") from exc

                if msg.get("parent_header", {}).get("msg_id") != msg_id:
                    continue
                mtype = msg["msg_type"]
                content = msg["content"]

                if mtype == "status" and content.get("execution_state") == "idle":
                    break
                if mtype == "stream":
                    text = content.get("text", "")
                    lines = text.splitlines(keepends=True)
                    if outputs and outputs[-1]["output_type"] == "stream" and outputs[-1]["name"] == content["name"]:
                        outputs[-1]["text"].extend(lines)
                    else:
                        outputs.append({
                            "output_type": "stream",
                            "name": content["name"],
                            "text": lines,
                        })
                elif mtype in ("display_data", "execute_result"):
                    data = {}
                    for k, v in content.get("data", {}).items():
                        if isinstance(v, str) and not k.startswith("image/"):
                            data[k] = v.splitlines(keepends=True)
                        else:
                            data[k] = v
                    out = {
                        "output_type": mtype,
                        "data": data,
                        "metadata": content.get("metadata", {}),
                    }
                    if mtype == "execute_result":
                        out["execution_count"] = content.get("execution_count", exec_count)
                    outputs.append(out)
                elif mtype == "error":
                    tb = "\n".join(content.get("traceback", []))
                    raise RuntimeError(f"Error en celda {idx} ({content.get('ename')}): {content.get('evalue')}\n{tb}")

            cell["execution_count"] = exec_count
            cell["outputs"] = outputs
    finally:
        kc.stop_channels()
        km.shutdown_kernel(now=True)
    return nb


def inline_md(text: str) -> str:
    # Escape HTML unless line appears to be raw HTML block; for inline markdown escape safely
    s = html.escape(text, quote=False)
    s = re.sub(r"`([^`]+)`", lambda m: f"<code>{m.group(1)}</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
    return s


def markdown_to_html(md_text: str) -> str:
    lines = md_text.strip().splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Raw HTML block (used for cover card)
        if stripped.startswith("<div"):
            buf = [line]
            depth = line.count("<div") - line.count("</div")
            i += 1
            while i < len(lines) and depth > 0:
                buf.append(lines[i])
                depth += lines[i].count("<div") - lines[i].count("</div")
                i += 1
            out.append("\n".join(buf))
            continue

        if stripped == "---":
            out.append("<hr>")
            i += 1
            continue

        # Headings
        m_head = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if m_head:
            lvl = len(m_head.group(1))
            out.append(f"<h{lvl}>{inline_md(m_head.group(2))}</h{lvl}>")
            i += 1
            continue

        # Markdown pipe tables
        if stripped.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            tbl = ['<table class="md-table"><thead><tr>']
            tbl.extend(f"<th>{inline_md(h)}</th>" for h in headers)
            tbl.append("</tr></thead><tbody>")
            for r in rows:
                tbl.append("<tr>" + "".join(f"<td>{inline_md(c)}</td>" for c in r) + "</tr>")
            tbl.append("</tbody></table>")
            out.append("".join(tbl))
            continue

        # Unordered list
        if re.match(r"^[-*]\s+", stripped):
            items = []
            while i < len(lines) and re.match(r"^\s*[-*]\s+", lines[i]):
                item_txt = re.sub(r"^\s*[-*]\s+", "", lines[i]).strip()
                items.append(f"<li>{inline_md(item_txt)}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue

        # Ordered list
        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < len(lines) and re.match(r"^\s*\d+\.\s+", lines[i]):
                item_txt = re.sub(r"^\s*\d+\.\s+", "", lines[i]).strip()
                items.append(f"<li>{inline_md(item_txt)}</li>")
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
            continue

        # Paragraph
        para = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if not nxt or nxt.startswith("#") or nxt.startswith("|") or nxt.startswith("<div") or nxt == "---" or re.match(r"^[-*]\s+", nxt) or re.match(r"^\d+\.\s+", nxt):
                break
            para.append(nxt)
            i += 1
        out.append(f"<p>{inline_md(' '.join(para))}</p>")

    return "\n".join(out)


def export_html(nb: dict, out_path: Path) -> None:
    formatter = HtmlFormatter(style="default", noclasses=False)
    pygments_css = formatter.get_style_defs(".highlight")
    lexer = PythonLexer()

    body_parts: list[str] = []
    for cell in nb["cells"]:
        src = "".join(cell["source"])
        if cell["cell_type"] == "markdown":
            body_parts.append(f'<section class="cell md-cell">{markdown_to_html(src)}</section>')
        elif cell["cell_type"] == "code":
            ec = cell.get("execution_count") or ""
            code_html = highlight(src, lexer, formatter)
            outs_html: list[str] = []
            for out in cell.get("outputs", []):
                otype = out["output_type"]
                if otype == "stream":
                    txt = html.escape("".join(out.get("text", [])))
                    outs_html.append(f'<pre class="stream">{txt}</pre>')
                elif otype in ("display_data", "execute_result"):
                    data = out.get("data", {})
                    if "image/png" in data:
                        b64 = data["image/png"]
                        if isinstance(b64, list):
                            b64 = "".join(b64)
                        b64 = b64.strip()
                        outs_html.append(f'<div class="img-out"><img src="data:image/png;base64,{b64}" alt="Salida gráfica"></div>')
                    elif "text/html" in data:
                        raw_h = "".join(data["text/html"]) if isinstance(data["text/html"], list) else data["text/html"]
                        outs_html.append(f'<div class="df-out">{raw_h}</div>')
                    elif "text/plain" in data:
                        txt = "".join(data["text/plain"]) if isinstance(data["text/plain"], list) else data["text/plain"]
                        outs_html.append(f'<pre class="plain-out">{html.escape(txt)}</pre>')
            body_parts.append(
                f'<section class="cell code-cell">'
                f'<div class="code-box"><span class="prompt">In [{ec}]:</span>{code_html}</div>'
                f'<div class="outputs">{"".join(outs_html)}</div>'
                f'</section>'
            )

    doc = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>Cuaderno 1 — Fase 1: Planteamiento y Adquisición de Imágenes</title>
  <style>
    body {{ font-family: "Segoe UI", Arial, sans-serif; color: #1e293b; background: #f1f5f9; margin: 0; padding: 28px 16px; line-height: 1.55; }}
    .container {{ max-width: 1120px; margin: 0 auto; background: #ffffff; padding: 34px 40px; border-radius: 12px; box-shadow: 0 4px 20px rgba(15, 39, 68, 0.08); }}
    h1, h2, h3 {{ color: #0f2744; margin-top: 22px; }}
    hr {{ border: none; border-top: 1px solid #cbd5e1; margin: 26px 0; }}
    code {{ background: #f1f5f9; padding: 2px 5px; border-radius: 4px; font-family: Consolas, monospace; font-size: 0.9em; }}
    .cell {{ margin-bottom: 18px; }}
    .md-table, .dataframe {{ width: 100%; border-collapse: collapse; margin: 12px 0; font-size: 13px; }}
    .md-table th, .md-table td, .dataframe th, .dataframe td {{ border: 1px solid #cbd5e1; padding: 6px 9px; text-align: left; }}
    .md-table th, .dataframe thead th {{ background: #1b365d; color: #ffffff; }}
    .md-table tr:nth-child(even), .dataframe tbody tr:nth-child(even) {{ background: #f8fafc; }}
    .code-box {{ background: #f8fafc; border: 1px solid #e2e8f0; border-left: 4px solid #2b547e; border-radius: 6px; padding: 8px 12px; overflow-x: auto; }}
    .prompt {{ font-family: Consolas, monospace; font-size: 12px; color: #475569; font-weight: 700; display: block; margin-bottom: 4px; }}
    .highlight pre {{ margin: 0; font-family: Consolas, monospace; font-size: 12.5px; }}
    .outputs {{ margin-top: 8px; padding-left: 6px; }}
    .stream, .plain-out {{ background: #0f172a; color: #e2e8f0; padding: 10px 12px; border-radius: 6px; font-size: 12.5px; overflow-x: auto; }}
    .df-out {{ overflow-x: auto; margin: 8px 0; }}
    .img-out {{ text-align: center; margin: 10px 0; }}
    .img-out img {{ max-width: 100%; height: auto; border: 1px solid #e2e8f0; border-radius: 6px; }}
    {pygments_css}
  </style>
</head>
<body>
  <div class="container">
    {''.join(body_parts)}
  </div>
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(doc, encoding="utf-8")


def main() -> None:
    cells = build_cells()
    nb = build_notebook(cells)
    NB_PATH.parent.mkdir(parents=True, exist_ok=True)
    print(f"Ejecutando cuaderno en kernel ({sys.executable})...")
    nb = execute_notebook(nb, cwd=NB_PATH.parent)
    NB_PATH.write_text(json.dumps(nb, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Cuaderno guardado: {NB_PATH}")
    export_html(nb, HTML_PATH)
    print(f"HTML exportado: {HTML_PATH} ({HTML_PATH.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
