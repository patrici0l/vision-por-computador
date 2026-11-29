"""Interactive polygon tool for the Phase 0 reference-mask manifest.

Usage from the project directory:
    python scripts/anotar_mascaras.py

Controls: left click adds a contour point, Enter saves, U undoes the last
point, R clears, N skips the image, and Q exits. The generated masks are
manual drafts and must be reviewed before calculating Dice.
"""

from __future__ import annotations

import csv
from pathlib import Path

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "metadata" / "anotaciones_fase0.csv"
WINDOW = "Fase 0 | anotar producto"
MAX_SIZE = (1100, 760)


def main() -> None:
    with MANIFEST.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
        columns = list(rows[0].keys()) if rows else []
    if not rows:
        print("El manifiesto no tiene imágenes pendientes.")
        return

    cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
    for row in rows:
        if row["estado"].startswith("anotada"):
            continue
        image_path = ROOT / "data" / "propio" / "imagenes" / row["archivo"]
        image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
        if image is None:
            print(f"No se pudo abrir: {image_path}")
            continue
        h, w = image.shape[:2]
        scale = min(MAX_SIZE[0] / w, MAX_SIZE[1] / h, 1.0)
        display_size = (round(w * scale), round(h * scale))
        cv2.resizeWindow(WINDOW, *display_size)
        points: list[tuple[int, int]] = []
        action = "skip"

        def draw(_event=None, _x=None, _y=None, _flags=None, _param=None):
            shown = cv2.resize(image, display_size, interpolation=cv2.INTER_AREA)
            if points:
                disp = np.array([(round(x * scale), round(y * scale)) for x, y in points], dtype=np.int32)
                cv2.polylines(shown, [disp], False, (0, 0, 255), 2, cv2.LINE_AA)
                for point in disp:
                    cv2.circle(shown, tuple(point), 4, (0, 255, 255), -1, cv2.LINE_AA)
            cv2.putText(shown, f"{row['archivo']} | {row['clase']} | {row['particion']}", (12, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (20, 20, 20), 2, cv2.LINE_AA)
            cv2.putText(shown, "Click: contorno | Enter: guardar | U: deshacer | R: limpiar | N: saltar | Q: salir", (12, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (20, 20, 20), 2, cv2.LINE_AA)
            cv2.imshow(WINDOW, shown)

        def on_mouse(event, x, y, _flags, _param):
            if event == cv2.EVENT_LBUTTONDOWN:
                points.append((min(w - 1, round(x / scale)), min(h - 1, round(y / scale))))
                draw()

        cv2.setMouseCallback(WINDOW, on_mouse)
        draw()
        print(f"Anota el producto completo: {row['archivo']} [{row['particion']}]")
        while True:
            key = cv2.waitKey(30) & 0xFF
            if key in (10, 13):
                if len(points) < 3:
                    print("Añade al menos tres puntos para cerrar el contorno.")
                    continue
                action = "save"
                break
            if key == ord("u") and points:
                points.pop()
                draw()
            elif key == ord("r"):
                points.clear()
                draw()
            elif key == ord("n"):
                action = "skip"
                break
            elif key == ord("q"):
                action = "quit"
                break

        if action == "save":
            polygon = np.array(points, dtype=np.int32)
            mask = np.zeros((h, w), dtype=np.uint8)
            cv2.fillPoly(mask, [polygon], 255)
            mask_path = ROOT / Path(row["mascara_png"])
            mask_path.parent.mkdir(parents=True, exist_ok=True)
            if not cv2.imwrite(str(mask_path), mask):
                raise OSError(f"No se pudo guardar la máscara: {mask_path}")
            row["estado"] = "anotada_pendiente_revision"
            row["observacion"] = "Contorno manual guardado; revisar visualmente antes de calcular Dice."
            print(f"Guardada: {mask_path}")
        if action == "quit":
            break

    cv2.destroyAllWindows()
    with MANIFEST.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    print("Manifiesto actualizado. Revisa todas las máscaras antes de evaluar Dice.")


if __name__ == "__main__":
    main()
