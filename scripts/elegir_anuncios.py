# -*- coding: utf-8 -*-
"""Videos extra: elige los anuncios de Meta de una marca, aparte de sus reels.

  python -I scripts/elegir_anuncios.py --estudio "." Carpeta

Los anuncios no tienen views ni likes publicos. Lo que dice que un anuncio funciona es que
la marca lo mantiene: cuantos mas dias activo y mas versiones (el mismo video en varios
anuncios, para varios publicos), mas probable es que le salga rentable. Se ordenan asi,
desde `anuncio_dias_min` (14) dias, y se quedan los `anuncios_por_referente` (3) primeros
que pasan la misma revision que los reels: produccion hasta `produccion_maxima` y
replicable. La revision va en <Carpeta>/anuncios/revision.json; los pendientes se bajan y
se miran con:

  python -I scripts/revisar_candidatos.py --estudio "." Carpeta --anuncios

Guarda <Carpeta>/anuncios/seleccion.json. Despues:
  python -I scripts/procesar_anuncios.py --estudio "." Carpeta
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import metricas as m

HOLGURA = 2   # candidatos de mas que se piden revisar de una vez


def fila(a):
    return {k: a.get(k) for k in ("id", "dias", "versiones", "activo", "inicio", "fin",
                                  "url", "texto")}


def elegir(anuncios, revision, niveles, nivel_max, k, dias_min):
    cands = sorted((a for a in anuncios if (a.get("dias") or 0) >= dias_min and a.get("video")),
                   key=lambda a: (-(a.get("dias") or 0), -(a.get("versiones") or 1)))
    elegidos, rechazados, pendientes = [], [], []
    for a in cands:
        if len(elegidos) >= k:
            break
        rv = revision.get(a["id"])
        if not rv:
            pendientes.append(fila(a))
            if len(pendientes) >= k - len(elegidos) + HOLGURA:
                break
            continue
        motivo = m.motivo_rechazo(rv, niveles, nivel_max)
        if motivo:
            rechazados.append(dict(fila(a), motivo=motivo))
        else:
            elegidos.append(dict(fila(a), produccion=rv.get("nivel")))
    return {"elegidos": elegidos, "rechazados": rechazados, "pendientes": pendientes,
            "provisional": bool(pendientes), "candidatos": len(cands),
            "cortos": sum(1 for a in anuncios if (a.get("dias") or 0) < dias_min)}


def main():
    p = c.argumentos("Elige los anuncios de Meta de una marca", [
        (["carpeta"], {"help": "Carpeta del referente o de la marca"}),
    ])
    a = p.parse_args()
    est = c.estudio(a.estudio)
    cfg = c.config(est)
    base = c.carpeta_anuncios(est, a.carpeta)
    datos = c.jload(os.path.join(base, "anuncios.json"))
    if not datos:
        sys.exit(f"{a.carpeta} no tiene anuncios: pega scripts/remoto/anuncios_cuenta.py en el "
                 f"workbench e impórtalos con importar_anuncios.py")
    niveles = c.niveles_produccion(est)
    rev = c.revision(est, os.path.join(a.carpeta, "anuncios"))
    k, dmin = cfg["anuncios_por_referente"], cfg["anuncio_dias_min"]
    res = elegir(list(datos["anuncios"].values()), rev, niveles, cfg["produccion_maxima"],
                 k, dmin)
    c.jdump(os.path.join(base, "seleccion.json"), res)

    print(f"{datos.get('anunciante') or a.carpeta}: {len(datos['anuncios'])} piezas, "
          f"{res['candidatos']} con {dmin} días o más ({res['cortos']} más cortas fuera)\n")
    for x in res["elegidos"]:
        print(f"  {x['id']:>18}  {x['dias']:>4} días  {x['versiones']:>3} versiones  "
              f"{'activo ' if x['activo'] else '       '} {x.get('produccion') or ''}")
    if res["rechazados"]:
        print("\nDescartados al revisarlos:")
        for x in res["rechazados"]:
            print(f"  {x['id']:>18}  {x['dias']:>4} días  {x['motivo']}")
    if res["provisional"]:
        print(f"\nPROVISIONAL: faltan por revisar {len(res['pendientes'])}: "
              + ", ".join(x["id"] for x in res["pendientes"]))
        print(f"  python -I {os.path.join(c.KIT, 'scripts', 'revisar_candidatos.py')} "
              f"--estudio \".\" {a.carpeta} --anuncios")
        return
    if len(res["elegidos"]) < k:
        print(f"\nSOLO {len(res['elegidos'])} DE {k}: no hay más anuncios con {dmin} días o más "
              f"que se puedan replicar. Díselo al usuario.")
    if res["elegidos"]:
        print(f"\nSiguiente: python -I {os.path.join(c.KIT, 'scripts', 'procesar_anuncios.py')} "
              f"--estudio \".\" {a.carpeta}")


if __name__ == "__main__":
    main()
