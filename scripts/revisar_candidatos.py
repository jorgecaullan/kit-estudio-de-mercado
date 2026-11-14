# -*- coding: utf-8 -*-
"""Paso 4 de la busqueda: prepara la revision de los candidatos de una cuenta.

  python -I scripts/revisar_candidatos.py --estudio "." Carpeta [SC ...] [--urls <url>]

Sin shortcodes toma los `pendientes` de <Carpeta>/seleccion.json (los deja
elegir_videos.py). De cada uno baja el mp4 a <Carpeta>/candidatos/ y saca una tira de 12
fotogramas repartidos por todo el video (<Carpeta>/candidatos/<SC>.jpg). Con la tira y el
caption se decide si el video se puede producir sin productora y si su idea se puede
llevar al nicho del usuario; eso se escribe en <Carpeta>/revision.json:

  {"SC": {"nivel": "Fácil", "por_que": "…", "replicable": true, "adaptacion": "…"}}
  {"SC": {"nivel": "Muy difícil", "por_que": "…", "replicable": false, "motivo": "…"}}

Si Instagram bloquea la descarga anonima, saca las URL de los videos con
scripts/remoto/urls_video.py y pasalas con --urls.

Con --anuncios hace lo mismo con los anuncios de Meta pendientes de elegir_anuncios.py:
los baja de la Biblioteca a <Carpeta>/anuncios/candidatos/ y la revision va en
<Carpeta>/anuncios/revision.json.

Los mp4 de candidatos/ no los procesa procesar.py; nuevo_referente.py los reutiliza si el
video acaba elegido, para no bajarlo otra vez.
"""
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c

FOTOGRAMAS = 12


def duracion(ruta):
    r = c.correr([c.ffprobe(), "-v", "error", "-show_entries", "format=duration",
                  "-of", "default=nw=1:nk=1", ruta])
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


def tira(src, dst, ffmpeg):
    """12 fotogramas repartidos por todo el video, en dos filas de seis."""
    if os.path.exists(dst):
        return "ya existía"
    dur = duracion(src) or 60
    r = c.correr([ffmpeg, "-y", "-loglevel", "error", "-i", src, "-vf",
                  f"fps={FOTOGRAMAS / dur:.4f},scale=240:-1,tile=6x2",
                  "-frames:v", "1", "-q:v", "3", dst])
    return "ok" if os.path.exists(dst) else "ERROR " + r.stderr[-200:]


def revisar_anuncios(est, carpeta, ids):
    """Baja los anuncios pendientes (o los ids dados) y les saca la tira."""
    import urllib.request
    ffmpeg = c.ffmpeg()
    base = c.carpeta_anuncios(est, carpeta)
    ads = (c.jload(os.path.join(base, "anuncios.json")) or {}).get("anuncios", {})
    sel = c.jload(os.path.join(base, "seleccion.json")) or {}
    ids = ids or [x["id"] for x in sel.get("pendientes", [])]
    if not ids:
        sys.exit(f"{carpeta} no tiene anuncios pendientes: ejecuta elegir_anuncios.py.")
    rev = c.revision(est, os.path.join(carpeta, "anuncios"))
    dest = os.path.join(base, "candidatos")
    os.makedirs(dest, exist_ok=True)
    for i in ids:
        ad = ads.get(i) or {}
        mp4 = os.path.join(dest, i + ".mp4")
        fallo = None
        if not os.path.exists(mp4) and ad.get("video"):
            try:
                pet = urllib.request.Request(ad["video"], headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(pet, timeout=120) as r, open(mp4, "wb") as f:
                    shutil.copyfileobj(r, f)
            except Exception as ex:   # las URL de la Biblioteca caducan: vuelve a bajarlos
                fallo = f"{ex}. La URL ha caducado: vuelve a pegar anuncios_cuenta.py e importa."
                if os.path.exists(mp4):
                    os.remove(mp4)
        estado = tira(mp4, os.path.join(dest, i + ".jpg"), ffmpeg) \
            if os.path.exists(mp4) else f"ERROR: {fallo or 'sin video'}"
        print(f"\n--- {i}  {ad.get('dias')} días  {ad.get('versiones')} versiones"
              + ("  activo" if ad.get("activo") else "")
              + ("  [ya revisado]" if i in rev else ""))
        print(f"  tira: {carpeta}/anuncios/candidatos/{i}.jpg ({estado})")
        print("  texto: " + " ".join((ad.get("texto") or "—").split())[:400])
    print(f"\nMira cada tira y escribe su entrada en {carpeta}/anuncios/revision.json (mismo "
          f"formato que la de los reels). Después vuelve a ejecutar elegir_anuncios.py.")


def main():
    p = c.argumentos("Baja los candidatos de una cuenta y les saca una tira de fotogramas", [
        (["carpeta"], {"help": "Carpeta del referente"}),
        (["codigos"], {"nargs": "*", "help": "Shortcodes (por defecto, los pendientes)"}),
        (["--urls"], {"default": None,
                      "help": "JSON {shortcode: url del mp4} de scripts/remoto/urls_video.py"}),
        (["--anuncios"], {"action": "store_true",
                          "help": "Revisar los anuncios pendientes de elegir_anuncios.py"}),
    ])
    a = p.parse_args()
    est = c.estudio(a.estudio)
    if a.anuncios:
        return revisar_anuncios(est, a.carpeta, a.codigos)
    ffmpeg = c.ffmpeg()
    urls = c.urls_video(a.urls)
    base = os.path.join(est, a.carpeta)

    sel = c.jload(os.path.join(base, "seleccion.json")) or {}
    pendientes = {x["sc"]: x for x in sel.get("pendientes", [])}
    codigos = a.codigos or list(pendientes)
    if not codigos:
        sys.exit(f"{a.carpeta} no tiene candidatos pendientes: ejecuta elegir_videos.py.")
    datos = c.jload(os.path.join(base, "reels.json")) or {}
    reels, cuenta = datos.get("reels", {}), (datos.get("cuenta") or sel.get("cuenta") or "")
    rev = c.revision(est, a.carpeta)
    anterior = c.estudio_anterior(est)
    prod_ant = (c.jload(os.path.join(anterior, "produccion.json")) or {}) if anterior else {}

    dest = os.path.join(base, "candidatos")
    os.makedirs(dest, exist_ok=True)
    for sc in codigos:
        mp4 = os.path.join(dest, sc + ".mp4")
        origen = os.path.join(anterior, a.carpeta, sc + ".mp4") if anterior else None
        fallo = None
        if not os.path.exists(mp4):
            if origen and os.path.exists(origen):
                shutil.copy(origen, mp4)
            else:
                fallo = c.bajar_video(sc, mp4, urls)
        estado = tira(mp4, os.path.join(dest, sc + ".jpg"), ffmpeg) \
            if os.path.exists(mp4) else f"ERROR: {fallo}"

        r = reels.get(sc) or pendientes.get(sc) or {}
        print(f"\n--- {sc}  {c.miles(r.get('views'))} views"
              + (f"  {round(r['dur'])} s" if r.get("dur") else "")
              + ("  [ya revisado]" if sc in rev else ""))
        print(f"  tira: {a.carpeta}/candidatos/{sc}.jpg ({estado})")
        if r.get("autor") and r["autor"].lower() != cuenta.lower():
            print(f"  lo publica @{r['autor']}")
        previo = prod_ant.get(f"{a.carpeta}/{sc}")
        if previo:
            nivel = previo.get("nivel") if isinstance(previo, dict) else previo
            print(f"  en el estudio anterior: {nivel}")
        print("  caption: " + " ".join((r.get("caption") or "—").split())[:400])

    print(f"\nMira cada tira y escribe su entrada en {a.carpeta}/revision.json:")
    print('  "SC": {"nivel": "<nivel de produccion.json>", "por_que": "<qué recursos usa>",')
    print('         "replicable": true, "adaptacion": "<la idea llevada al nicho del brief>"}')
    print('  (o "replicable": false con "motivo"). Después vuelve a ejecutar elegir_videos.py.')


if __name__ == "__main__":
    main()
