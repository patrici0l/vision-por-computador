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
<div style="border: 2px solid #1b365d; border-radius: 10px; padding: 24px 28px; background: linear-gradient(135deg, #f8fafc 0%, #eef4fb 100%);">
  <p style="margin: 0; font-size: 13px; letter-spacing: 1.5px; color: #1b365d; font-weight: 700; text-transform: uppercase;">
    Universidad Politécnica Salesiana — Carrera de Computación
  </p>
  <h1 style="margin: 8px 0 6px 0; color: #0f2744; font-size: 25px;">
    Proyecto Integrador — Sistema Inteligente de Reconocimiento de Productos en Retail
  </h1>
  <h2 style="margin: 0 0 16px 0; color: #2b547e; font-size: 17px; font-weight: 600;">
    Cuaderno 1 · Fase 1: Planteamiento y Adquisición de Imágenes (Entrega 1)
  </h2>
  <table style="width: 100%; border-collapse: collapse; font-size: 14px; background: #ffffff;">
    <tbody>
      <tr>
        <td style="padding: 7px 12px; border: 1px solid #d5dfec; width: 28%;"><strong>Materia</strong></td>
        <td style="padding: 7px 12px; border: 1px solid #d5dfec;">Visión por Computador</td>
      </tr>
      <tr>
        <td style="padding: 7px 12px; border: 1px solid #d5dfec;"><strong>Periodo Académico</strong></td>
        <td style="padding: 7px 12px; border: 1px solid #d5dfec;">69 (2026–2027)</td>
      </tr>
      <tr>
        <td style="padding: 7px 12px; border: 1px solid #d5dfec;"><strong>Docente</strong></td>
        <td style="padding: 7px 12px; border: 1px solid #d5dfec;">Ing. Remigio Hurtado</td>
      </tr>
      <tr>
        <td style="padding: 7px 12px; border: 1px solid #d5dfec;"><strong>Integrantes</strong></td>
        <td style="padding: 7px 12px; border: 1px solid #d5dfec;">Patricio Lucero · Bryam Mejía · Fernando Mejía · Erick Salinas</td>
      </tr>
      <tr>
        <td style="padding: 7px 12px; border: 1px solid #d5dfec;"><strong>Productos foco</strong></td>
        <td style="padding: 7px 12px; border: 1px solid #d5dfec;">Chocapic · Aceite Palma de Oro · Galleta Amor</td>
      </tr>
      <tr>
        <td style="padding: 7px 12px; border: 1px solid #d5dfec;"><strong>Dataset público</strong></td>
        <td style="padding: 7px 12px; border: 1px solid #d5dfec;">Grocery Store Dataset (complemento opcional en Fase 4: SKU-110K)</td>
      </tr>
    </tbody>
  </table>
  <p style="margin: 12px 0 0 0; font-size: 12.5px; color: #475569;">
    <em>Nota: Las tablas completas de inventario por imagen, auditoría de limpieza y matrices detalladas se documentan en <a href="README.md"><code>notebooks/README.md</code></a>.</em>
  </p>
</div>
"""))

    # ------------------------------------------------------------------
    # CONFIGURACION DEL ENTORNO
    # ------------------------------------------------------------------
    cells.append(md_cell("""
## Configuración del entorno e imágenes de referencia

Se cargan las librerías base (`OpenCV`, `NumPy`, `Pandas`, `Matplotlib`), se ubica la raíz del proyecto y se fijan las **3 imágenes representativas** (`aceite_oro_despensa_01.jpg`, `chocapic_estante_04.jpg`, `galleta_amor_estante_06.jpg`) usadas en todas las pruebas de representación y color.
"""))

    cells.append(code_cell("""
from pathlib import Path
import cv2
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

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

IMAGENES_REF = {
    "aceite_oro": {
        "nombre": "Aceite Palma de Oro",
        "ruta": ROOT / "data/propio/imagenes/aceite_oro/aceite_oro_despensa_01.jpg",
    },
    "chocapic": {
        "nombre": "Chocapic",
        "ruta": ROOT / "data/propio/imagenes/chocapic/chocapic_estante_04.jpg",
    },
    "galleta_amor": {
        "nombre": "Galleta Amor",
        "ruta": ROOT / "data/propio/imagenes/galleta_amor/galleta_amor_estante_06.jpg",
    },
}

for clave, info in IMAGENES_REF.items():
    assert info["ruta"].is_file(), f"No existe: {info['ruta']}"
    assert cv2.imread(str(info["ruta"])) is not None, f"OpenCV no pudo leer: {info['ruta']}"

print(f"Raiz: {ROOT} | 3 imagenes representativas verificadas.")
"""))

    # ------------------------------------------------------------------
    # SECCION 1.1
    # ------------------------------------------------------------------
    cells.append(md_cell("""
---
## 1.1 Planteamiento del problema, requisitos, restricciones y métricas

* **Escenario y alcance:** Supermercado / retail, acotado por indicación docente a **3 productos foco**: **Chocapic** (cajas marrón/rojo), **Aceite Palma de Oro** (botella transparente dorada y etiqueta amarilla/verde) y **Galleta Amor** (empaques plásticos rojo/fucsia/verde/azul).
* **Problema (causas y consecuencias):** La auditoría visual manual de góndolas frente a marcas vecinas similares y capturas en condiciones no controladas (sombras, reflejos, oclusión parcial) genera quiebres de stock no detectados, errores de conteo y desfase entre inventario, precio y exhibición.
* **Actores involucrados:** Reponedor de góndola, administrador de inventario, operador/cajero y sistema backend (Fase 5).
* **Requisitos priorizados:**
  * *Funcionales (Alta):* carga/auditoría del dataset propio y público; preprocesamiento de orientación y contraste; segmentación de envases; reconocimiento en imagen y video `.mov`. *Funcionales (Media):* OCR de apoyo y consulta backend.
  * *No funcionales (Alta):* trazabilidad/reproducibilidad y privacidad (sin rostros ni datos personales). *No funcionales (Media):* latencia controlada (`ms/img` y `FPS`).
* **Restricciones y métricas de éxito:** Iluminación heterogénea (`luma < 40/255`), reflejos en plásticos/botellas, oclusión y resoluciones dispares (`184×275` a `4032×3024 px`). Metas: `0` duplicados SHA-256, `100 %` lectura válida, **Dice ≥ 0.70** e **IoU** en segmentación, y **F1 / mAP / FPS** en reconocimiento. *(Matriz completa de actores y requisitos RF/RNF en [notebooks/README.md](README.md).)*

> **Conclusión (1.1):** Se delimitó el problema de auditoría visual en retail a 3 productos foco con requisitos priorizados, restricciones reales de captura y métricas verificables (`0` duplicados, `Dice ≥ 0.70`, `mAP` y `FPS`), estableciendo criterios medibles para las fases siguientes.
"""))

    # ------------------------------------------------------------------
    # SECCION 1.2 DATASET PUBLICO
    # ------------------------------------------------------------------
    cells.append(md_cell("""
---
## 1.2 Selección y análisis del dataset público

* **Grocery Store Dataset (Seleccionado):** Dominio directo de supermercado con `5.421` imágenes (`81` clases finas y `43` gruesas) ya organizadas en `train`, `val` y `test` y disponibles localmente.
* **SKU-110K (Complemento opcional Fase 4):** Útil para detección genérica en estantes densos, pero sin distinción entre nuestras 3 marcas.
* **CIFAR-10 / CIFAR-100 (Descartado):** Resolución `32×32 px` insuficiente para etiquetas y dominio ajeno al retail. *(Comparativa ampliada en [notebooks/README.md](README.md).)*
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
], ignore_index=True).merge(
    classes_df[["Class ID (int)", "Class Name (str)", "Coarse Class Name (str)"]],
    left_on="fine_id",
    right_on="Class ID (int)",
    how="left",
)

resumen_pub = (
    pub_df.groupby("particion", sort=False)
    .agg(imagenes=("ruta_rel", "count"), clases_finas=("fine_id", "nunique"), clases_gruesas=("coarse_id", "nunique"))
    .reset_index()
)
resumen_pub["porcentaje_%"] = (resumen_pub["imagenes"] / len(pub_df) * 100).round(2)

print(
    f"Grocery Store Dataset: {len(pub_df)} imagenes | "
    f"{classes_df['Class ID (int)'].nunique()} clases finas | "
    f"{classes_df['Coarse Class ID (int)'].nunique()} clases gruesas"
)
for _, r in resumen_pub.iterrows():
    print(f"  - {r['particion']}: {r['imagenes']} imgs ({r['porcentaje_%']}%) | {r['clases_finas']} finas / {r['clases_gruesas']} gruesas")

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

muestras = (
    pub_df[pub_df["particion"] == "train"]
    .drop_duplicates(subset=["Coarse Class Name (str)"])
    .iloc[[0, 6, 12, 18, 24, 30]]
)

fig, axes = plt.subplots(2, 3, figsize=(12, 6.6))
for ax, (_, row) in zip(axes.flat, muestras.iterrows()):
    bgr = cv2.imread(str(PUB_DIR / row["ruta_rel"]))
    assert bgr is not None, f"No se pudo leer {row['ruta_rel']}"
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    h, w = rgb.shape[:2]
    ax.imshow(rgb)
    ax.set_title(f"{row['Coarse Class Name (str)']} / {row['Class Name (str)']}\\n{w}x{h} px", fontsize=9)
    ax.axis("off")
fig.suptitle("Ejemplos reales del dataset público: Grocery Store Dataset", fontsize=13, fontweight="bold")
plt.tight_layout()
plt.show()
"""))

    cells.append(md_cell("""
> **Conclusión (1.2):** Se validó la carga completa de **Grocery Store Dataset** (`5.421` imágenes: `48.70 %` train, `5.46 %` val, `45.84 %` test en `81` clases finas y `43` grupos), confirmando un conjunto público de supermercado legible y estructurado para complementar el dataset propio en preprocesamiento, descriptores y entrenamiento.
"""))

    # ------------------------------------------------------------------
    # SECCION 1.3 DATASET PROPIO Y LIMPIEZA
    # ------------------------------------------------------------------
    cells.append(md_cell("""
---
## 1.3 Dataset propio: inventario, condiciones de captura, videos y auditoría de limpieza

* **Composición curada:** `48` imágenes únicas (`aceite_oro`, `chocapic`, `galleta_amor`) integrando capturas propias en supermercado/despensa y referencias web, más `2` videos `.mov` de estante.
* **Condiciones registradas:** Se auditan origen, sesión, dispositivo, luminancia media (`0–255`) y nitidez mediante varianza del Laplaciano (`inventario_propio.csv`).
* **Limpieza aplicada:** Se eliminaron duplicados exactos (SHA-256), ráfagas redundantes (`dHash`), una escena sin Chocapic, clases/datasets fuera del alcance actual y se corrigió la orientación EXIF, reubicando además el video de *Galleta Amor*. *(Tablas completas de inventario y limpieza en [notebooks/README.md](README.md).)*
"""))

    cells.append(code_cell("""
inv_df = pd.read_csv(ROOT / "metadata" / "inventario_propio.csv")
vid_df = pd.read_csv(ROOT / "metadata" / "inventario_videos.csv")

n_baja_40 = int((inv_df["luma_media"] < 40).sum())
n_baja_60 = int((inv_df["luma_media"] < 60).sum())
print(
    f"Dataset propio: {len(inv_df)} imagenes limpias ({inv_df['sha256'].nunique()} SHA-256 unicos) | "
    f"{len(vid_df)} videos .mov | Tomas baja luz: {n_baja_40} (luma<40), {n_baja_60} (luma<60)"
)
for cls, grp in inv_df.groupby("clase"):
    n_prop = int((grp["origen"] != "web").sum())
    n_web = int((grp["origen"] == "web").sum())
    luma_prop = grp.loc[grp["origen"] != "web", "luma_media"].mean()
    luma_web = grp.loc[grp["origen"] == "web", "luma_media"].mean()
    print(f"  - {cls}: {len(grp)} imgs ({n_prop} propias [luma={luma_prop:.1f}], {n_web} web [luma={luma_web:.1f}]) | Laplaciano med={grp['var_laplaciano'].median():.1f}")
for _, vr in vid_df.iterrows():
    print(f"  - Video {vr['archivo']}: {vr['ancho_px']}x{vr['alto_px']} px, {vr['fps']} fps, {vr['frames']} frames ({vr['duracion_s']} s)")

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

fig, axes = plt.subplots(len(vid_df), 3, figsize=(12, 6.8))
for r_idx, (_, vrow) in enumerate(vid_df.iterrows()):
    vpath = ROOT / vrow["ruta_relativa"]
    cap = cv2.VideoCapture(str(vpath))
    assert cap.isOpened(), f"No se pudo abrir {vpath}"
    total_f = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    for c_idx, f_idx in enumerate([0, total_f // 2, max(0, total_f - 2)]):
        cap.set(cv2.CAP_PROP_POS_FRAMES, f_idx)
        ok, frame = cap.read()
        assert ok, f"Fallo al leer frame {f_idx} de {vpath}"
        axes[r_idx, c_idx].imshow(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        axes[r_idx, c_idx].set_title(f"{vrow['clase']} · frame {f_idx}/{total_f}", fontsize=9)
        axes[r_idx, c_idx].axis("off")
    cap.release()
fig.suptitle("Muestras de fotogramas extraídos de los videos propios (.mov)", fontsize=13, fontweight="bold")
plt.tight_layout()
plt.show()
"""))

    cells.append(md_cell("""
> **Conclusión (1.3):** El dataset propio quedó curado, balanceado y trazable (`48` imágenes únicas sin duplicados y `2` videos `.mov` operativos a `1080×1920`, `30 fps`). La inspección revela tomas reales subexpuestas (`luma < 40/255`) y brechas de iluminación entre fotos de estante/despensa (`luma ~100–108`) e imágenes web (`luma ~167–200`), lo que justifica aplicar mejora de contraste adaptativa en Fase 2 y completar capturas pendientes (`aceite_oro` en estante/video y tomas individuales de `chocapic` y `galleta_amor`) antes de anotar.
"""))

    # ------------------------------------------------------------------
    # SECCION 1.4.1 ANALISIS DE RESOLUCION
    # ------------------------------------------------------------------
    cells.append(md_cell("""
---
## 1.4 Representación de la imagen y espacios de color

### 1.4.1 Análisis de resolución espacial

Se visualizan las **3 imágenes representativas** con sus dimensiones (`W × H`, megapíxeles, relación de aspecto y KB) y la distribución de resoluciones de las `48` imágenes por producto. *(El listado completo de las 48 resoluciones está en [notebooks/README.md](README.md).)*
"""))

    cells.append(code_cell("""
fig, axes = plt.subplots(1, 3, figsize=(15, 4.8))
for ax, (_, info) in zip(axes, IMAGENES_REF.items()):
    ruta = info["ruta"]
    rgb = cv2.cvtColor(cv2.imread(str(ruta)), cv2.COLOR_BGR2RGB)
    h, w, _ = rgb.shape
    mpix = (w * h) / 1_000_000
    aspecto = w / h
    tam_kb = ruta.stat().st_size / 1024
    ax.imshow(rgb)
    ax.set_title(f"{info['nombre']}\\n{w} × {h} px ({mpix:.2f} MP) | Rel. {aspecto:.2f}:1", fontsize=10, fontweight="bold")
    ax.set_xlabel(f"{ruta.name} · {tam_kb:.1f} KB", fontsize=8.5)
    ax.set_xticks([])
    ax.set_yticks([])
fig.suptitle("Imágenes representativas seleccionadas — Análisis de resolución", fontsize=13, fontweight="bold")
plt.tight_layout()
plt.show()

inv_res = inv_df.copy()
inv_res["megapixeles"] = (inv_res["ancho_px"] * inv_res["alto_px"]) / 1_000_000

print("Resumen de resoluciones espaciales (48 imagenes por producto):")
for cls_key, grp in inv_res.groupby("clase"):
    print(
        f"  - {cls_key} (n={len(grp)}): ancho [{grp['ancho_px'].min()}–{grp['ancho_px'].max()}] px | "
        f"alto [{grp['alto_px'].min()}–{grp['alto_px'].max()}] px | mediana={grp['megapixeles'].median():.2f} MP"
    )

fig, ax = plt.subplots(figsize=(9, 4.3))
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

    cells.append(md_cell("""
> **Conclusión (1.4.1):** El dataset combina capturas móviles de `12.19 MP` (`4032×3024` / `3024×4032 px`), fotos individuales (`1200×1600 px`) e imágenes web de baja resolución (`184×275` a `500×500 px`), con orientaciones vertical, horizontal y cuadrada. En la Fase 2 será obligatorio estandarizar la resolución preservando la relación de aspecto (*letterbox/padding*) para no deformar los envases.
"""))

    # ------------------------------------------------------------------
    # SECCION 1.4.2 PROFUNDIDAD DE COLOR, CANALES E HISTOGRAMAS
    # ------------------------------------------------------------------
    cells.append(md_cell("""
### 1.4.2 Profundidad de color, separación de canales e histogramas

Sobre **las mismas tres imágenes representativas**, se verifica la profundidad de color (`uint8`, `24 bpp`), se separan los canales `R`, `G` y `B`, y se grafican sus histogramas normalizados (`0–255`).
"""))

    cells.append(code_cell("""
print("Profundidad de color y estadisticas RGB por producto:")
for clave, info in IMAGENES_REF.items():
    bgr = cv2.imread(str(info["ruta"]), cv2.IMREAD_UNCHANGED)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    h, w, ch = rgb.shape
    bits_canal = rgb.dtype.itemsize * 8
    bits_pixel = bits_canal * ch
    r_ch, g_ch, b_ch = cv2.split(rgb)

    print(
        f"  - {info['nombre']}: shape=({h},{w},{ch}), dtype={rgb.dtype}, {bits_pixel} bpp ({bits_canal} bits/canal) | "
        f"medias R={r_ch.mean():.1f}, G={g_ch.mean():.1f}, B={b_ch.mean():.1f} | rango=[{rgb.min()}, {rgb.max()}]"
    )

    fig, axes = plt.subplots(1, 5, figsize=(18, 3.5))
    axes[0].imshow(rgb)
    axes[0].set_title(f"{info['nombre']}\\nOriginal RGB ({bits_pixel} bpp)")
    axes[0].axis("off")

    zeros = np.zeros_like(r_ch)
    for ax, vis, titulo in zip(
        axes[1:4],
        [np.stack([r_ch, zeros, zeros], axis=-1), np.stack([zeros, g_ch, zeros], axis=-1), np.stack([zeros, zeros, b_ch], axis=-1)],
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
"""))

    cells.append(md_cell("""
> **Conclusión (1.4.2):** Todas las imágenes trabajan a `24 bpp` (`uint8`, `8 bits/canal`) y aprovechan el rango completo `[0, 255]`. Los histogramas confirman firmas cromáticas claras: *Aceite Palma de Oro* destaca en `R` y `G` sobre `B` (`μR=124.9`, `μG=108.7`, `μB=62.1`, tono amarillo/dorado), mientras *Chocapic* (`μR=134.3`) y *Galleta Amor* (`μR=136.9`) concentran mayor peso en rojo; sin embargo, cambios de luz y sombras en góndola desplazan simultáneamente los tres canales RGB.
"""))

    # ------------------------------------------------------------------
    # SECCION 1.4.3 COMPARATIVA GRISES VS RGB VS HSV
    # ------------------------------------------------------------------
    cells.append(md_cell("""
### 1.4.3 Comparación de espacios de color: Escala de Grises vs. RGB vs. HSV

Se comparan **Escala de Grises**, **RGB** y **HSV** (`H`: matiz `0–179`, `S`: saturación `0–255`, `V`: brillo `0–255`) sobre **las mismas tres imágenes representativas** para determinar qué representación separa mejor los productos en góndola.
"""))

    cells.append(code_cell("""
fig, axes = plt.subplots(3, 5, figsize=(18, 9.8))
titulos_col = ["Original RGB", "Escala de Grises", "HSV — Matiz (H)", "HSV — Saturación (S)", "HSV — Valor/Brillo (V)"]

print("Comparativa cuantitativa Escala de Grises vs. HSV:")
for r_idx, (clave, info) in enumerate(IMAGENES_REF.items()):
    bgr = cv2.imread(str(info["ruta"]))
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    h_ch, s_ch, v_ch = cv2.split(hsv)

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

    mask_sat = s_ch > 80
    pct_sat = float(mask_sat.mean() * 100.0)
    h_sat = h_ch[mask_sat] if mask_sat.any() else np.array([])
    pct_amarillo = float(((h_sat >= 15) & (h_sat <= 38)).mean() * 100.0) if h_sat.size else 0.0
    pct_rojo_fucsia = float(((h_sat <= 14) | (h_sat >= 155)).mean() * 100.0) if h_sat.size else 0.0

    print(
        f"  - {info['nombre']}: Gris_media={gray.mean():.1f} | S>80={pct_sat:.1f}% | "
        f"Amarillo(H 15-38)={pct_amarillo:.1f}% | Rojo/Fucsia={pct_rojo_fucsia:.1f}%"
    )

fig.suptitle("Comparación visual de espacios de color: RGB vs. Escala de Grises vs. HSV", fontsize=13, fontweight="bold")
plt.tight_layout()
plt.show()

fig, axes = plt.subplots(1, 3, figsize=(16, 3.8))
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
"""))

    cells.append(md_cell("""
> **Conclusión (1.4.3):** **HSV es el espacio de color más adecuado** para separar nuestros productos en supermercado. En Escala de Grises las medias se solapan (`107.8–114.1`) perdiendo el color, y en RGB la iluminación altera los tres canales a la vez. HSV desacopla el brillo en `V` (permitiendo aplicar CLAHE sin alterar el tono), filtra fondos neutros mediante `S` y separa el matiz `H` en píxeles saturados (`S > 80`): *Aceite Palma de Oro* concentra `91.5 %` en amarillo (`H ∈ [15, 38]`), mientras *Chocapic* (`86.5 %`) y *Galleta Amor* (`67.4 %`) predominan en rojo/fucsia. Escala de Grises se reserva como apoyo para bordes (`Canny`) y textura.
"""))

    # ------------------------------------------------------------------
    # SECCION 1.5 CIERRE FASE 1
    # ------------------------------------------------------------------
    cells.append(md_cell("""
---
## 1.5 Síntesis de la Fase 1 y transición a la Fase 2

* **Base de datos consolidada:** Dataset público **Grocery Store Dataset** (`5.421` imágenes) integrado con el dataset propio limpio (`48` imágenes únicas, `0` duplicados SHA-256, `2` videos `.mov`).
* **Estrategia técnica definida:** Estandarización espacial con preservación de aspecto (*letterbox/padding*), mejora de contraste adaptativa (**CLAHE** sobre el canal `V` de HSV) para tomas subexpuestas y representación **HSV + Grises** para segmentación clásica.
* **Próximos pasos (Fase 2):** Completar capturas brecha (`aceite_oro` en estante/video y fotos individuales de `chocapic` y `galleta_amor`), anotar máscaras, generar el split `70/15/15` agrupado por sesión, evaluar filtros/augmentation y medir segmentación clásica con **Dice** e **IoU**.
* **Documentación ampliada:** Las tablas completas por producto, auditoría de limpieza y especificaciones detalladas se encuentran en [notebooks/README.md](README.md).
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

        # Blockquote (conclusiones por apartado)
        if stripped.startswith(">"):
            bq_lines = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                bq_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            out.append(f"<blockquote><p>{inline_md(' '.join(bq_lines))}</p></blockquote>")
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
            if (
                not nxt
                or nxt.startswith("#")
                or nxt.startswith("|")
                or nxt.startswith("<div")
                or nxt.startswith(">")
                or nxt == "---"
                or re.match(r"^[-*]\s+", nxt)
                or re.match(r"^\d+\.\s+", nxt)
            ):
                break
            para.append(nxt)
            i += 1
        out.append(f"<p>{inline_md(' '.join(para))}</p>")

    return "\n".join(out)


def export_html(
    nb: dict,
    out_path: Path,
    title: str = "Cuaderno 1 — Fase 1: Planteamiento y Adquisición de Imágenes",
) -> None:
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
  <title>{html.escape(title)}</title>
  <style>
    body {{ font-family: "Segoe UI", Arial, sans-serif; color: #1e293b; background: #f1f5f9; margin: 0; padding: 28px 16px; line-height: 1.55; }}
    .container {{ max-width: 1120px; margin: 0 auto; background: #ffffff; padding: 34px 40px; border-radius: 12px; box-shadow: 0 4px 20px rgba(15, 39, 68, 0.08); }}
    h1, h2, h3 {{ color: #0f2744; margin-top: 22px; }}
    hr {{ border: none; border-top: 1px solid #cbd5e1; margin: 26px 0; }}
    code {{ background: #f1f5f9; padding: 2px 5px; border-radius: 4px; font-family: Consolas, monospace; font-size: 0.9em; }}
    blockquote {{ background: #eff6ff; border-left: 4px solid #1b365d; margin: 12px 0; padding: 10px 14px; border-radius: 0 6px 6px 0; color: #0f2744; }}
    blockquote p {{ margin: 0; }}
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
