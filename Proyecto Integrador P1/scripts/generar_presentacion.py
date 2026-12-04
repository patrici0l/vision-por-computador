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




# Las dos versiones comparten textos, imágenes y orden de exposición.
SLIDES = [
    ("Entrega 1 · Visión por computador", "¿Dónde termina un producto y empieza el siguiente?",
     [("fig_s1_productos.png", "Aceite Palma de Oro · Chocapic · Galletas Amor")],
     "Tres productos en un estante",
     "Señala dos envases contiguos. Para reconocer uno, primero necesitamos separarlo del fondo. En esta entrega evaluamos ese primer paso."),
    ("Fase 1 · Adquisición", "Del catálogo al supermercado",
     [("fig_s2_publico.png", "Grocery Store Dataset · 5.421 imágenes"),
      ("fig_s2_propio_videos.png", "32 fotos propias · 16 de catálogo · 2 videos")],
     "¿Qué cambia cuando el fondo es un estante?",
     "Compara una imagen pública con un fotograma real. Explica la diferencia entre las imágenes reunidas para los tres productos y el conjunto público de referencia."),
    ("Fase 1 · Representación", "La misma escena, canal por canal",
     [("fig_s3_resoluciones.png", "Resoluciones de cámara y catálogo"),
      ("fig_s3_canales_rgb.png", "Rojo · verde · azul")],
     "Tres canales de 8 bits por píxel",
     "Escoge una foto del aceite. Sigue un canal hasta su histograma y explica dónde se concentran sus intensidades. Las fotos de cámara y catálogo también difieren en tamaño."),
    ("Fase 1 · Color", "¿Qué se pierde al pasar a gris?",
     [("fig_s4_espacios.png", "De RGB a gris y HSV"),
      ("fig_s4_hist_hue.png", "Matiz y saturación de los tres productos")],
     "El amarillo distingue al aceite; el rojo aparece en dos empaques",
     "Compara el aceite y el cereal en gris. Después señala cómo cambia el histograma de matiz. Las dos marcas de empaque rojizo ilustran el límite de separar productos solo por color."),
    ("Fase 2 · Preprocesamiento", "Cómo recuperamos detalle en las sombras",
     [("fig_s5_mascaras.png", "14 máscaras de referencia"),
      ("fig_s5_clahe_filtros.png", "Contraste local con CLAHE · suavizado gaussiano")],
     "Una foto oscura, antes y después",
     "Señala primero el contorno anotado. En la comparación de contraste, muestra qué detalle se recupera con CLAHE y por qué interesa conservar los bordes al suavizar."),
    ("Fase 2 · Preparación", "Primero dividimos las fotos. Después las aumentamos.",
     [("fig_s6_split.png", "34 entrenamiento · 7 validación · 7 prueba"),
      ("fig_s6_augmentation.png", "Cinco variaciones por foto de entrenamiento")],
     "34 originales → 204 con sus variantes",
     "Sigue una imagen a través de los cambios de luz, giro, escala, oclusión y desenfoque. Validación y prueba conservan sus originales. Hay sesiones compartidas entre particiones."),
    ("Fase 2 · Segmentación", "¿Cuánto coincide el recorte con la máscara?",
     [("fig_s7_paso_a_paso.png", "Del color al contorno"),
      ("fig_s7_recortes.png", "14 recortes evaluados")],
     "Dice inicial → optimizado     Validación  0,5454 → 0,6641     Prueba  0,6660 → 0,6784",
     "Señala una predicción y su máscara de referencia. Dice mide coincidencia entre áreas. La mejora en validación fue más marcada que en las siete imágenes de prueba."),
    ("Resultados · Demo en vivo", "El fondo cambia el resultado",
     [("fig_s8_exito_vs_fallo.png", "Verde: referencia · Rojo: contorno obtenido")],
     "Dice medio · Catálogo  0,978   /   Fotos propias  0,441",
     "Compara el contorno en un fondo uniforme con el de una góndola. Después abre la demo y pausa un video: muestra original, máscara HSV y cajas. Cada caja delimita una región de color. El método del video es una demostración simplificada; los valores Dice corresponden a las fotos anotadas."),
]



def build_presentations():
    from PIL import ImageOps
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(SLIDE_W_IN), Inches(SLIDE_H_IN)
    cream, ink, muted = "FFFFFF", "222222", "555555"
    green, lime, white = "444444", "505050", "FFFFFF"
    sections = []
    def css(x,y,w,h):
        return f'position:absolute;left:{x/SLIDE_W_IN*100:.4f}%;top:{y/7.5*100:.4f}%;width:{w/SLIDE_W_IN*100:.4f}%;height:{h/7.5*100:.4f}%;'
    def block(x,y,w,h,color):
        add_rect(slide,x,y,w,h,RGBColor.from_string(color))
        elements.append(f'<div style="{css(x,y,w,h)}background:#{color}"></div>')
    def txt(x,y,w,h,value,size=18,color=ink,bold=False):
        add_textbox(slide,x,y,w,h,value,size,bold,RGBColor.from_string(color))
        elements.append(f'<div style="{css(x,y,w,h)}font-size:{size/9.6:.3f}cqw;color:#{color};font-weight:{700 if bold else 400}">{html.escape(value)}</div>')
    def picture(path,x,y,w,h,crop=False):
        with Image.open(path) as source:
            im=ImageOps.exif_transpose(source).convert("RGB")
            if crop:
                im=ImageOps.fit(im,(round(w*155),round(h*155)),centering=(.5,.48))
            else:
                ratio=min(w/im.width,h/im.height)
                iw,ih=im.size
                x+=(w-iw*ratio)/2; y+=(h-ih*ratio)/2
                w,h=iw*ratio,ih*ratio
            im.thumbnail((2000,1500))
            data=io.BytesIO()
            im.save(data,format="JPEG",quality=93)
        slide.shapes.add_picture(io.BytesIO(data.getvalue()), Inches(x), Inches(y), Inches(w), Inches(h))
        encoded=base64.b64encode(data.getvalue()).decode()
        elements.append(f'<img alt="{html.escape(path.stem)}" style="{css(x,y,w,h)}" src="data:image/jpeg;base64,{encoded}">')
    def fig(n,x,y,w,h):
        picture(FIG_DIR/SLIDES[i-1][2][n][0],x,y,w,h)
    def logo(x, y, w):
        path = ROOT.parent / "practica1/logo_ups.png"
        with Image.open(path) as artwork:
            h = w * artwork.height / artwork.width
        slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        elements.append(f'<img alt="Universidad Politécnica Salesiana" style="{css(x,y,w,h)}" src="data:image/png;base64,{encoded}">')
    def heading(title):
        block(.52,.32,.09,.24,"CCCCCC")
        txt(.72,.25,9.4,.36,phase.upper(),13,green,True)
        logo(11.38,.16,1.41)
        txt(.52,.74,12.3,.78,title,33,ink,True)
    def panel(x,y,w,h):
        block(x,y,w,h,white)
    def raw(cls,name): return ROOT/"data/propio/imagenes"/cls/(cls+"_"+name+".jpg")
    for i,(phase,title,_,_,note) in enumerate(SLIDES,1):
        slide=deck.slides.add_slide(deck.slide_layouts[6])
        elements=[]
        block(0,0,SLIDE_W_IN,7.5,cream)
        if i==1:
            block(0,0,13.333,1.20,white)
            logo(.54,.19,2.62)
            txt(8.35,.25,4.46,.31,"CARRERA DE COMPUTACIÓN",13,green,True)
            txt(8.35,.63,4.46,.35,"Visión por Computador",16,ink)
            block(0,1.20,7.22,6.30,"F4F4F4")
            picture(raw("chocapic","estante_04"),7.22,1.20,6.11,6.30,True)
            block(0,1.20,13.333,.045,"CCCCCC")
            txt(.56,1.69,6.0,.42,"PROYECTO INTEGRADOR   /   ENTREGA 1",14,lime,True)
            txt(.54,2.27,6.25,2.16,"Sistema inteligente de reconocimiento de productos en imágenes y video para retail",30,ink,True)
            txt(.57,4.56,6.11,.63,"Fases 1 y 2 · Adquisición y segmentación clásica",16,ink)
            block(.59,5.40,5.99,.016,"CCCCCC")
            txt(.56,5.64,5.94,.32,"INTEGRANTES",12,lime,True)
            txt(.56,6.03,6.05,.74,"Patricio Lucero  ·  Bryam Mejía\nFernando Mejía  ·  Erick Salinas",16,ink)
            txt(.56,6.98,6.14,.37,"Docente: Ing. Remigio Hurtado",14,ink)
            note="¿Dónde termina un producto y empieza el siguiente? " + note
        elif i==2:
            heading("Dos fuentes, dos formas de ver el producto")
            for j,(x,tag,num,desc) in enumerate([(.53,"CONJUNTO PÚBLICO","5.421","imágenes de Grocery Store Dataset"),(6.77,"CONJUNTO DEL PROYECTO","48","imágenes de los tres productos")]):
                panel(x,1.75,6.02,5.27)
                txt(x+.18,1.93,5.65,.35,tag,13,green,True)
                txt(x+.17,2.37,2.0,.82,num,38,ink,True)
                txt(x+2.28,2.45,3.46,.78,desc,17,muted)
                fig(j,x+.15,3.29,5.72,3.08)
            txt(7,6.44,5.6,.46,"32 fotos propias · 16 de catálogo · 2 videos",15,green,True)
        elif i==3:
            heading("Cada canal cuenta una parte de la escena")
            panel(.52,1.68,7.23,5.41); fig(1,.74,1.82,6.79,5.04)
            txt(8.04,1.92,4.83,.72,"24 bits por píxel",30,green,True)
            txt(8.07,2.76,4.65,.72,"Rojo, verde y azul: 8 bits por canal.",19,muted)
            panel(8.03,3.62,4.77,2.35); fig(0,8.12,3.69,4.58,2.20)
            txt(8.05,6.15,4.7,.83,"La cámara y el catálogo aportan resoluciones distintas.",17)
        elif i==4:
            heading("En gris, el aceite y el cereal se parecen")
            panel(.52,1.65,7.37,4.72);fig(0,.64,1.78,7.12,4.45)
            panel(8.06,1.65,4.74,4.72);fig(1,8.19,1.84,4.47,4.22)
            block(.52,6.48,12.28,.66,"F4F4F4")
            txt(.76,6.61,11.85,.42,"HSV revela el amarillo del aceite. El rojo sigue apareciendo en los dos empaques.",17,ink,True)
        elif i==5:
            heading("Recuperar detalle sin borrar el borde")
            panel(.52,1.68,7.05,5.40);fig(1,.67,1.84,6.75,5.01)
            txt(7.92,1.78,4.9,.37,"CHOCAPIC  /  TOMA SUBEXPUESTA",13,green,True)
            txt(7.91,2.36,4.9,.74,"5,81 → 6,67",34,ink,True)
            txt(7.94,3.18,4.8,.85,"bits de entropía al ajustar el contraste con CLAHE",18,muted)
            fig(0,7.86,4.33,4.97,1.42)
            txt(7.95,5.97,4.77,.86,"14 máscaras de referencia para comprobar los contornos.",17)
        elif i==6:
            heading("Las variaciones salen del entrenamiento")
            block(.52,1.71,4.03,5.36,"F4F4F4")
            txt(.77,2.04,3.54,.39,"ENTRENAMIENTO",14,lime,True)
            txt(.76,2.72,3.66,.88,"34 → 204",34,ink,True)
            txt(.79,3.77,3.48,1.14,"Cada original aporta cinco variaciones.",21,ink)
            txt(.79,5.55,3.47,1.08,"7 para validación\n7 para prueba",17,lime,True)
            panel(4.70,1.71,8.10,5.36)
            fig(1,4.84,1.82,7.84,3.40)
            fig(0,4.86,5.25,4.24,1.57)
            txt(9.30,5.38,3.14,1.32,"Hay sesiones de captura compartidas entre particiones.",15,muted)
        elif i==7:
            heading("El ajuste mejora más en validación")
            panel(.52,1.65,7.02,5.43)
            fig(0,.67,1.76,6.71,3.53);fig(1,.69,5.36,6.65,1.49)
            txt(7.91,1.83,4.9,.4,"COINCIDENCIA DE MÁSCARAS · DICE",13,green,True)
            for y,label,a,b in [(2.53,"Validación",.5454,.6641),(4.70,"Prueba",.6660,.6784)]:
                txt(7.91,y,4.70,.43,label,21,ink,True)
                for k,(method,v,c) in enumerate([("Inicial",a,"ABABAB"),("Ajustado",b,green)]):
                    yy=y+.60+k*.55
                    txt(7.93,yy,1.18,.35,method,14,muted)
                    block(9.14,yy+.09,v*3.48,.18,c)
                    txt(11.57,yy-.03,1.22,.40,f"{v:.4f}".replace(".",","),16,ink,True)
        else:
            block(0,0,SLIDE_W_IN,7.5,"F4F4F4")
            txt(.52,.37,5.32,.42,"RESULTADOS  /  DEMO EN VIVO",14,lime,True)
            txt(.50,1.06,5.38,1.48,"El fondo cambia\nel resultado",35,ink,True)
            txt(.54,2.94,5.08,.52,"Dice medio por entorno",19,ink)
            txt(.53,3.66,5.27,.60,"0,978   Catálogo",25,lime,True)
            txt(.53,4.39,5.28,.68,"0,441   Fotos propias",25,ink,True)
            txt(.55,5.73,5.02,1.18,"En vivo: pausa el video.\n¿La caja encierra un solo envase?",19,ink)
            panel(6.03,.49,6.81,6.54)
            fig(0,6.14,.68,6.59,5.84)
            txt(6.38,6.55,6.2,.36,"Verde: referencia   /   Rojo: contorno obtenido",14,muted)
        if i > 1:
            block(.52,7.34,12.28,.025,"DDDDDD")
            block(.52,7.34,12.28*i/len(SLIDES),.025,"777777")
        slide.notes_slide.notes_text_frame.text=note
        sections.append("<section>"+"".join(elements)+"</section>")
    deck.save(PPTX_PATH)
    page="""<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Separar productos en el estante</title><style>*{box-sizing:border-box}body{margin:0;background:#202020;font-family:'Segoe UI',Arial,sans-serif;display:grid;place-items:center;height:100dvh;grid-template-rows:1fr auto}article{width:min(100vw,calc((100dvh - 46px)*16/9));aspect-ratio:16/9;container-type:inline-size;position:relative}section{display:none;position:absolute;inset:0;overflow:hidden}section.active{display:block}section div{white-space:pre-line;line-height:1.13}nav{height:46px;display:flex;align-items:center;gap:15px;color:white}button{background:#333333;color:white;border:1px solid #999999;border-radius:4px;padding:5px 12px;cursor:pointer}</style><article>"""+ "".join(sections)+"</article>"+NAVIGATION
    HTML_PATH.write_text(page,encoding="utf-8")


NAVIGATION = """<nav><button aria-label="Anterior" onclick="move(-1)">←</button><span id="counter"></span><button aria-label="Siguiente" onclick="move(1)">→</button><button onclick="fullscreen()">Pantalla completa</button></nav><script>
const slides=[...document.querySelectorAll('section')];let i=0;
function move(d){i=Math.max(0,Math.min(i+d,slides.length-1));slides.forEach((s,n)=>s.classList.toggle('active',n===i));document.getElementById('counter').textContent=(i+1)+' / '+slides.length}
function fullscreen(){if(document.fullscreenElement)document.exitFullscreen();else document.documentElement.requestFullscreen()}
onkeydown=e=>{if(e.target.tagName==='BUTTON'&&e.key===' ')return;if(['ArrowRight','PageDown',' '].includes(e.key)){e.preventDefault();move(1)}if(['ArrowLeft','PageUp'].includes(e.key)){e.preventDefault();move(-1)}if(e.key.toLowerCase()==='f')fullscreen()};move(0)
</script></html>"""

if __name__ == "__main__":
    if not all((FIG_DIR / file).exists() for _,_,images,_,_ in SLIDES for file,_ in images):
        prepare_figures()
    build_presentations()
