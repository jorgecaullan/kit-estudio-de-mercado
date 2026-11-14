# -*- coding: utf-8 -*-
"""Reglas de la busqueda de referentes: que es un reel pagado, que reels cuentan para la
media de una cuenta (paso 3) y como se eligen sus videos para el estudio (paso 4): los
mas vistos que, ademas, se pueden producir sin productora y adaptar al nicho del usuario.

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
    if r.get("likes_ocultos"):      # lo marca marcar_likes_ocultos() mirando la cuenta
        return True
    likes, coms, views = r.get("likes"), r.get("coms") or 0, r.get("views") or 0
    return likes is not None and likes < coms and likes < views * 0.001


def marcar_likes_ocultos(reels):
    """Con el contador oculto, la API repite el mismo numero pequeno en casi todos los
    reels de la cuenta (un 3 en todos), aunque las views vayan de 200 a 5.000. Un reel con
    menos comentarios que ese numero se escapa de likes_ocultos(); mirando la cuenta
    entera, no. Marca esos reels con "likes_ocultos": True."""
    con_likes = [r for r in reels if r.get("likes") is not None and r.get("views")]
    if len(con_likes) < 5:
        return
    cuenta = {}
    for r in con_likes:
        cuenta[r["likes"]] = cuenta.get(r["likes"], 0) + 1
    valor, veces = max(cuenta.items(), key=lambda kv: kv[1])
    if valor <= 5 and veces >= len(con_likes) * 0.6:
        for r in con_likes:
            if r["likes"] == valor:
                r["likes_ocultos"] = True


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
    marcar_likes_ocultos(reels)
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

def motivo_rechazo(rev, niveles, nivel_max):
    """Por que un candidato revisado no entra en el estudio, o None si vale.

    El estudio sirve para sacar videos que el usuario pueda copiar o adaptar y producir
    el mismo: fuera los que necesitan una productora (nivel por encima de `nivel_max`) y
    los que no se pueden llevar a su oferta y a su cliente."""
    nivel = rev.get("nivel")
    if nivel not in niveles:
        return f"nivel de producción desconocido: {nivel!r}"
    if nivel_max in niveles and niveles.index(nivel) > niveles.index(nivel_max):
        return f"producción {nivel}: {rev.get('por_que') or 'necesita productora'}"
    if not rev.get("replicable"):
        return "no replicable: " + (rev.get("motivo") or "sin motivo")
    return None


def elegir(reels, views_prom, er_prom, cuenta, n=80, k=5, umbral=1.5,
           revision=None, niveles=None, nivel_max=None, holgura=3):
    """Los `k` reels mas vistos de los ultimos `n`, con estas reglas:

    1. Fuera los pagados (ER < umbral o colaboracion pagada).
    2. Nunca entra un reel por debajo de las views promedio de la cuenta.
    3. Candidatos en este orden: primero los que no bajan del ER de la cuenta, por views;
       detras, el resto (ER flexibilizado), tambien por views.
    4. Cada candidato tiene que estar revisado (`revision`, de revision.json): entra si se
       puede producir sin productora (nivel <= `nivel_max`) y si es replicable en el nicho.
    5. Se recorren en orden hasta tener `k`. Si por el camino hay candidatos sin revisar,
       la eleccion es provisional y se devuelven en `pendientes` (los que faltan mas
       `holgura`), porque uno de ellos podria desplazar a un elegido.
    6. Si aun asi faltan, se queda con menos: no se rellena con reels bajo el promedio.

    Con `revision=None` no se filtra por produccion ni por replicabilidad.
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

    orden = ([(r, "estricto") for r in sobre_media if pasa_er(r)]
             + [(r, "ER flexibilizado") for r in sobre_media if not pasa_er(r)])

    elegidos, pendientes, rechazados = [], [], []
    for r, criterio in orden:
        if len(elegidos) >= k:
            break
        if revision is None:
            elegidos.append((r, criterio))
            continue
        rev = revision.get(r["sc"])
        if rev is None:
            pendientes.append(r)
            if len(pendientes) >= k - len(elegidos) + holgura:
                break
            continue
        motivo = motivo_rechazo(rev, niveles or [], nivel_max)
        if motivo:
            rechazados.append({"sc": r["sc"], "views": r["views"], "motivo": motivo})
        else:
            elegidos.append((r, criterio))
    elegidos.sort(key=lambda x: x[0].get("views") or 0, reverse=True)

    rev = revision or {}
    return {
        "cuenta": cuenta,
        "reels_en_ventana": len(ventana),
        "ventana_objetivo": n,
        "desde": fecha_iso(ventana[-1]["fecha"]) if ventana else None,
        "pagados_excluidos": pagados,
        "sobre_views_promedio": len(sobre_media),
        "views_promedio": views_prom,
        "er_promedio": er_prom,
        "produccion_maxima": nivel_max if revision is not None else None,
        "elegidos": [_fila(r, cr, views_prom, cuenta, rev.get(r["sc"])) for r, cr in elegidos],
        "rechazados": rechazados,
        "pendientes": [_fila(r, "pendiente", views_prom, cuenta) for r in pendientes],
        "provisional": bool(pendientes),
        "faltan": max(0, k - len(elegidos)),
        "calculado": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }


def _fila(r, criterio, views_prom, cuenta, rev=None):
    v = er(r)
    fila = {
        "sc": r["sc"],
        "url": f"https://www.instagram.com/reel/{r['sc']}/",
        "fecha": fecha_iso(r["fecha"]),
        "views": r["views"], "likes": r.get("likes"), "coms": r.get("coms"),
        "er": _redondo(v),
        "veces_media": round(r["views"] / views_prom, 1) if views_prom else None,
        "dur": r.get("dur"),
        "criterio": criterio,
    }
    if v is None:
        fila["aviso"] = "likes ocultos: no se pudo filtrar por ER"
    if r.get("autor") and r["autor"].lower() != cuenta.lower():
        fila["autor"] = r["autor"]
    if r.get("colab"):
        fila["colab"] = r["colab"]
    if rev:
        fila["produccion"] = rev.get("nivel")
    if criterio == "pendiente":
        fila["caption"] = r.get("caption")
    return fila


def _redondo(x, d=2):
    return round(x, d) if x is not None else None
