# -*- coding: utf-8 -*-
# NO se ejecuta en local. Se pega tal cual en COMPOSIO_REMOTE_WORKBENCH cambiando solo
# la primera linea. Usa los helpers del workbench (run_composio_tool, upload_local_file).
#
# Para cuando Instagram bloquea la descarga anonima (yt-dlp: "rate-limit", "login page").
# Pide cada reel a SCRAPECREATORS_GET_INSTAGRAM_POST (~0,001 $ cada uno), se queda con la
# URL del mp4 y el caption entero, y sube el resultado. En local:
#   python -I scripts/revisar_candidatos.py --estudio "." Carpeta SC ... --urls <url>
#   python -I scripts/nuevo_referente.py --estudio "." Carpeta --seleccion --urls <url>
# Las URL del mp4 caducan en unas horas: usalas enseguida.
SHORTCODES = ["SC1", "SC2"]

import json
from concurrent.futures import ThreadPoolExecutor


def buscar(d, clave):
    """Primer valor de `clave`, en profundidad: la respuesta viene anidada."""
    if isinstance(d, dict):
        if clave in d:
            return d[clave]
        hijos = d.values()
    elif isinstance(d, list):
        hijos = d
    else:
        return None
    for v in hijos:
        r = buscar(v, clave)
        if r is not None:
            return r
    return None


def pedir(sc):
    res, err = run_composio_tool("SCRAPECREATORS_GET_INSTAGRAM_POST",
                                 {"url": f"https://www.instagram.com/reel/{sc}/"})
    if err:
        return sc, None
    cap = buscar(res, "edge_media_to_caption")
    texto = None
    if isinstance(cap, dict):
        nodos = cap.get("edges") or []
        texto = ((nodos[0] or {}).get("node") or {}).get("text") if nodos else None
    return sc, {"video": buscar(res, "video_url"), "caption": texto}


with ThreadPoolExecutor(8) as ex:
    salida = dict(ex.map(pedir, dict.fromkeys(SHORTCODES)))

RUTA = "/mnt/files/urls_video.json"
json.dump(salida, open(RUTA, "w"))
subida, err = upload_local_file(RUTA)
print(json.dumps({
    "pedidos": len(salida),
    "con_video": sum(1 for v in salida.values() if v and v.get("video")),
    "fallidos": [sc for sc, v in salida.items() if not v or not v.get("video")],
    "url": (subida or {}).get("s3_url") if not err and isinstance(subida, dict) else None,
    "error": str(err)[:200] if err else None,
}, ensure_ascii=False))
