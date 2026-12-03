"""Genera los activos visuales limpios y la presentacion de Entrega 1 (8 diapositivas: 2 por integrante)
en formato PowerPoint editable (.pptx) y web interactivo autocontenido (.html).

Uso:
    .\\.venv\\Scripts\\python.exe "Proyecto Integrador P1/scripts/generar_presentacion.py"
"""

from __future__ import annotations

import base64
import html
import io
import json
from pathlib import Path

import cv2
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
NB1_PATH = ROOT / "notebooks" / "01_fase1_planteamiento_adquisicion.ipynb"
NB2_PATH = ROOT / "notebooks" / "02_fase2_preprocesamiento_segmentacion.ipynb"
FIG_DIR = ROOT / "resultados" / "figuras"
PPTX_PATH = ROOT / "entrega1" / "Presentacion.pptx"
HTML_PATH = ROOT / "entrega1" / "Presentacion.html"

SLIDE_W_IN = 13.333
SLIDE_H_IN = 7.5

# Paleta institucional coherente con los cuadernos
NAVY = RGBColor(0x0F, 0x27, 0x44)
STEEL = RGBColor(0x1B, 0x36, 0x5D)
TEAL = RGBColor(0x2C, 0x7D, 0xA0)
GOLD = RGBColor(0xE0, 0x9F, 0x3E)
CRIMSON = RGBColor(0xD9, 0x04, 0x29)
GREEN = RGBColor(0x15, 0x80, 0x3D)
CANVAS = RGBColor(0xF8, 0xFA, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BORDER = RGBColor(0xCB, 0xD5, 0xE1)
SLATE = RGBColor(0x47, 0x55, 0x69)
DARK_TEXT = RGBColor(0x1E, 0x29, 0x3B)
SOFT_BLUE = RGBColor(0xEF, 0xF6, 0xFF)
SOFT_AMBER = RGBColor(0xFF, 0xFB, 0xEB)

FONT_FAMILY = "Segoe UI"


# ----------------------------------------------------------------------
# Utilidades de imagen y recorte
# ----------------------------------------------------------------------
def trim_whitespace(im: Image.Image, pad: int = 10, thresh: int = 248) -> Image.Image:
    rgb = im.convert("RGB")
    arr = np.asarray(rgb)
    mask = np.any(arr < thresh, axis=2)
    if not mask.any():
        return rgb
    ys, xs = np.where(mask)
    y0 = max(0, int(ys.min()) - pad)
    y1 = min(arr.shape[0], int(ys.max()) + pad + 1)
    x0 = max(0, int(xs.min()) - pad)
    x1 = min(arr.shape[1], int(xs.max()) + pad + 1)
    return rgb.crop((x0, y0, x1, y1))


def extract_nb_images(nb_path: Path) -> list[Image.Image]:
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    imgs: list[Image.Image] = []
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        for out in cell.get("outputs", []):
            b64 = out.get("data", {}).get("image/png")
            if b64:
                if isinstance(b64, list):
                    b64 = "".join(b64)
                imgs.append(Image.open(io.BytesIO(base64.b64decode(b64))))
    return imgs


def center_crop_aspect(rgb: np.ndarray, target_aspect: float) -> np.ndarray:
    h, w = rgb.shape[:2]
    cur_aspect = w / h
    if cur_aspect > target_aspect:
        nw = int(round(h * target_aspect))
        x0 = (w - nw) // 2
        return rgb[:, x0 : x0 + nw]
    nh = int(round(w / target_aspect))
    y0 = (h - nh) // 2
    return rgb[y0 : y0 + nh, :]


def letterbox_384(bgr: np.ndarray, size: int = 384):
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


def clahe_hsv(bgr: np.ndarray) -> np.ndarray:
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    hsv[:, :, 2] = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(hsv[:, :, 2])
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)


def eq_global(bgr: np.ndarray) -> np.ndarray:
    ycc = cv2.cvtColor(bgr, cv2.COLOR_BGR2YCrCb)
    ycc[:, :, 0] = cv2.equalizeHist(ycc[:, :, 0])
    return cv2.cvtColor(ycc, cv2.COLOR_YCrCb2BGR)


def segmentar_opt_local(bgr: np.ndarray) -> np.ndarray:
    sq, meta = letterbox_384(bgr, 384)
    suave = cv2.GaussianBlur(clahe_hsv(sq), (3, 3), 0.8)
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

    morph = cv2.morphologyEx(th, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    morph = cv2.morphologyEx(morph, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    cnts, _ = cv2.findContours(morph, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    area_valid = float(nh * nw)
    mask_sq = np.zeros_like(morph)
    kept = [c for c in cnts if cv2.contourArea(c) >= 0.018 * area_valid]
    if not kept and cnts:
        kept = [max(cnts, key=cv2.contourArea)]
    for c in kept:
        cv2.drawContours(mask_sq, [c], -1, 255, thickness=cv2.FILLED)

    crop = mask_sq[t : t + nh, l : l + nw]
    return cv2.resize(crop, (meta["orig_w"], meta["orig_h"]), interpolation=cv2.INTER_NEAREST)


# ----------------------------------------------------------------------
# Generacion de activos visuales para las 8 diapositivas
# ----------------------------------------------------------------------
def prepare_figures() -> dict[str, Path]:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    nb1_imgs = extract_nb_images(NB1_PATH)
    nb2_imgs = extract_nb_images(NB2_PATH)

    paths: dict[str, Path] = {}
    refs = [
        ("Aceite Palma de Oro", "4032×3024 px · 12.19 MP", ROOT / "data/propio/imagenes/aceite_oro/aceite_oro_despensa_01.jpg", "#E09F3E"),
        ("Chocapic Original", "3024×4032 px · 12.19 MP", ROOT / "data/propio/imagenes/chocapic/chocapic_estante_04.jpg", "#8B4513"),
        ("Galleta Amor Fresa", "4032×3024 px · 12.19 MP", ROOT / "data/propio/imagenes/galleta_amor/galleta_amor_estante_06.jpg", "#D90429"),
    ]

    # S1: Collage hero de los 3 productos foco
    fig, axes = plt.subplots(3, 1, figsize=(5.2, 6.8), dpi=170)
    fig.patch.set_facecolor("#0F2744")
    for ax, (titulo, sub, p, col) in zip(axes, refs):
        rgb = cv2.cvtColor(cv2.imread(str(p)), cv2.COLOR_BGR2RGB)
        crop = center_crop_aspect(rgb, 2.35)
        ax.imshow(crop)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor(col)
            sp.set_linewidth(2.5)
        ax.text(
            0.02, 0.08, f"{titulo}  ({sub})",
            transform=ax.transAxes, color="white", fontsize=9.5, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#0F2744", alpha=0.86, edgecolor=col, linewidth=1.2),
        )
    plt.subplots_adjust(left=0.02, right=0.98, top=0.98, bottom=0.02, hspace=0.08)
    p_s1 = FIG_DIR / "fig_s1_productos.png"
    fig.savefig(p_s1, dpi=170, facecolor=fig.get_facecolor())
    plt.close(fig)
    paths["s1_productos"] = p_s1

    # S2a: Ejemplos reales Grocery Store Dataset
    p_s2_pub = FIG_DIR / "fig_s2_publico.png"
    trim_whitespace(nb1_imgs[1]).save(p_s2_pub)
    paths["s2_publico"] = p_s2_pub

    # S2b: Distribucion propio + calidad + 2 fotogramas de videos .mov
    vid_frames = []
    for vrel, lbl in [
        ("data/propio/videos/chocapic/chocapic_video_01.mov", "chocapic_video_01.mov (4.27 s)"),
        ("data/propio/videos/galleta_amor/galleta_amor_video_01.mov", "galleta_amor_video_01.mov (7.07 s)"),
    ]:
        cap = cv2.VideoCapture(str(ROOT / vrel))
        tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        cap.set(cv2.CAP_PROP_POS_FRAMES, tot // 2)
        ok, fr = cap.read()
        cap.release()
        assert ok
        vid_frames.append((lbl, cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)))

    fig = plt.figure(figsize=(7.6, 5.8), dpi=160)
    gs = fig.add_gridspec(2, 2, height_ratios=[1.25, 1.0], hspace=0.18, wspace=0.08)
    ax_top = fig.add_subplot(gs[0, :])
    ax_top.imshow(np.asarray(trim_whitespace(nb1_imgs[2], pad=4)))
    ax_top.axis("off")
    for idx, (lbl, fr_rgb) in enumerate(vid_frames):
        ax_v = fig.add_subplot(gs[1, idx])
        ax_v.imshow(center_crop_aspect(fr_rgb, 1.35))
        ax_v.set_title(lbl, fontsize=9, fontweight="bold", color="#0F2744", pad=4)
        ax_v.axis("off")
    plt.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.02)
    p_s2_prop = FIG_DIR / "fig_s2_propio_videos.png"
    fig.savefig(p_s2_prop, dpi=160, facecolor="white")
    plt.close(fig)
    paths["s2_propio"] = p_s2_prop

    # S3a: Dispersion resoluciones
    p_s3_res = FIG_DIR / "fig_s3_resoluciones.png"
    trim_whitespace(nb1_imgs[5]).save(p_s3_res)
    paths["s3_resoluciones"] = p_s3_res

    # S3b: Panel limpio 3x2 (Original + Histograma RGB)
    fig, axes = plt.subplots(3, 2, figsize=(7.2, 6.2), dpi=160, gridspec_kw={"width_ratios": [1.0, 1.35]})
    for r_idx, (titulo, _, p, _) in enumerate(refs):
        rgb = cv2.cvtColor(cv2.imread(str(p)), cv2.COLOR_BGR2RGB)
        r_ch, g_ch, b_ch = cv2.split(rgb)
        axes[r_idx, 0].imshow(center_crop_aspect(rgb, 1.33))
        axes[r_idx, 0].set_ylabel(titulo.split()[0], fontsize=9.5, fontweight="bold", color="#0F2744")
        axes[r_idx, 0].set_xticks([])
        axes[r_idx, 0].set_yticks([])

        ax_h = axes[r_idx, 1]
        for ch_i, (cname, lcol, mu) in enumerate([("R", "#D62828", r_ch.mean()), ("G", "#2A9D8F", g_ch.mean()), ("B", "#1D3557", b_ch.mean())]):
            hist = cv2.calcHist([rgb], [ch_i], None, [256], [0, 256]).ravel()
            ax_h.plot(hist / hist.sum() * 100.0, color=lcol, linewidth=1.5, label=f"{cname} (μ={mu:.0f})")
        ax_h.set_xlim(0, 255)
        ax_h.grid(True, alpha=0.25)
        ax_h.legend(fontsize=7.5, loc="upper right", frameon=True)
        if r_idx == 0:
            ax_h.set_title("Histogramas RGB normalizados (24 bpp)", fontsize=10, fontweight="bold", color="#0F2744")
        if r_idx == 2:
            ax_h.set_xlabel("Intensidad (0–255)", fontsize=8.5)
    plt.tight_layout()
    p_s3_rgb = FIG_DIR / "fig_s3_canales_rgb.png"
    fig.savefig(p_s3_rgb, dpi=160, facecolor="white")
    plt.close(fig)
    paths["s3_rgb"] = p_s3_rgb

    # S4a: Matriz 3x5 espacios de color
    p_s4_esp = FIG_DIR / "fig_s4_espacios.png"
    trim_whitespace(nb1_imgs[9]).save(p_s4_esp)
    paths["s4_espacios"] = p_s4_esp

    # S4b: Histogramas comparativos Gris vs Matiz H
    fig, axes = plt.subplots(2, 1, figsize=(5.2, 4.4), dpi=160)
    col_prod = ["#E09F3E", "#6F1D1B", "#D90429"]
    for (titulo, _, p, _), lcol in zip(refs, col_prod):
        bgr = cv2.imread(str(p))
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
        hg = cv2.calcHist([gray], [0], None, [256], [0, 256]).ravel()
        hh = cv2.calcHist([hsv], [0], None, [180], [0, 180]).ravel()
        axes[0].plot(hg / hg.sum() * 100, color=lcol, linewidth=1.6, label=titulo.split()[0])
        axes[1].plot(hh / hh.sum() * 100, color=lcol, linewidth=1.6, label=titulo.split()[0])
    axes[0].set_title("Escala de Grises (fuerte solapamiento)", fontsize=9.5, fontweight="bold", color="#0F2744")
    axes[0].set_xlim(0, 255)
    axes[0].set_ylabel("% píxeles", fontsize=8)
    axes[1].set_title("Matiz H en HSV (bandas amarillo vs. rojo/fucsia)", fontsize=9.5, fontweight="bold", color="#0F2744")
    axes[1].set_xlim(0, 179)
    axes[1].set_xlabel("Matiz H (0–179)", fontsize=8.5)
    axes[1].set_ylabel("% píxeles", fontsize=8)
    axes[1].axvspan(15, 38, color="#E09F3E", alpha=0.14, label="Amarillo (15–38)")
    for ax in axes:
        ax.grid(True, alpha=0.25)
        ax.legend(fontsize=7.5, loc="upper right")
    plt.tight_layout()
    p_s4_hue = FIG_DIR / "fig_s4_hist_hue.png"
    fig.savefig(p_s4_hue, dpi=160, facecolor="white")
    plt.close(fig)
    paths["s4_hue"] = p_s4_hue

    # S5a: Mascaras y BBoxes de referencia
    p_s5_mask = FIG_DIR / "fig_s5_mascaras.png"
    trim_whitespace(nb2_imgs[1]).save(p_s5_mask)
    paths["s5_mascaras"] = p_s5_mask

    # S5b: Comparativa CLAHE en toma subexpuesta + Barras de filtros PSNR/SSIM
    sub_bgr, _ = letterbox_384(cv2.imread(str(ROOT / "data/propio/imagenes/chocapic/chocapic_estante_10.jpg")), 384)
    sub_eq = eq_global(sub_bgr)
    sub_cl = clahe_hsv(sub_bgr)

    fig = plt.figure(figsize=(6.8, 5.2), dpi=160)
    gs = fig.add_gridspec(2, 3, height_ratios=[1.1, 1.0], hspace=0.34, wspace=0.14)
    for idx, (im, lbl) in enumerate([
        (sub_bgr, "Original (5.81 bits)"),
        (sub_eq, "Eq. Global (3.63% sat.)"),
        (sub_cl, "CLAHE en V (6.67 bits, 0% sat.)"),
    ]):
        ax = fig.add_subplot(gs[0, idx])
        ax.imshow(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
        ax.set_title(lbl, fontsize=8.5, fontweight="bold", color="#0F2744")
        ax.set_xticks([])
        ax.set_yticks([])

    ax_b = fig.add_subplot(gs[1, :])
    filtros_lbl = ["Media 3×3", "Mediana 3×3", "Gaussiano 3×3 (σ=0.8)"]
    psnr_vals = [24.12, 24.91, 26.12]
    ssim_vals = [0.822, 0.842, 0.882]
    x = np.arange(len(filtros_lbl))
    w_bar = 0.34
    b1 = ax_b.bar(x - w_bar / 2, psnr_vals, width=w_bar, color=["#94A3B8", "#5FA8D3", "#1B365D"], label="PSNR Ruido Gauss (dB)")
    ax_b2 = ax_b.twinx()
    b2 = ax_b2.bar(x + w_bar / 2, ssim_vals, width=w_bar, color=["#CBD5E1", "#90E0EF", "#E09F3E"], label="SSIM")
    ax_b.set_xticks(x)
    ax_b.set_xticklabels(filtros_lbl, fontsize=9, fontweight="bold")
    ax_b.set_ylim(20, 28.5)
    ax_b2.set_ylim(0.75, 0.94)
    ax_b.set_ylabel("PSNR (dB)", fontsize=8.5)
    ax_b2.set_ylabel("SSIM", fontsize=8.5)
    ax_b.set_title("Filtros de ruido: Gaussiano 3×3 logra mejor PSNR (26.12 dB) y SSIM (0.882)", fontsize=9.5, fontweight="bold", color="#0F2744")
    for bar, val in zip(b1, psnr_vals):
        ax_b.text(bar.get_x() + bar.get_width() / 2, val + 0.15, f"{val:.2f}", ha="center", fontsize=8, fontweight="bold")
    for bar, val in zip(b2, ssim_vals):
        ax_b2.text(bar.get_x() + bar.get_width() / 2, val + 0.004, f"{val:.3f}", ha="center", fontsize=8, fontweight="bold")
    ax_b.grid(True, axis="y", alpha=0.25)
    plt.subplots_adjust(left=0.08, right=0.91, top=0.94, bottom=0.10)
    p_s5_cf = FIG_DIR / "fig_s5_clahe_filtros.png"
    fig.savefig(p_s5_cf, dpi=160, facecolor="white")
    plt.close(fig)
    paths["s5_clahe_filtros"] = p_s5_cf

    # S6: Split + Augmentation
    p_s6_sp = FIG_DIR / "fig_s6_split.png"
    trim_whitespace(nb2_imgs[5]).save(p_s6_sp)
    paths["s6_split"] = p_s6_sp

    p_s6_aug = FIG_DIR / "fig_s6_augmentation.png"
    trim_whitespace(nb2_imgs[6]).save(p_s6_aug)
    paths["s6_aug"] = p_s6_aug

    # S7: Paso a paso + Recortes
    p_s7_paso = FIG_DIR / "fig_s7_paso_a_paso.png"
    trim_whitespace(nb2_imgs[7]).save(p_s7_paso)
    paths["s7_paso"] = p_s7_paso

    p_s7_rec = FIG_DIR / "fig_s7_recortes.png"
    trim_whitespace(nb2_imgs[8]).save(p_s7_rec)
    paths["s7_recortes"] = p_s7_rec

    # S8: Comparativa visual Exito vs Fallos reales con contorno Pred (rojo) vs GT (verde)
    anot_df = pd.read_csv(ROOT / "metadata" / "anotaciones_fase2.csv")
    eval_df = pd.read_csv(ROOT / "resultados" / "fase2_metricas_segmentacion.csv")
    casos_s8 = [
        ("aceite_oro_web_02", "Éxito catálogo (fondo uniforme)", "#15803D"),
        ("chocapic_estante_02", "Fallo: marcas vecinas en góndola", "#D90429"),
        ("aceite_oro_despensa_01", "Fallo: botella vecina mismo tono", "#D90429"),
        ("galleta_amor_estante_06", "Fallo: reflejos y mano en empaque", "#D90429"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(7.6, 5.8), dpi=160)
    for ax, (img_id, desc, badge_col) in zip(axes.flat, casos_s8):
        arow = anot_df[anot_df["id"] == img_id].iloc[0]
        erow = eval_df[eval_df["id"] == img_id].iloc[0]
        bgr = cv2.imread(str(ROOT / arow["ruta_imagen"]))
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        gt = cv2.imread(str(ROOT / arow["ruta_mascara"]), cv2.IMREAD_GRAYSCALE)
        pred = segmentar_opt_local(bgr)

        comp = rgb.copy()
        gt_b = gt > 0
        comp[gt_b] = (comp[gt_b].astype(np.float32) * 0.65 + np.array([0, 210, 80]) * 0.35).astype(np.uint8)
        cnt_pr, _ = cv2.findContours(pred, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(comp, cnt_pr, -1, (255, 45, 45), max(3, rgb.shape[1] // 220))

        ax.imshow(comp)
        ax.set_title(f"{desc}\n{img_id} · Dice = {erow['Dice_Optimizado']:.2f}", fontsize=8.8, fontweight="bold", color=badge_col)
        ax.set_xticks([])
        ax.set_yticks([])
    plt.tight_layout()
    p_s8 = FIG_DIR / "fig_s8_exito_vs_fallo.png"
    fig.savefig(p_s8, dpi=160, facecolor="white")
    plt.close(fig)
    paths["s8_fallos"] = p_s8

    return paths


# ----------------------------------------------------------------------
# Helpers PowerPoint
# ----------------------------------------------------------------------
def set_slide_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, left: float, top: float, width: float, height: float, fill_color: RGBColor, border_color: RGBColor | None = None, rounded: bool = False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(left), Inches(top), Inches(width), Inches(height))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_color
    if border_color is not None:
        shp.line.color.rgb = border_color
        shp.line.width = Pt(1)
    else:
        shp.line.fill.background()
    if rounded and len(shp.adjustments) > 0:
        shp.adjustments[0] = 0.06
    return shp


def add_textbox(slide, left: float, top: float, width: float, height: float, text: str, font_size: int = 12, bold: bool = False, color: RGBColor = DARK_TEXT, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = FONT_FAMILY
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb


def add_picture_fit(slide, img_path: Path, left: float, top: float, max_w: float, max_h: float):
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = iw / ih
    box_ratio = max_w / max_h
    if ratio > box_ratio:
        w = max_w
        h = w / ratio
    else:
        h = max_h
        w = h * ratio
    x = left + (max_w - w) / 2.0
    y = top + (max_h - h) / 2.0
    return slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def add_header(slide, phase_tag: str, title: str, speaker: str, num: int) -> None:
    add_rect(slide, 0, 0, SLIDE_W_IN, 0.86, NAVY)
    add_rect(slide, 0, 0.86, SLIDE_W_IN, 0.04, GOLD)
    add_textbox(slide, 0.45, 0.08, 2.8, 0.24, phase_tag.upper(), font_size=9, bold=True, color=GOLD)
    add_textbox(slide, 0.45, 0.30, 9.6, 0.48, title, font_size=20, bold=True, color=WHITE, valign=MSO_ANCHOR.MIDDLE)
    pill = add_rect(slide, 10.25, 0.20, 2.68, 0.46, STEEL, border_color=TEAL, rounded=True)
    pill.text_frame.word_wrap = False
    p = pill.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = f"{speaker}  ·  {num}/8"
    r.font.name = FONT_FAMILY
    r.font.size = Pt(11)
    r.font.bold = True
    r.font.color.rgb = WHITE


def add_kpi_card(slide, left: float, top: float, width: float, height: float, val: str, label: str, accent: RGBColor = STEEL) -> None:
    add_rect(slide, left, top, width, height, WHITE, border_color=BORDER, rounded=True)
    add_rect(slide, left, top, 0.08, height, accent)
    add_textbox(slide, left + 0.16, top + 0.06, width - 0.22, 0.38, val, font_size=19, bold=True, color=accent)
    add_textbox(slide, left + 0.16, top + 0.43, width - 0.22, 0.34, label, font_size=9.5, bold=False, color=SLATE)


def add_footer_conclusion(slide, text: str) -> None:
    add_rect(slide, 0.45, 6.72, 12.43, 0.54, SOFT_BLUE, border_color=TEAL, rounded=True)
    add_textbox(slide, 0.60, 6.77, 12.15, 0.44, text, font_size=11, bold=True, color=NAVY, valign=MSO_ANCHOR.MIDDLE)


def add_image_card(slide, left: float, top: float, width: float, height: float, caption: str, img_path: Path) -> None:
    add_rect(slide, left, top, width, height, WHITE, border_color=BORDER, rounded=True)
    add_textbox(slide, left + 0.14, top + 0.08, width - 0.28, 0.30, caption, font_size=11, bold=True, color=STEEL)
    add_picture_fit(slide, img_path, left + 0.12, top + 0.40, width - 0.24, height - 0.50)


# ----------------------------------------------------------------------
# Construccion de las 8 diapositivas en PowerPoint
# ----------------------------------------------------------------------
def build_pptx(figs: dict[str, Path]) -> None:
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W_IN)
    prs.slide_height = Inches(SLIDE_H_IN)
    blank = prs.slide_layouts[6]

    # --- SLIDE 1: Patricio Lucero (Portada + Problema y Alcance) ---
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, NAVY)
    add_rect(s1, 0, 0, 0.14, SLIDE_H_IN, GOLD)

    add_textbox(s1, 0.55, 0.42, 7.2, 0.32, "UNIVERSIDAD POLITÉCNICA SALESIANA · VISIÓN POR COMPUTADOR", font_size=11, bold=True, color=GOLD)
    add_textbox(s1, 0.55, 0.82, 7.2, 1.35, "Reconocimiento Inteligente\nde Productos en Retail", font_size=33, bold=True, color=WHITE)
    add_textbox(s1, 0.55, 2.22, 7.2, 0.40, "Entrega 1 (Fases 1 y 2) · Periodo 69 · Docente: Ing. Remigio Hurtado", font_size=13, bold=False, color=RGBColor(0xCB, 0xD5, 0xE1))

    # 3 pildoras concisas (Problema, Alcance, Metas)
    cards_s1 = [
        ("PROBLEMA", "Auditoría manual en góndolas con reflejos, baja luz y marcas similares genera errores de stock."),
        ("ALCANCE (3 CLASES FOCO)", "Chocapic · Aceite Palma de Oro · Galleta Amor + respaldo público Grocery Store Dataset."),
        ("METAS VERIFICABLES", "0 duplicados SHA-256 · Estandarización reproducible · Segmentación clásica medida con Dice/IoU."),
    ]
    y_c = 2.88
    for tit, desc in cards_s1:
        add_rect(s1, 0.55, y_c, 7.15, 0.96, STEEL, border_color=TEAL, rounded=True)
        add_textbox(s1, 0.72, y_c + 0.08, 6.8, 0.25, tit, font_size=10, bold=True, color=GOLD)
        add_textbox(s1, 0.72, y_c + 0.34, 6.8, 0.52, desc, font_size=11.5, bold=False, color=WHITE)
        y_c += 1.08

    add_textbox(
        s1, 0.55, 6.32, 7.15, 0.65,
        "Equipo:  Patricio Lucero (1–2)  ·  Bryam Mejía (3–4)  ·  Fernando Mejía (5–6)  ·  Erick Salinas (7–8)",
        font_size=11, bold=True, color=RGBColor(0xE2, 0xE8, 0xF0),
    )
    add_picture_fit(s1, figs["s1_productos"], 8.05, 0.40, 4.85, 6.70)

    # --- SLIDE 2: Patricio Lucero (Datasets Publico + Propio y Limpieza) ---
    s2 = prs.slides.add_slide(blank)
    set_slide_bg(s2, CANVAS)
    add_header(s2, "Fase 1 · 1.2–1.3 Construcción de Datasets", "Dataset Público + Dataset Propio Limpio y Videos", "Patricio Lucero", 2)

    kpis_s2 = [
        ("5.421 imgs", "Grocery Store Dataset (81 clases)", STEEL),
        ("48 imgs", "Dataset propio (0 dup. SHA-256)", TEAL),
        ("2 videos", ".mov en estante (1080×1920, 30 fps)", GOLD),
        ("5 tomas", "Baja luz (luma < 60) conservadas", CRIMSON),
    ]
    for i, (v, l, c) in enumerate(kpis_s2):
        add_kpi_card(s2, 0.45 + i * 3.16, 1.08, 2.95, 0.86, v, l, c)

    add_image_card(s2, 0.45, 2.08, 5.55, 4.46, "Dataset público seleccionado: Grocery Store Dataset", figs["s2_publico"])
    add_image_card(s2, 6.18, 2.08, 6.70, 4.46, "Dataset propio: distribución, nitidez (Laplaciano) y videos .mov", figs["s2_propio"])
    add_footer_conclusion(s2, "Conclusión: Base curada y trazable sin duplicados (EXIF corregido); brechas reales detectadas (baja luz) se abordan en Fase 2.")

    # --- SLIDE 3: Bryam Mejia (Resolucion, Profundidad y Canales RGB) ---
    s3 = prs.slides.add_slide(blank)
    set_slide_bg(s3, CANVAS)
    add_header(s3, "Fase 1 · 1.4.1–1.4.2 Representación", "Resolución Espacial, Profundidad (24 bpp) e Histogramas RGB", "Bryam Mejía", 3)

    kpis_s3 = [
        ("184×275 → 4032×3024", "Rango espacial (web vs. móvil 12.2 MP)", STEEL),
        ("uint8 · 24 bpp", "8 bits/canal y rango dinámico [0, 255]", TEAL),
        ("Firmas RGB", "Amarillo (R,G > B) vs. Rojo dominante", GOLD),
    ]
    for i, (v, l, c) in enumerate(kpis_s3):
        add_kpi_card(s3, 0.45 + i * 4.22, 1.08, 3.98, 0.86, v, l, c)

    add_image_card(s3, 0.45, 2.08, 5.45, 4.46, "Dispersión de resoluciones (48 imágenes por producto)", figs["s3_resoluciones"])
    add_image_card(s3, 6.08, 2.08, 6.80, 4.46, "Muestras representativas e histogramas R / G / B", figs["s3_rgb"])
    add_footer_conclusion(s3, "Conclusión: La disparidad espacial exige letterbox preservando aspecto; en RGB el brillo altera los 3 canales ante sombras.")

    # --- SLIDE 4: Bryam Mejia (Espacios de Color: Grises vs RGB vs HSV) ---
    s4 = prs.slides.add_slide(blank)
    set_slide_bg(s4, CANVAS)
    add_header(s4, "Fase 1 · 1.4.3 Espacios de Color", "Comparativa Escala de Grises vs. RGB vs. HSV", "Bryam Mejía", 4)

    add_image_card(s4, 0.45, 1.08, 7.55, 5.46, "Descomposición visual sobre las 3 imágenes representativas", figs["s4_espacios"])
    add_image_card(s4, 8.18, 1.08, 4.70, 3.70, "Solapamiento en Gris vs. Separación en Matiz H", figs["s4_hue"])

    add_rect(s4, 8.18, 4.92, 4.70, 1.62, WHITE, border_color=BORDER, rounded=True)
    add_textbox(s4, 8.34, 5.00, 4.40, 0.28, "Evidencia cuantitativa (píxeles saturados S > 80)", font_size=10.5, bold=True, color=STEEL)
    bullets_s4 = [
        ("Aceite Palma de Oro:", "91.5 % en banda amarilla (H ∈ [15, 38])", GOLD),
        ("Chocapic / Galleta Amor:", "86.5 % y 67.4 % en rojo/fucsia", CRIMSON),
        ("Escala de Grises:", "Medias solapadas (107.8–114.1) → solo bordes", SLATE),
    ]
    yb = 5.32
    for lbl, val, col in bullets_s4:
        add_textbox(s4, 8.34, yb, 2.1, 0.34, lbl, font_size=9.5, bold=True, color=col)
        add_textbox(s4, 10.35, yb, 2.45, 0.34, val, font_size=9.5, bold=False, color=DARK_TEXT)
        yb += 0.38

    add_footer_conclusion(s4, "Conclusión: HSV es el espacio óptimo al aislar el brillo en V (para CLAHE) y separar cromáticamente los productos en H y S.")

    # --- SLIDE 5: Fernando Mejia (Anotaciones + Preprocesamiento CLAHE y Filtros) ---
    s5 = prs.slides.add_slide(blank)
    set_slide_bg(s5, CANVAS)
    add_header(s5, "Fase 2 · 2.1–2.2 Anotación y Preprocesamiento", "Máscaras Verificadas, CLAHE en V y Filtros de Ruido", "Fernando Mejía", 5)

    # Franja pipeline ganador
    add_rect(s5, 0.45, 1.05, 12.43, 0.58, SOFT_AMBER, border_color=GOLD, rounded=True)
    add_textbox(
        s5, 0.62, 1.12, 12.1, 0.44,
        "Pipeline óptimo:   Letterbox 384×384 (padding reflectante)  →  CLAHE en V (HSV, clip=2.0)  →  Gaussiano 3×3 (σ=0.8)  →  Normalización [0, 1]",
        font_size=12, bold=True, color=NAVY, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
    )

    add_image_card(s5, 0.45, 1.78, 5.75, 4.76, "2.1 Verificación de 14 máscaras GT y BBoxes (7 val + 7 test)", figs["s5_mascaras"])
    add_image_card(s5, 6.38, 1.78, 6.50, 4.76, "2.2 CLAHE en toma subexpuesta y comparativa de filtros", figs["s5_clahe_filtros"])
    add_footer_conclusion(s5, "Conclusión: CLAHE eleva la entropía (5.81 → 6.67 bits) con 0% de saturación; Gaussiano 3×3 logra mejor PSNR (26.12 dB) y SSIM (0.882).")

    # --- SLIDE 6: Fernando Mejia (Split 70/15/15 + Data Augmentation) ---
    s6 = prs.slides.add_slide(blank)
    set_slide_bg(s6, CANVAS)
    add_header(s6, "Fase 2 · 2.4 y 2.3 Split sin Fuga y Augmentation", "División 70 / 15 / 15 Previa y Data Augmentation (5× en train)", "Fernando Mejía", 6)

    kpis_s6 = [
        ("34 / 7 / 7", "Split 70.8% train · 14.6% val · 14.6% test", STEEL),
        ("0 fuga de datos", "Separación de sesiones Coral vs. Supermaxi", GREEN),
        ("34 → 204 imgs", "5 transformaciones solo en train (val/test intactos)", GOLD),
    ]
    for i, (v, l, c) in enumerate(kpis_s6):
        add_kpi_card(s6, 0.45 + i * 4.22, 1.08, 3.98, 0.86, v, l, c)

    add_image_card(s6, 0.45, 2.08, 5.00, 4.46, "2.4 Distribución por producto y sesión", figs["s6_split"])
    add_image_card(s6, 5.63, 2.08, 7.25, 4.46, "2.3 Cinco transformaciones moderadas aplicadas solo a train", figs["s6_aug"])
    add_footer_conclusion(s6, "Conclusión: Dividir antes de aumentar evita data leakage; el aumento 5× robustece train ante luz, giro, escala, oclusión y desenfoque.")

    # --- SLIDE 7: Erick Salinas (Segmentacion Clasica Paso a Paso y Metricas) ---
    s7 = prs.slides.add_slide(blank)
    set_slide_bg(s7, CANVAS)
    add_header(s7, "Fase 2 · 2.5 Segmentación Clásica", "Pipeline Lab/HSV + Morfología + Canny y Evaluación Dice / IoU", "Erick Salinas", 7)

    kpis_s7 = [
        ("0.6641 vs. 0.5454", "Dice en val (Optimizado vs. Baseline)", STEEL),
        ("0.6784 vs. 0.6660", "Dice en test (IoU 0.5771 vs. 0.5615)", TEAL),
        ("0.95 – 0.99", "Dice en catálogo / fondo uniforme (n=6)", GREEN),
        ("0.34 – 0.57", "Dice en escenas reales de góndola (n=8)", CRIMSON),
    ]
    for i, (v, l, c) in enumerate(kpis_s7):
        add_kpi_card(s7, 0.45 + i * 3.16, 1.08, 2.95, 0.86, v, l, c)

    add_image_card(s7, 0.45, 2.08, 7.45, 4.46, "Paso a paso: Preproc. → Umbral Lab/HSV → Morfología → Canny → Pred vs. GT", figs["s7_paso"])
    add_image_card(s7, 8.08, 2.08, 4.80, 4.46, "Galería de los 14 recortes ROI generados", figs["s7_recortes"])
    add_footer_conclusion(s7, "Conclusión: El pipeline Lab/HSV + morfología + Canny supera al baseline en Grises y extrae 14 recortes limpios en catálogo/aislado.")

    # --- SLIDE 8: Erick Salinas (Fallos reales, Conclusiones y Hoja de Ruta Entrega 2) ---
    s8 = prs.slides.add_slide(blank)
    set_slide_bg(s8, CANVAS)
    add_header(s8, "Cierre Entrega 1 · Análisis Crítico y Siguiente Etapa", "Límites de la Segmentación Clásica y Ruta a la Entrega 2", "Erick Salinas", 8)

    add_image_card(s8, 0.45, 1.08, 7.35, 5.46, "Comparativa visual: éxito en catálogo vs. fallos reales (rojo=Pred, verde=GT)", figs["s8_fallos"])

    # Tarjeta 1: Limitaciones y mejoras inmediatas
    add_rect(s8, 7.98, 1.08, 4.90, 2.58, WHITE, border_color=BORDER, rounded=True)
    add_rect(s8, 7.98, 1.08, 4.90, 0.07, CRIMSON)
    add_textbox(s8, 8.16, 1.22, 4.55, 0.30, "Limitaciones clásicas observadas", font_size=12.5, bold=True, color=CRIMSON)
    lim_items = [
        "• Góndolas densas: agrupa marcas vecinas de color cálido.",
        "• Transparencia: botella Criollo adyacente comparte tono dorado.",
        "• Reflejos plásticos: cortan bordes Canny y saturación S.",
        "• Mejora: capturas individuales + Watershed con marcadores.",
    ]
    add_textbox(s8, 8.16, 1.56, 4.55, 1.98, "\n".join(lim_items), font_size=10.5, bold=False, color=DARK_TEXT)

    # Tarjeta 2: Hoja de ruta Entrega 2
    add_rect(s8, 7.98, 3.82, 4.90, 2.72, NAVY, border_color=TEAL, rounded=True)
    add_rect(s8, 7.98, 3.82, 4.90, 0.07, GOLD)
    add_textbox(s8, 8.16, 3.96, 4.55, 0.30, "Hoja de ruta · Entrega 2", font_size=12.5, bold=True, color=GOLD)
    ruta_items = [
        "• Fase 3: Descriptores Hu, HOG, LBP, SIFT + SVM / Random Forest.",
        "• Fase 4: Template Matching, Hough, fine-tuning YOLOv8-seg (GPU)",
        "  y evaluación de mAP, Dice ≥ 0.70 y FPS en los videos .mov.",
        "• Fase 5: EasyOCR de apoyo + consulta Backend (JSON estructurado).",
    ]
    add_textbox(s8, 8.16, 4.30, 4.55, 2.10, "\n".join(ruta_items), font_size=10.5, bold=False, color=WHITE)

    add_footer_conclusion(s8, "Conclusión general: Entrega 1 completada (2 cuadernos .ipynb/.html, 14 máscaras, 14 recortes) lista para escalar a reconocimiento y YOLO.")

    PPTX_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(PPTX_PATH))


# ----------------------------------------------------------------------
# Generacion de la presentacion web interactiva autocontenida (.html)
# ----------------------------------------------------------------------
def img_b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("ascii")


def build_html(figs: dict[str, Path]) -> None:
    b = {k: img_b64(v) for k, v in figs.items()}

    def header_html(phase: str, title: str, speaker: str, num: int) -> str:
        return f"""
        <header class="s-header">
          <div>
            <div class="s-phase">{html.escape(phase)}</div>
            <h2 class="s-title">{html.escape(title)}</h2>
          </div>
          <div class="s-speaker">{html.escape(speaker)} · {num}/8</div>
        </header>"""

    def kpis_html(items: list[tuple[str, str, str]]) -> str:
        cards = []
        for val, lbl, cls in items:
            cards.append(f'<div class="kpi {cls}"><div class="kpi-val">{html.escape(val)}</div><div class="kpi-lbl">{html.escape(lbl)}</div></div>')
        return f'<div class="kpi-row cols-{len(items)}">{"".join(cards)}</div>'

    def card_img(caption: str, key: str, extra_cls: str = "") -> str:
        return f"""
        <div class="img-card {extra_cls}">
          <div class="card-cap">{html.escape(caption)}</div>
          <div class="card-img-wrap"><img src="data:image/png;base64,{b[key]}" alt="{html.escape(caption)}"></div>
        </div>"""

    def footer_html(text: str) -> str:
        return f'<footer class="s-footer">{html.escape(text)}</footer>'

    slides_html = [
        # Slide 1
        f"""
        <section class="slide active slide-cover">
          <div class="cover-accent"></div>
          <div class="cover-left">
            <div class="cover-uni">UNIVERSIDAD POLITÉCNICA SALESIANA · VISIÓN POR COMPUTADOR</div>
            <h1 class="cover-h1">Reconocimiento Inteligente<br>de Productos en Retail</h1>
            <p class="cover-sub">Entrega 1 (Fases 1 y 2) · Periodo 69 · Docente: Ing. Remigio Hurtado</p>
            <div class="cover-cards">
              <div class="cover-pill"><span>PROBLEMA</span><p>Auditoría manual en góndolas con reflejos, baja luz y marcas similares genera errores de stock.</p></div>
              <div class="cover-pill"><span>ALCANCE (3 CLASES FOCO)</span><p>Chocapic · Aceite Palma de Oro · Galleta Amor + respaldo público Grocery Store Dataset.</p></div>
              <div class="cover-pill"><span>METAS VERIFICABLES</span><p>0 duplicados SHA-256 · Estandarización reproducible · Segmentación clásica medida con Dice/IoU.</p></div>
            </div>
            <div class="cover-team">Equipo: Patricio Lucero (1–2) · Bryam Mejía (3–4) · Fernando Mejía (5–6) · Erick Salinas (7–8)</div>
          </div>
          <div class="cover-right">
            <img src="data:image/png;base64,{b['s1_productos']}" alt="3 productos foco">
          </div>
        </section>""",
        # Slide 2
        f"""
        <section class="slide">
          {header_html("Fase 1 · 1.2–1.3 Construcción de Datasets", "Dataset Público + Dataset Propio Limpio y Videos", "Patricio Lucero", 2)}
          <div class="s-body">
            {kpis_html([("5.421 imgs", "Grocery Store Dataset (81 clases)", "steel"), ("48 imgs", "Dataset propio (0 dup. SHA-256)", "teal"), ("2 videos", ".mov en estante (1080×1920, 30 fps)", "gold"), ("5 tomas", "Baja luz (luma < 60) conservadas", "crimson")])}
            <div class="grid-2 r-45-55">
              {card_img("Dataset público seleccionado: Grocery Store Dataset", "s2_publico")}
              {card_img("Dataset propio: distribución, nitidez (Laplaciano) y videos .mov", "s2_propio")}
            </div>
            {footer_html("Conclusión: Base curada y trazable sin duplicados (EXIF corregido); brechas reales detectadas (baja luz) se abordan en Fase 2.")}
          </div>
        </section>""",
        # Slide 3
        f"""
        <section class="slide">
          {header_html("Fase 1 · 1.4.1–1.4.2 Representación", "Resolución Espacial, Profundidad (24 bpp) e Histogramas RGB", "Bryam Mejía", 3)}
          <div class="s-body">
            {kpis_html([("184×275 → 4032×3024", "Rango espacial (web vs. móvil 12.2 MP)", "steel"), ("uint8 · 24 bpp", "8 bits/canal y rango dinámico [0, 255]", "teal"), ("Firmas RGB", "Amarillo (R,G > B) vs. Rojo dominante", "gold")])}
            <div class="grid-2 r-44-56">
              {card_img("Dispersión de resoluciones (48 imágenes por producto)", "s3_resoluciones")}
              {card_img("Muestras representativas e histogramas R / G / B", "s3_rgb")}
            </div>
            {footer_html("Conclusión: La disparidad espacial exige letterbox preservando aspecto; en RGB el brillo altera los 3 canales ante sombras.")}
          </div>
        </section>""",
        # Slide 4
        f"""
        <section class="slide">
          {header_html("Fase 1 · 1.4.3 Espacios de Color", "Comparativa Escala de Grises vs. RGB vs. HSV", "Bryam Mejía", 4)}
          <div class="s-body">
            <div class="grid-2 r-61-39 tall">
              {card_img("Descomposición visual sobre las 3 imágenes representativas", "s4_espacios")}
              <div class="col-stack">
                {card_img("Solapamiento en Gris vs. Separación en Matiz H", "s4_hue", "grow-img")}
                <div class="info-box">
                  <div class="card-cap">Evidencia cuantitativa (píxeles saturados S &gt; 80)</div>
                  <div class="kv-row"><span class="k-gold">Aceite Palma de Oro:</span><span>91.5 % en banda amarilla (H ∈ [15, 38])</span></div>
                  <div class="kv-row"><span class="k-crim">Chocapic / Galleta Amor:</span><span>86.5 % y 67.4 % en rojo/fucsia</span></div>
                  <div class="kv-row"><span class="k-slate">Escala de Grises:</span><span>Medias solapadas (107.8–114.1) → solo bordes</span></div>
                </div>
              </div>
            </div>
            {footer_html("Conclusión: HSV es el espacio óptimo al aislar el brillo en V (para CLAHE) y separar cromáticamente los productos en H y S.")}
          </div>
        </section>""",
        # Slide 5
        f"""
        <section class="slide">
          {header_html("Fase 2 · 2.1–2.2 Anotación y Preprocesamiento", "Máscaras Verificadas, CLAHE en V y Filtros de Ruido", "Fernando Mejía", 5)}
          <div class="s-body">
            <div class="pipe-banner">Pipeline óptimo: &nbsp; Letterbox 384×384 (padding reflectante) &rarr; CLAHE en V (HSV, clip=2.0) &rarr; Gaussiano 3×3 (σ=0.8) &rarr; Normalización [0, 1]</div>
            <div class="grid-2 r-47-53 med">
              {card_img("2.1 Verificación de 14 máscaras GT y BBoxes (7 val + 7 test)", "s5_mascaras")}
              {card_img("2.2 CLAHE en toma subexpuesta y comparativa de filtros", "s5_clahe_filtros")}
            </div>
            {footer_html("Conclusión: CLAHE eleva la entropía (5.81 → 6.67 bits) con 0% de saturación; Gaussiano 3×3 logra mejor PSNR (26.12 dB) y SSIM (0.882).")}
          </div>
        </section>""",
        # Slide 6
        f"""
        <section class="slide">
          {header_html("Fase 2 · 2.4 y 2.3 Split sin Fuga y Augmentation", "División 70 / 15 / 15 Previa y Data Augmentation (5× en train)", "Fernando Mejía", 6)}
          <div class="s-body">
            {kpis_html([("34 / 7 / 7", "Split 70.8% train · 14.6% val · 14.6% test", "steel"), ("0 fuga de datos", "Separación de sesiones Coral vs. Supermaxi", "green"), ("34 → 204 imgs", "5 transformaciones solo en train (val/test intactos)", "gold")])}
            <div class="grid-2 r-41-59">
              {card_img("2.4 Distribución por producto y sesión", "s6_split")}
              {card_img("2.3 Cinco transformaciones moderadas aplicadas solo a train", "s6_aug")}
            </div>
            {footer_html("Conclusión: Dividir antes de aumentar evita data leakage; el aumento 5× robustece train ante luz, giro, escala, oclusión y desenfoque.")}
          </div>
        </section>""",
        # Slide 7
        f"""
        <section class="slide">
          {header_html("Fase 2 · 2.5 Segmentación Clásica", "Pipeline Lab/HSV + Morfología + Canny y Evaluación Dice / IoU", "Erick Salinas", 7)}
          <div class="s-body">
            {kpis_html([("0.6641 vs. 0.5454", "Dice en val (Optimizado vs. Baseline)", "steel"), ("0.6784 vs. 0.6660", "Dice en test (IoU 0.5771 vs. 0.5615)", "teal"), ("0.95 – 0.99", "Dice en catálogo / fondo uniforme (n=6)", "green"), ("0.34 – 0.57", "Dice en escenas reales de góndola (n=8)", "crimson")])}
            <div class="grid-2 r-60-40">
              {card_img("Paso a paso: Preproc. → Umbral Lab/HSV → Morfología → Canny → Pred vs. GT", "s7_paso")}
              {card_img("Galería de los 14 recortes ROI generados", "s7_recortes")}
            </div>
            {footer_html("Conclusión: El pipeline Lab/HSV + morfología + Canny supera al baseline en Grises y extrae 14 recortes limpios en catálogo/aislado.")}
          </div>
        </section>""",
        # Slide 8
        f"""
        <section class="slide">
          {header_html("Cierre Entrega 1 · Análisis Crítico y Siguiente Etapa", "Límites de la Segmentación Clásica y Ruta a la Entrega 2", "Erick Salinas", 8)}
          <div class="s-body">
            <div class="grid-2 r-60-40 tall">
              {card_img("Comparativa visual: éxito en catálogo vs. fallos reales (rojo=Pred, verde=GT)", "s8_fallos")}
              <div class="col-stack">
                <div class="info-box top-crimson">
                  <div class="card-cap k-crim">Limitaciones clásicas observadas</div>
                  <ul>
                    <li>Góndolas densas: agrupa marcas vecinas de color cálido.</li>
                    <li>Transparencia: botella Criollo adyacente comparte tono dorado.</li>
                    <li>Reflejos plásticos: cortan bordes Canny y saturación S.</li>
                    <li>Mejora: capturas individuales + Watershed con marcadores.</li>
                  </ul>
                </div>
                <div class="info-box dark-card top-gold">
                  <div class="card-cap k-gold">Hoja de ruta · Entrega 2</div>
                  <ul>
                    <li><strong>Fase 3:</strong> Descriptores Hu, HOG, LBP, SIFT + SVM / Random Forest.</li>
                    <li><strong>Fase 4:</strong> Template Matching, Hough, YOLOv8-seg (GPU) y mAP / Dice ≥ 0.70 / FPS en videos .mov.</li>
                    <li><strong>Fase 5:</strong> EasyOCR de apoyo + Backend (JSON estructurado).</li>
                  </ul>
                </div>
              </div>
            </div>
            {footer_html("Conclusión general: Entrega 1 completada (2 cuadernos .ipynb/.html, 14 máscaras, 14 recortes) lista para escalar a reconocimiento y YOLO.")}
          </div>
        </section>""",
    ]

    doc = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>Presentación Entrega 1 — Proyecto Integrador Visión por Computador</title>
  <style>
    * {{ box-sizing: border-box; }}
    html, body {{ margin: 0; padding: 0; width: 100%; height: 100%; background: #0b1626; font-family: "Segoe UI", Arial, sans-serif; overflow: hidden; }}
    .stage {{ position: relative; width: 100vw; height: 100vh; display: flex; align-items: center; justify-content: center; }}
    .deck {{ position: relative; width: 1280px; height: 720px; transform-origin: center center; box-shadow: 0 24px 60px rgba(0,0,0,0.55); border-radius: 8px; overflow: hidden; }}
    .slide {{ position: absolute; inset: 0; background: #f8fafc; display: none; flex-direction: column; }}
    .slide.active {{ display: flex; }}

    /* Cover */
    .slide-cover {{ background: #0f2744; color: #ffffff; flex-direction: row; padding: 36px 40px 36px 52px; gap: 32px; }}
    .cover-accent {{ position: absolute; left: 0; top: 0; bottom: 0; width: 14px; background: #e09f3e; }}
    .cover-left {{ flex: 1.45; display: flex; flex-direction: column; justify-content: space-between; }}
    .cover-right {{ flex: 1; display: flex; align-items: center; justify-content: center; }}
    .cover-right img {{ max-width: 100%; max-height: 100%; object-fit: contain; border-radius: 8px; }}
    .cover-uni {{ color: #e09f3e; font-size: 13px; font-weight: 700; letter-spacing: 1px; }}
    .cover-h1 {{ margin: 6px 0 6px; font-size: 40px; line-height: 1.12; font-weight: 800; }}
    .cover-sub {{ margin: 0 0 12px; color: #cbd5e1; font-size: 16px; }}
    .cover-cards {{ display: flex; flex-direction: column; gap: 12px; }}
    .cover-pill {{ background: #1b365d; border: 1px solid #2c7da0; border-radius: 8px; padding: 11px 16px; }}
    .cover-pill span {{ color: #e09f3e; font-size: 11px; font-weight: 700; letter-spacing: 0.8px; display: block; margin-bottom: 3px; }}
    .cover-pill p {{ margin: 0; font-size: 14.5px; color: #ffffff; line-height: 1.3; }}
    .cover-team {{ font-size: 13.5px; font-weight: 700; color: #e2e8f0; margin-top: 8px; }}

    /* Standard slide */
    .s-header {{ background: #0f2744; border-bottom: 4px solid #e09f3e; padding: 11px 36px; display: flex; align-items: center; justify-content: space-between; flex-shrink: 0; }}
    .s-phase {{ color: #e09f3e; font-size: 11px; font-weight: 700; letter-spacing: 0.9px; text-transform: uppercase; }}
    .s-title {{ margin: 2px 0 0; color: #ffffff; font-size: 24px; font-weight: 700; }}
    .s-speaker {{ background: #1b365d; border: 1px solid #2c7da0; color: #ffffff; padding: 7px 16px; border-radius: 8px; font-size: 13.5px; font-weight: 700; white-space: nowrap; }}

    .s-body {{ flex: 1; padding: 14px 36px 14px; display: flex; flex-direction: column; gap: 11px; min-height: 0; }}
    .kpi-row {{ display: grid; gap: 14px; flex-shrink: 0; }}
    .kpi-row.cols-3 {{ grid-template-columns: repeat(3, 1fr); }}
    .kpi-row.cols-4 {{ grid-template-columns: repeat(4, 1fr); }}
    .kpi {{ background: #ffffff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 8px 14px 8px 18px; position: relative; overflow: hidden; }}
    .kpi::before {{ content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 6px; background: #1b365d; }}
    .kpi.teal::before {{ background: #2c7da0; }} .kpi.teal .kpi-val {{ color: #2c7da0; }}
    .kpi.gold::before {{ background: #e09f3e; }} .kpi.gold .kpi-val {{ color: #c9831d; }}
    .kpi.crimson::before {{ background: #d90429; }} .kpi.crimson .kpi-val {{ color: #d90429; }}
    .kpi.green::before {{ background: #15803d; }} .kpi.green .kpi-val {{ color: #15803d; }}
    .kpi-val {{ font-size: 21px; font-weight: 800; color: #1b365d; line-height: 1.15; }}
    .kpi-lbl {{ font-size: 12px; color: #475569; margin-top: 2px; }}

    .pipe-banner {{ background: #fffbeb; border: 1.5px solid #e09f3e; border-radius: 8px; padding: 10px 16px; font-size: 14.5px; font-weight: 700; color: #0f2744; text-align: center; flex-shrink: 0; }}

    .grid-2 {{ display: grid; gap: 16px; flex: 1; min-height: 0; }}
    .r-45-55 {{ grid-template-columns: 45fr 55fr; }}
    .r-44-56 {{ grid-template-columns: 44fr 56fr; }}
    .r-61-39 {{ grid-template-columns: 61fr 39fr; }}
    .r-47-53 {{ grid-template-columns: 47fr 53fr; }}
    .r-41-59 {{ grid-template-columns: 41fr 59fr; }}
    .r-60-40 {{ grid-template-columns: 60fr 40fr; }}

    .img-card {{ background: #ffffff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 9px 12px; display: flex; flex-direction: column; min-height: 0; }}
    .card-cap {{ font-size: 13px; font-weight: 700; color: #1b365d; margin-bottom: 6px; flex-shrink: 0; }}
    .card-img-wrap {{ flex: 1; display: flex; align-items: center; justify-content: center; min-height: 0; }}
    .card-img-wrap img {{ max-width: 100%; max-height: 100%; object-fit: contain; }}

    .col-stack {{ display: flex; flex-direction: column; gap: 12px; min-height: 0; }}
    .grow-img {{ flex: 1; }}
    .info-box {{ background: #ffffff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 11px 14px; font-size: 12.5px; color: #1e293b; }}
    .info-box ul {{ margin: 4px 0 0; padding-left: 18px; line-height: 1.45; }}
    .dark-card {{ background: #0f2744; border-color: #2c7da0; color: #ffffff; flex: 1; }}
    .top-crimson {{ border-top: 5px solid #d90429; }}
    .top-gold {{ border-top: 5px solid #e09f3e; }}
    .kv-row {{ display: flex; gap: 6px; margin-top: 5px; font-size: 12px; }}
    .k-gold {{ color: #c9831d; font-weight: 700; white-space: nowrap; }}
    .k-crim {{ color: #d90429; font-weight: 700; white-space: nowrap; }}
    .k-slate {{ color: #475569; font-weight: 700; white-space: nowrap; }}
    .dark-card .k-gold {{ color: #e09f3e; }}

    .s-footer {{ background: #eff6ff; border: 1.5px solid #2c7da0; border-radius: 8px; padding: 9px 16px; color: #0f2744; font-size: 13px; font-weight: 700; flex-shrink: 0; }}

    /* Controls */
    .controls {{ position: fixed; bottom: 14px; right: 18px; display: flex; align-items: center; gap: 8px; background: rgba(15, 39, 68, 0.88); color: #ffffff; padding: 6px 12px; border-radius: 999px; border: 1px solid #2c7da0; font-size: 13px; z-index: 20; }}
    .controls button {{ background: #1b365d; color: #ffffff; border: 1px solid #2c7da0; border-radius: 6px; padding: 4px 10px; cursor: pointer; font-weight: 700; }}
    .controls button:hover {{ background: #2c7da0; }}

    @media print {{
      @page {{ size: 1280px 720px; margin: 0; }}
      html, body {{ overflow: visible; background: #ffffff; }}
      .stage {{ display: block; width: auto; height: auto; }}
      .deck {{ width: 1280px; height: auto; transform: none !important; box-shadow: none; }}
      .slide {{ position: relative; width: 1280px; height: 720px; display: flex !important; page-break-after: always; break-after: page; }}
      .controls {{ display: none !important; }}
    }}
  </style>
</head>
<body>
  <div class="stage">
    <div class="deck" id="deck">
      {''.join(slides_html)}
    </div>
  </div>
  <div class="controls">
    <button onclick="go(-1)">&larr;</button>
    <span id="counter">1 / 8</span>
    <button onclick="go(1)">&rarr;</button>
    <button onclick="toggleFS()">Pantalla completa</button>
  </div>
  <script>
    const slides = Array.from(document.querySelectorAll('.slide'));
    const deck = document.getElementById('deck');
    const counter = document.getElementById('counter');
    let idx = 0;

    function fitDeck() {{
      const s = Math.min(window.innerWidth / 1280, window.innerHeight / 720) * 0.97;
      deck.style.transform = `scale(${{s}})`;
    }}
    function show(n) {{
      idx = Math.max(0, Math.min(slides.length - 1, n));
      slides.forEach((el, i) => el.classList.toggle('active', i === idx));
      counter.textContent = `${{idx + 1}} / ${{slides.length}}`;
    }}
    function go(d) {{ show(idx + d); }}
    function toggleFS() {{
      if (!document.fullscreenElement) document.documentElement.requestFullscreen();
      else document.exitFullscreen();
    }}
    window.addEventListener('resize', fitDeck);
    window.addEventListener('keydown', (e) => {{
      if (e.key === 'ArrowRight' || e.key === 'PageDown' || e.key === ' ') go(1);
      else if (e.key === 'ArrowLeft' || e.key === 'PageUp') go(-1);
      else if (e.key.toLowerCase() === 'f') toggleFS();
    }});
    fitDeck();
    show(0);
  </script>
</body>
</html>
"""
    HTML_PATH.parent.mkdir(parents=True, exist_ok=True)
    HTML_PATH.write_text(doc, encoding="utf-8")


def main() -> None:
    print("Generando activos visuales para la presentacion...")
    figs = prepare_figures()
    print(f"Figuras generadas en {FIG_DIR}: {len(figs)}")
    build_pptx(figs)
    print(f"PowerPoint generado: {PPTX_PATH} ({PPTX_PATH.stat().st_size / 1024:.1f} KB)")
    build_html(figs)
    print(f"HTML generado: {HTML_PATH} ({HTML_PATH.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
