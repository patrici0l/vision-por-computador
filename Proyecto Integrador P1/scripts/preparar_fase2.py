"""Genera el split estratificado 70/15/15 y las 14 mascaras binarias de referencia (Fase 2).

Uso:
    .\\.venv\\Scripts\\python.exe "Proyecto Integrador P1/scripts/preparar_fase2.py"
"""

from __future__ import annotations

import csv
import subprocess
from pathlib import Path

import cv2
import matplotlib.pyplot as plt
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
META = ROOT / "metadata"
MASK_DIR = ROOT / "data" / "anotaciones" / "mascaras"
INV_CSV = META / "inventario_propio.csv"
SPLIT_CSV = META / "split_fase2.csv"
ANOT_CSV = META / "anotaciones_fase2.csv"

REF_CUADERNO1 = {
    "aceite_oro_despensa_01",
    "chocapic_estante_04",
    "galleta_amor_estante_06",
}

VAL_IDS = {
    "aceite_oro_individual_01",
    "aceite_oro_despensa_01",
    "aceite_oro_web_02",
    "chocapic_estante_04",
    "chocapic_web_02",
    "galleta_amor_estante_06",
    "galleta_amor_web_01",
}

TEST_IDS = {
    "aceite_oro_individual_03",
    "aceite_oro_web_03",
    "chocapic_estante_03",
    "chocapic_estante_02",
    "chocapic_web_03",
    "galleta_amor_estante_01",
    "galleta_amor_web_04",
}

GIT_RESCUE_MASKS = {
    "aceite_oro_individual_01": "Proyecto Integrador P1/data/anotaciones/fase0/producto_aceite_oro_01_mask.png",
    "aceite_oro_individual_03": "Proyecto Integrador P1/data/anotaciones/fase0/producto_aceite_oro_03_mask.png",
}

WEB_CATALOG_IDS = {
    "aceite_oro_web_02": ("dark", 20),
    "aceite_oro_web_03": ("light", 10),
    "chocapic_web_02": ("light", 14),
    "chocapic_web_03": ("light", 14),
    "galleta_amor_web_01": ("light", 12),
    "galleta_amor_web_04": ("light", 12),
}

# Poligonos normalizados (x, y en [0, 1]) trazados sobre las escenas reales
SCENE_POLYGONS: dict[str, list[list[tuple[float, float]]]] = {
    "aceite_oro_despensa_01": [
        # Botella Palma de Oro 1 (izquierda)
        [(0.215, 0.175), (0.285, 0.175), (0.290, 0.235), (0.348, 0.360), (0.352, 0.925), (0.330, 0.950), (0.220, 0.950), (0.195, 0.925), (0.190, 0.360), (0.215, 0.235)],
        # Botella Palma de Oro 2 (centro-izquierda)
        [(0.385, 0.172), (0.455, 0.172), (0.458, 0.235), (0.505, 0.360), (0.505, 0.925), (0.485, 0.948), (0.375, 0.948), (0.352, 0.920), (0.352, 0.360), (0.382, 0.235)],
        # Botella Palma de Oro 3 (derecha, excluyendo Aceite Criollo al medio)
        [(0.730, 0.170), (0.800, 0.170), (0.800, 0.235), (0.835, 0.365), (0.822, 0.915), (0.790, 0.938), (0.680, 0.938), (0.655, 0.910), (0.655, 0.365), (0.725, 0.235)],
    ],
    "chocapic_estante_04": [
        [(0.193, 0.210), (0.782, 0.210), (0.785, 0.778), (0.197, 0.785)],
    ],
    "galleta_amor_estante_06": [
        [(0.245, 0.508), (0.755, 0.210), (0.878, 0.495), (0.372, 0.782), (0.298, 0.625)],
    ],
    "chocapic_estante_03": [
        [(0.285, 0.368), (0.735, 0.388), (0.752, 0.822), (0.282, 0.822)],
    ],
    "chocapic_estante_02": [
        # Bloques de cajas Chocapic en los 5 niveles de la gondola
        [(0.422, 0.155), (0.750, 0.130), (0.750, 0.275), (0.422, 0.285)],
        [(0.405, 0.302), (0.735, 0.292), (0.735, 0.415), (0.405, 0.422)],
        [(0.388, 0.448), (0.708, 0.445), (0.708, 0.558), (0.388, 0.562)],
        [(0.398, 0.585), (0.998, 0.592), (0.998, 0.695), (0.398, 0.688)],
        [(0.425, 0.715), (0.998, 0.730), (0.998, 0.850), (0.425, 0.818)],
    ],
    "galleta_amor_estante_01": [
        [(0.115, 0.310), (0.765, 0.175), (0.745, 0.560), (0.730, 0.900), (0.440, 0.960), (0.155, 0.650)],
    ],
}


def build_web_mask(bgr: np.ndarray, mode: str = "light", tol: int = 18) -> np.ndarray:
    """Genera mascara binaria por BFS desde las esquinas restringida al color uniforme del fondo."""
    from collections import deque

    h, w = bgr.shape[:2]
    if mode == "dark":
        is_bg_cand = np.max(bgr, axis=2) <= tol
    else:
        # Fondo blanco de catalogo: brillo alto y baja saturacion cromatica
        max_c = np.max(bgr, axis=2)
        min_c = np.min(bgr, axis=2)
        is_bg_cand = (min_c >= 255 - tol * 2) & ((max_c - min_c) <= 22)

    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for sx, sy in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        if is_bg_cand[sy, sx] and not visited[sy, sx]:
            visited[sy, sx] = True
            q.append((sy, sx))

    while q:
        y, x = q.popleft()
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_bg_cand[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    fg = (~visited).astype(np.uint8) * 255
    # Rellenar huecos internos (como el corazon blanco dentro del empaque) y limpiar ruido
    contours, _ = cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    filled = np.zeros_like(fg)
    for cnt in contours:
        if cv2.contourArea(cnt) >= 0.005 * h * w:
            cv2.drawContours(filled, [cnt], -1, 255, thickness=cv2.FILLED)
    return filled


def build_polygon_mask(shape_hw: tuple[int, int], polys: list[list[tuple[float, float]]]) -> np.ndarray:
    h, w = shape_hw
    mask = np.zeros((h, w), dtype=np.uint8)
    for poly in polys:
        pts = np.array([[int(round(x * w)), int(round(y * h))] for x, y in poly], dtype=np.int32)
        cv2.fillPoly(mask, [pts], 255)
    return mask


def main() -> None:
    with INV_CSV.open(encoding="utf-8") as f:
        inv_rows = list(csv.DictReader(f))
    assert len(inv_rows) == 48, f"Se esperaban 48 filas en {INV_CSV}, hay {len(inv_rows)}"

    split_rows = []
    by_id = {}
    for r in inv_rows:
        img_id = r["id"]
        if img_id in VAL_IDS:
            part = "val"
        elif img_id in TEST_IDS:
            part = "test"
        else:
            part = "train"
        row_out = {
            "id": img_id,
            "clase": r["clase"],
            "archivo": r["archivo"],
            "ruta_relativa": r["ruta_relativa"],
            "origen": r["origen"],
            "sesion": r["sesion"],
            "particion": part,
            "es_imagen_ref_cuaderno1": "si" if img_id in REF_CUADERNO1 else "no",
            "ancho_px": r["ancho_px"],
            "alto_px": r["alto_px"],
        }
        split_rows.append(row_out)
        by_id[img_id] = row_out

    with SPLIT_CSV.open("w", encoding="utf-8", newline="") as f:
        fields = list(split_rows[0].keys())
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(split_rows)

    MASK_DIR.mkdir(parents=True, exist_ok=True)
    eval_ids = sorted(VAL_IDS | TEST_IDS, key=lambda k: (by_id[k]["particion"], by_id[k]["clase"], k))
    anot_rows = []

    for img_id in eval_ids:
        info = by_id[img_id]
        img_path = ROOT / info["ruta_relativa"]
        bgr = cv2.imread(str(img_path))
        assert bgr is not None, f"No se pudo leer {img_path}"
        h, w_px = bgr.shape[:2]

        if img_id in GIT_RESCUE_MASKS:
            raw = subprocess.check_output(["git", "show", f"8bb05e8:{GIT_RESCUE_MASKS[img_id]}"])
            mask = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
            _, mask = cv2.threshold(mask, 127, 255, cv2.THRESH_BINARY)
            metodo = "poligono_manual_rescatado_git"
        elif img_id in WEB_CATALOG_IDS:
            mode, tol = WEB_CATALOG_IDS[img_id]
            mask = build_web_mask(bgr, mode=mode, tol=tol)
            metodo = "catalogo_fondo_uniforme_floodfill"
        elif img_id in SCENE_POLYGONS:
            mask = build_polygon_mask((h, w_px), SCENE_POLYGONS[img_id])
            metodo = "poligono_manual_escena"
        else:
            raise KeyError(f"Sin metodo de mascara para {img_id}")

        assert mask.shape == (h, w_px), f"Shape mismatch {img_id}: {mask.shape} vs {(h, w_px)}"
        ys, xs = np.where(mask > 0)
        assert len(xs) > 0, f"Mascara vacia para {img_id}"
        bx, by = int(xs.min()), int(ys.min())
        bw, bh = int(xs.max() - bx + 1), int(ys.max() - by + 1)
        area_pct = round(float((mask > 0).mean() * 100.0), 2)

        mask_rel = f"data/anotaciones/mascaras/{img_id}_mask.png"
        cv2.imwrite(str(ROOT / mask_rel), mask)

        anot_rows.append({
            "id": img_id,
            "clase": info["clase"],
            "particion": info["particion"],
            "ruta_imagen": info["ruta_relativa"],
            "ruta_mascara": mask_rel,
            "bbox_x": bx,
            "bbox_y": by,
            "bbox_w": bw,
            "bbox_h": bh,
            "area_mascara_pct": area_pct,
            "metodo_anotacion": metodo,
            "verificada": "si",
        })

    with ANOT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(anot_rows[0].keys()))
        w.writeheader()
        w.writerows(anot_rows)

    # Hoja de verificacion visual de las 14 mascaras
    fig, axes = plt.subplots(4, 4, figsize=(16, 15))
    for ax in axes.flat:
        ax.axis("off")
    for ax, r in zip(axes.flat, anot_rows):
        rgb = cv2.cvtColor(cv2.imread(str(ROOT / r["ruta_imagen"])), cv2.COLOR_BGR2RGB)
        mask = cv2.imread(str(ROOT / r["ruta_mascara"]), cv2.IMREAD_GRAYSCALE)
        overlay = rgb.copy()
        fg = mask > 0
        overlay[fg] = (overlay[fg].astype(np.float32) * 0.65 + np.array([0, 220, 90]) * 0.35).astype(np.uint8)
        cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(overlay, cnts, -1, (255, 220, 0), max(2, rgb.shape[1] // 250))
        x, y, bw, bh = r["bbox_x"], r["bbox_y"], r["bbox_w"], r["bbox_h"]
        cv2.rectangle(overlay, (x, y), (x + bw, y + bh), (255, 60, 60), max(2, rgb.shape[1] // 250))
        ax.imshow(overlay)
        ax.set_title(f"[{r['particion']}] {r['id']}\narea={r['area_mascara_pct']}%", fontsize=8.5, fontweight="bold")
    plt.tight_layout()
    scratch_verif = Path(r"C:\Users\lpatr\.gemini\antigravity\brain\90dfc596-3349-4e72-bd3a-96843ec5557b\scratch\verificacion_14_mascaras.png")
    fig.savefig(scratch_verif, dpi=130)
    plt.close(fig)

    print(f"Split guardado: {SPLIT_CSV} ({len(split_rows)} filas)")
    print(f"Anotaciones guardadas: {ANOT_CSV} ({len(anot_rows)} mascaras)")
    print(f"Verificacion visual: {scratch_verif}")


if __name__ == "__main__":
    main()
