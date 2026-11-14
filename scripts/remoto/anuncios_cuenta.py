# -*- coding: utf-8 -*-
# NO se ejecuta en local. Se pega tal cual en COMPOSIO_REMOTE_WORKBENCH cambiando solo
# las tres primeras lineas. Usa los helpers del workbench (run_composio_tool,
# upload_local_file), que alli ya estan cargados.
#
# Baja los anuncios en video de una marca de la Biblioteca de anuncios de Meta
# (SCRAPECREATORS_LIST_FACEBOOK_COMPANY_ADS, 30 anuncios por pagina, ~0,001 $ cada una),
# activos y pasados, agrupa las versiones del mismo video y sube el resultado. En local:
#   python -I scripts/importar_anuncios.py --estudio "." Carpeta <url>
#
# Con PAGE_ID vacio busca por nombre: la Biblioteca devuelve tambien paginas parecidas, asi
# que se queda con las de nombre igual a ANUNCIANTE (o, si no hay, con la que mas sale) e
# imprime las demas. Si se ha colado otra marca, pon su PAGE_ID y pegalo otra vez.
ANUNCIANTE = "Nombre de la marca en Facebook"
PAGE_ID = ""      # id de la pagina de Facebook, si lo sabes
PAGINAS = 3       # paginas de 30 anuncios como maximo

import json, os, re, time
from collections import Counter

RUTA = f"/mnt/files/estudio_anuncios/{re.sub(r'[^a-z0-9]+', '_', ANUNCIANTE.lower())}.json"
os.makedirs(os.path.dirname(RUTA), exist_ok=True)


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


def normal(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


items, cursor, error = [], None, None
for _ in range(PAGINAS):
    args = {"status": "ALL", "media_type": "VIDEO", "sort_by": "total_impressions"}
    args.update({"page_id": PAGE_ID} if PAGE_ID else {"company_name": ANUNCIANTE})
    if cursor:
        args["next_cursor"] = cursor
    res, err = run_composio_tool("SCRAPECREATORS_LIST_FACEBOOK_COMPANY_ADS", args)
    if err:
        error = str(err)[:300]
        break
    d = buscar(res, "items") or {}
    items += d.get("items") or []
    cursor = d.get("next_cursor")
    if not cursor or not d.get("has_more"):
        break

paginas = Counter((a.get("page_id"), a.get("page_name")) for a in items)
if not PAGE_ID and items:
    iguales = [k for k in paginas if normal(k[1]) == normal(ANUNCIANTE)]
    quedan = set(iguales) or {paginas.most_common(1)[0][0]}
    items = [a for a in items if (a.get("page_id"), a.get("page_name")) in quedan]

ahora = time.time()
grupos = {}
for a in items:
    s = a.get("snapshot") or {}
    v = (s.get("videos") or [{}])[0]
    video = v.get("video_hd_url") or v.get("video_sd_url")
    if not video:
        continue
    # el mismo video subido en varios anuncios comparte archivo: es una sola pieza
    clave = os.path.basename(video.split("?")[0]) or a.get("collation_id") or a.get("ad_archive_id")
    inicio, fin = a.get("start_date"), a.get("end_date") or ahora
    dias = round(((fin or ahora) - (inicio or fin or ahora)) / 86400)
    previo = grupos.get(clave)
    versiones = (previo["versiones"] if previo else 0) + max(1, a.get("collation_count") or 1)
    if previo and previo["dias"] >= dias:
        previo["versiones"] = versiones
        previo["activo"] = previo["activo"] or bool(a.get("is_active"))
        continue
    grupos[clave] = {
        "id": str(a.get("ad_archive_id")),
        "pagina": a.get("page_name"), "page_id": a.get("page_id"),
        "inicio": time.strftime("%Y-%m-%d", time.gmtime(inicio)) if inicio else None,
        "fin": time.strftime("%Y-%m-%d", time.gmtime(fin)) if fin else None,
        "dias": dias, "versiones": versiones,
        "activo": bool(a.get("is_active")) or bool(previo and previo["activo"]),
        "texto": ((s.get("body") or {}).get("text") or "")[:1500],
        "titulo": s.get("title"), "cta": s.get("cta_text"),
        "video": video, "imagen": v.get("video_preview_image_url"),
        "plataformas": a.get("publisher_platform") or [],
        "url": a.get("url") or f"https://www.facebook.com/ads/library/?id={a.get('ad_archive_id')}",
    }

salida = {"anunciante": ANUNCIANTE, "page_id": PAGE_ID or None,
          "paginas_vistas": [{"page_id": k[0], "pagina": k[1], "anuncios": n}
                             for k, n in paginas.most_common()],
          "anuncios": {g["id"]: g for g in grupos.values()}}
json.dump(salida, open(RUTA, "w"))
subida, err = upload_local_file(RUTA)
print(json.dumps({
    "anunciante": ANUNCIANTE, "anuncios_leidos": len(items), "piezas": len(grupos),
    "mas_dias": max((g["dias"] for g in grupos.values()), default=None),
    "paginas_vistas": salida["paginas_vistas"][:6],
    "error": error or (str(err)[:200] if err else None),
    "url": (subida or {}).get("s3_url") if not err and isinstance(subida, dict) else None,
}, ensure_ascii=False))
