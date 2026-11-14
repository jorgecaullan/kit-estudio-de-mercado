# -*- coding: utf-8 -*-
"""Trae a local los anuncios de una marca que ha bajado scripts/remoto/anuncios_cuenta.py.

  python -I scripts/importar_anuncios.py --estudio "." Carpeta <url o archivo.json>

Guarda <Carpeta>/anuncios/anuncios.json (fusionando con lo que ya hubiera). La carpeta
puede ser la de un referente o la de una marca que solo aporta anuncios: estas no cuentan
como referente del estudio.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c


def main():
    p = c.argumentos("Importa los anuncios de una marca bajados en el workbench", [
        (["carpeta"], {"help": "Carpeta del referente o de la marca (p. ej. YRFitness)"}),
        (["origen"], {"help": "URL que imprime el bloque remoto, o un .json local"}),
    ])
    a = p.parse_args()
    est = c.estudio(a.estudio)
    nuevo = c.leer_json(a.origen)
    base = c.carpeta_anuncios(est, a.carpeta)
    os.makedirs(base, exist_ok=True)
    ruta = os.path.join(base, "anuncios.json")
    datos = c.jload(ruta) or {"anuncios": {}}
    antes = len(datos["anuncios"])
    datos["anuncios"].update(nuevo.get("anuncios") or {})
    for k in ("anunciante", "page_id", "paginas_vistas"):
        datos[k] = nuevo.get(k) or datos.get(k)
    c.jdump(ruta, datos)

    ads = sorted(datos["anuncios"].values(), key=lambda x: -(x.get("dias") or 0))
    print(f"{datos.get('anunciante')} -> {ruta}")
    print(f"  piezas: {len(ads)} ({len(ads) - antes} nuevas) | activas: "
          f"{sum(1 for x in ads if x.get('activo'))}")
    otras = [x for x in (datos.get("paginas_vistas") or [])]
    if len(otras) > 1:
        print("  páginas que devolvió la Biblioteca (comprueba que es la marca):")
        for x in otras[:6]:
            print(f"    {x.get('pagina')} (page_id {x.get('page_id')}): {x.get('anuncios')}")
    for x in ads[:8]:
        print(f"  {x['id']:>18}  {x.get('dias', 0):>4} días  {x.get('versiones', 1):>3} versiones  "
              + ("activo  " if x.get("activo") else "        ")
              + " ".join((x.get("texto") or "").split())[:70])


if __name__ == "__main__":
    main()
