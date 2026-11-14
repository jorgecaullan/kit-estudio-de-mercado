# -*- coding: utf-8 -*-
"""Paso 3 de la busqueda: views y ER promedio de cada cuenta en sus ultimos reels.

  python -I scripts/analizar_cuenta.py --estudio "." Carpeta [Carpeta2 ...]
  python -I scripts/analizar_cuenta.py --estudio "." --todas

Usa los ultimos `reels_promedio` reels (12) que no sean pagados: fuera los que tienen un
ER por debajo de `er_pagado` (1,5 %) y las colaboraciones pagadas que marca Instagram.
Guarda el resultado en referentes.json, en el campo "metricas" de cada cuenta, y saca una
tabla comparativa con el control de cuantas cuentas hablan en ingles y cuantas le hablan
al mismo cliente que el usuario (tipo competidor o proveedor).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import metricas as m


def analizar(est, cfg, lista, carpeta):
    datos = c.jload(os.path.join(est, carpeta, "reels.json"))
    if not datos:
        print(f"[{carpeta}] no tiene reels.json: impórtalo antes con importar_reels.py")
        return None
    ficha = c.ficha_cuenta(lista, cuenta=datos.get("cuenta"), carpeta=carpeta)
    if ficha is None:
        ficha = {"cuenta": datos.get("cuenta"), "carpeta": carpeta, "estado": "propuesto"}
        lista["referentes"].append(ficha)

    n = cfg["reels_promedio"]
    res = m.resumen_cuenta(list(datos["reels"].values()), n=n, umbral=cfg["er_pagado"])
    ficha["metricas"] = res

    if res["reels_considerados"] < n and not datos.get("fin"):
        pedir = n + len(res["pagados_excluidos"]) + 6
        print(f"[{carpeta}] solo {res['reels_considerados']} de {n} reels válidos. Vuelve a "
              f"pegar el bloque remoto con REELS = {pedir} e importa otra vez.")
    for p in res["pagados_excluidos"]:
        print(f"[{carpeta}] excluido {p['sc']} ({p['fecha']}): {p['motivo']}")
    if res["likes_ocultos"]:
        print(f"[{carpeta}] OJO: la mayoría de sus reels tiene los likes ocultos; el ER no es "
              f"fiable y no se puede detectar lo pagado por ER.")
    return ficha


def tabla(lista, cfg):
    filas = [r for r in lista["referentes"] if r.get("estado") != "descartado"]
    if not filas:
        return
    print()
    cab = f"{'cuenta':24} {'idioma':9} {'tipo':10} {'estado':10} {'seguid.':>10} {'views prom':>11} " \
          f"{'mediana':>10} {'ER prom':>8} {'reels/sem':>9} {'últ.':>5} {'pag.':>4}"
    print(cab)
    print("-" * len(cab))
    for r in sorted(filas, key=lambda r: -((r.get("metricas") or {}).get("views_promedio") or 0)):
        mt = r.get("metricas") or {}
        er = mt.get("er_promedio")
        print(f"{'@' + (r.get('cuenta') or '?'):24.24} {(r.get('idioma') or '?'):9.9} "
              f"{(r.get('tipo') or '?'):10.10} "
              f"{(r.get('estado') or '?'):10.10} {c.miles(r.get('seguidores')):>10} "
              f"{c.miles(mt.get('views_promedio')):>11} {c.miles(mt.get('views_mediana')):>10} "
              f"{(c.coma(er) + ' %') if er is not None else 'n/d':>8} "
              f"{mt.get('reels_por_semana') if mt.get('reels_por_semana') is not None else '—':>9} "
              f"{(str(mt['dias_desde_ultimo_reel']) + 'd') if mt.get('dias_desde_ultimo_reel') is not None else '—':>5} "
              f"{len(mt.get('pagados_excluidos', [])) if mt else '—':>4}")

    elegidos = [r for r in lista["referentes"] if r.get("estado") == "elegido"]
    ingles = [r for r in elegidos if (r.get("idioma") or "").lower().startswith(("ingl", "engl"))]
    meta, minimo = cfg["referentes_esperados"], cfg["min_referentes_ingles"]
    mismo = [r for r in elegidos if r.get("tipo") in c.TIPOS_MISMO_CLIENTE]
    min_mismo = cfg["min_referentes_mismo_cliente"]
    print(f"\nElegidos: {len(elegidos)} de {meta} | en inglés: {len(ingles)} (mínimo {minimo})"
          f" | le hablan al mismo cliente: {len(mismo)} (mínimo {min_mismo})")
    if len(elegidos) >= meta and len(ingles) < minimo:
        print(f"  -> faltan {minimo - len(ingles)} cuentas en inglés: cambia alguna de las otras.")
    if len(elegidos) >= meta and len(mismo) < min_mismo:
        print(f"  -> faltan {min_mismo - len(mismo)} competidores o proveedores del mismo "
              f"cliente: cambia alguna de las otras.")
    sin_tipo = [r["cuenta"] for r in filas if r.get("estado") != "descartado" and not r.get("tipo")]
    if sin_tipo:
        print("  Sin `tipo` (" + " | ".join(c.TIPOS_REFERENTE) + "): "
              + ", ".join("@" + x for x in sin_tipo))
    inactivas = [r["cuenta"] for r in filas
                 if ((r.get("metricas") or {}).get("dias_desde_ultimo_reel") or 0) > 60]
    if inactivas:
        print("  Sin reels en los últimos 60 días: " + ", ".join("@" + x for x in inactivas))


def main():
    p = c.argumentos("Calcula las views y el ER promedio de las cuentas candidatas", [
        (["carpetas"], {"nargs": "*", "help": "Carpetas a analizar"}),
        (["--todas"], {"action": "store_true",
                       "help": "Todas las carpetas que tengan reels.json"}),
    ])
    a = p.parse_args()
    est = c.estudio(a.estudio)
    cfg = c.config(est)
    lista = c.lista_referentes(est)

    carpetas = a.carpetas
    if a.todas:
        carpetas = [d for d in sorted(os.listdir(est))
                    if os.path.exists(os.path.join(est, d, "reels.json"))]
    for carpeta in carpetas:
        analizar(est, cfg, lista, carpeta)
    if carpetas:
        c.jdump(c.ruta_referentes(est), lista)
    tabla(lista, cfg)


if __name__ == "__main__":
    main()
