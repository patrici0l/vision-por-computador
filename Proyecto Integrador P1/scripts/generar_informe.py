"""Construye el informe en Word a partir de los resultados de las fases 1 y 2."""
from pathlib import Path
import html
import re
import pandas as pd
from PIL import Image
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from docx.opc.constants import RELATIONSHIP_TYPE as RT

ROOT = Path(__file__).resolve().parents[1]
META_DIR = ROOT / "metadata"
RES_DIR = ROOT / "resultados"
FIG_DIR = RES_DIR / "figuras"
DEST = ROOT / "entrega1/Informe_Tecnico_Entrega1.docx"
# Tablas cuantitativas verificadas en los cuadernos 1 y 2 (ver notebooks/README.md)
GROCERY_SPLITS = [
    ("train", "2.640", "48,70 %", "81", "43"),
    ("val", "296", "5,46 %", "60", "37"),
    ("test", "2.485", "45,84 %", "81", "43"),
    ("Total", "5.421", "100,00 %", "81", "43"),
]

RGB_STATS = [
    ("Aceite Palma de Oro", "aceite_oro_despensa_01.jpg", "(3024, 4032, 3)", "uint8 (24 bpp)", "124,9", "108,7", "62,1", "[0, 255]"),
    ("Cereal Chocapic", "chocapic_estante_04.jpg", "(4032, 3024, 3)", "uint8 (24 bpp)", "134,3", "99,6", "80,0", "[0, 255]"),
    ("Galleta Amor", "galleta_amor_estante_06.jpg", "(3024, 4032, 3)", "uint8 (24 bpp)", "136,9", "106,7", "92,3", "[0, 255]"),
]

COLOR_SPACE_STATS = [
    ("Aceite Palma de Oro", "108,2", "52,6", "26,9", "24,9", "131,4", "127,0", "83,3 %", "91,5 %", "5,6 %"),
    ("Cereal Chocapic", "107,8", "69,4", "18,7", "32,6", "114,3", "134,8", "70,5 %", "13,1 %", "86,5 %"),
    ("Galleta Amor", "114,1", "49,9", "50,0", "63,3", "97,4", "137,4", "54,5 %", "31,0 %", "67,4 %"),
]

EQ_STATS = [
    ("Aceite Palma de Oro", "Original (384×384)", "105,6", "48,6", "7,34", "0,02 %"),
    ("Aceite Palma de Oro", "Eq. Global (YCrCb)", "128,2", "72,5", "7,15", "2,11 %"),
    ("Aceite Palma de Oro", "CLAHE en V (HSV)", "103,7", "53,1", "7,61", "0,07 %"),
    ("Chocapic", "Original (384×384)", "107,6", "64,8", "7,54", "0,33 %"),
    ("Chocapic", "Eq. Global (YCrCb)", "128,2", "73,1", "7,27", "4,38 %"),
    ("Chocapic", "CLAHE en V (HSV)", "103,3", "64,9", "7,71", "0,50 %"),
    ("Galleta Amor", "Original (384×384)", "115,1", "49,3", "7,50", "0,04 %"),
    ("Galleta Amor", "Eq. Global (YCrCb)", "128,3", "73,1", "7,40", "2,95 %"),
    ("Galleta Amor", "CLAHE en V (HSV)", "116,9", "58,2", "7,75", "0,07 %"),
    ("Chocapic (Subexpuesta)", "Original (384×384)", "26,0", "30,3", "5,81", "0,00 %"),
    ("Chocapic (Subexpuesta)", "Eq. Global (YCrCb)", "131,9", "70,3", "5,66", "3,63 %"),
    ("Chocapic (Subexpuesta)", "CLAHE en V (HSV)", "46,3", "48,9", "6,67", "0,00 %"),
]

FILTER_STATS = [
    ("Media 3×3", "24,12", "0,822", "23,52", "8,5 %", "Suavizado uniforme; degrada tipografía de etiquetas."),
    ("Mediana 3×3", "24,91", "0,842", "25,63", "36,4 %", "Mejor ante ruido impulsivo (sal y pimienta) y preservación de bordes."),
    ("Gaussiano 3×3 (σ=0.8)", "26,12", "0,882", "24,98", "12,7 %", "Mejor PSNR y SSIM frente a ruido térmico/sensor; seleccionado en el pipeline."),
]

AUG_OPS_TABLE = [
    ("1. Iluminación", "Corrección gamma γ = 0,72 sobre tabla LUT", "Simula sombras en pasillo y tomas subexpuestas en góndola."),
    ("2. Rotación", "Giro afín +11° con padding reflectante", "Simula inclinación natural de la cámara móvil durante la captura."),
    ("3. Escalado", "Factor de zoom 1,14× con recorte centrado", "Simula variación de distancia entre el operador y el estante."),
    ("4. Oclusión parcial", "Bloque gris neutro cubriendo ~22 % de ancho/alto", "Simula manos, etiquetas de precio o productos adyacentes."),
    ("5. Desenfoque suave", "Filtro Gaussiano 5×5 con σ = 1,3", "Simula ligero desenfoque de movimiento al recorrer el pasillo."),
]

CLASS_NAMES = {
    "aceite_oro": "Aceite Palma de Oro",
    "chocapic": "Cereal Chocapic",
    "galleta_amor": "Galleta Amor",
}


def fmt_num(val: float, dec: int = 2) -> str:
    return f"{val:.{dec}f}".replace(".", ",")


def report_tables():
    inv_df = pd.read_csv(META_DIR / "inventario_propio.csv")
    vid_df = pd.read_csv(META_DIR / "inventario_videos.csv")
    limp_df = pd.read_csv(META_DIR / "limpieza_registro.csv")
    split_df = pd.read_csv(META_DIR / "split_fase2.csv")
    anot_df = pd.read_csv(META_DIR / "anotaciones_fase2.csv")
    tiempos_df = pd.read_csv(RES_DIR / "fase2_tiempos_preprocesamiento.csv")
    seg_df = pd.read_csv(RES_DIR / "fase2_metricas_segmentacion.csv")

    # Cálculos dinámicos verificados
    n_imgs = len(inv_df)
    n_hashes = inv_df["sha256"].nunique()
    n_vids = len(vid_df)
    n_anot = len(anot_df)

    # Resumen propio por clase y origen
    resumen_propio_rows: list[list[str]] = []
    for (cls, origen), grp in inv_df.groupby(["clase", "origen"], sort=True):
        resumen_propio_rows.append([
            f"<code>{html.escape(cls)}</code> ({html.escape(CLASS_NAMES.get(cls, cls))})",
            f"<code>{html.escape(origen)}</code>",
            str(len(grp)),
            f"{int(grp['ancho_px'].min())}×{int(grp['alto_px'].min())} – {int(grp['ancho_px'].max())}×{int(grp['alto_px'].max())}",
            fmt_num(float(grp["luma_media"].mean()), 1),
            fmt_num(float(grp["var_laplaciano"].median()), 1),
        ])
    resumen_propio_rows.append([
        "<strong>Total dataset propio</strong>",
        "7 combinaciones de clase y origen / 5 sesiones",
        f"<strong>{n_imgs}</strong>",
        f"Ancho: {inv_df.ancho_px.min()}–{inv_df.ancho_px.max()} px; alto: {inv_df.alto_px.min()}–{inv_df.alto_px.max()} px",
        fmt_num(float(inv_df["luma_media"].mean()), 1),
        fmt_num(float(inv_df["var_laplaciano"].median()), 1),
    ])

    # Tomas con baja luminancia (< 60)
    baja_luz_df = inv_df[inv_df["luma_media"] < 60.0].sort_values("luma_media")
    baja_luz_rows = [
        [
            f"<code>{html.escape(r['id'])}</code>",
            f"<code>{html.escape(r['clase'])}</code>",
            f"<code>{html.escape(r['origen'])}</code>",
            fmt_num(float(r["luma_media"]), 2),
            fmt_num(float(r["var_laplaciano"]), 2),
            html.escape(str(r["observaciones"])),
        ]
        for _, r in baja_luz_df.iterrows()
    ]

    # Videos propios
    vid_rows = [
        [
            f"<code>{html.escape(r['id'])}</code>",
            f"<code>{html.escape(r['clase'])}</code>",
            html.escape(str(r["dispositivo"])),
            f"{int(r['ancho_px'])}×{int(r['alto_px'])}",
            fmt_num(float(r["fps"]), 1),
            str(int(r["frames"])),
            fmt_num(float(r["duracion_s"]), 2),
            fmt_num(float(r["tamano_kb"]) / 1024.0, 2) + " MB",
            html.escape(str(r["observaciones"])),
        ]
        for _, r in vid_df.iterrows()
    ]

    # Limpieza
    limp_rows = [
        [
            f"<code>{html.escape(str(r['archivo_original']))}</code>",
            f"<strong>{html.escape(str(r['accion']))}</strong>",
            html.escape(str(r["motivo"])),
            f"<code>{html.escape(str(r['destino']))}</code>",
        ]
        for _, r in limp_df.iterrows()
    ]

    # Anotaciones
    anot_rows = [
        [
            f"<code>{html.escape(r['id'])}</code>",
            f"<code>{html.escape(r['clase'])}</code>",
            f"<strong>{html.escape(r['particion'])}</strong>",
            f"({int(r['bbox_x'])}, {int(r['bbox_y'])}, {int(r['bbox_w'])}, {int(r['bbox_h'])})",
            fmt_num(float(r["area_mascara_pct"]), 2) + " %",
            f"<code>{html.escape(r['metodo_anotacion'])}</code>",
        ]
        for _, r in anot_df.sort_values(["particion", "id"]).iterrows()
    ]

    # Latencia preprocesamiento
    tiempos_merged = tiempos_df.merge(inv_df[["id", "ancho_px", "alto_px"]], on="id", how="left")
    tiempo_rows: list[list[str]] = []
    for cls, grp in tiempos_merged.groupby("clase", sort=True):
        tiempo_rows.append([
            f"<code>{html.escape(cls)}</code>",
            str(len(grp)),
            fmt_num(float(grp["tiempo_ms"].median()), 2),
            fmt_num(float(grp["tiempo_ms"].mean()), 2),
            fmt_num(float(grp["tiempo_ms"].min()), 2),
            fmt_num(float(grp["tiempo_ms"].max()), 2),
        ])
    med_global = float(tiempos_df["tiempo_ms"].median())
    mean_global = float(tiempos_df["tiempo_ms"].mean())
    tiempo_rows.append([
        "<strong>Global (48 imágenes)</strong>",
        f"<strong>{len(tiempos_df)}</strong>",
        f"<strong>{fmt_num(med_global, 2)}</strong>",
        f"<strong>{fmt_num(mean_global, 2)}</strong>",
        fmt_num(float(tiempos_df["tiempo_ms"].min()), 2),
        fmt_num(float(tiempos_df["tiempo_ms"].max()), 2),
    ])

    # Split 70/15/15 y Augmentation 6x
    split_piv = split_df.pivot_table(index="clase", columns="particion", values="id", aggfunc="count", fill_value=0)[["train", "val", "test"]]
    split_rows: list[list[str]] = []
    for cls, r in split_piv.iterrows():
        tot = int(r["train"] + r["val"] + r["test"])
        tr = int(r["train"])
        split_rows.append([
            f"<code>{html.escape(cls)}</code> ({html.escape(CLASS_NAMES.get(cls, cls))})",
            str(tr),
            str(tr * 5),
            f"<strong>{tr * 6}</strong>",
            str(int(r["val"])),
            str(int(r["test"])),
            str(tot),
        ])
    tot_tr = int(split_piv["train"].sum())
    tot_val = int(split_piv["val"].sum())
    tot_test = int(split_piv["test"].sum())
    split_rows.append([
        "<strong>TOTAL</strong>",
        f"<strong>{tot_tr} ({fmt_num(tot_tr / len(split_df) * 100, 1)} %)</strong>",
        f"<strong>{tot_tr * 5}</strong>",
        f"<strong>{tot_tr * 6}</strong>",
        f"<strong>{tot_val} ({fmt_num(tot_val / len(split_df) * 100, 1)} %)</strong>",
        f"<strong>{tot_test} ({fmt_num(tot_test / len(split_df) * 100, 1)} %)</strong>",
        f"<strong>{len(split_df)}</strong>",
    ])

    # Cobertura por sesión
    ses_piv = split_df.pivot_table(index="sesion", columns="particion", values="id", aggfunc="count", fill_value=0)[["train", "val", "test"]]
    ses_rows = [
        [
            f"<code>{html.escape(ses)}</code>",
            str(int(r["train"])),
            str(int(r["val"])),
            str(int(r["test"])),
            str(int(r["train"] + r["val"] + r["test"])),
        ]
        for ses, r in ses_piv.iterrows()
    ]

    # Métricas de segmentación imagen por imagen
    val_df = seg_df[seg_df["particion"] == "val"].sort_values("id")
    test_df = seg_df[seg_df["particion"] == "test"].sort_values("id")

    def seg_rows_for(df_part: pd.DataFrame, label: str) -> list[list[str]]:
        out = []
        for _, r in df_part.iterrows():
            delta = float(r["Mejora_Dice"])
            sign = "+" if delta >= 0 else ""
            out.append([
                f"<code>{html.escape(r['id'])}</code>",
                f"<code>{html.escape(r['clase'])}</code>",
                html.escape(r["particion"]),
                fmt_num(float(r["Dice_Baseline"]), 4),
                fmt_num(float(r["IoU_Baseline"]), 4),
                f"<strong>{fmt_num(float(r['Dice_Optimizado']), 4)}</strong>",
                fmt_num(float(r["IoU_Optimizado"]), 4),
                f"{sign}{fmt_num(delta, 4)}",
            ])
        d_b = float(df_part["Dice_Baseline"].mean())
        i_b = float(df_part["IoU_Baseline"].mean())
        d_o = float(df_part["Dice_Optimizado"].mean())
        i_o = float(df_part["IoU_Optimizado"].mean())
        d_m = d_o - d_b
        out.append([
            f"<strong>Promedio {label} (n={len(df_part)})</strong>",
            "—",
            label,
            f"<strong>{fmt_num(d_b, 4)}</strong>",
            f"<strong>{fmt_num(i_b, 4)}</strong>",
            f"<strong>{fmt_num(d_o, 4)}</strong>",
            f"<strong>{fmt_num(i_o, 4)}</strong>",
            f"<strong>{'+' if d_m >= 0 else ''}{fmt_num(d_m, 4)}</strong>",
        ])
        return out

    seg_all_rows = seg_rows_for(val_df, "val") + seg_rows_for(test_df, "test")

    # Resumen segmentación por partición/clase y entorno
    seg_cls_rows: list[list[str]] = []
    for (part, cls), grp in seg_df.groupby(["particion", "clase"]):
        seg_cls_rows.append([
            f"<strong>{html.escape(part)}</strong>",
            f"<code>{html.escape(cls)}</code>",
            str(len(grp)),
            fmt_num(float(grp["Dice_Baseline"].mean()), 4),
            f"<strong>{fmt_num(float(grp['Dice_Optimizado'].mean()), 4)}</strong>",
            fmt_num(float(grp["IoU_Optimizado"].mean()), 4),
        ])
    es_web = seg_df["id"].str.contains("_web_")
    web_sub = seg_df[es_web]
    real_sub = seg_df[~es_web]
    seg_cls_rows.append([
        "<strong>Entorno</strong>",
        "<strong>Catálogo / web (n=6)</strong>",
        str(len(web_sub)),
        fmt_num(float(web_sub["Dice_Baseline"].mean()), 4),
        f"<strong>{fmt_num(float(web_sub['Dice_Optimizado'].mean()), 5)}</strong>",
        fmt_num(float(web_sub["IoU_Optimizado"].mean()), 4),
    ])
    seg_cls_rows.append([
        "<strong>Entorno</strong>",
        "<strong>Escenas reales (n=8)</strong>",
        str(len(real_sub)),
        fmt_num(float(real_sub["Dice_Baseline"].mean()), 4),
        f"<strong>{fmt_num(float(real_sub['Dice_Optimizado'].mean()), 4)}</strong>",
        fmt_num(float(real_sub["IoU_Optimizado"].mean()), 4),
    ])

    return [
        (['Actor', 'Rol en el flujo operativo', 'Necesidad principal'], [['Reponedor de góndola', 'Captura fotografías o videos cortos del pasillo', 'Identificar rápidamente productos faltantes o mal ubicados'], ['Administrador de inventario', 'Consulta reportes consolidados y alertas de stock', 'Conteo fiable por SKU, control de reposición y trazabilidad'], ['Operador / Cajero', 'Verifica productos marcados para revisión manual', 'Confirmar identidad y precio cuando el empaque o etiqueta está dañado'], ['Sistema Backend (Fase 5)', 'Recibe clase/código y retorna precio, stock y vencimiento', 'Integración estructurada y tolerancia a fallos parciales de OCR']]),
        (['ID', 'Tipo', 'Requisito', 'Prioridad', 'Justificación técnica'], [["<span style='white-space:nowrap'><strong>RF-01</strong></span>", 'Funcional', 'Integrar y auditar el dataset propio (3 clases foco) y el dataset público (Grocery Store Dataset).', '<strong>Alta</strong>', 'Garantiza trazabilidad y base reproducible para todo el pipeline.'], ["<span style='white-space:nowrap'><strong>RF-02</strong></span>", 'Funcional', 'Estandarizar resolución, orientación EXIF, contraste e iluminación mediante preprocesamiento.', '<strong>Alta</strong>', 'Las capturas móviles presentan orientación EXIF rotada y tomas subexpuestas.'], ["<span style='white-space:nowrap'><strong>RF-03</strong></span>", 'Funcional', 'Segmentar y recortar productos mediante técnicas clásicas (Fase 2) y profundas (Fase 4).', '<strong>Alta</strong>', 'Aísla cada envase en góndolas con múltiples productos y fondos complejos.'], ["<span style='white-space:nowrap'><strong>RF-04</strong></span>", 'Funcional', 'Clasificar los 3 productos foco y procesar los videos <code>.mov</code> de estante.', '<strong>Alta</strong>', 'Cumple el objetivo central de reconocimiento en imagen y video.'], ["<span style='white-space:nowrap'><strong>RF-05</strong></span>", 'Funcional', 'Aplicar OCR de apoyo para leer código/precio y consultar backend (Fase 5).', '<strong>Media</strong>', 'Confirma el SKU sin depender exclusivamente de texto legible.'], ["<span style='white-space:nowrap'><strong>RNF-01</strong></span>", 'No funcional', 'Reproducibilidad total con rutas relativas, semillas fijas, inventarios CSV y Git.', '<strong>Alta</strong>', 'Exigido por la rúbrica de calidad de datos y trabajo en equipo.'], ["<span style='white-space:nowrap'><strong>RNF-02</strong></span>", 'No funcional', 'Latencia controlada de preprocesamiento e inferencia (reporte de ms/imagen y FPS).', '<strong>Media</strong>', 'Permite escalar la inspección de estantes en servidor con GPU.'], ["<span style='white-space:nowrap'><strong>RNF-03</strong></span>", 'No funcional', 'Privacidad en capturas (sin rostros, placas ni datos personales).', '<strong>Alta</strong>', 'Restricción ética obligatoria al capturar en establecimientos comerciales.']]),
        (['Partición', 'Imágenes', 'Porcentaje (%)', 'Clases finas', 'Clases gruesas'], [list(r) for r in GROCERY_SPLITS]),
        (['Clase', 'Origen', 'Imágenes', 'Rango W×H (px)', 'Luma media', 'Var. Laplaciano (med.)'], resumen_propio_rows),
        (['ID', 'Clase', 'Dispositivo', 'Resolución', 'FPS', 'Frames', 'Duración (s)', 'Tamaño', 'Observaciones'], vid_rows),
        (['Archivo o grupo original', 'Acción', 'Justificación técnica', 'Destino'], limp_rows),
        (['ID', 'Clase', 'Origen', 'Luma media', 'Var. Laplaciano', 'Observaciones'], baja_luz_rows),
        (['Producto', 'Archivo representativo', 'Forma (H, W, C)', 'Profundidad', 'Media R', 'Media G', 'Media B', 'Rango'], [list(r) for r in RGB_STATS]),
        (['Producto', 'Gris media', 'Gris std', 'H media', 'H std', 'S media', 'V media', '% S > 80', '% Amarillo (H 15–38)', '% Rojo/Fucsia'], [list(r) for r in COLOR_SPACE_STATS]),
        (['ID', 'Clase', 'Partición', 'Bounding Box (x, y, w, h)', 'Área máscara (%)', 'Método de anotación'], anot_rows),
        (['Imagen', 'Método', 'Luma media', 'Contraste (std)', 'Entropía (bits)', '% Saturado (>245)'], [list(r) for r in EQ_STATS]),
        (['Filtro', 'PSNR Gauss (dB)', 'SSIM Gauss', 'PSNR Sal y Pimienta (dB)', 'Retención bordes (%)', 'Criterio técnico'], [list(r) for r in FILTER_STATS]),
        (['Clase', 'Imágenes', 'Mediana (ms)', 'Media (ms)', 'Mínimo (ms)', 'Máximo (ms)'], tiempo_rows),
        (['Clase', 'Train orig.', 'Aumentadas (5×)', 'Train total', 'Val (intacto)', 'Test (intacto)', 'Total orig.'], split_rows),
        (['Sesión de captura', 'Train', 'Val', 'Test', 'Total'], ses_rows),
        (['Transformación', 'Parámetros reproducibles', 'Condición de retail simulada'], [list(r) for r in AUG_OPS_TABLE]),
        (['ID', 'Clase', 'Part.', 'Dice Base', 'IoU Base', 'Dice Opt.', 'IoU Opt.', 'Δ Dice'], seg_all_rows),
        (['Ámbito / Partición', 'Clase / Entorno', 'n', 'Dice Baseline', 'Dice Optimizado', 'IoU Optimizado'], seg_cls_rows),
        (['Entregable exigido por la guía', 'Archivo(s) en el repositorio', 'Estado'], [['Cuaderno Fase 1 (.ipynb y .html)', '<code>notebooks/01_fase1_planteamiento_adquisicion.ipynb</code><br><code>entrega1/01_fase1_planteamiento_adquisicion.html</code>', '<strong>Ejecutado y exportado</strong>'], ['Cuaderno Fase 2 (.ipynb y .html)', '<code>notebooks/02_fase2_preprocesamiento_segmentacion.ipynb</code><br><code>entrega1/02_fase2_preprocesamiento_segmentacion.html</code>', '<strong>Ejecutado y exportado</strong>'], ['Descripción y metadatos del dataset', '<code>metadata/*.csv</code>, <code>metadata/protocolo_captura.md</code>, <code>notebooks/README.md</code>', '<strong>Completo (enlace externo pendiente de subir a AVAC)</strong>'], ['Informe técnico de avance', '<code>entrega1/Informe_Tecnico_Entrega1.docx</code>', '<strong>Generado</strong>'], ['Presentación para sustentación', '<code>entrega1/Presentacion.pptx</code> y <code>entrega1/Presentacion.html</code>', '<strong>Generada (8 diapositivas)</strong>']]),
    ]

FIGURES = [('fig_s1_productos.png', 'Muestras representativas de las tres clases foco en condiciones reales de captura: Aceite Palma de Oro, Cereal Chocapic y Galleta Amor.'), ('fig_s2_publico.png', 'Ejemplos y distribución de clases del conjunto público Grocery Store Dataset utilizado como complemento de dominio retail.'), ('fig_s2_propio_videos.png', 'Distribución por origen y clase del dataset propio junto con fotogramas representativos de los videos de estante.'), ('fig_s3_resoluciones.png', 'Distribución de resoluciones (ancho vs. alto y megapíxeles) en las 48 imágenes del dataset propio.'), ('fig_s3_canales_rgb.png', 'Descomposición en canales R, G, B e histogramas normalizados sobre las tres imágenes representativas.'), ('fig_s4_espacios.png', 'Comparación visual entre RGB original, Escala de Grises y canales H, S y V del espacio HSV.'), ('fig_s4_hist_hue.png', 'Curvas de histograma comparativas en Escala de Grises, Matiz (H) y Saturación (S) para las tres clases.'), ('fig_s5_mascaras.png', 'Superposición de máscaras binarias de referencia (ground truth) y cajas delimitadoras verificadas.'), ('fig_s5_clahe_filtros.png', 'Comparativa visual de ecualización (Original vs. Global vs. CLAHE en V) y filtros reductores de ruido.'), ('fig_s6_split.png', 'Distribución estratificada 70/15/15 por producto y distribución de las sesiones entre particiones.'), ('fig_s6_augmentation.png', 'Visualización de las 5 transformaciones moderadas de Data Augmentation sobre las imágenes base preprocesadas.'), ('fig_s7_paso_a_paso.png', 'Secuencia paso a paso del pipeline clásico optimizado sobre las tres imágenes representativas frente al ground truth.'), ('fig_s7_recortes.png', 'Galería de los 14 recortes ROI generados automáticamente en validación y prueba (resultados/recortes/).'), ('fig_s8_exito_vs_fallo.png', 'Contraste visual entre casos de éxito en fondo limpio (Dice 0,95–0,99) y fallos típicos en góndolas densas o con reflejos.')]
REFERENCES = ['R. C. Gonzalez y R. E. Woods, Digital Image Processing, 4th ed. New York, NY, USA: Pearson, 2018.', 'R. Szeliski, Computer Vision: Algorithms and Applications, 2nd ed. Cham, Switzerland: Springer, 2022.', 'G. Bradski, "The OpenCV Library," Dr. Dobb\'s Journal of Software Tools, vol. 25, no. 11, pp. 120–123, 2000. [En línea]. Disponible en: https://docs.opencv.org', 'M. Klasson, C. Zhang y H. Kjellström, "A Hierarchical Grocery Store Image Dataset with Visual and Semantic Labels," en Proc. IEEE Winter Conf. on Applications of Computer Vision (WACV), Waikoloa Village, HI, USA, 2019, pp. 491–500.', 'E. Goldman, R. Herzig, A. Eisenschtat, J. Goldberger y T. Hassner, "Precise Detection in Densely Packed Scenes," en Proc. IEEE/CVF Conf. on Computer Vision and Pattern Recognition (CVPR), Long Beach, CA, USA, 2019, pp. 5227–5236.', 'K. Zuiderveld, "Contrast Limited Adaptive Histogram Equalization," en Graphics Gems IV, P. S. Heckbert, Ed. Boston, MA, USA: Academic Press, 1994, pp. 474–485.', 'N. Otsu, "A Threshold Selection Method from Gray-Level Histograms," IEEE Trans. Systems, Man, and Cybernetics, vol. 9, no. 1, pp. 62–66, Jan. 1979.', 'J. Canny, "A Computational Approach to Edge Detection," IEEE Trans. Pattern Analysis and Machine Intelligence, vol. PAMI-8, no. 6, pp. 679–698, Nov. 1986.', 'Z. Wang, A. C. Bovik, H. R. Sheikh y E. P. Simoncelli, "Image Quality Assessment: From Error Visibility to Structural Similarity," IEEE Trans. Image Processing, vol. 13, no. 4, pp. 600–612, Apr. 2004.']

TITLES = [
    "Actores y necesidades en el supermercado", "Requisitos y prioridades del sistema",
    "Particiones oficiales de Grocery Store Dataset", "Imágenes por producto y procedencia",
    "Videos grabados en el supermercado", "Decisiones registradas durante la limpieza",
    "Imágenes con luminancia media inferior a 60", "Dimensiones y estadísticas de los canales RGB",
    "Mediciones en gris y HSV en tres fotografías", "Máscaras de referencia y cajas delimitadoras",
    "Efectos de la ecualización a 384 × 384 píxeles", "Comparación de filtros ante ruido añadido",
    "Tiempo de preprocesamiento por imagen", "Distribución por producto antes y después del aumento",
    "Distribución de las sesiones", "Transformaciones aplicadas al entrenamiento",
    "Resultados de segmentación por imagen", "Resultados por producto y entorno",
    "Archivos de la primera entrega",
]


def field(p, instruction):
    node = OxmlElement("w:fldSimple")
    node.set(qn("w:instr"), instruction)
    p._p.append(node)


def compact(p, size=10):
    fmt = p.paragraph_format
    fmt.first_line_indent = Cm(0)
    fmt.line_spacing = 1.0
    fmt.space_after = Pt(3)
    for run in p.runs:
        run.font.size = Pt(size)
    return p


def plain(value):
    return html.unescape(re.sub(r"<[^>]*>", "", str(value).replace("<br>", "\n")))


def make_table(doc, index, data):
    heads, rows = data[index-1]
    label = str(index) if index < 15 else {15:"15a",16:"15b"}.get(index,str(index-1))
    caption = compact(doc.add_paragraph(f"Tabla {label}. {TITLES[index-1]}"), 11)
    caption.runs[0].bold = True
    caption.paragraph_format.keep_with_next = True
    table = doc.add_table(rows=0, cols=len(heads))
    table.style = "Table Grid"
    table.autofit = False
    matrix = [[plain(x) for x in row] for row in [heads, *rows]]
    weights = [min(48,max(8,max(len(x) for x in col)))**0.65 for col in zip(*matrix)]
    for column, weight in zip(table.columns, weights):
        column.width = Cm(15.85*weight/sum(weights))
    for i, row in enumerate(matrix):
        tr = table.add_row()
        prop = tr._tr.get_or_add_trPr()
        prop.append(OxmlElement("w:cantSplit"))
        if i == 0:
            prop.append(OxmlElement("w:tblHeader"))
        for col, cell, val in zip(table.columns,tr.cells,row):
            cell.width = col.width
            cell.text = val
            p = compact(cell.paragraphs[0])
            p.alignment = Align.RIGHT if i and re.match(r"^[+−\-]?\d",val) else Align.LEFT
            for run in p.runs:
                run.bold = i == 0
            if i == 0:
                p.paragraph_format.keep_with_next = True


def figure(doc, number):
    filename, title = FIGURES[number-1]
    path = FIG_DIR / filename
    with Image.open(path) as pic:
        ratio = pic.width / pic.height
    p = compact(doc.add_paragraph())
    p.alignment = Align.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Cm(min(15.8,14*ratio)))
    cap = compact(doc.add_paragraph(f"Figura {number}. {title.replace('clases foco','clases seleccionadas')}"))
    cap.alignment = Align.CENTER


def link(p,url):
    el = OxmlElement("w:hyperlink")
    el.set(qn("r:id"),p.part.relate_to(url,RT.HYPERLINK,is_external=True))
    run = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = url
    run.append(t)
    el.append(run)
    p._p.append(el)


def main():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Cm(2.54)
    sec.different_first_page_header_footer = True
    footer = sec.footer.paragraphs[0]
    footer.alignment = Align.CENTER
    field(footer,"PAGE")
    normal = doc.styles["Normal"]
    for style in (normal,doc.styles["Heading 1"],doc.styles["Heading 2"]):
        style.font.name = "Times New Roman"
        fonts = style.element.get_or_add_rPr().rFonts
        for key in ("asciiTheme","hAnsiTheme","eastAsiaTheme","cstheme"):
            fonts.attrib.pop(qn("w:"+key),None)
        style.font.color.rgb = RGBColor(0,0,0)
        style.font.size = Pt(14 if style.name=="Heading 1" else 12)
        if style != normal:
            style.font.bold = True
            style.paragraph_format.first_line_indent = Cm(0)
    fmt = normal.paragraph_format
    fmt.alignment = Align.JUSTIFY
    fmt.line_spacing = 1.5
    fmt.first_line_indent = Cm(1.25)
    fmt.space_after = Pt(6)
    p = compact(doc.add_paragraph())
    p.alignment = Align.CENTER
    p.add_run().add_picture(str(ROOT.parent/"practica1/logo_ups.png"),width=Cm(6))
    cover = [
        ("UNIVERSIDAD POLITÉCNICA SALESIANA",14,14),("CARRERA DE COMPUTACIÓN",12,4),
        ("VISIÓN POR COMPUTADOR",12,4),("PROYECTO INTEGRADOR",14,22),
        ("Sistema Inteligente de Reconocimiento de Productos en Imágenes y Video para Retail",14,8),
        ("Informe técnico de avance",12,12),("Entrega 1 – Fases 1 y 2",12,2),
        ("Integrantes",12,16),("Patricio Lucero\nBryam Mejía\nFernando Mejía\nErick Salinas",12,2),
        ("Docente",12,12),("Ing. Remigio Hurtado",12,2),("Periodo académico 69 (2026-2027)",12,12),
        ("Cuenca – Ecuador\nDiciembre de 2026",12,14)]
    for title,size,space in cover:
        p = compact(doc.add_paragraph(title),size)
        p.alignment = Align.CENTER
        p.paragraph_format.space_before = Pt(space)
        p.paragraph_format.line_spacing = 1.2
        p.runs[0].bold = title.isupper() or title in ("Integrantes","Docente")
    doc.add_page_break()
    p = compact(doc.add_paragraph("Índice de contenidos"),14)
    p.runs[0].bold = True
    p.alignment = Align.CENTER
    field(doc.add_paragraph(),r'TOC \o "1-2" \h \z \u')
    doc.add_page_break()
    data = report_tables()
    def h(title): doc.add_heading(title,1)
    def sub(title): doc.add_heading(title,2)
    def body(text): doc.add_paragraph(text)
    def tab(i): make_table(doc,i,data)
    def fig(i): figure(doc,i)

    h("Resumen")
    body("En un estante de supermercado, el color de un envase puede ayudar a localizarlo, pero también puede confundirse con el de los productos vecinos. En esta primera entrega estudiamos hasta qué punto se puede separar un producto del fondo antes de intentar reconocerlo. Trabajamos con Aceite Palma de Oro, cereal Chocapic y galletas Amor. Reunimos 32 fotografías propias y 16 imágenes de catálogo, registramos dos videos de estante y analizamos las particiones del conjunto público Grocery Store Dataset.")
    body("En la primera fase revisamos la procedencia y la calidad de las imágenes y comparamos su representación en RGB, gris y HSV. En la segunda preparamos máscaras de referencia, ajustamos el contraste y comparamos dos métodos de segmentación. Reservamos siete imágenes para validación y siete para prueba. En estas últimas, la coincidencia media con la máscara de referencia, medida con Dice, pasó de 0,6660 a 0,6784. La diferencia fue mayor en validación. Al reunir ambas particiones, los recortes de catálogo se ajustaron mejor al contorno anotado que los de las fotografías propias. La presencia de envases contiguos y los reflejos sobre el plástico limitaron la separación. Estos resultados sirven de referencia para evaluar métodos de reconocimiento en las siguientes fases.")
    body("Palabras clave: visión por computador, supermercados, segmentación de imágenes, espacios de color, OpenCV.")
    h("Introducción")
    body("Para comprobar qué producto ocupa un espacio en una góndola, primero hay que decidir dónde termina un envase y empieza el siguiente. Una caja de cereal fotografiada sobre un fondo liso ofrece un contorno reconocible. En el supermercado, esa misma caja puede aparecer junto a otra de color y tamaño parecidos. Esta diferencia orientó la selección de fotografías y la comparación entre métodos.")
    body("El proyecto busca reconocer productos en imágenes y video y relacionarlos con datos de inventario. Esta entrega cubre la adquisición de imágenes de la unidad 1 y el preprocesamiento y la segmentación clásica de la unidad 2. La evidencia experimental consiste en máscaras y recortes de imágenes fijas. Los videos quedan disponibles para las pruebas de reconocimiento previstas más adelante.")
    h("1. Planteamiento del problema")
    sub("1.1. El producto y su entorno")
    body("El reponedor necesita identificar productos ausentes o mal ubicados. En las fotografías de Chocapic aparecen cajas de otras marcas con tonos cálidos. En la despensa, otra botella de aceite comparte el color dorado de Palma de Oro. Si se agrupan dos envases en un mismo recorte, el reconocimiento posterior recibe información de ambos. Por ello evaluamos primero la calidad del contorno.")
    fig(1)
    sub("1.2. Actores, requisitos y criterios de evaluación")
    body("La guía plantea una solución que llegue desde la captura hasta la consulta de inventario. Las tablas 1 y 2 distinguen a quienes usarían esa información y recogen los requisitos del sistema completo. Para las fases actuales tienen prioridad el registro de procedencia, la preparación de imágenes y la evaluación de las regiones segmentadas.")
    tab(1); tab(2)
    body("Evaluamos la limpieza mediante lectura válida, revisión de orientación y comparación de archivos. Para el preprocesamiento se fijaron como referencias una proporción de píxeles saturados de hasta 1 % y un SSIM de al menos 0,85 frente al ruido gaussiano. Para los recortes se emplearon Dice e IoU. La meta de Dice de 0,70 corresponde a la etapa posterior de aprendizaje profundo. La cámara, la luz del local y la privacidad de las personas limitan las condiciones de adquisición.")
    h("2. Adquisición y preparación del conjunto de datos")
    sub("2.1. Selección del conjunto público")
    body("Seleccionamos Grocery Store Dataset [4] porque reúne imágenes de supermercado con etiquetas de producto y particiones oficiales. Sus 5.421 imágenes permiten estudiar la variedad visual de 81 clases agrupadas en 43 categorías. SKU-110K [5] ofrece cajas de objetos en estantes densos, útiles para localizar envases, aunque su etiqueta genérica no identifica nuestras tres clases. Las imágenes de CIFAR, de 32 × 32 píxeles, ofrecen poco detalle para examinar las etiquetas de los empaques.")
    tab(3); fig(2)
    sub("2.2. Procedencia de las fotografías y los videos")
    body("El protocolo del proyecto recoge la indicación docente de trabajar con tres clases, frente a las diez de la guía general. De las 48 imágenes reunidas, 22 son fotografías de supermercado, seis se tomaron en despensa, cuatro muestran botellas de aceite individuales y 16 provienen de catálogos web. El cereal y las galletas cuentan con fotografías y video de estante. Para el aceite se dispone de fotografías individuales, de despensa y de catálogo.")
    tab(4); tab(5); fig(3)
    sub("2.3. Limpieza y condiciones de captura")
    body("El inventario registra un hash SHA-256 distinto por imagen. La comparación perceptual permitió reconocer dos capturas de ráfaga con encuadre casi idéntico, separadas de sus respectivas tomas por uno y dos segundos (distancia dHash de 4). El registro de limpieza conserva los motivos de exclusión. Un hash diferente identifica archivos distintos, incluso cuando muestran una escena muy parecida.")
    tab(6)
    body("Cinco imágenes tienen luminancia media inferior a 40 sobre 255. Conservamos esas tomas para evaluar el tratamiento de sombras. En particular, una varianza baja del Laplaciano en una fotografía oscura puede reflejar escaso contraste. Por sí sola, esta medida no basta para atribuir el resultado al movimiento de la cámara.")
    tab(7)
    h("3. Representación de imágenes y espacios de color")
    sub("3.1. Resolución, canales e histogramas")
    body("Las fotografías móviles de 3024 × 4032 píxeles contienen mucho más detalle que las imágenes pequeñas del catálogo. La orientación también cambia entre tomas. Una imagen RGB de ocho bits por canal guarda tres valores enteros entre 0 y 255 por píxel, equivalentes a 24 bits. Para comparar productos se conservaron el ancho y el alto originales y se examinaron por separado los canales rojo, verde y azul.")
    fig(4); tab(8); fig(5)
    sub("3.2. Comparación entre gris, RGB y HSV")
    body("Las tres escenas representativas tienen medias en gris entre 107,8 y 114,1. Una intensidad parecida puede corresponder al amarillo del aceite o al rojo del empaque de galletas. RGB conserva esa diferencia, aunque sus tres componentes varían con la iluminación. HSV permite examinar el matiz H entre los píxeles de saturación suficiente y tratar aparte el brillo V.")
    tab(9); fig(6); fig(7)
    body("Al considerar los píxeles con S superior a 80, el 91,5 % de los de la escena de aceite cae en el intervalo amarillo. El rojo y el fucsia reúnen el 86,5 % en la escena de Chocapic y el 67,4 % en la de Amor. El matiz ayuda a distinguir el aceite en estos ejemplos. El solapamiento entre los otros dos productos limita el valor de un umbral de color para identificar marcas.")
    h("4. Anotación y preprocesamiento")
    sub("4.1. Máscaras de referencia")
    body("Para las 14 imágenes de evaluación se dispuso de una máscara binaria y de la caja que encierra sus píxeles de primer plano. En las escenas complejas se utilizaron polígonos manuales. En las imágenes de catálogo, el fondo uniforme permitió obtener máscaras por relleno de regiones. La superposición sobre cada imagen permitió revisar el borde elegido y distinguir el envase de sus vecinos.")
    tab(10); fig(8)
    sub("4.2. Tamaño, contraste y reducción de ruido")
    body("El ajuste Letterbox conserva las proporciones del envase al llevar la imagen a 384 × 384 píxeles. Se usa interpolación de área al reducir y cúbica al ampliar, con borde reflectante para completar el cuadrado. Después se aplica CLAHE al canal V de HSV, con límite de contraste de 2,0 y cuadrícula de 8 × 8 [6]. El flujo termina con un filtro gaussiano de 3 × 3 (σ = 0,8) y la normalización a valores float32 entre 0 y 1.")
    tab(11)
    body("En la toma oscura de Chocapic, la entropía pasó de 5,81 a 6,67 bits con CLAHE. La ecualización global aclaró más la escena, pero llevó una mayor fracción de píxeles por encima de 245. En las cuatro comparaciones, esa fracción con CLAHE estuvo entre 0,00 % y 0,50 %. El resultado respalda la elección de una corrección local cuando interesa conservar detalle en zonas claras del empaque.")
    tab(12)
    body("Con ruido gaussiano añadido, el filtro gaussiano obtuvo en promedio 26,12 dB de PSNR y 0,882 de SSIM [9]. La primera medida resume el error de intensidad y la segunda compara la estructura de la imagen. Ante ruido de sal y pimienta, la mediana consiguió el mejor PSNR y también retuvo más bordes. La elección del filtro depende, por tanto, del tipo de deterioro que se busca corregir.")
    fig(9); tab(13)
    body("Los tiempos de la tabla 13 corresponden al preprocesamiento registrado por imagen, incluida la lectura de archivos. La mediana global fue de aproximadamente 98,2 ms. La mezcla de imágenes móviles de alta resolución con archivos pequeños de catálogo debe tenerse en cuenta al interpretar esta cifra. La velocidad de inferencia en video queda para una evaluación posterior.")
    sub("4.3. División y aumento de datos")
    body("El script asigna identificadores concretos a validación y prueba y reserva los restantes para entrenamiento. Así se obtienen 34, siete y siete imágenes, respectivamente. Las cinco transformaciones se aplican después de dividir y solo a las 34 de entrenamiento. Al conservar cada original y añadir sus cinco variantes se llega a 204 imágenes disponibles para entrenar.")
    tab(14); tab(15); tab(16)
    body("La separación se hizo por imagen. Cuatro fotografías de Coral quedaron en entrenamiento y tres en prueba. De Supermaxi, trece quedaron en entrenamiento y dos en validación. También se comparten sesiones de despensa y de fotografías individuales. Aunque se retiraron las ráfagas identificadas, las particiones pueden contener encuadres e iluminación parecidos. Por ello estas pruebas no miden la generalización a sesiones completamente nuevas.")
    fig(10); fig(11)
    h("5. Segmentación clásica de productos")
    sub("5.1. Métodos y métricas")
    body("El método inicial convierte la imagen a gris, aplica suavizado gaussiano de 5 × 5 y calcula un umbral con Otsu [7]. Ajusta la polaridad según el borde, ejecuta apertura y cierre de 5 × 5 y conserva el contorno de mayor área. El método optimizado estima el color mediano del marco exterior en CIE Lab. Combina la distancia a ese color con la saturación HSV (pesos 0,72 y 0,28), aplica Otsu en la región válida y refina la máscara mediante apertura de 5 × 5 y cierre de 9 × 9. Usa bordes de Canny con umbrales 60 y 160 [8] y un área mínima del 1,8 % de la región válida para seleccionar contornos.")
    body("Sea P el conjunto de píxeles predichos como producto y G el de la máscara de referencia. Dice mide el doble del área común respecto de la suma de ambas áreas. IoU divide la intersección por la unión. En ambos casos, 1 indica coincidencia completa. Las métricas evalúan el contorno del producto, no la identificación de su marca.")
    for formula in ("Dice = 2 |P ∩ G| / (|P| + |G|)", "IoU = |P ∩ G| / |P ∪ G|"):
        p = compact(doc.add_paragraph())
        p.alignment = Align.CENTER
        math = OxmlElement("m:oMath")
        r = OxmlElement("m:r")
        t = OxmlElement("m:t")
        t.text = formula
        r.append(t); math.append(r); p._p.append(math)
    fig(12); fig(13)
    sub("5.2. Resultados de validación y prueba")
    tab(17); tab(18)
    body("El aumento medio de Dice fue de 0,1187 en validación y de 0,0124 en prueba. En la foto de estante 01 de galletas Amor, el valor bajó de 0,5118 a 0,3791. Este ejemplo muestra por qué el promedio debe leerse junto con los resultados individuales: cambiar el criterio de selección del contorno puede beneficiar a unas escenas y empeorar otras.")
    sub("5.3. Interpretación de los errores")
    body("Las seis imágenes de catálogo alcanzaron un Dice medio de 0,97775 con el método optimizado. En las ocho fotografías propias el promedio fue de 0,4413. Este segundo grupo incluye tomas individuales, de despensa y de góndola. Los contornos se separan con facilidad cuando el fondo es uniforme. En el estante, los colores de cajas vecinas se parecen entre sí y los reflejos interrumpen el borde del empaque. En la despensa, las botellas de Palma de Oro y Criollo ilustran el problema de los objetos contiguos.")
    fig(14)
    h("6. Conclusiones")
    body("Registrar la procedencia de cada imagen cambió la interpretación de los resultados. Las fotografías de catálogo permiten comprobar si un método recupera un contorno bien definido. Las tomas de supermercado plantean otra dificultad: elegir un envase entre varios visualmente similares. Un promedio que reúna ambas situaciones oculta parte de esa diferencia.")
    body("La comparación de canales justificó conservar el color y ajustar el brillo por separado. CLAHE permitió recuperar contraste en una toma oscura con una proporción baja de píxeles saturados. Sin embargo, distinguir mejor los colores de una escena no resuelve por sí solo la separación entre envases del mismo tono. La pequeña diferencia de Dice en prueba y el número reducido de máscaras aconsejan interpretar el método clásico como referencia para la siguiente entrega.")
    h("7. Recomendaciones")
    body("Conviene incorporar fotografías y video de Palma de Oro en supermercado, así como tomas individuales de Chocapic y Amor sobre fondos sencillos. Registrar nuevas sesiones con diferentes condiciones de iluminación permitiría reservar sesiones completas para prueba y evaluar el efecto del cambio de entorno.")
    body("Para los envases que se tocan, se propone evaluar Watershed con marcadores. En las fases siguientes se prevé comparar descriptores HOG, SIFT y LBP y clasificadores como SVM y Random Forest, además de evaluar segmentación supervisada con YOLOv8-seg. La comparación deberá conservar resultados diferenciados para catálogo y escenas reales.")
    h("8. Referencias bibliográficas")
    for i,ref in enumerate(REFERENCES,1):
        p = doc.add_paragraph(f"[{i}] {ref}")
        p.paragraph_format.left_indent = Cm(.9)
        p.paragraph_format.first_line_indent = Cm(-.9)
        p.paragraph_format.keep_together = True
    h("Anexo. Material de la entrega")
    body("Los identificadores de las imágenes permiten relacionar fotografías, anotaciones, recortes y mediciones. Los inventarios distinguen la procedencia y la sesión de captura. Las dos versiones de cada cuaderno permiten consultar tanto el código como sus salidas guardadas.")
    tab(19)
    p = doc.add_paragraph("Repositorio del proyecto: ")
    link(p,"https://github.com/patrici0l/vision-por-computador")
    body("Enlace público al conjunto de datos para AVAC: pendiente de publicación.")
    doc.core_properties.title = "Informe técnico de avance — Entrega 1"
    doc.core_properties.author = "Patricio Lucero, Bryam Mejía, Fernando Mejía y Erick Salinas"
    doc.save(DEST)


if __name__ == "__main__":
    main()

