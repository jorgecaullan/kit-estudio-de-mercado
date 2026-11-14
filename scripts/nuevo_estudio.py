# -*- coding: utf-8 -*-
"""Crea la carpeta de un estudio nuevo con su configuracion y sus reglas.

  python scripts/nuevo_estudio.py "C:/.../Escritorio/estudio tal" --titulo "Competencia en Reels"
  python scripts/nuevo_estudio.py "C:/.../estudio tal v2" --desde "C:/.../estudio tal"

Con --desde, el estudio nuevo es la version siguiente de otro, que no se toca. Se trae:
- la configuracion de estudio.json, con "estudio_anterior" apuntando al viejo;
- el brief y todas las cuentas de referentes.json. Las que estaban elegidas vuelven a
  "propuesto" (hay que pasarlas otra vez por las reglas), con lo que eran en "anterior";
- el reels.json de cada cuenta, para no volver a pagar la descarga;
- las clasificaciones (familias, produccion, ganchos, ctas), que valen para los videos
  que vuelvan a salir.
Los videos no se copian ahora: nuevo_referente.py los trae del estudio anterior, con su
transcripcion y su ficha, si vuelven a salir elegidos.
"""
import argparse
import os
import shutil
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c

CLASIFICACIONES = ("familias.json", "produccion.json", "ganchos.json", "ctas.json")
GITIGNORE = "*.mp4\n*.jpg\n*.wav\n"


def heredar(origen, destino, cfg, fijados):
    """Copia del estudio anterior lo que sirve a la version nueva."""
    previa = c.jload(os.path.join(origen, "estudio.json")) or {}
    for k, v in previa.items():
        if not k.startswith("_") and k not in fijados:
            cfg[k] = v
    cfg["estudio_anterior"] = origen

    lista = c.lista_referentes(origen)
    lista["brief"]["version_anterior"] = {"ruta": origen, "fecha": date.today().isoformat()}
    copiadas = 0
    for r in lista["referentes"]:
        r["anterior"] = {"estado": r.get("estado"), "seleccion": r.pop("seleccion", None)}
        if r.get("estado") == "elegido":
            r["estado"] = "propuesto"
        carpeta = r.get("carpeta")
        reels = os.path.join(origen, carpeta or "", "reels.json")
        if carpeta and os.path.exists(reels):
            os.makedirs(os.path.join(destino, carpeta), exist_ok=True)
            shutil.copy(reels, os.path.join(destino, carpeta, "reels.json"))
            copiadas += 1
    c.jdump(c.ruta_referentes(destino), lista)

    for nombre in CLASIFICACIONES:
        src = os.path.join(origen, nombre)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(destino, nombre))
    return len(lista["referentes"]), copiadas


def main():
    p = argparse.ArgumentParser(description="Crea un estudio nuevo")
    p.add_argument("ruta", help="Carpeta del estudio a crear")
    p.add_argument("--desde", default=None,
                   help="Estudio anterior del que esta es la version siguiente")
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
    origen = None
    if a.desde:
        origen = os.path.abspath(a.desde)
        if not os.path.exists(os.path.join(origen, "estudio.json")):
            sys.exit(f"No es un estudio (falta estudio.json): {origen}")
    os.makedirs(destino, exist_ok=True)

    cfg = dict(c.CONFIG_POR_DEFECTO)
    fijados = {k: v for k, v in (("titulo", a.titulo), ("subtitulo", a.subtitulo),
                                 ("referentes_esperados", a.referentes),
                                 ("videos_por_referente", a.videos)) if v}
    cfg.update(fijados)

    for plantilla in ("familias.json", "produccion.json", "referentes.json"):
        shutil.copy(os.path.join(c.PLANTILLAS, plantilla), os.path.join(destino, plantilla))
    heredadas = heredar(origen, destino, cfg, fijados) if origen else None

    cfg["_kit"] = c.KIT
    c.jdump(os.path.join(destino, "estudio.json"), cfg)
    open(os.path.join(destino, ".gitignore"), "w", encoding="utf-8").write(GITIGNORE)

    reglas = open(os.path.join(c.PLANTILLAS, "CLAUDE.md"), encoding="utf-8").read()
    reglas = reglas.replace("{{KIT}}", c.KIT.replace("\\", "/"))
    open(os.path.join(destino, "CLAUDE.md"), "w", encoding="utf-8").write(reglas)

    print("Estudio creado en:", destino)
    print("  estudio.json   configuracion (titulo, nº de referentes, modelo de whisper)")
    print("  familias.json  taxonomia de tipos de contenido")
    print("  produccion.json  niveles de dificultad de produccion")
    print("  referentes.json  el brief y las cuentas candidatas de la busqueda")
    print("  CLAUDE.md      las reglas del flujo, para la sesion de Claude")
    if heredadas:
        print(f"\nVersion nueva de: {origen}")
        print(f"  {heredadas[0]} cuentas heredadas ({heredadas[1]} con reels.json); las "
              f"elegidas vuelven a 'propuesto'")
        print("\nAbre esa carpeta con Claude: repasa el brief con el usuario, pasa las cuentas"
              "\nheredadas por las reglas nuevas y completa la busqueda.")
    else:
        print("\nAbre esa carpeta con Claude y cuentale que buscas y como quieres posicionarte;"
              "\no, si ya tienes los referentes, pasale los links del primero.")


if __name__ == "__main__":
    main()
