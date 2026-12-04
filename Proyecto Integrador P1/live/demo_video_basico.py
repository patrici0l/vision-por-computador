"""Demo en vivo basico (Unidad 1 y Unidad 2) sobre los videos .mov del proyecto.

Controles en vivo:
    1       -> chocapic_video_01.mov
    2       -> galleta_amor_video_01.mov
    Espacio -> pausar / continuar
    Q / Esc -> salir

Ejecucion:
    .\\.venv\\Scripts\\python.exe "Proyecto Integrador P1/live/demo_video_basico.py"
"""

import argparse
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]

VIDEOS = {
    "1": {
        "nombre": "Chocapic (chocapic_video_01.mov)",
        "ruta": ROOT / "data/propio/videos/chocapic/chocapic_video_01.mov",
        # Rojo/marron en HSV (dos bandas por cierre circular del matiz H en 0..179)
        "rango_1": ((0, 95, 55), (15, 255, 255)),
        "rango_2": ((160, 95, 55), (179, 255, 255)),
    },
    "2": {
        "nombre": "Galleta Amor (galleta_amor_video_01.mov)",
        "ruta": ROOT / "data/propio/videos/galleta_amor/galleta_amor_video_01.mov",
        # Rojo/fucsia en HSV
        "rango_1": ((0, 95, 60), (12, 255, 255)),
        "rango_2": ((148, 90, 60), (179, 255, 255)),
    },
}

PANEL_W, PANEL_H = 360, 640
AREA_MINIMA = 1500
CLAHE = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
K_OPEN = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
K_CLOSE = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))


def procesar_frame(frame: np.ndarray, cfg: dict) -> tuple[np.ndarray, int]:
    """Aplica el flujo basico de Unidad 1 y 2: resize -> CLAHE(V) -> Gauss -> HSV -> morfologia -> contornos."""
    # 1. Ajuste de resolucion para ejecucion fluida
    original = cv2.resize(frame, (PANEL_W, PANEL_H), interpolation=cv2.INTER_AREA)

    # 2. Preprocesamiento: CLAHE sobre el canal V (HSV) + suavizado Gaussiano 3x3
    hsv = cv2.cvtColor(original, cv2.COLOR_BGR2HSV)
    hsv[:, :, 2] = CLAHE.apply(hsv[:, :, 2])
    bgr_clahe = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    suave = cv2.GaussianBlur(bgr_clahe, (3, 3), 0.8)
    hsv_suave = cv2.cvtColor(suave, cv2.COLOR_BGR2HSV)

    # 3. Segmentacion por color HSV (inRange) + limpieza morfologica
    m1 = cv2.inRange(hsv_suave, np.array(cfg["rango_1"][0]), np.array(cfg["rango_1"][1]))
    m2 = cv2.inRange(hsv_suave, np.array(cfg["rango_2"][0]), np.array(cfg["rango_2"][1]))
    mascara = cv2.bitwise_or(m1, m2)
    mascara = cv2.morphologyEx(mascara, cv2.MORPH_OPEN, K_OPEN)
    mascara = cv2.morphologyEx(mascara, cv2.MORPH_CLOSE, K_CLOSE)

    # 4. Deteccion de contornos y cajas delimitadoras (boundingRect)
    contornos, _ = cv2.findContours(mascara, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contornos_ok = [c for c in contornos if cv2.contourArea(c) >= AREA_MINIMA]

    resultado = original.copy()
    cv2.drawContours(resultado, contornos_ok, -1, (0, 220, 90), 2)
    for c in contornos_ok:
        x, y, w, h = cv2.boundingRect(c)
        cv2.rectangle(resultado, (x, y), (x + w, y + h), (0, 180, 255), 2)

    # Vista combinada de 3 paneles lado a lado
    mascara_bgr = cv2.cvtColor(mascara, cv2.COLOR_GRAY2BGR)
    etiquetas = ["1. Original", "2. Mascara HSV + Morfologia", f"3. Contornos y Cajas ({len(contornos_ok)})"]
    paneles = [original.copy(), mascara_bgr, resultado]
    for panel, txt in zip(paneles, etiquetas):
        cv2.rectangle(panel, (0, 0), (PANEL_W, 30), (15, 39, 68), -1)
        cv2.putText(panel, txt, (10, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.56, (255, 255, 255), 2)

    return np.hstack(paneles), len(contornos_ok)


def ejecutar_prueba() -> None:
    """Verifica sin GUI que ambos videos cargan y producen regiones detectadas."""
    for clave, cfg in VIDEOS.items():
        cap = cv2.VideoCapture(str(cfg["ruta"]))
        assert cap.isOpened(), f"No se pudo abrir: {cfg['ruta']}"
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        cap.set(cv2.CAP_PROP_POS_FRAMES, total // 2)
        ok, frame = cap.read()
        cap.release()
        assert ok and frame is not None, f"Fallo al leer frame en {cfg['ruta']}"
        vista, n_regiones = procesar_frame(frame, cfg)
        assert n_regiones > 0, f"Sin regiones detectadas en {cfg['nombre']}"
        print(f"[OK] {cfg['nombre']}: vista={vista.shape[1]}x{vista.shape[0]} px | regiones={n_regiones}")


def ejecutar_vivo() -> None:
    clave = "1"
    cap = cv2.VideoCapture(str(VIDEOS[clave]["ruta"]))
    assert cap.isOpened(), f"No se pudo abrir {VIDEOS[clave]['ruta']}"

    pausado = False
    ultimo_frame = None
    ventana = "Demo en Vivo (Basico U1-U2) - Proyecto Integrador"

    while True:
        if not pausado or ultimo_frame is None:
            ok, frame = cap.read()
            if not ok:
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ok, frame = cap.read()
                if not ok:
                    break
            ultimo_frame = frame

        vista, _ = procesar_frame(ultimo_frame, VIDEOS[clave])
        cv2.imshow(ventana, vista)

        tecla = cv2.waitKey(30) & 0xFF
        if tecla in (ord("q"), ord("Q"), 27):
            break
        if tecla == ord(" "):
            pausado = not pausado
        elif chr(tecla) in VIDEOS and chr(tecla) != clave:
            clave = chr(tecla)
            cap.release()
            cap = cv2.VideoCapture(str(VIDEOS[clave]["ruta"]))
            pausado = False
            ultimo_frame = None

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true", help="Verifica lectura y procesamiento sin abrir ventana.")
    args = parser.parse_args()
    if args.test:
        ejecutar_prueba()
    else:
        ejecutar_vivo()
