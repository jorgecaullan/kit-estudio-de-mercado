# -*- coding: utf-8 -*-
"""Descarga los reels de un referente y lanza el procesado.

  python scripts/nuevo_referente.py --estudio "ruta" Boxmagic <link1> <link2> ...
  python scripts/nuevo_referente.py --estudio "ruta" Boxmagic --seleccion

Con --seleccion toma los links de <Carpeta>/seleccion.json (lo deja elegir_videos.py) y,
como los play counts ya vienen de reels.json, deja views.json relleno y fichas.json con la
cabecera de la cuenta. Avisa de links repetidos y de si faltan videos.

Si Instagram bloquea la descarga anonima, saca las URL de los videos con
scripts/remoto/urls_video.py y pasalas con --urls <url>.

No baja lo que ya tiene: un mp4 de <Carpeta>/candidatos/ (lo dejo revisar_candidatos.py)
se mueve a su sitio, y si el estudio es una version nueva ("estudio_anterior" en
estudio.json) se copian de alli el mp4, el frame, la transcripcion y la ficha del video.
"""
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c

AQUI = os.path.dirname(os.path.abspath(__file__))


def shortcode(url):
    m = re.search(r"/(?:reel|reels|p|tv)/([A-Za-z0-9_-]+)", url)
    return m.group(1) if m else None


def cabecera_fichas(est, referente, carpeta):
    """fichas.json con los datos de la cuenta que ya estan en referentes.json."""
    ruta = os.path.join(carpeta, "fichas.json")
    ficha = c.ficha_cuenta(c.lista_referentes(est), carpeta=referente)
    if os.path.exists(ruta) or not ficha:
        return
    c.jdump(ruta, {
        "referente": ficha.get("nombre_visible") or ficha.get("nombre") or referente,
        "cuenta": ficha.get("cuenta"),
        "nombre": ficha.get("nombre"),
        "seguidores": ficha.get("seguidores"),
        "web": ficha.get("web"),
        "bio": ficha.get("bio"),
        "videos": {},
    })
    print("cabecera de fichas:", ruta)


def reutilizar(est, referente, carpeta, sc):
    """Trae el video de candidatos/ o del estudio anterior. Devuelve de donde, o None."""
    dst = os.path.join(carpeta, sc + ".mp4")
    cand = os.path.join(carpeta, "candidatos", sc + ".mp4")
    if os.path.exists(cand):
        shutil.move(cand, dst)
        return "candidatos/"
    anterior = c.estudio_anterior(est)
    if not anterior:
        return None
    previa = os.path.join(anterior, referente)
    if not os.path.exists(os.path.join(previa, sc + ".mp4")):
        return None
    shutil.copy(os.path.join(previa, sc + ".mp4"), dst)
    for sub, ext in (("frames", ".jpg"), ("guiones", ".txt")):
        src = os.path.join(previa, sub, sc + ext)
        if os.path.exists(src):
            os.makedirs(os.path.join(carpeta, sub), exist_ok=True)
            shutil.copy(src, os.path.join(carpeta, sub, sc + ext))
    return "estudio anterior"


def fichas_anteriores(est, referente, carpeta, codigos):
    """Copia a fichas.json las fichas de los videos que ya estaban en el estudio anterior."""
    anterior = c.estudio_anterior(est)
    if not anterior:
        return []
    previas = (c.jload(os.path.join(anterior, referente, "fichas.json")) or {}).get("videos", {})
    ruta = os.path.join(carpeta, "fichas.json")
    fichas = c.jload(ruta)
    if not fichas:
        return []
    copiadas = [sc for sc in codigos if sc in previas and sc not in fichas["videos"]]
    for sc in copiadas:
        fichas["videos"][sc] = previas[sc]
    if copiadas:
        c.jdump(ruta, fichas)
    return copiadas


def main():
    p = c.argumentos("Descarga y procesa los reels de un referente", [
        (["referente"], {"help": "Nombre de la carpeta del referente"}),
        (["links"], {"nargs": "*", "help": "Links de Instagram"}),
        (["--seleccion"], {"action": "store_true",
                           "help": "Usar los links de seleccion.json en vez de pasarlos"}),
        (["--urls"], {"default": None,
                      "help": "JSON {shortcode: url del mp4} de scripts/remoto/urls_video.py"}),
        (["--solo-descargar"], {"action": "store_true",
                                "help": "No lanzar el procesado al terminar"}),
    ])
    a = p.parse_args()
    est = c.estudio(a.estudio)
    cfg = c.config(est)
    urls = c.urls_video(a.urls)

    carpeta = os.path.join(est, a.referente)
    os.makedirs(carpeta, exist_ok=True)

    links = list(a.links)
    if a.seleccion:
        sel = c.jload(os.path.join(carpeta, "seleccion.json"))
        if not sel:
            sys.exit(f"No hay {a.referente}/seleccion.json: ejecuta antes elegir_videos.py")
        if sel.get("provisional"):
            sys.exit(f"La selección de {a.referente} es provisional: quedan candidatos por "
                     f"revisar. Termina la revisión y vuelve a ejecutar elegir_videos.py.")
        links += [x["url"] for x in sel["elegidos"]]
    if not links:
        sys.exit("Pasa los links o usa --seleccion.")

    codigos, repetidos, invalidos = [], [], []
    for url in links:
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
        de = reutilizar(est, a.referente, carpeta, sc)
        if de:
            print(f"  {sc}: reutilizado de {de}")
            continue
        fallo = c.bajar_video(sc, dst, urls)
        print(f"  {sc}: {'descargado' if not fallo else 'ERROR ' + fallo}")

    # plantilla de views para rellenar con los play counts
    vpath = os.path.join(carpeta, "views.json")
    previas = c.jload(vpath) or {}
    conocidos = (c.jload(os.path.join(carpeta, "reels.json")) or {}).get("reels", {})
    cambia = False
    for sc in codigos:
        if previas.get(sc) is None:
            previas[sc] = (conocidos.get(sc) or {}).get("views")
            cambia = True
    if cambia:
        c.jdump(vpath, previas)
    sin_views = [sc for sc in codigos if previas.get(sc) is None]
    print("views:", vpath, f"({len(codigos) - len(sin_views)} de {len(codigos)} rellenas)")
    cabecera_fichas(est, a.referente, carpeta)
    copiadas = fichas_anteriores(est, a.referente, carpeta, codigos)
    if copiadas:
        print(f"fichas del estudio anterior: {', '.join(copiadas)} (revísalas y añade "
              f"`adaptacion`)")
    sobran = sorted(os.path.splitext(f)[0] for f in os.listdir(carpeta)
                    if f.lower().endswith(".mp4") and os.path.splitext(f)[0] not in codigos)
    if a.seleccion and sobran:
        print(f"OJO: hay mp4 que ya no están en la selección y se procesarían: "
              f"{', '.join(sobran)}. Bórralos o muévelos a candidatos/.")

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
