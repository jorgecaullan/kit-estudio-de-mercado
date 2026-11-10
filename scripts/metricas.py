# -*- coding: utf-8 -*-
"""Reglas de la busqueda de referentes: que es un reel pagado, que reels cuentan para la
media de una cuenta (paso 3) y como se eligen sus videos para el estudio (paso 4).

Trabaja sobre los reels de <Carpeta>/reels.json, que deja importar_reels.py:
  {"sc", "fecha" (epoch), "views", "likes", "coms", "dur", "autor", "colab",
   "contenido_pagado", "fijado", "caption"}
"""
from datetime import datetime, timezone


def er(r):
    """(likes + comentarios) / views * 100, o None si no se puede calcular."""
    if not r.get("views") or r.get("likes") is None or likes_ocultos(r):
        return None
    return (r["likes"] + (r.get("coms") or 0)) / r["views"] * 100


def likes_ocultos(r):
    """Con el contador oculto la API devuelve un numero pequeno y falso (un 3, un 0) con
    mas comentarios que likes. Un reel de "comenta X y te lo mando" tambien tiene muchos
    comentarios, pero sus likes siguen siendo del orden del 1 % de las views, no del 0,1."""
    likes, coms, views = r.get("likes"), r.get("coms") or 0, r.get("views") or 0
    return likes is not None and likes < coms and likes < views * 0.001


def motivo_pagado(r, umbral):
    """Por que se descarta un reel como pagado, o None si cuenta."""
    if r.get("contenido_pagado"):
        return "colaboración pagada (marcada por Instagram)"
    valor = er(r)
    if valor is not None and valor < umbral:
        return f"ER {valor:.2f} % < {umbral} % (probable promoción)"
    return None


def cronologia(reels):
    """Reels ordenados del mas nuevo al mas viejo, sin los fijados que quedan fuera del
    tramo descargado.

    Los fijados se cuelan al principio de la primera pagina aunque sean de hace anos. Un
    fijado solo es "de los ultimos N" si su fecha cae dentro del tramo que se ha bajado
    entero, es decir, no es anterior al reel no fijado mas viejo que tenemos."""
    normales = [r for r in reels if not r.get("fijado")]
    if not normales:
        return []
    corte = min(r["fecha"] for r in normales)
    dentro = [r for r in reels if not r.get("fijado") or r["fecha"] >= corte]
    return sorted(dentro, key=lambda r: r["fecha"], reverse=True)


def media(xs):
    return sum(xs) / len(xs) if xs else None


def mediana(xs):
    xs = sorted(xs)
    n = len(xs)
    if not n:
        return None
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def fecha_iso(ts):
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d") if ts else None


def fecha_compacta(ts):
    """El formato YYYYMMDD que usa datos.json."""
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y%m%d") if ts else None


# --- paso 3: media de la cuenta ---------------------------------------------

def resumen_cuenta(reels, n=12, umbral=1.5):
    """Media de views y de ER de los ultimos `n` reels que no son pagados."""
    base, pagados, sin_er = [], [], 0
    for r in cronologia(reels):
        if len(base) >= n:
            break
        motivo = motivo_pagado(r, umbral)
        if motivo:
            pagados.append({"sc": r["sc"], "fecha": fecha_iso(r["fecha"]),
                            "views": r["views"], "er": _redondo(er(r)), "motivo": motivo})
            continue
        base.append(r)
        if er(r) is None:
            sin_er += 1

    views = [r["views"] for r in base if r.get("views")]
    ers = [er(r) for r in base if er(r) is not None]
    hoy = datetime.now(timezone.utc).timestamp()
    ultimo = max((r["fecha"] for r in base), default=None)
    primero = min((r["fecha"] for r in base), default=None)
    dias = (ultimo - primero) / 86400 if base and len(base) > 1 else None
    return {
        "reels_considerados": len(base),
        "reels_objetivo": n,
        "views_promedio": round(media(views)) if views else None,
        "views_mediana": round(mediana(views)) if views else None,
        "er_promedio": _redondo(media(ers)),
        "er_mediana": _redondo(mediana(ers)),
        "reels_sin_er": sin_er,
        "likes_ocultos": bool(base) and sin_er > len(base) / 2,
        "pagados_excluidos": pagados,
        "desde": fecha_iso(primero),
        "hasta": fecha_iso(ultimo),
        "dias_desde_ultimo_reel": round((hoy - ultimo) / 86400) if ultimo else None,
        "reels_por_semana": round(len(base) / dias * 7, 1) if dias else None,
        "colaboraciones": sum(1 for r in base if r.get("colab")),
        "calculado": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }


# --- paso 4: eleccion de videos ----------------------------------------------

def elegir(reels, views_prom, er_prom, cuenta, n=80, k=5, umbral=1.5):
    """Los `k` reels mas vistos de los ultimos `n`, con estas reglas:

    1. Fuera los pagados (ER < umbral o colaboracion pagada).
    2. Se ordenan por views y se quitan los que tienen un ER por debajo del de la cuenta.
    3. Nunca entra un reel por debajo de las views promedio de la cuenta.
    4. Si con eso no llegan a `k`, se flexibiliza el ER: se completan con los mas vistos
       que superan las views promedio aunque su ER este bajo la media.
    5. Si aun asi faltan, se queda con menos: no se rellena con reels bajo el promedio.
    """
    ventana = cronologia(reels)[:n]
    validos, pagados = [], 0
    for r in ventana:
        if motivo_pagado(r, umbral):
            pagados += 1
        else:
            validos.append(r)
    validos.sort(key=lambda r: r.get("views") or 0, reverse=True)
    sobre_media = [r for r in validos if (r.get("views") or 0) >= (views_prom or 0)]

    def pasa_er(r):
        v = er(r)
        return er_prom is None or v is None or v >= er_prom

    elegidos = [(r, "estricto") for r in sobre_media if pasa_er(r)][:k]
    if len(elegidos) < k:
        ya = {r["sc"] for r, _ in elegidos}
        extra = [r for r in sobre_media if r["sc"] not in ya][:k - len(elegidos)]
        elegidos += [(r, "ER flexibilizado") for r in extra]
    elegidos.sort(key=lambda x: x[0].get("views") or 0, reverse=True)

    salida = []
    for r, criterio in elegidos:
        v = er(r)
        fila = {
            "sc": r["sc"],
            "url": f"https://www.instagram.com/reel/{r['sc']}/",
            "fecha": fecha_iso(r["fecha"]),
            "views": r["views"], "likes": r.get("likes"), "coms": r.get("coms"),
            "er": _redondo(v),
            "veces_media": round(r["views"] / views_prom, 1) if views_prom else None,
            "criterio": criterio,
        }
        if v is None:
            fila["aviso"] = "likes ocultos: no se pudo filtrar por ER"
        if r.get("autor") and r["autor"].lower() != cuenta.lower():
            fila["autor"] = r["autor"]
        if r.get("colab"):
            fila["colab"] = r["colab"]
        salida.append(fila)

    return {
        "cuenta": cuenta,
        "reels_en_ventana": len(ventana),
        "ventana_objetivo": n,
        "desde": fecha_iso(ventana[-1]["fecha"]) if ventana else None,
        "pagados_excluidos": pagados,
        "sobre_views_promedio": len(sobre_media),
        "views_promedio": views_prom,
        "er_promedio": er_prom,
        "elegidos": salida,
        "faltan": max(0, k - len(salida)),
        "calculado": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }


def _redondo(x, d=2):
    return round(x, d) if x is not None else None
