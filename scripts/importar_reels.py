# -*- coding: utf-8 -*-
"""Trae a local los reels de una cuenta que ha bajado scripts/remoto/reels_cuenta.py.

  python -I scripts/importar_reels.py --estudio "." Carpeta <url o archivo.json> [--cuenta handle]

Guarda <Carpeta>/reels.json (fusionando con lo que ya hubiera) y apunta la cuenta en
referentes.json con su perfil: seguidores, bio y web.
"""
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c


def leer(origen):
    if os.path.exists(origen):
        return json.load(open(origen, encoding="utf-8"))
    if not origen.startswith("https://"):
        sys.exit(f"No es ni un archivo ni una URL https: {origen}")
    pet = urllib.request.Request(origen, headers={"User-Agent": "kit-estudio-mercado"})
    with urllib.request.urlopen(pet, timeout=60) as r:   # sigue la redireccion a R2
        return json.loads(r.read().decode("utf-8"))


def main():
    p = c.argumentos("Importa los reels de una cuenta bajados en el workbench de Composio", [
        (["carpeta"], {"help": "Nombre de la carpeta del referente (p. ej. GaryVee)"}),
        (["origen"], {"help": "URL que imprime el bloque remoto, o un .json local"}),
        (["--cuenta"], {"help": "Handle, si no coincide con el del archivo"}),
    ])
    a = p.parse_args()
    est = c.estudio(a.estudio)
    nuevo = leer(a.origen)
    if not isinstance(nuevo.get("reels"), dict):
        sys.exit("El archivo no tiene el formato de reels_cuenta.py (falta 'reels').")

    cuenta = (a.cuenta or nuevo.get("handle") or "").lstrip("@")
    carpeta = os.path.join(est, a.carpeta)
    os.makedirs(carpeta, exist_ok=True)
    ruta = os.path.join(carpeta, "reels.json")

    previo = c.jload(ruta) or {}
    if previo.get("cuenta") and previo["cuenta"].lower() != cuenta.lower():
        sys.exit(f"{ruta} es de @{previo['cuenta']}, no de @{cuenta}. ¿Carpeta equivocada?")
    reels = previo.get("reels", {})
    antes = len(reels)
    reels.update(nuevo["reels"])            # lo nuevo manda: views mas recientes
    perfil = nuevo.get("perfil") or previo.get("perfil") or {}
    usuario = nuevo.get("usuario") or {}
    if not perfil.get("seguidores") and usuario.get("follower_count"):
        perfil["seguidores"] = usuario["follower_count"]
        perfil.setdefault("nombre", usuario.get("full_name"))

    datos = {
        "cuenta": cuenta,
        "perfil": perfil,
        "paginas": nuevo.get("paginas"),
        "fin": nuevo.get("fin"),           # true: no hay mas reels en la cuenta
        "reels": reels,
    }
    c.jdump(ruta, datos)

    # apuntar la cuenta en referentes.json
    lista = c.lista_referentes(est)
    ficha = c.ficha_cuenta(lista, cuenta=cuenta) or c.ficha_cuenta(lista, carpeta=a.carpeta)
    if ficha is None:
        ficha = {"cuenta": cuenta, "estado": "propuesto"}
        lista["referentes"].append(ficha)
    ficha["cuenta"] = cuenta
    ficha["carpeta"] = a.carpeta
    for campo in ("nombre", "seguidores", "bio", "web", "categoria", "verificada", "privada"):
        if perfil.get(campo) is not None:
            ficha[campo] = perfil[campo]
    c.jdump(c.ruta_referentes(est), lista)

    no_fijados = sum(1 for r in reels.values() if not r.get("fijado"))
    suma = sum(r.get("views") or 0 for r in nuevo["reels"].values())
    print(f"@{cuenta} -> {ruta}")
    print(f"  reels: {len(reels)} ({len(reels) - antes} nuevos), {no_fijados} no fijados"
          + (" | la cuenta no tiene mas" if datos["fin"] else ""))
    print(f"  control: suma de views del archivo = {suma}  (compárala con la del workbench)")
    print(f"  perfil: {c.miles(perfil.get('seguidores'))} seguidores | web: {perfil.get('web') or '—'}")
    if perfil.get("privada"):
        print("  OJO: la cuenta es privada")


if __name__ == "__main__":
    main()
