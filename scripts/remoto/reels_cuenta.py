# -*- coding: utf-8 -*-
# NO se ejecuta en local. Se pega tal cual en COMPOSIO_REMOTE_WORKBENCH cambiando solo
# las dos primeras lineas. Usa los helpers del workbench (run_composio_tool,
# upload_local_file), que alli ya estan cargados.
#
# Pagina SCRAPECREATORS_LIST_INSTAGRAM_USER_POSTS (12 posts por pagina, ~0,001 $ cada una),
# se queda solo con los reels, marca los fijados, pide el perfil y sube el resultado a una
# URL temporal. En local:  python -I scripts/importar_reels.py --estudio "." Carpeta <url>
#
# Es reanudable: guarda el cursor en /mnt/files, asi que para pasar de 12 a 80 reels se
# vuelve a pegar con REELS = 80 y continua donde lo dejo. Si imprime "fin": false y
# "faltan" > 0 es que se acabo el tiempo de la celda: pegalo otra vez igual.
HANDLE = "cuenta_sin_arroba"
REELS = 12   # reels no fijados que hacen falta en total (12 para el paso 3, 80 para el 4)

import json, os, time

RUTA = f"/mnt/files/estudio_reels/{HANDLE}.json"
os.makedirs(os.path.dirname(RUTA), exist_ok=True)
est = (json.load(open(RUTA)) if os.path.exists(RUTA) else
       {"handle": HANDLE, "reels": {}, "cursor": None, "paginas": 0, "fin": False,
        "usuario": None, "perfil": None})


def buscar(d, clave):
    """Primer dict que contiene `clave`, en profundidad: la respuesta viene anidada."""
    if isinstance(d, dict):
        if clave in d:
            return d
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


def normal(it, fijado):
    cap = it.get("caption") or {}
    texto = cap.get("text") if isinstance(cap, dict) else str(cap)
    return {
        "sc": it.get("code"),
        "fecha": it.get("taken_at"),
        "views": it.get("ig_play_count") or it.get("play_count"),
        "likes": it.get("like_count"),
        "coms": it.get("comment_count"),
        "dur": it.get("video_duration"),
        "autor": (it.get("owner") or it.get("user") or {}).get("username"),
        "colab": [x.get("username") for x in (it.get("coauthor_producers") or [])
                  if isinstance(x, dict)],
        "contenido_pagado": bool(it.get("is_paid_partnership")),
        "fijado": fijado,
        "caption": (texto or "")[:400],
    }


def utiles():
    return sum(1 for r in est["reels"].values() if not r["fijado"])


t0 = time.time()
error = None
while not est["fin"] and utiles() < REELS and time.time() - t0 < 140:
    args = {"handle": HANDLE}
    if est["cursor"]:
        args["next_cursor"] = est["cursor"]
    res, err = run_composio_tool("SCRAPECREATORS_LIST_INSTAGRAM_USER_POSTS", args)
    if err:
        error = str(err)[:300]
        break
    d = buscar(res, "items") or {}
    items = d.get("items") or []
    if not est["usuario"] and isinstance(d.get("user"), dict):
        u = d["user"]
        est["usuario"] = {k: u.get(k) for k in
                          ("username", "full_name", "follower_count", "is_verified", "id")}
    primera = est["paginas"] == 0
    for i, it in enumerate(items):
        if it.get("product_type") != "clips":     # fuera fotos y carruseles
            continue
        # Los fijados salen al principio de la primera pagina, con fecha anterior a la de
        # algun post que viene detras. Instagram no los marca de otra forma.
        fij = primera and any((o.get("taken_at") or 0) > (it.get("taken_at") or 0)
                              for o in items[i + 1:])
        r = normal(it, fij)
        if r["sc"]:
            est["reels"][r["sc"]] = r
    est["paginas"] += 1
    est["cursor"] = d.get("next_cursor") or d.get("next_max_id")
    est["fin"] = (not items or not est["cursor"]
                  or not (d.get("more_available") or d.get("has_more")))
    json.dump(est, open(RUTA, "w"))

if est["perfil"] is None and not error:
    res, err = run_composio_tool("SCRAPECREATORS_GET_INSTAGRAM_PROFILE",
                                 {"handle": HANDLE, "cache_max_age": "7d"})
    u = buscar(res, "follower_count") if not err else None
    if u:
        links = [b.get("url") for b in (u.get("bio_links") or [])
                 if isinstance(b, dict) and b.get("url")]
        est["perfil"] = {
            "username": u.get("username"), "nombre": u.get("full_name"),
            "seguidores": u.get("follower_count"), "bio": u.get("biography"),
            "web": u.get("external_url") or (links[0] if links else None),
            "links": links, "categoria": u.get("category_name"),
            "verificada": u.get("is_verified"), "privada": u.get("is_private"),
            "posts": u.get("timeline_media_count") or u.get("media_count"),
        }
    json.dump(est, open(RUTA, "w"))

subida, err = upload_local_file(RUTA)
url = (buscar(subida, "s3_url") or {}).get("s3_url") if not err else None
print(json.dumps({
    "handle": HANDLE, "paginas": est["paginas"], "reels": len(est["reels"]),
    "no_fijados": utiles(), "faltan": max(0, REELS - utiles()), "fin": est["fin"],
    "suma_views": sum(r["views"] or 0 for r in est["reels"].values()),
    "perfil": bool(est["perfil"]), "error": error or (str(err)[:200] if err else None),
    "url": url,
}, ensure_ascii=False))
