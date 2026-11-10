# -*- coding: utf-8 -*-
"""Paso 4 de la busqueda: elige los videos del estudio de una cuenta, de una en una.

  python -I scripts/elegir_videos.py --estudio "." Carpeta

Entre los ultimos `reels_seleccion` reels (80) de la cuenta, sin los pagados, se queda con
los `videos_por_referente` (5) mas vistos cuyo ER no baja de la media de la cuenta. Nunca
elige un reel por debajo de las views promedio: si no llegan a 5, se flexibiliza el filtro
de ER antes que bajar el listón de views. Las medias son las del paso 3.

Guarda <Carpeta>/seleccion.json y la lista en referentes.json. Despues:
  python -I scripts/nuevo_referente.py --estudio "." Carpeta --seleccion
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import metricas as m


def main():
    p = c.argumentos("Elige los videos de una cuenta para el estudio", [
        (["carpeta"], {"help": "Carpeta del referente"}),
        (["--sin-ventana-completa"], {"action": "store_true",
                                      "help": "Elegir aunque no esten bajados los 80 reels"}),
    ])
    a = p.parse_args()
    est = c.estudio(a.estudio)
    cfg = c.config(est)
    lista = c.lista_referentes(est)

    datos = c.jload(os.path.join(est, a.carpeta, "reels.json"))
    if not datos:
        sys.exit(f"{a.carpeta} no tiene reels.json: impórtalo con importar_reels.py")
    cuenta = datos["cuenta"]
    ficha = c.ficha_cuenta(lista, cuenta=cuenta, carpeta=a.carpeta)
    mt = (ficha or {}).get("metricas")
    if not mt or not mt.get("views_promedio"):
        sys.exit(f"@{cuenta} no tiene medias. Ejecuta antes analizar_cuenta.py {a.carpeta}")

    n, k = cfg["reels_seleccion"], cfg["videos_por_referente"]
    reels = list(datos["reels"].values())
    en_ventana = len(m.cronologia(reels))
    if en_ventana < n and not datos.get("fin") and not a.sin_ventana_completa:
        sys.exit(f"@{cuenta}: hay {en_ventana} reels bajados de los {n} de la ventana. Pega el "
                 f"bloque remoto con REELS = {n} (continúa donde lo dejó) e importa otra vez.")

    res = m.elegir(reels, mt["views_promedio"], mt.get("er_promedio"), cuenta,
                   n=n, k=k, umbral=cfg["er_pagado"])
    c.jdump(os.path.join(est, a.carpeta, "seleccion.json"), res)
    ficha["seleccion"] = [x["sc"] for x in res["elegidos"]]
    c.jdump(c.ruta_referentes(est), lista)

    er_txt = c.coma(mt["er_promedio"]) + " %" if mt.get("er_promedio") is not None else "n/d"
    print(f"@{cuenta}: {res['reels_en_ventana']} reels desde {res['desde']}, "
          f"{res['pagados_excluidos']} pagados fuera")
    print(f"  media de la cuenta: {c.miles(mt['views_promedio'])} views | ER {er_txt}")
    print(f"  {res['sobre_views_promedio']} reels superan las views promedio\n")
    for x in res["elegidos"]:
        er = c.coma(x["er"]) + " %" if x["er"] is not None else "n/d"
        extra = []
        if x["criterio"] != "estricto":
            extra.append(x["criterio"])
        if x.get("autor"):
            extra.append(f"lo publica @{x['autor']}")
        if x.get("colab"):
            extra.append("colab con " + ", ".join("@" + u for u in x["colab"]))
        if x.get("aviso"):
            extra.append(x["aviso"])
        print(f"  {x['sc']:13} {c.miles(x['views']):>12} views  x{c.coma(x['veces_media'], 1):>5}"
              f"  ER {er:>8}  {x['fecha']}  {' | '.join(extra)}")
    if res["faltan"]:
        print(f"\nSOLO {len(res['elegidos'])} DE {k}: no hay más reels sobre las views promedio "
              f"en la ventana. Díselo al usuario; no se rellena con reels por debajo.")
    print(f"\nSiguiente: python -I {os.path.join(c.KIT, 'scripts', 'nuevo_referente.py')} "
          f"--estudio \".\" {a.carpeta} --seleccion")


if __name__ == "__main__":
    main()
