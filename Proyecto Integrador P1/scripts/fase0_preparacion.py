"""Generate the reproducible, explicitly provisional Phase 0 artifacts.

Run from any directory with:
    python "Proyecto Integrador P1/scripts/fase0_preparacion.py"

The split is image-stratified because capture-session IDs are missing. It must
not be presented as leakage-free until session metadata is recovered.
"""

from __future__ import annotations

import csv
import random
import statistics
import time
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
from matplotlib import pyplot as plt


ROOT = Path(__file__).resolve().parents[1]
IMAGE_DIR = ROOT / "data" / "propio" / "imagenes"
META_DIR = ROOT / "metadata"
RESULTS_DIR = ROOT / "resultados"
FIGURES_DIR = RESULTS_DIR / "figuras"
SPLIT_CSV = META_DIR / "split_fase0.csv"
BASELINE_CSV = RESULTS_DIR / "fase0_baseline_preprocesamiento.csv"
SEED = 42
SPLIT_COUNTS = {"train": 85, "val": 18, "test": 18}


def load_inventory() -> list[dict[str, str | int]]:
    rows: list[dict[str, str | int]] = []
    products_path = META_DIR / "registro_capturas.csv"
    scenes_path = META_DIR / "registro_escenas_supermercado.csv"

    with products_path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            name = row["archivo"]
            rows.append({
                "id": row["id_imagen"],
                "archivo": name,
                "ruta_relativa": f"data/propio/imagenes/{name}",
                "tipo": "producto_individual",
                "clase": row["clase_provisional"],
            })

    with scenes_path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            name = Path(row["archivo_derivado"]).name
            rows.append({
                "id": row["id_escena"],
                "archivo": name,
                "ruta_relativa": f"data/propio/imagenes/{name}",
                "tipo": "escena_estante",
                "clase": row["categoria_escena_provisional"],
            })

    if len(rows) != 121:
        raise ValueError(f"Se esperaban 121 filas de inventario, se encontraron {len(rows)}.")
    if len({row["archivo"] for row in rows}) != len(rows):
        raise ValueError("Hay nombres de archivo duplicados en los registros.")
    for row in rows:
        path = ROOT / str(row["ruta_relativa"])
        if not path.is_file():
            raise FileNotFoundError(path)
        image = cv2.imread(str(path), cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError(f"OpenCV no puede leer {path}")
        row["ancho_px"] = int(image.shape[1])
        row["alto_px"] = int(image.shape[0])
    return rows


def create_split(rows: list[dict[str, str | int]]) -> list[dict[str, str | int]]:
    """Create deterministic image-level stratification with exact 85/18/18 totals."""
    type_targets = {
        # Reserve one individual-product image per class for both validation
        # and final test. Remaining scene images keep the global 85/18/18 split.
        "producto_individual": {"train": 30, "val": 10, "test": 10},
        "escena_estante": {"train": 55, "val": 8, "test": 8},
    }
    by_stratum: dict[tuple[str, str], list[dict[str, str | int]]] = defaultdict(list)
    for row in rows:
        by_stratum[(str(row["tipo"]), str(row["clase"]))].append(row)

    rng = random.Random(SEED)
    assigned: list[dict[str, str | int]] = []
    for sample_type, targets in type_targets.items():
        strata = {key: value for key, value in by_stratum.items() if key[0] == sample_type}
        type_total = sum(len(group) for group in strata.values())
        expected = {
            key: {part: len(group) * targets[part] / type_total for part in targets}
            for key, group in strata.items()
        }
        counts = {key: {part: int(value) for part, value in expected[key].items()} for key in strata}
        # First make every category total exact using largest remainders.
        for key, group in strata.items():
            remainder = len(group) - sum(counts[key].values())
            order = sorted(
                targets,
                key=lambda part: (expected[key][part] - counts[key][part], part),
                reverse=True,
            )
            for part in order[:remainder]:
                counts[key][part] += 1

        # Then rebalance to the requested type-level counts with the smallest
        # change to proportional class allocation. Keep at least one train item
        # for each category. Session independence remains unprovable without IDs.
        actual = {part: sum(counts[key][part] for key in strata) for part in targets}
        while actual != targets:
            sources = [part for part in targets if actual[part] > targets[part]]
            destinations = [part for part in targets if actual[part] < targets[part]]
            moves = []
            for source in sources:
                for destination in destinations:
                    for key, group in strata.items():
                        minimum = 1 if source == "train" else 0
                        if counts[key][source] <= minimum:
                            continue
                        before = sum((counts[key][p] - expected[key][p]) ** 2 for p in targets)
                        after_counts = dict(counts[key])
                        after_counts[source] -= 1
                        after_counts[destination] += 1
                        after = sum((after_counts[p] - expected[key][p]) ** 2 for p in targets)
                        moves.append((after - before, key, source, destination))
            if not moves:
                raise ValueError(f"No se pudo equilibrar el split para {sample_type}: {actual} vs {targets}")
            _, key, source, destination = min(moves)
            counts[key][source] -= 1
            counts[key][destination] += 1
            actual[source] -= 1
            actual[destination] += 1

        for key, group in strata.items():
            shuffled = list(group)
            rng.shuffle(shuffled)
            start = 0
            for part in ("train", "val", "test"):
                for row in shuffled[start:start + counts[key][part]]:
                    item = dict(row)
                    item.update({
                        "particion": part,
                        "grupo_captura": "no_registrado",
                        "estado_split": "provisional_por_imagen; validar sesiones antes de evaluación final",
                    })
                    assigned.append(item)
                start += counts[key][part]
    actual = Counter(str(row["particion"]) for row in assigned)
    if actual != Counter(SPLIT_COUNTS):
        raise AssertionError(f"Particiones no coinciden con 85/18/18: {actual}")
    assigned.sort(key=lambda row: str(row["id"]))
    columns = ["id", "archivo", "ruta_relativa", "tipo", "clase", "particion", "grupo_captura", "estado_split", "ancho_px", "alto_px"]
    with SPLIT_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(assigned)
    return assigned


def preprocess_bgr(image_bgr: np.ndarray, size: int = 224) -> tuple[np.ndarray, np.ndarray]:
    """Aspect-preserving resize, reflect pad, CLAHE on HSV V, Gaussian 3x3."""
    rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    height, width = rgb.shape[:2]
    scale = size / max(height, width)
    resized = cv2.resize(
        rgb,
        (max(1, round(width * scale)), max(1, round(height * scale))),
        interpolation=cv2.INTER_AREA,
    )
    pad_h, pad_w = size - resized.shape[0], size - resized.shape[1]
    padded = cv2.copyMakeBorder(
        resized,
        pad_h // 2, pad_h - pad_h // 2,
        pad_w // 2, pad_w - pad_w // 2,
        cv2.BORDER_REFLECT,
    )
    hsv = cv2.cvtColor(padded, cv2.COLOR_RGB2HSV)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    hsv[..., 2] = clahe.apply(hsv[..., 2])
    processed = cv2.GaussianBlur(cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB), (3, 3), 0.8)
    return padded, processed


def segment_baseline(processed_rgb: np.ndarray) -> np.ndarray:
    """Exploratory Otsu S/V prediction; this output is not a reference mask."""
    hsv = cv2.cvtColor(processed_rgb, cv2.COLOR_RGB2HSV)
    saturation, value = hsv[..., 1], hsv[..., 2]
    _, mask_s = cv2.threshold(saturation, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    _, mask_v = cv2.threshold(value, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    chromatic_bright = cv2.bitwise_and(mask_v, cv2.compare(saturation, 25, cv2.CMP_GT))
    mask = cv2.bitwise_or(mask_s, chromatic_bright)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    return mask


def create_annotation_manifest(rows: list[dict[str, str | int]], split: list[dict[str, str | int]]) -> Path:
    selected_parts = {str(row["archivo"]): str(row["particion"]) for row in split if row["particion"] in {"val", "test"}}
    products = [
        row for row in rows
        if row["tipo"] == "producto_individual" and str(row["archivo"]) in selected_parts
    ]
    by_class: dict[tuple[str, str], list[dict[str, str | int]]] = defaultdict(list)
    for row in products:
        by_class[(str(row["clase"]), selected_parts[str(row["archivo"])])].append(row)
    selected = []
    for (label, partition), group in sorted(by_class.items()):
        chosen = sorted(group, key=lambda row: str(row["archivo"]))[0]
        selected.append({
            "archivo": chosen["archivo"],
            "clase": label,
            "tipo_objetivo": "producto_individual",
            "particion": partition,
            "mascara_png": f"data/anotaciones/fase0/{Path(str(chosen['archivo'])).stem}_mask.png",
            "valores_mascara": "0=fondo; 255=producto",
            "estado": "pendiente_anotacion_manual",
            "observacion": "No usar como Dice hasta revisar el contorno y aprobar la máscara.",
        })
    out = META_DIR / "anotaciones_fase0.csv"
    with out.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(selected[0]))
        writer.writeheader()
        writer.writerows(selected)
    return out


def run_baseline(rows: list[dict[str, str | int]]) -> tuple[pd.DataFrame, Path]:
    records = []
    sample_names = {
        "producto_cereal_milo_02.jpeg",
        "producto_margarina_girasol_01.jpeg",
        "escena_bebidas_01.jpg",
        "escena_abarrotes_cereales_01.jpg",
    }
    samples = []
    for row in rows:
        path = ROOT / str(row["ruta_relativa"])
        image = cv2.imread(str(path), cv2.IMREAD_COLOR)
        durations = []
        padded = processed = mask = None
        for _ in range(3):
            start = time.perf_counter()
            padded, processed = preprocess_bgr(image)
            mask = segment_baseline(processed)
            durations.append((time.perf_counter() - start) * 1000.0)
        records.append({
            "id": row["id"],
            "archivo": row["archivo"],
            "tipo": row["tipo"],
            "clase": row["clase"],
            "ancho_original_px": row["ancho_px"],
            "alto_original_px": row["alto_px"],
            "salida_px": "224x224",
            "metodo": "resize_conservando_aspecto + reflect_pad + CLAHE_V(2.0,8x8) + Gaussian(3x3,sigma=0.8)",
            "segmentacion_base": "Otsu_S OR (Otsu_V AND S>25) + apertura/cierre eliptico 7x7",
            "tiempo_mediano_ms_local_3_repeticiones": round(statistics.median(durations), 3),
            "area_mascara_predicha_pct": round(float(np.count_nonzero(mask)) / mask.size * 100.0, 2),
            "dice": "no_calculado: faltan mascaras manuales",
        })
        if str(row["archivo"]) in sample_names:
            samples.append((str(row["archivo"]), padded, processed, mask))

    df = pd.DataFrame(records)
    df.to_csv(BASELINE_CSV, index=False, encoding="utf-8-sig")
    fig, axes = plt.subplots(len(samples), 3, figsize=(11, 3.2 * len(samples)))
    if len(samples) == 1:
        axes = np.array([axes])
    for idx, (name, original_fit, processed, mask) in enumerate(samples):
        axes[idx, 0].imshow(original_fit)
        axes[idx, 0].set_title(f"Entrada ajustada 224x224\n{name}", fontsize=9)
        axes[idx, 1].imshow(processed)
        axes[idx, 1].set_title("Preproceso: CLAHE en V + Gauss 3x3", fontsize=9)
        axes[idx, 2].imshow(mask, cmap="gray", vmin=0, vmax=255)
        axes[idx, 2].set_title("Máscara predicha (no ground truth)", fontsize=9)
        for ax in axes[idx]:
            ax.axis("off")
    fig.suptitle("Fase 0 — inspección visual del preprocesamiento base", fontsize=12)
    fig.tight_layout()
    figure_path = FIGURES_DIR / "fase0_baseline_preprocesamiento.png"
    fig.savefig(figure_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return df, figure_path


def write_readme(split: list[dict[str, str | int]], baseline: pd.DataFrame, annotation_path: Path) -> Path:
    counts = Counter(str(row["particion"]) for row in split)
    med = float(baseline["tiempo_mediano_ms_local_3_repeticiones"].median())
    mean = float(baseline["tiempo_mediano_ms_local_3_repeticiones"].mean())
    note = f"""# Fase 0 — estado de preparación

## Ejecutado
- Inventario revalidado: {len(split)} imágenes propias legibles por OpenCV.
- Split determinista (`SEED={SEED}`): train {counts['train']}, val {counts['val']}, test {counts['test']}.
- Baseline de preprocesamiento y segmentación exploratoria ejecutado en las 121 imágenes: redimensionamiento con aspecto conservado a 224×224, padding reflectante, CLAHE `clipLimit=2.0` en `V` con rejilla 8×8, Gaussiano 3×3 (`sigma=0.8`), Otsu en `S/V` y morfología elíptica 7×7 (apertura + cierre).
- Latencia local por imagen: mediana de las medianas por archivo {med:.3f} ms; media {mean:.3f} ms. Es una medición de referencia de este equipo, no una métrica de GPU ni inferencia de un modelo.
- Salidas: `metadata/split_fase0.csv`, `resultados/fase0_baseline_preprocesamiento.csv` y `resultados/figuras/fase0_baseline_preprocesamiento.png`.

## Limitaciones que impiden declarar cerrada la Fase 0
- Los registros no contienen identificadores de sesión de captura. El split actual es estratificado por tipo y clase a nivel de imagen y está marcado como provisional; no demuestra independencia entre sesiones.
- El CSV de anotación contiene una imagen de validación y una de prueba por cada clase de producto (20 en total). Las máscaras siguen pendientes de delineación y revisión humana: `metadata/anotaciones_fase0.csv`.
- Las máscaras Otsu guardadas son predicciones iniciales, no referencias. Por lo anterior, no se calcula ni se reporta Dice. El Dice debe calcularse solo después de aprobar máscaras de referencia independientes.
- El subconjunto inicial evalúa producto individual sobre fondo; no representa todavía segmentación de productos dentro de estantes.

## Decisiones antes del split final
1. Añadir a los registros `sesion_captura` y asignar una sesión a cada foto usando evidencia real; no inferir sesiones desde la clase.
2. Anotar y revisar las 20 máscaras indicadas en `metadata/anotaciones_fase0.csv`.
3. Regenerar el split agrupando por sesión y calcular Dice macro en validación; consultar las diez máscaras de prueba solo después de congelar los parámetros.

La distribución por clase y partición está en el propio CSV del split. Las clases con pocas imágenes pueden no aparecer en todas las particiones.
"""
    out = META_DIR / "fase0_estado.md"
    out.write_text(note, encoding="utf-8")
    return out


def main() -> None:
    META_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    rows = load_inventory()
    split = create_split(rows)
    annotation_path = create_annotation_manifest(rows, split)
    baseline, figure_path = run_baseline(rows)
    readme_path = write_readme(split, baseline, annotation_path)
    print(f"Inventario: {len(rows)} imágenes OK")
    print(f"Split provisional: {dict(Counter(str(row['particion']) for row in split))}")
    print(f"Baseline CSV: {BASELINE_CSV}")
    print(f"Latencia mediana local: {baseline['tiempo_mediano_ms_local_3_repeticiones'].median():.3f} ms/imagen")
    print(f"Figura: {figure_path}")
    print(f"Manifiesto de máscaras pendientes: {annotation_path}")
    print(f"Estado Fase 0: {readme_path}")


if __name__ == "__main__":
    main()
