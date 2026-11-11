# -*- coding: utf-8 -*-
"""Crea la carpeta de un estudio nuevo con su configuracion y sus reglas.

  python scripts/nuevo_estudio.py "C:/.../Escritorio/estudio tal" --titulo "Competencia en Reels"
"""
import argparse
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c


def main():
    p = argparse.ArgumentParser(description="Crea un estudio nuevo")
    p.add_argument("ruta", help="Carpeta del estudio a crear")
    p.add_argument("--titulo", default=None, help="Titulo de la web")
    p.add_argument("--subtitulo", default=None)
    p.add_argument("--referentes", type=int, default=None,
                   help="Cuantos referentes tendra el estudio (por defecto 10)")
    p.add_argument("--videos", type=int, default=None,
                   help="Cuantos videos por referente (por defecto 5)")
    a = p.parse_args()

    destino = os.path.abspath(a.ruta)
    if os.path.exists(destino) and os.listdir(destino):
        sys.exit(f"La carpeta ya existe y no esta vacia: {destino}")
    os.makedirs(destino, exist_ok=True)

    cfg = dict(c.CONFIG_POR_DEFECTO)
    if a.titulo:
        cfg["titulo"] = a.titulo
    if a.subtitulo:
        cfg["subtitulo"] = a.subtitulo
    if a.referentes:
        cfg["referentes_esperados"] = a.referentes
    if a.videos:
        cfg["videos_por_referente"] = a.videos
    cfg["_kit"] = c.KIT
    c.jdump(os.path.join(destino, "estudio.json"), cfg)

    for plantilla in ("familias.json", "produccion.json", "referentes.json"):
        shutil.copy(os.path.join(c.PLANTILLAS, plantilla), os.path.join(destino, plantilla))

    reglas = open(os.path.join(c.PLANTILLAS, "CLAUDE.md"), encoding="utf-8").read()
    reglas = reglas.replace("{{KIT}}", c.KIT.replace("\\", "/"))
    open(os.path.join(destino, "CLAUDE.md"), "w", encoding="utf-8").write(reglas)

    print("Estudio creado en:", destino)
    print("  estudio.json   configuracion (titulo, nº de referentes, modelo de whisper)")
    print("  familias.json  taxonomia de tipos de contenido, vacia")
    print("  produccion.json  niveles de dificultad de produccion, vacio")
    print("  referentes.json  el brief y las cuentas candidatas de la busqueda")
    print("  CLAUDE.md      las reglas del flujo, para la sesion de Claude")
    print("\nAbre esa carpeta con Claude y cuentale que buscas y como quieres posicionarte;"
          "\no, si ya tienes los referentes, pasale los links del primero.")


if __name__ == "__main__":
    main()
