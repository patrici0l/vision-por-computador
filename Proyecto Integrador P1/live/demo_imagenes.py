"""Demo de segmentación clásica con las fotografías de los tres productos."""

import argparse

import cv2

from demo_video_basico import PANEL_H, PANEL_W, ROOT, VIDEOS, procesar_frame


PRODUCTOS = [
    ("chocapic", VIDEOS["1"]),
    ("galleta_amor", VIDEOS["2"]),
    ("aceite_oro", {"rango_1": ((15, 60, 45), (29, 255, 255)),
                    "rango_2": ((30, 60, 45), (44, 255, 255))}),
]


def preparar_vista(ruta, config):
    foto = cv2.imread(str(ruta))
    if foto is None:
        raise ValueError(f"No se pudo leer {ruta}")

    alto, ancho = foto.shape[:2]
    escala = min(PANEL_W / ancho, PANEL_H / alto)
    foto = cv2.resize(foto, (max(1, round(ancho * escala)), max(1, round(alto * escala))),
                      interpolation=cv2.INTER_AREA)
    margen_y = PANEL_H - foto.shape[0]
    margen_x = PANEL_W - foto.shape[1]
    panel = cv2.copyMakeBorder(foto, margen_y // 2, margen_y - margen_y // 2,
                               margen_x // 2, margen_x - margen_x // 2, cv2.BORDER_CONSTANT)
    vista, _ = procesar_frame(panel, config)
    return vista


def ejecutar(prueba):
    carpeta = ROOT / "data/propio/imagenes"
    grupos = []
    for producto, config in PRODUCTOS:
        fotos = sorted((carpeta / producto).glob("*.jpg"))
        if not fotos:
            raise FileNotFoundError(f"No hay fotos en {carpeta / producto}")
        grupos.append(fotos)
        if prueba:
            for ruta in fotos:
                preparar_vista(ruta, config)
            print(f"{producto}: {len(fotos)} fotos procesadas")
    if prueba:
        return

    grupo = indice = 0
    ventana = "Demo con imagenes"
    cv2.namedWindow(ventana, cv2.WINDOW_NORMAL)
    try:
        while True:
            fotos = grupos[grupo]
            ruta = fotos[indice]
            vista = preparar_vista(ruta, PRODUCTOS[grupo][1])
            vista = cv2.copyMakeBorder(vista, 0, 52, 0, 0, cv2.BORDER_CONSTANT)
            for fila, texto in enumerate((
                f"{ruta.name}   ({indice + 1}/{len(fotos)})",
                "1: Chocapic   2: Galleta Amor   3: Aceite Oro   |   A: anterior   Espacio: siguiente   Q: salir",
            )):
                cv2.putText(vista, texto, (10, PANEL_H + 20 + 23 * fila),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
            cv2.imshow(ventana, vista)
            tecla = -1
            while tecla == -1:
                tecla = cv2.waitKey(100)
                if cv2.getWindowProperty(ventana, cv2.WND_PROP_VISIBLE) < 1:
                    return
            if tecla in (27, ord("q"), ord("Q")):
                return
            if tecla in map(ord, "123"):
                grupo, indice = tecla - ord("1"), 0
            elif tecla == ord(" "):
                indice = (indice + 1) % len(fotos)
            elif tecla in (ord("a"), ord("A")):
                indice = (indice - 1) % len(fotos)
    finally:
        cv2.destroyAllWindows()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true", help="Procesar todas las fotos sin abrir la ventana.")
    ejecutar(parser.parse_args().test)
