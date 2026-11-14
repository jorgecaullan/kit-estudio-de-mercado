# -*- coding: utf-8 -*-
"""Une datos.json + fichas.json + views.json de cada referente en un unico Excel.

  python scripts/generar_excel.py --estudio "ruta"
"""
import os
import sys

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c

IMG_H = 190  # px

COLS = [
    ("Referente", 16), ("Cuenta IG", 16), ("Seguidores", 11), ("Web", 24),
    ("#", 4), ("Frame 0", 15), ("Link del video", 30), ("Formato", 24),
    ("Lo publica", 16), ("Fecha", 11), ("Dur. (s)", 8), ("Views", 11),
    ("Likes", 9), ("Coment.", 9), ("ER %", 8), ("Resumen", 60), ("Cómo adaptarlo", 50),
    ("Guion (ES)", 80),
]

COLS_ADS = [
    ("Marca", 18), ("#", 4), ("Frame 0", 15), ("Link en la Biblioteca", 30), ("Formato", 24),
    ("Desde", 11), ("Días activo", 9), ("Versiones", 9), ("Activo", 8), ("Dur. (s)", 8),
    ("Texto del anuncio", 50), ("Resumen", 50), ("Cómo adaptarlo", 50), ("Guion (ES)", 80),
]

AZUL = PatternFill("solid", fgColor="1F3864")
GRIS = PatternFill("solid", fgColor="F2F2F2")
BORDE = Border(*[Side(style="thin", color="BFBFBF")] * 4)


def cabecera(ws, cols):
    for i, (titulo, ancho) in enumerate(cols, 1):
        cel = ws.cell(1, i, titulo)
        cel.fill, cel.font = AZUL, Font(color="FFFFFF", bold=True, size=11)
        cel.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = ancho
    ws.row_dimensions[1].height = 28


def hoja_anuncios(wb, est):
    """Hoja aparte con los anuncios de Meta elegidos de cada marca (<Carpeta>/anuncios/)."""
    marcas = c.marcas_con_anuncios(est)
    if not marcas:
        return 0
    ws = wb.create_sheet("Anuncios")
    cabecera(ws, COLS_ADS)
    ws.freeze_panes = "C2"
    lista = c.lista_referentes(est)
    fila = 2
    for d in marcas:
        base = c.carpeta_anuncios(est, d)
        datos = c.jload(os.path.join(base, "datos.json")) or {}
        fichas = (c.jload(os.path.join(base, "fichas.json")) or {}).get("videos", {})
        rev = c.revision(est, os.path.join(d, "anuncios"))
        nombre = (c.ficha_cuenta(lista, carpeta=d) or {}).get("nombre_visible") or d
        for n, x in enumerate(datos.get("anuncios", []), 1):
            fi = fichas.get(x["id"], {})
            valores = [nombre, n, "", x.get("url"), fi.get("formato", ""), x.get("inicio"),
                       x.get("dias"), x.get("versiones"), "sí" if x.get("activo") else "no",
                       round(x["duracion_s"]) if x.get("duracion_s") else None,
                       x.get("texto", ""), fi.get("resumen", ""),
                       fi.get("adaptacion") or (rev.get(x["id"]) or {}).get("adaptacion", ""),
                       fi.get("guion_es") or x.get("guion_crudo", "")]
            for i, val in enumerate(valores, 1):
                cel = ws.cell(fila, i, val)
                cel.border = BORDE
                wrap = i in (4, 5, 11, 12, 13, 14)
                cel.alignment = Alignment(vertical="top", wrap_text=wrap,
                                          horizontal="left" if wrap else "center")
            if x.get("url"):
                ws.cell(fila, 4).hyperlink = x["url"]
                ws.cell(fila, 4).font = Font(color="0563C1", underline="single", size=9)
            img = os.path.join(base, "frames", x["id"] + ".jpg")
            if os.path.exists(img):
                xi = XLImage(img)
                xi.height, xi.width = IMG_H, int(xi.width * IMG_H / xi.height)
                ws.add_image(xi, f"C{fila}")
            ws.row_dimensions[fila].height = IMG_H * 0.75
            fila += 1
    return fila - 2


def main():
    a = c.argumentos("Genera el Excel del estudio").parse_args()
    est = c.estudio(a.estudio)
    cfg = c.config(est)
    salida = os.path.join(est, cfg["nombre_excel"])

    wb = Workbook()
    ws = wb.active
    ws.title = "Videos"

    for i, (titulo, ancho) in enumerate(COLS, 1):
        cel = ws.cell(1, i, titulo)
        cel.fill, cel.font = AZUL, Font(color="FFFFFF", bold=True, size=11)
        cel.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = ancho
    ws.row_dimensions[1].height = 28
    ws.freeze_panes = "E2"

    fila = 2
    faltan_views = []
    for nombre in c.referentes(est):
        carpeta = os.path.join(est, nombre)
        datos = c.jload(os.path.join(carpeta, "datos.json"))
        fichas = c.jload(os.path.join(carpeta, "fichas.json")) or {}
        views = c.jload(os.path.join(carpeta, "views.json")) or {}
        f_vid = fichas.get("videos", {})
        revision = c.revision(est, nombre)

        for n, v in enumerate(datos["videos"], 1):
            sc = v["shortcode"]
            fi = f_vid.get(sc, {})
            adaptacion = fi.get("adaptacion") or (revision.get(sc) or {}).get("adaptacion", "")
            vw = views.get(sc)
            likes, coms = v.get("likes") or 0, v.get("comentarios") or 0
            ocultos = bool(fi.get("likes_ocultos"))
            er = round((likes + coms) / vw * 100, 2) if (vw and not ocultos) else None
            if ocultos:
                likes = "oculto"
            if not vw:
                faltan_views.append(f"{nombre}/{sc}")
            fecha = v.get("fecha") or ""
            fecha = f"{fecha[6:8]}/{fecha[4:6]}/{fecha[:4]}" if len(fecha) == 8 else fecha

            valores = [
                fichas.get("referente", nombre),
                "@" + (fichas.get("cuenta") or v.get("cuenta") or ""),
                fichas.get("seguidores"), fichas.get("web", ""), n, "", v["url"],
                fi.get("formato", ""),
                ("@" + fi["autor"]) if fi.get("autor") else "la marca",
                fecha, round(v["duracion_s"]) if v.get("duracion_s") else None,
                vw, likes, coms, er, fi.get("resumen", ""), adaptacion,
                fi.get("guion_es") or v.get("guion_crudo", ""),
            ]
            for i, val in enumerate(valores, 1):
                cel = ws.cell(fila, i, val)
                cel.border = BORDE
                wrap = i in (4, 7, 8, 16, 17, 18)
                cel.alignment = Alignment(vertical="top", wrap_text=wrap,
                                          horizontal="left" if wrap else "center")
                if fila % 2 == 0:
                    cel.fill = GRIS
            ws.cell(fila, 7).hyperlink = v["url"]
            ws.cell(fila, 7).font = Font(color="0563C1", underline="single", size=9)
            if fichas.get("web"):
                ws.cell(fila, 4).hyperlink = fichas["web"]
                ws.cell(fila, 4).font = Font(color="0563C1", underline="single")
            if er is None:
                ws.cell(fila, 15, "likes ocultos" if ocultos else "pendiente").font = Font(
                    color="C00000", italic=True)

            img = os.path.join(carpeta, "frames", sc + ".jpg")
            if os.path.exists(img):
                xi = XLImage(img)
                xi.height, xi.width = IMG_H, int(xi.width * IMG_H / xi.height)
                ws.add_image(xi, f"F{fila}")
            ws.row_dimensions[fila].height = IMG_H * 0.75
            fila += 1

    filas_ads = hoja_anuncios(wb, est)
    wb.save(salida)
    print("Excel:", salida)
    print("Filas:", fila - 2, "| anuncios:", filas_ads)
    if faltan_views:
        print(f"\nSin views ({len(faltan_views)}):", ", ".join(faltan_views))


if __name__ == "__main__":
    main()
