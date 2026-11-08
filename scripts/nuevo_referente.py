# -*- coding: utf-8 -*-
"""Descarga los reels de un referente y lanza el procesado.

  python scripts/nuevo_referente.py --estudio "ruta" Boxmagic <link1> <link2> ...

Avisa de links repetidos y de si faltan videos para llegar al numero esperado.
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c

AQUI = os.path.dirname(os.path.abspath(__file__))


def shortcode(url):
    m = re.search(r"/(?:reel|reels|p|tv)/([A-Za-z0-9_-]+)", url)
    return m.group(1) if m else None


def main():
    p = c.argumentos("Descarga y procesa los reels de un referente", [
        (["referente"], {"help": "Nombre de la carpeta del referente"}),
        (["links"], {"nargs": "+", "help": "Links de Instagram"}),
        (["--solo-descargar"], {"action": "store_true",
                                "help": "No lanzar el procesado al terminar"}),
    ])
    a = p.parse_args()
    est = c.estudio(a.estudio)
    cfg = c.config(est)
    ytdlp = c.ytdlp()

    carpeta = os.path.join(est, a.referente)
    os.makedirs(carpeta, exist_ok=True)

    codigos, repetidos, invalidos = [], [], []
    for url in a.links:
        sc = shortcode(url)
        if not sc:
            invalidos.append(url)
            continue
        if sc in codigos:
            repetidos.append(sc)
            continue
        codigos.append(sc)

    for sc in codigos:
        dst = os.path.join(carpeta, sc + ".mp4")
        if os.path.exists(dst):
            print(f"  {sc}: ya descargado")
            continue
        r = c.correr([ytdlp, "--no-warnings", "-o", dst, "-f", "mp4/best",
                      f"https://www.instagram.com/reel/{sc}/"])
        print(f"  {sc}: {'descargado' if os.path.exists(dst) else 'ERROR ' + r.stderr[-300:]}")

    # plantilla de views para rellenar con los play counts
    vpath = os.path.join(carpeta, "views.json")
    previas = c.jload(vpath) or {}
    faltan = [sc for sc in codigos if sc not in previas]
    if faltan:
        for sc in faltan:
            previas[sc] = None
        c.jdump(vpath, previas)
        print("plantilla de views:", vpath)

    print()
    if invalidos:
        print("LINKS NO RECONOCIDOS:")
        for u in invalidos:
            print("  ", u)
    if repetidos:
        print(f"LINKS REPETIDOS EN LA TANDA ({len(repetidos)}): " + ", ".join(repetidos))
        print("  -> pide al usuario los que falten antes de dar el referente por cerrado")
    esperados = cfg["videos_por_referente"]
    if len(codigos) < esperados:
        print(f"OJO: {len(codigos)} videos unicos de los {esperados} esperados.")

    if a.solo_descargar:
        return
    print("\n--- procesando ---", flush=True)
    subprocess.run([sys.executable, "-I", os.path.join(AQUI, "procesar.py"),
                    "--estudio", est, a.referente])


if __name__ == "__main__":
    main()
