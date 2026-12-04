"""Genera, ejecuta (kernel .venv) y exporta a HTML el Cuaderno 2 (Fase 2).

Uso:
    .\\.venv\\Scripts\\python.exe "Proyecto Integrador P1/scripts/generar_cuaderno2.py"
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from generar_cuaderno1 import (
    build_notebook,
    code_cell,
    execute_notebook,
    export_html,
    md_cell,
)


ROOT = Path(__file__).resolve().parents[1]
NB_PATH = ROOT / "notebooks" / "02_fase2_preprocesamiento_segmentacion.ipynb"
HTML_PATH = ROOT / "entrega1" / "02_fase2_preprocesamiento_segmentacion.html"


def build_cells() -> list[dict]:
    cells: list[dict] = []

    # ------------------------------------------------------------------
    # CARATULA (mismo estilo exacto del Cuaderno 1)
    # ------------------------------------------------------------------
    cells.append(md_cell("""
<div style="border-left: 5px solid #1b365d; border-radius: 8px; padding: 22px 26px; background: #f8fafc; border-top: 1px solid #e2e8f0; border-right: 1px solid #e2e8f0; border-bottom: 1px solid #e2e8f0;">
  <p style="margin: 0; font-size: 12px; letter-spacing: 1.4px; color: #1b365d; font-weight: 700; text-transform: uppercase;">
    Universidad Politécnica Salesiana · Carrera de Computación
  </p>
  <h1 style="margin: 8px 0 4px 0; color: #0f2744; font-size: 23px; line-height: 1.25;">
    Proyecto Integrador — Sistema Inteligente de Reconocimiento de Productos en Retail
  </h1>
  <p style="margin: 0 0 14px 0; color: #2b547e; font-size: 15.5px; font-weight: 600;">
    Cuaderno 2 · Fase 2: Preprocesamiento y Segmentación Clásica (Entrega 1)
  </p>
  <hr style="border: none; border-top: 1px solid #cbd5e1; margin: 12px 0 14px 0;">
  <p style="margin: 4px 0; font-size: 13.5px; color: #1e293b;"><strong>Materia:</strong> Visión por Computador &nbsp;|&nbsp; <strong>Periodo Académico:</strong> 69 (2026–2027)</p>
  <p style="margin: 4px 0; font-size: 13.5px; color: #1e293b;"><strong>Docente:</strong> Ing. Remigio Hurtado</p>
  <p style="margin: 4px 0; font-size: 13.5px; color: #1e293b;"><strong>Integrantes:</strong> Patricio Lucero · Bryam Mejía · Fernando Mejía · Erick Salinas</p>
  <p style="margin: 4px 0; font-size: 13.5px; color: #1e293b;"><strong>Productos foco:</strong> Chocapic · Aceite Palma de Oro · Galleta Amor</p>
  <p style="margin: 4px 0; font-size: 13.5px; color: #1e293b;"><strong>Enfoque técnico:</strong> Visión clásica reproducible con OpenCV (sin aprendizaje profundo)</p>
  <p style="margin: 12px 0 0 0; font-size: 12px; color: #64748b;">
    <em>Nota: Las tablas extensas de anotaciones, comparativas numéricas de ecualización/filtros, matrices del split y métricas Dice/IoU por imagen se documentan en <a href="README.md"><code>notebooks/README.md</code></a>.</em>
  </p>
</div>
"""))

    # ------------------------------------------------------------------
    # CONFIGURACION DEL ENTORNO
    # ------------------------------------------------------------------
    cells.append(md_cell("""
## Configuración del entorno e imágenes representativas del Cuaderno 1

Se cargan las librerías base (`OpenCV`, `NumPy`, `Pandas`, `Matplotlib`), se leen los metadatos limpios (`inventario_propio.csv`, `split_fase2.csv`, `anotaciones_fase2.csv`) y se fijan **las mismas tres imágenes representativas del Cuaderno 1** para comparar cada transformación paso a paso.
"""))

    cells.append(code_cell("""
import time
from pathlib import Path
import cv2
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

cwd = Path.cwd().resolve()
if (cwd / "metadata" / "inventario_propio.csv").exists():
    ROOT = cwd
elif (cwd.parent / "metadata" / "inventario_propio.csv").exists():
    ROOT = cwd.parent
elif (cwd / "Proyecto Integrador P1" / "metadata" / "inventario_propio.csv").exists():
    ROOT = cwd / "Proyecto Integrador P1"
else:
    raise FileNotFoundError("No se encontro la raiz de 'Proyecto Integrador P1'.")

RESULTS_DIR = ROOT / "resultados"
RECORTES_DIR = RESULTS_DIR / "recortes"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
RECORTES_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams["figure.dpi"] = 110
plt.rcParams["axes.titlesize"] = 10.5
plt.rcParams["axes.labelsize"] = 9

inv_df = pd.read_csv(ROOT / "metadata" / "inventario_propio.csv")
split_df = pd.read_csv(ROOT / "metadata" / "split_fase2.csv")
anot_df = pd.read_csv(ROOT / "metadata" / "anotaciones_fase2.csv")

IMAGENES_REF = {
    "aceite_oro": {
        "id": "aceite_oro_despensa_01",
        "nombre": "Aceite Palma de Oro",
        "ruta": ROOT / "data/propio/imagenes/aceite_oro/aceite_oro_despensa_01.jpg",
    },
    "chocapic": {
        "id": "chocapic_estante_04",
        "nombre": "Chocapic",
        "ruta": ROOT / "data/propio/imagenes/chocapic/chocapic_estante_04.jpg",
    },
    "galleta_amor": {
        "id": "galleta_amor_estante_06",
        "nombre": "Galleta Amor",
        "ruta": ROOT / "data/propio/imagenes/galleta_amor/galleta_amor_estante_06.jpg",
    },
}

for clave, info in IMAGENES_REF.items():
    assert info["ruta"].is_file(), f"No existe {info['ruta']}"

print(f"Raiz: {ROOT} | Inventario: {len(inv_df)} imgs | Split: {len(split_df)} filas | Mascaras anotadas: {len(anot_df)}")
"""))

    # ------------------------------------------------------------------
    # SECCION 2.1 ANOTACION Y LIMPIEZA
    # ------------------------------------------------------------------
    cells.append(md_cell("""
---
## 2.1 Anotación y limpieza: verificación de máscaras, cajas y calidad visual

* **Auditoría de nitidez vs. subexposición:** Se revisan las tomas con menor varianza del Laplaciano dentro de las `48` imágenes limpias para confirmar que no hay desenfoque severo descartable, sino baja luz recuperable.
* **Verificación de anotaciones (`ground truth`):** Se comprueba la integridad de las `14` máscaras binarias (`7 val + 7 test`, incluidas las `3` imágenes representativas) y sus cajas delimitadoras derivadas. *(Tabla completa de las 14 anotaciones en [notebooks/README.md](README.md).)*
"""))

    cells.append(code_cell("""
bajas_lap = inv_df.sort_values("var_laplaciano").head(3)
print("Top 3 menor varianza del Laplaciano:")
for _, r in bajas_lap.iterrows():
    print(f"  - {r['id']} ({r['clase']}): luma={r['luma_media']:.1f} | Lap={r['var_laplaciano']:.2f}")

fig, axes = plt.subplots(1, 3, figsize=(15, 4.4))
for ax, (_, row) in zip(axes, bajas_lap.iterrows()):
    rgb = cv2.cvtColor(cv2.imread(str(ROOT / row["ruta_relativa"])), cv2.COLOR_BGR2RGB)
    ax.imshow(rgb)
    ax.set_title(f"{row['id']}\\nLuma={row['luma_media']:.1f} | Lap={row['var_laplaciano']:.1f}", fontsize=9.5)
    ax.axis("off")
fig.suptitle("Inspección de tomas con menor Laplaciano: subexposición recuperable (no desenfoque severo)", fontsize=12, fontweight="bold")
plt.tight_layout()
plt.show()

fig, axes = plt.subplots(1, 3, figsize=(15, 4.6))
for ax, (_, info) in zip(axes, IMAGENES_REF.items()):
    arow = anot_df[anot_df["id"] == info["id"]].iloc[0]
    rgb = cv2.cvtColor(cv2.imread(str(ROOT / arow["ruta_imagen"])), cv2.COLOR_BGR2RGB)
    mask = cv2.imread(str(ROOT / arow["ruta_mascara"]), cv2.IMREAD_GRAYSCALE)
    assert mask is not None and mask.shape[:2] == rgb.shape[:2]

    overlay = rgb.copy()
    fg = mask > 0
    overlay[fg] = (overlay[fg].astype(np.float32) * 0.62 + np.array([0, 215, 90]) * 0.38).astype(np.uint8)
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(overlay, cnts, -1, (255, 225, 0), max(3, rgb.shape[1] // 300))
    x, y, bw, bh = int(arow["bbox_x"]), int(arow["bbox_y"]), int(arow["bbox_w"]), int(arow["bbox_h"])
    cv2.rectangle(overlay, (x, y), (x + bw, y + bh), (255, 50, 50), max(3, rgb.shape[1] // 300))

    ax.imshow(overlay)
    ax.set_title(f"{info['nombre']} ({arow['id']})\\nÁrea máscara: {arow['area_mascara_pct']}% | BBox: {bw}×{bh} px", fontsize=9.5)
    ax.axis("off")
fig.suptitle("Verificación de máscaras binarias (verde) y cajas delimitadoras (rojo) en imágenes de referencia", fontsize=12, fontweight="bold")
plt.tight_layout()
plt.show()

for part, grp in anot_df.groupby("particion"):
    print(f"Mascaras [{part}]: n={len(grp)} | area=[{grp['area_mascara_pct'].min():.2f}%–{grp['area_mascara_pct'].max():.2f}%]")

fig, axes = plt.subplots(2, 7, figsize=(18, 5.6))
for ax, (_, r) in zip(axes.flat, anot_df.iterrows()):
    rgb = cv2.cvtColor(cv2.imread(str(ROOT / r["ruta_imagen"])), cv2.COLOR_BGR2RGB)
    mask = cv2.imread(str(ROOT / r["ruta_mascara"]), cv2.IMREAD_GRAYSCALE)
    ov = rgb.copy()
    fg = mask > 0
    ov[fg] = (ov[fg].astype(np.float32) * 0.60 + np.array([0, 215, 90]) * 0.40).astype(np.uint8)
    ax.imshow(ov)
    ax.set_title(f"[{r['particion']}] {r['id'][:16]}", fontsize=7.5)
    ax.axis("off")
fig.suptitle("Conjunto completo de 14 anotaciones verificadas (validación y prueba)", fontsize=12, fontweight="bold")
plt.tight_layout()
plt.show()
"""))

    cells.append(md_cell("""
> **Conclusión (2.1):** Se verificaron las `14` máscaras binarias (`7 val + 7 test`) y sus cajas delimitadoras sin archivos corruptos. Las dos tomas con menor varianza del Laplaciano (`chocapic_estante_10`: `luma=26.5, Lap=21.9`; `galleta_amor_estante_08`: `luma=38.6, Lap=22.9`) corresponden a **subexposición recuperable** y no a desenfoque severo, por lo que se conservan para mejorar su contraste con CLAHE en `2.2`.
"""))

    # ------------------------------------------------------------------
    # SECCION 2.2 PREPROCESAMIENTO
    # ------------------------------------------------------------------
    cells.append(md_cell("""
---
## 2.2 Preprocesamiento: normalización, ecualización de histograma y reducción de ruido

* **Estandarización y normalización:** `redimensionar_letterbox(384×384)` con *padding* reflectante para conservar la geometría del envase, más normalización `[0, 1]`.
* **Comparativa de ecualización:** **Ecualización Global (`YCrCb`)** vs. **CLAHE en el canal `V` (HSV, `clip=2.0`, rejilla `8×8`)** sobre las 3 imágenes representativas y la toma subexpuesta `chocapic_estante_10.jpg`.
* **Comparativa de filtros y pipeline final:** **Media (`3×3`)**, **Mediana (`3×3`)** y **Gaussiano (`3×3, σ=0.8`)** medidos con **PSNR**, **SSIM**, retención de bordes y latencia sobre las `48` imágenes. *(Tablas numéricas completas en [notebooks/README.md](README.md).)*
"""))

    cells.append(code_cell("""
TARGET_SIZE = 384

def redimensionar_letterbox(bgr: np.ndarray, size: int = TARGET_SIZE):
    h, w = bgr.shape[:2]
    scale = min(size / w, size / h)
    nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    interp = cv2.INTER_AREA if scale < 1.0 else cv2.INTER_CUBIC
    resized = cv2.resize(bgr, (nw, nh), interpolation=interp)
    top = (size - nh) // 2
    bottom = size - nh - top
    left = (size - nw) // 2
    right = size - nw - left
    padded = cv2.copyMakeBorder(resized, top, bottom, left, right, cv2.BORDER_REFLECT_101)
    meta = {"orig_h": h, "orig_w": w, "nw": nw, "nh": nh, "top": top, "left": left, "size": size}
    return padded, meta

def invertir_letterbox(mask_sq: np.ndarray, meta: dict) -> np.ndarray:
    t, l, nh, nw = meta["top"], meta["left"], meta["nh"], meta["nw"]
    crop = mask_sq[t : t + nh, l : l + nw]
    return cv2.resize(crop, (meta["orig_w"], meta["orig_h"]), interpolation=cv2.INTER_NEAREST)

def aplicar_eq_global(bgr: np.ndarray) -> np.ndarray:
    ycrcb = cv2.cvtColor(bgr, cv2.COLOR_BGR2YCrCb)
    ycrcb[:, :, 0] = cv2.equalizeHist(ycrcb[:, :, 0])
    return cv2.cvtColor(ycrcb, cv2.COLOR_YCrCb2BGR)

def aplicar_clahe_hsv(bgr: np.ndarray, clip: float = 2.0, grid: tuple[int, int] = (8, 8)) -> np.ndarray:
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    clahe = cv2.createCLAHE(clipLimit=clip, tileGridSize=grid)
    hsv[:, :, 2] = clahe.apply(hsv[:, :, 2])
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)

def entropia_shannon(gray: np.ndarray) -> float:
    hist = cv2.calcHist([gray], [0], None, [256], [0, 256]).ravel()
    p = hist / hist.sum()
    p = p[p > 0]
    return float(-np.sum(p * np.log2(p)))

casos_contraste = list(IMAGENES_REF.items()) + [
    ("subexpuesta", {
        "id": "chocapic_estante_10",
        "nombre": "Chocapic (Subexpuesta)",
        "ruta": ROOT / "data/propio/imagenes/chocapic/chocapic_estante_10.jpg",
    })
]

fig, axes = plt.subplots(len(casos_contraste), 4, figsize=(15.5, 12.5))
cols_c = ["Original (384×384)", "Ecualización Global (YCrCb)", "CLAHE en V (HSV, clip=2.0)", "Histograma de Luminancia (V)"]

print("Comparativa entropia (bits) y % saturado (>245) — Original | Eq. Global | CLAHE:")
for r_idx, (_, info) in enumerate(casos_contraste):
    bgr, _ = redimensionar_letterbox(cv2.imread(str(info["ruta"])), TARGET_SIZE)
    eq_glob = aplicar_eq_global(bgr)
    clahe_img = aplicar_clahe_hsv(bgr)

    for c_idx, im_show in enumerate([bgr, eq_glob, clahe_img]):
        axes[r_idx, c_idx].imshow(cv2.cvtColor(im_show, cv2.COLOR_BGR2RGB))
        if r_idx == 0:
            axes[r_idx, c_idx].set_title(cols_c[c_idx], fontweight="bold")
        if c_idx == 0:
            axes[r_idx, c_idx].set_ylabel(info["nombre"], fontweight="bold")
        axes[r_idx, c_idx].set_xticks([])
        axes[r_idx, c_idx].set_yticks([])

    ax_h = axes[r_idx, 3]
    res_caso = []
    for label, im_v, col in [("Orig", bgr, "#475569"), ("EqGlob", eq_glob, "#e76f51"), ("CLAHE", clahe_img, "#1d3557")]:
        g = cv2.cvtColor(im_v, cv2.COLOR_BGR2GRAY)
        h_g = cv2.calcHist([g], [0], None, [256], [0, 256]).ravel()
        ax_h.plot(h_g / h_g.sum() * 100, label=label, color=col, linewidth=1.2)
        res_caso.append(f"{label}: H={entropia_shannon(g):.2f}, sat={(g > 245).mean()*100:.2f}%")
    print(f"  - {info['nombre']}: " + " | ".join(res_caso))

    if r_idx == 0:
        ax_h.set_title(cols_c[3], fontweight="bold")
    ax_h.set_xlim(0, 255)
    ax_h.legend(fontsize=7.5)
    ax_h.grid(True, alpha=0.25)

plt.suptitle("Comparativa de ecualización: Original vs. Global vs. CLAHE en canal V", fontsize=13, fontweight="bold")
plt.tight_layout()
plt.show()
"""))

    cells.append(code_cell("""
def ssim_simple(img_a: np.ndarray, img_b: np.ndarray) -> float:
    a, b = img_a.astype(np.float64), img_b.astype(np.float64)
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    mu1, mu2 = cv2.GaussianBlur(a, (11, 11), 1.5), cv2.GaussianBlur(b, (11, 11), 1.5)
    s1_sq = cv2.GaussianBlur(a * a, (11, 11), 1.5) - mu1 * mu1
    s2_sq = cv2.GaussianBlur(b * b, (11, 11), 1.5) - mu2 * mu2
    s12 = cv2.GaussianBlur(a * b, (11, 11), 1.5) - mu1 * mu2
    num = (2 * mu1 * mu2 + c1) * (2 * s12 + c2)
    den = (mu1 * mu1 + mu2 * mu2 + c1) * (s1_sq + s2_sq + c2)
    return float(np.mean(num / np.maximum(den, 1e-12)))

rng = np.random.default_rng(42)
filas_filtros = []

fig, axes = plt.subplots(3, 5, figsize=(17, 9.2))
tit_f = ["CLAHE Base", "Con Ruido (Gauss σ=12)", "Filtro Media 3×3", "Filtro Mediana 3×3", "Filtro Gaussiano 3×3 (σ=0.8)"]

for r_idx, (_, info) in enumerate(IMAGENES_REF.items()):
    bgr, _ = redimensionar_letterbox(cv2.imread(str(info["ruta"])), TARGET_SIZE)
    base = aplicar_clahe_hsv(bgr)
    base_g = cv2.cvtColor(base, cv2.COLOR_BGR2GRAY)

    ruido_gauss = np.clip(base.astype(np.float32) + rng.normal(0, 12.0, base.shape), 0, 255).astype(np.uint8)
    ruido_sp = base.copy()
    ruido_sp[rng.random(base.shape[:2]) < 0.01] = 255
    ruido_sp[rng.random(base.shape[:2]) < 0.01] = 0

    filtros = {
        "Media 3x3": lambda im: cv2.blur(im, (3, 3)),
        "Mediana 3x3": lambda im: cv2.medianBlur(im, 3),
        "Gaussiano 3x3 (s=0.8)": lambda im: cv2.GaussianBlur(im, (3, 3), 0.8),
    }

    vis_imgs = [base, ruido_gauss]
    for fname, ffn in filtros.items():
        t0 = time.perf_counter()
        out_g = ffn(ruido_gauss)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        out_sp = ffn(ruido_sp)
        out_clean = ffn(base)

        psnr_g = cv2.PSNR(base, out_g)
        ssim_g = ssim_simple(base_g, cv2.cvtColor(out_g, cv2.COLOR_BGR2GRAY))
        psnr_sp = cv2.PSNR(base, out_sp)
        lap_ret = cv2.Laplacian(cv2.cvtColor(out_clean, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var() / max(
            1e-6, cv2.Laplacian(base_g, cv2.CV_64F).var()
        ) * 100.0

        filas_filtros.append({
            "Filtro": fname,
            "PSNR_Gauss": float(psnr_g),
            "SSIM_Gauss": ssim_g,
            "PSNR_SP": float(psnr_sp),
            "Ret_Bordes_%": float(lap_ret),
            "Tiempo_ms": dt_ms,
        })
        vis_imgs.append(out_g)

    for c_idx, im_v in enumerate(vis_imgs):
        axes[r_idx, c_idx].imshow(cv2.cvtColor(im_v, cv2.COLOR_BGR2RGB))
        if r_idx == 0:
            axes[r_idx, c_idx].set_title(tit_f[c_idx], fontsize=9.5, fontweight="bold")
        if c_idx == 0:
            axes[r_idx, c_idx].set_ylabel(info["nombre"], fontweight="bold")
        axes[r_idx, c_idx].set_xticks([])
        axes[r_idx, c_idx].set_yticks([])

plt.suptitle("Comparación visual de filtros reductores de ruido (sobre CLAHE 384×384)", fontsize=13, fontweight="bold")
plt.tight_layout()
plt.show()

df_filtros = pd.DataFrame(filas_filtros)
print("Promedio global por filtro:")
for fname, grp in df_filtros.groupby("Filtro"):
    print(
        f"  - {fname}: PSNR_Gauss={grp['PSNR_Gauss'].mean():.2f} dB | SSIM={grp['SSIM_Gauss'].mean():.3f} | "
        f"PSNR_SalPim={grp['PSNR_SP'].mean():.2f} dB | RetBordes={grp['Ret_Bordes_%'].mean():.1f}% | {grp['Tiempo_ms'].mean():.3f} ms"
    )

def preprocesar_imagen(bgr: np.ndarray, size: int = TARGET_SIZE):
    sq, meta = redimensionar_letterbox(bgr, size=size)
    eq = aplicar_clahe_hsv(sq, clip=2.0, grid=(8, 8))
    suave = cv2.GaussianBlur(eq, (3, 3), 0.8)
    norm = suave.astype(np.float32) / 255.0
    return suave, norm, meta

tiempos = []
for _, r in inv_df.iterrows():
    t0 = time.perf_counter()
    suave, norm, _ = preprocesar_imagen(cv2.imread(str(ROOT / r["ruta_relativa"])))
    dt_ms = (time.perf_counter() - t0) * 1000.0
    assert norm.shape == (TARGET_SIZE, TARGET_SIZE, 3) and 0.0 <= float(norm.min()) and float(norm.max()) <= 1.0
    tiempos.append({"id": r["id"], "clase": r["clase"], "tiempo_ms": round(dt_ms, 2)})

df_tiempos = pd.DataFrame(tiempos)
df_tiempos.to_csv(RESULTS_DIR / "fase2_tiempos_preprocesamiento.csv", index=False)
print(f"Pipeline ejecutado en {len(df_tiempos)} imagenes | Mediana: {df_tiempos['tiempo_ms'].median():.2f} ms | Media: {df_tiempos['tiempo_ms'].mean():.2f} ms")
"""))

    cells.append(md_cell("""
> **Conclusión (2.2):** El pipeline óptimo reproducible queda fijado en **Letterbox `384×384` (padding reflectante) → CLAHE en `V` (HSV, `clip=2.0`) → Filtro Gaussiano `3×3` (`σ=0.8`) → Normalización `[0, 1]`**. CLAHE incrementa la entropía en todos los casos (subiendo de `5.81` a `6.67` bits en la toma subexpuesta) con mínima saturación (`≤ 0.50 %` frente a `2.11–4.38 %` de Eq. Global), y el filtro Gaussiano logra el mejor rendimiento frente a ruido de sensor (`PSNR=26.12 dB`, `SSIM=0.882`), dejando Mediana (`PSNR=25.62 dB`) solo para ruido impulsivo.
"""))

    # ------------------------------------------------------------------
    # SECCION 2.4 DIVISION DEL DATASET (ANTES DE AUGMENTATION)
    # ------------------------------------------------------------------
    cells.append(md_cell("""
---
## 2.4 División del dataset (`70 % / 15 % / 15 %`) — previa al Data Augmentation

Se audita la partición determinista `metadata/split_fase2.csv` (`34 train / 7 val / 7 test`) estratificada por producto y separada por sesión (`Coral` vs. `Supermaxi`), ejecutada **antes** del *Data Augmentation* para evitar fuga de datos. *(Tabla completa del split por producto y sesión en [notebooks/README.md](README.md).)*
"""))

    cells.append(code_cell("""
tabla_split = split_df.pivot_table(index="clase", columns="particion", values="id", aggfunc="count", fill_value=0)[["train", "val", "test"]]
tabla_split["total"] = tabla_split.sum(axis=1)

print(f"Split 70/15/15 -> train={tabla_split['train'].sum()} ({tabla_split['train'].sum()/len(split_df)*100:.1f}%), val={tabla_split['val'].sum()} ({tabla_split['val'].sum()/len(split_df)*100:.1f}%), test={tabla_split['test'].sum()} ({tabla_split['test'].sum()/len(split_df)*100:.1f}%)")
for cls, r in tabla_split.iterrows():
    print(f"  - {cls}: train={r['train']}, val={r['val']}, test={r['test']} (total={r['total']})")

fig, axes = plt.subplots(1, 2, figsize=(13, 4.1))
tabla_split[["train", "val", "test"]].plot(kind="bar", stacked=True, ax=axes[0], color=["#1b4965", "#5fa8d3", "#ee9b00"])
axes[0].set_title("Distribución 70 / 15 / 15 estratificada por producto")
axes[0].set_ylabel("Número de imágenes")
axes[0].tick_params(axis="x", rotation=0)

part_sesion = split_df.pivot_table(index="sesion", columns="particion", values="id", aggfunc="count", fill_value=0)[["train", "val", "test"]]
part_sesion.plot(kind="barh", stacked=True, ax=axes[1], color=["#1b4965", "#5fa8d3", "#ee9b00"])
axes[1].set_title("Cobertura de sesiones de captura por partición")
axes[1].set_xlabel("Número de imágenes")
plt.tight_layout()
plt.show()
"""))

    cells.append(md_cell("""
> **Conclusión (2.4):** Se validó el split determinista `70.8 % / 14.6 % / 14.6 %` (`34 train`, `7 val`, `7 test`) equilibrado por producto (`12/3/2` en `aceite_oro`, `11/2/3` en `chocapic`, `11/2/2` en `galleta_amor`) y separando sesiones (`Coral` vs. `Supermaxi`). Dividir antes de aumentar garantiza una evaluación libre de *data leakage*.
"""))

    # ------------------------------------------------------------------
    # SECCION 2.3 DATA AUGMENTATION (SOLO SOBRE TRAIN)
    # ------------------------------------------------------------------
    cells.append(md_cell("""
---
## 2.3 Data Augmentation sobre entrenamiento (`train`)

Se aplican únicamente sobre `train` las **5 transformaciones moderadas** solicitadas en la guía (iluminación, rotación `+11°`, escalado `1.14×`, oclusión parcial `22 %` y desenfoque Gaussiano `5×5`), visualizadas sobre las 3 imágenes representativas. *(Detalle cuantitativo por clase en [notebooks/README.md](README.md).)*
"""))

    cells.append(code_cell("""
def aug_iluminacion(bgr: np.ndarray, gamma: float = 0.72) -> np.ndarray:
    tabla = np.array([((i / 255.0) ** (1.0 / gamma)) * 255 for i in range(256)], dtype=np.uint8)
    return cv2.LUT(bgr, tabla)

def aug_rotacion(bgr: np.ndarray, angulo: float = 11.0) -> np.ndarray:
    h, w = bgr.shape[:2]
    m = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), angulo, 1.0)
    return cv2.warpAffine(bgr, m, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

def aug_escalado(bgr: np.ndarray, factor: float = 1.14) -> np.ndarray:
    h, w = bgr.shape[:2]
    nh, nw = int(round(h * factor)), int(round(w * factor))
    zoom = cv2.resize(bgr, (nw, nh), interpolation=cv2.INTER_LINEAR)
    y0, x0 = max(0, (nh - h) // 2), max(0, (nw - w) // 2)
    return zoom[y0 : y0 + h, x0 : x0 + w]

def aug_oclusion(bgr: np.ndarray, frac: float = 0.22) -> np.ndarray:
    out = bgr.copy()
    h, w = out.shape[:2]
    bw, bh = int(w * frac), int(h * frac)
    x0, y0 = int(w * 0.56), int(h * 0.48)
    out[y0 : y0 + bh, x0 : x0 + bw] = (95, 95, 95)
    return out

def aug_desenfoque(bgr: np.ndarray) -> np.ndarray:
    return cv2.GaussianBlur(bgr, (5, 5), 1.3)

AUG_OPS = [
    ("Preprocesada Base", lambda im: im),
    ("1. Iluminación", aug_iluminacion),
    ("2. Rotación (+11°)", aug_rotacion),
    ("3. Escalado (1.14×)", aug_escalado),
    ("4. Oclusión parcial", aug_oclusion),
    ("5. Desenfoque suave", aug_desenfoque),
]

fig, axes = plt.subplots(3, 6, figsize=(18, 9.0))
for r_idx, (_, info) in enumerate(IMAGENES_REF.items()):
    base, _, _ = preprocesar_imagen(cv2.imread(str(info["ruta"])))
    for c_idx, (nombre_op, fn_op) in enumerate(AUG_OPS):
        out = fn_op(base)
        axes[r_idx, c_idx].imshow(cv2.cvtColor(out, cv2.COLOR_BGR2RGB))
        if r_idx == 0:
            axes[r_idx, c_idx].set_title(nombre_op, fontsize=9.5, fontweight="bold")
        if c_idx == 0:
            axes[r_idx, c_idx].set_ylabel(info["nombre"], fontweight="bold")
        axes[r_idx, c_idx].set_xticks([])
        axes[r_idx, c_idx].set_yticks([])

plt.suptitle("Data Augmentation: 5 transformaciones reproducibles aplicadas sobre las 3 imágenes representativas", fontsize=13, fontweight="bold")
plt.tight_layout()
plt.show()

train_counts = split_df[split_df["particion"] == "train"]["clase"].value_counts().sort_index()
print(f"Expansion train (5x): {int(train_counts.sum())} originales -> {int(train_counts.sum()*6)} totales (val=7 y test=7 intactos)")
for cls, cnt in train_counts.items():
    print(f"  - {cls}: {cnt} orig + {cnt*5} aug = {cnt*6} en train")
"""))

    cells.append(md_cell("""
> **Conclusión (2.3):** Las 5 transformaciones moderadas expanden `6×` el conjunto de entrenamiento (`34 → 204` muestras: `72 aceite_oro`, `66 chocapic`, `66 galleta_amor`), incorporando variabilidad realista de luz, ángulo, escala, oclusión y desenfoque sin contaminar `val` (`7`) ni `test` (`7`).
"""))

    # ------------------------------------------------------------------
    # SECCION 2.5 SEGMENTACION CLASICA
    # ------------------------------------------------------------------
    cells.append(md_cell("""
---
## 2.5 Segmentación clásica, recortes de productos y evaluación Dice / IoU

* **Dos enfoques clásicos comparados:** **Baseline** (Grises + Otsu + morfología `5×5`) vs. **Pipeline optimizado** (`CLAHE + Gauss` + saliencia cromática `Lab/HSV` + Otsu + morfología elíptica + bordes `Canny (60, 160)` + contornos).
* **Evaluación y productos:** Se muestra el paso a paso en las 3 imágenes representativas, se guardan los recortes ROI en `resultados/recortes/` y se mide **Dice** e **IoU** en `val` (`n=7`) y `test` (`n=7`). *(Tablas completas imagen por imagen en [notebooks/README.md](README.md).)*
"""))

    cells.append(code_cell("""
def metricas_mascara(pred: np.ndarray, gt: np.ndarray) -> tuple[float, float]:
    p, g = pred > 0, gt > 0
    inter = int(np.logical_and(p, g).sum())
    union = int(np.logical_or(p, g).sum())
    denom = int(p.sum() + g.sum())
    dice = (2.0 * inter / denom) if denom > 0 else 1.0
    iou = (inter / union) if union > 0 else 1.0
    return round(dice, 4), round(iou, 4)

def segmentar_baseline(bgr: np.ndarray):
    sq, meta = redimensionar_letterbox(bgr, TARGET_SIZE)
    gray = cv2.cvtColor(sq, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    _, th = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    border = np.concatenate([th[0, :], th[-1, :], th[:, 0], th[:, -1]])
    if (border > 0).mean() > 0.5:
        th = cv2.bitwise_not(th)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    morph = cv2.morphologyEx(cv2.morphologyEx(th, cv2.MORPH_OPEN, kernel), cv2.MORPH_CLOSE, kernel)
    cnts, _ = cv2.findContours(morph, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    mask_sq = np.zeros_like(morph)
    if cnts:
        cv2.drawContours(mask_sq, [max(cnts, key=cv2.contourArea)], -1, 255, thickness=cv2.FILLED)
    return invertir_letterbox(mask_sq, meta)

def segmentar_optimizado(bgr: np.ndarray):
    suave, _, meta = preprocesar_imagen(bgr, TARGET_SIZE)
    h, w = suave.shape[:2]
    t, l, nh, nw = meta["top"], meta["left"], meta["nh"], meta["nw"]
    valid = np.zeros((h, w), dtype=np.uint8)
    valid[t : t + nh, l : l + nw] = 255

    lab = cv2.cvtColor(suave, cv2.COLOR_BGR2Lab).astype(np.float32)
    hsv = cv2.cvtColor(suave, cv2.COLOR_BGR2HSV).astype(np.float32)
    frame = np.zeros((h, w), dtype=bool)
    pad = 10
    frame[t : min(t + nh, t + pad), l : l + nw] = True
    frame[max(t, t + nh - pad) : t + nh, l : l + nw] = True
    frame[t : t + nh, l : min(l + nw, l + pad)] = True
    frame[t : t + nh, max(l, l + nw - pad) : l + nw] = True
    bg_lab = np.median(lab[frame], axis=0)

    dist_norm = cv2.normalize(np.linalg.norm(lab - bg_lab, axis=2), None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    score = cv2.addWeighted(dist_norm, 0.72, hsv[:, :, 1].astype(np.uint8), 0.28, 0)
    score_blur = cv2.GaussianBlur(score, (5, 5), 0)

    otsu_thr, _ = cv2.threshold(score_blur[valid > 0], 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    th = np.where((score_blur >= otsu_thr) & (valid > 0), 255, 0).astype(np.uint8)

    edges = cv2.bitwise_and(cv2.Canny(cv2.cvtColor(suave, cv2.COLOR_BGR2GRAY), 60, 160), valid)
    morph = cv2.morphologyEx(th, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    morph = cv2.morphologyEx(morph, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))

    cnts, _ = cv2.findContours(morph, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    area_valid = float(nh * nw)
    mask_sq = np.zeros_like(morph)
    cnts_kept = [c for c in cnts if cv2.contourArea(c) >= 0.018 * area_valid]
    if not cnts_kept and cnts:
        cnts_kept = [max(cnts, key=cv2.contourArea)]
    for c in cnts_kept:
        cv2.drawContours(mask_sq, [c], -1, 255, thickness=cv2.FILLED)

    return invertir_letterbox(mask_sq, meta), {
        "suave": suave,
        "th": th,
        "edges": edges,
        "cnts_kept": cnts_kept,
    }

fig, axes = plt.subplots(3, 6, figsize=(18.5, 9.2))
col_titles = ["1. Original", "2. Preproc. (CLAHE+Gauss)", "3. Umbral HSV/Lab", "4. Morfología + Contorno", "5. Bordes Canny", "6. Pred. (rojo) vs GT (verde)"]

for r_idx, (_, info) in enumerate(IMAGENES_REF.items()):
    bgr = cv2.imread(str(info["ruta"]))
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    gt = cv2.imread(str(ROOT / anot_df[anot_df["id"] == info["id"]].iloc[0]["ruta_mascara"]), cv2.IMREAD_GRAYSCALE)
    pred, pasos = segmentar_optimizado(bgr)
    dice, iou = metricas_mascara(pred, gt)

    cont_vis = cv2.cvtColor(pasos["suave"], cv2.COLOR_BGR2RGB).copy()
    cv2.drawContours(cont_vis, pasos["cnts_kept"], -1, (0, 255, 80), 2)

    comp = rgb.copy()
    gt_b = gt > 0
    comp[gt_b] = (comp[gt_b].astype(np.float32) * 0.65 + np.array([0, 210, 80]) * 0.35).astype(np.uint8)
    cnt_pr, _ = cv2.findContours(pred, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(comp, cnt_pr, -1, (255, 45, 45), max(4, rgb.shape[1] // 250))

    paneles = [
        (rgb, None),
        (cv2.cvtColor(pasos["suave"], cv2.COLOR_BGR2RGB), None),
        (pasos["th"], "gray"),
        (cont_vis, None),
        (pasos["edges"], "gray"),
        (comp, None),
    ]
    for c_idx, (im_p, cmap_p) in enumerate(paneles):
        axes[r_idx, c_idx].imshow(im_p, cmap=cmap_p)
        if r_idx == 0:
            axes[r_idx, c_idx].set_title(col_titles[c_idx], fontsize=9, fontweight="bold")
        if c_idx == 5:
            axes[r_idx, c_idx].set_xlabel(f"Dice={dice:.3f} | IoU={iou:.3f}", fontsize=9, fontweight="bold")
        if c_idx == 0:
            axes[r_idx, c_idx].set_ylabel(info["nombre"], fontweight="bold")
        axes[r_idx, c_idx].set_xticks([])
        axes[r_idx, c_idx].set_yticks([])

plt.suptitle("Pipeline paso a paso de segmentación clásica (sobre las 3 imágenes representativas)", fontsize=13, fontweight="bold")
plt.tight_layout()
plt.show()
"""))

    cells.append(code_cell("""
eval_rows = []
recortes_vis = []

for _, arow in anot_df.iterrows():
    img_id = arow["id"]
    bgr = cv2.imread(str(ROOT / arow["ruta_imagen"]))
    gt = cv2.imread(str(ROOT / arow["ruta_mascara"]), cv2.IMREAD_GRAYSCALE)

    d_base, i_base = metricas_mascara(segmentar_baseline(bgr), gt)
    pred_opt, _ = segmentar_optimizado(bgr)
    d_opt, i_opt = metricas_mascara(pred_opt, gt)

    ys, xs = np.where(pred_opt > 0)
    recorte = bgr[int(ys.min()):int(ys.max()) + 1, int(xs.min()):int(xs.max()) + 1] if len(xs) > 0 else bgr
    cv2.imwrite(str(RECORTES_DIR / f"{img_id}_recorte.jpg"), recorte)
    recortes_vis.append((img_id, arow["particion"], recorte, d_opt, i_opt))

    eval_rows.append({
        "id": img_id,
        "clase": arow["clase"],
        "particion": arow["particion"],
        "Dice_Baseline": d_base,
        "IoU_Baseline": i_base,
        "Dice_Optimizado": d_opt,
        "IoU_Optimizado": i_opt,
        "Mejora_Dice": round(d_opt - d_base, 4),
    })

df_eval = pd.DataFrame(eval_rows)
df_eval.to_csv(RESULTS_DIR / "fase2_metricas_segmentacion.csv", index=False)

for part_lbl, part_key in [("Validacion (val, n=7)", "val"), ("Prueba Final (test, n=7)", "test")]:
    sub = df_eval[df_eval["particion"] == part_key]
    print(
        f"{part_lbl}: Baseline Dice={sub['Dice_Baseline'].mean():.4f} IoU={sub['IoU_Baseline'].mean():.4f} | "
        f"Optimizado Dice={sub['Dice_Optimizado'].mean():.4f} IoU={sub['IoU_Optimizado'].mean():.4f}"
    )

es_web = df_eval["id"].str.contains("_web_")
print(
    f"Desglose por entorno (Optimizado): Web/catalogo (n={int(es_web.sum())}) Dice=[{df_eval.loc[es_web, 'Dice_Optimizado'].min():.2f}–{df_eval.loc[es_web, 'Dice_Optimizado'].max():.2f}] | "
    f"Escenas reales (n={int((~es_web).sum())}) Dice=[{df_eval.loc[~es_web, 'Dice_Optimizado'].min():.2f}–{df_eval.loc[~es_web, 'Dice_Optimizado'].max():.2f}]"
)

fig, axes = plt.subplots(2, 7, figsize=(18, 5.6))
for ax, (img_id, part, rec, d_opt, i_opt) in zip(axes.flat, recortes_vis):
    ax.imshow(cv2.cvtColor(rec, cv2.COLOR_BGR2RGB))
    ax.set_title(f"[{part}] {img_id[:15]}\\nDice={d_opt:.2f} IoU={i_opt:.2f}", fontsize=7.5)
    ax.axis("off")
fig.suptitle("Galería de recortes obtenidos mediante segmentación clásica (guardados en resultados/recortes/)", fontsize=12, fontweight="bold")
plt.tight_layout()
plt.show()
"""))

    cells.append(md_cell("""
* **Fallos principales observados:** (1) En góndolas densas (`chocapic_estante_02`, `galleta_amor_estante_01`) los métodos de color/bordes agrupan marcas vecinas de tonos cálidos similares; (2) en `aceite_oro_despensa_01` la botella vecina (*Aceite Criollo*) comparte color dorado y se une si hay contacto visual; (3) los reflejos fluorescentes en empaques plásticos (`galleta_amor_estante_06`) fragmentan la saturación.
* **Mejoras propuestas:** Completar capturas individuales despejadas (`chocapic` y `galleta_amor`), aplicar *Watershed* con marcadores para botellas/cajas en contacto y combinar estos recortes con descriptores locales/modelos supervisados en la Entrega 2.

> **Conclusión (2.5):** El pipeline clásico optimizado (`Lab/HSV + morfología + Canny`) supera al baseline en escala de grises tanto en validación (**Dice `0.6641` vs. `0.5454`**, **IoU `0.5704` vs. `0.4846`**) como en prueba (**Dice `0.6784` vs. `0.6660`**, **IoU `0.5771` vs. `0.5615`**). Obtiene **Dice `0.95–0.99`** en catálogo/fondo uniforme y **`0.34–0.57`** en góndolas reales por marcas vecinas y reflejos, dejando trazados los `14` recortes y el límite técnico de la segmentación clásica antes de la Entrega 2.
"""))

    # ------------------------------------------------------------------
    # SECCION 2.6 CIERRE FASE 2
    # ------------------------------------------------------------------
    cells.append(md_cell("""
---
## 2.6 Conclusiones de la Fase 2 (Cierre de Entrega 1)

* **Calidad y anotaciones verificadas:** Se consolidaron `14` máscaras binarias (`7 val + 7 test`) y sus cajas delimitadoras sin archivos corruptos, conservando las tomas subexpuestas (`luma < 40/255`) tras comprobar que no presentan desenfoque severo sino baja luz recuperable.
* **Preprocesamiento reproducible:** El flujo `Letterbox 384×384` (padding reflectante) → `CLAHE en V (HSV, clip=2.0)` → `Gaussiano 3×3 (σ=0.8)` → normalización `[0, 1]` mejora la entropía en baja luz (`5.81 → 6.67` bits) evitando sobre-saturación y preserva mejor los bordes de etiquetas frente a ruido térmico (`PSNR=26.12 dB`, `SSIM=0.882`), con tiempos registrados en `resultados/fase2_tiempos_preprocesamiento.csv`.
* **División `70/15/15` y Augmentation sin fuga:** La partición estratificada previa (`34 train / 7 val / 7 test`) separando sesiones (`Coral` vs. `Supermaxi`) permitió expandir `6×` el entrenamiento (`34 → 204` muestras con `5` transformaciones moderadas) manteniendo `val` y `test` limpios.
* **Segmentación clásica evaluada (`Dice / IoU`):** El pipeline optimizado (`Lab/HSV + morfología elíptica + Canny`) supera al baseline en escala de grises en validación (`Dice 0.6641 vs. 0.5454`, `IoU 0.5704 vs. 0.4846`) y en prueba (`Dice 0.6784 vs. 0.6660`, `IoU 0.5771 vs. 0.5615`), exportando los `14` recortes ROI en `resultados/recortes/` y las métricas en `resultados/fase2_metricas_segmentacion.csv`. *(Tablas completas en [notebooks/README.md](README.md).)*

> **Conclusión general (Fase 2 / Entrega 1):** La Entrega 1 cierra con un pipeline clásico 100 % reproducible en OpenCV que resuelve la heterogeneidad de resolución e iluminación del dataset propio y logra recortes de alta precisión en productos aislados (`Dice 0.95–0.99`), dejando cuantificadas las limitaciones en góndolas densas (`Dice 0.34–0.57`) como punto de partida para la extracción de descriptores y reconocimiento en la segunda mitad del proyecto.
"""))

    return cells


def main() -> None:
    cells = build_cells()
    nb = build_notebook(cells)
    NB_PATH.parent.mkdir(parents=True, exist_ok=True)
    print(f"Ejecutando Cuaderno 2 en kernel ({sys.executable})...")
    nb = execute_notebook(nb, cwd=NB_PATH.parent)
    NB_PATH.write_text(json.dumps(nb, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Cuaderno 2 guardado: {NB_PATH}")
    export_html(
        nb,
        HTML_PATH,
        title="Cuaderno 2 — Fase 2: Preprocesamiento y Segmentación Clásica",
    )
    print(f"HTML exportado: {HTML_PATH} ({HTML_PATH.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
