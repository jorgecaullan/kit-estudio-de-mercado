# -*- coding: utf-8 -*-
"""Piezas compartidas por todos los scripts del kit: rutas, configuracion y formato."""
import argparse
import html
import json
import os
import shutil
import subprocess
import sys
import urllib.request

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLANTILLAS = os.path.join(KIT, "plantillas")

CONFIG_POR_DEFECTO = {
    "titulo": "Competencia en Reels",
    "subtitulo": "Los videos mas vistos de los referentes en Instagram, con su guion completo, "
                 "el formato que usan y lo que consiguen con el.",
    "referentes_esperados": 10,
    "videos_por_referente": 5,
    "modelo_whisper": "small",
    "altura_video_web": 640,
    "crf_video_web": 31,
    "nombre_excel": "Estudio de mercado - Instagram.xlsx",
    # busqueda de referentes (fase 0)
    "reels_promedio": 12,        # ultimos reels con que se calcula la media de la cuenta
    "reels_seleccion": 80,       # ultimos reels entre los que se eligen los del estudio
    "er_pagado": 1.5,            # por debajo de este ER (%) el reel se trata como pagado
    "min_referentes_ingles": 6,  # de los referentes_esperados, cuantos al menos en ingles
    "min_referentes_mismo_cliente": 5,  # cuantos le hablan al mismo cliente que el usuario
    "produccion_maxima": "Difícil",     # nivel de produccion.json mas alto que se elige
    "min_videos_replicables": 3,        # menos que esto y la cuenta no sirve como referente
    # videos extra: anuncios de la Biblioteca de anuncios de Meta, aparte de los reels
    "anuncios_por_referente": 3,        # cuantos anuncios se eligen de cada marca
    "anuncio_dias_min": 14,             # menos dias activo y no se sabe si funciono
}

# Que relacion tiene cada referente con el usuario (campo "tipo" en referentes.json).
# Los dos primeros le hablan al mismo cliente: son los que mas ideas trasladables dan.
TIPOS_REFERENTE = {
    "competidor": "vende lo mismo, o casi, al mismo cliente",
    "proveedor": "vende otra cosa al mismo cliente: equipamiento, software, servicios, "
                 "ferias o formacion para ese cliente",
    "vecino": "vende lo mismo a otro cliente: la misma oferta en otro nicho",
    "negocio": "creador de contenido de negocio general para el mismo tipo de comprador",
}
TIPOS_MISMO_CLIENTE = ("competidor", "proveedor")

NIVELES_PRODUCCION = ["Muy fácil", "Fácil", "Media", "Difícil", "Muy difícil"]


def niveles_produccion(est):
    """Niveles de produccion.json del estudio, de menos a mas esfuerzo."""
    n = (jload(os.path.join(est, "produccion.json")) or {}).get("_niveles")
    return list(n) if n else list(NIVELES_PRODUCCION)


def estudio_anterior(est):
    """Carpeta de la version anterior del estudio (estudio.json: "estudio_anterior")."""
    ruta = (jload(os.path.join(est, "estudio.json")) or {}).get("estudio_anterior")
    if not ruta:
        return None
    ruta = ruta if os.path.isabs(ruta) else os.path.join(est, ruta)
    return os.path.abspath(ruta) if os.path.isdir(ruta) else None


def revision(est, carpeta):
    """<Carpeta>/revision.json: lo que Claude decide de cada candidato al verlo
    ({"SC": {"nivel", "por_que", "replicable", "adaptacion" | "motivo"}})."""
    return jload(os.path.join(est, carpeta, "revision.json")) or {}


# --- rutas -------------------------------------------------------------

def argumentos(descripcion, extras=None):
    """Parser con --estudio comun a todos los scripts."""
    p = argparse.ArgumentParser(description=descripcion)
    p.add_argument("--estudio", default=os.getcwd(),
                   help="Carpeta del estudio (por defecto, la carpeta actual)")
    for args, kwargs in (extras or []):
        p.add_argument(*args, **kwargs)
    return p


def estudio(ruta):
    ruta = os.path.abspath(ruta)
    if not os.path.isdir(ruta):
        sys.exit(f"No existe la carpeta del estudio: {ruta}")
    return ruta


def config(est):
    cfg = dict(CONFIG_POR_DEFECTO)
    propia = jload(os.path.join(est, "estudio.json"))
    if propia:
        cfg.update({k: v for k, v in propia.items() if not k.startswith("_")})
    return cfg


def carpeta_web(est):
    return os.path.join(est, "_web")


def ruta_referentes(est):
    return os.path.join(est, "referentes.json")


def lista_referentes(est):
    """referentes.json: el brief de la busqueda y las cuentas candidatas."""
    datos = jload(ruta_referentes(est)) or {}
    datos.setdefault("brief", {})
    datos.setdefault("referentes", [])
    return datos


def ficha_cuenta(lista, cuenta=None, carpeta=None):
    """Entrada de referentes.json por handle o por carpeta (None si no esta)."""
    cuenta = (cuenta or "").lstrip("@").lower()
    for r in lista["referentes"]:
        if cuenta and (r.get("cuenta") or "").lower() == cuenta:
            return r
        if carpeta and r.get("carpeta") == carpeta:
            return r
    return None


def carpeta_anuncios(est, carpeta):
    """<Carpeta>/anuncios: los anuncios de Meta de esa marca, fuera del flujo de reels."""
    return os.path.join(est, carpeta, "anuncios")


def marcas_con_anuncios(est):
    """Carpetas con anuncios elegidos y procesados (<Carpeta>/anuncios/datos.json)."""
    return [d for d in sorted(os.listdir(est)) if not d.startswith((".", "_"))
            and os.path.exists(os.path.join(est, d, "anuncios", "datos.json"))]


def referentes_con_seleccion(est):
    """Carpetas que ya tienen seleccion.json (paso 4 de la busqueda)."""
    return [d for d in sorted(os.listdir(est))
            if os.path.exists(os.path.join(est, d, "seleccion.json"))]


def referentes(est):
    """Carpetas de referente: las que tienen datos.json, en orden alfabetico."""
    salida = []
    for d in sorted(os.listdir(est)):
        p = os.path.join(est, d)
        if os.path.isdir(p) and not d.startswith((".", "_")) \
                and os.path.exists(os.path.join(p, "datos.json")):
            salida.append(d)
    return salida


# --- herramientas externas --------------------------------------------

def _buscar(nombre, candidatos):
    hallado = shutil.which(nombre)
    if hallado:
        return hallado
    for patron in candidatos:
        for base in (os.environ.get("LOCALAPPDATA", ""), os.environ.get("ProgramFiles", "")):
            if not base:
                continue
            ruta = os.path.join(base, patron)
            if os.path.exists(ruta):
                return ruta
            # winget guarda ffmpeg bajo una carpeta con version variable
            padre = os.path.dirname(ruta)
            if os.path.isdir(padre):
                for hijo in sorted(os.listdir(padre), reverse=True):
                    alt = os.path.join(padre, hijo, "bin", os.path.basename(ruta))
                    if os.path.exists(alt):
                        return alt
    return None


def ffmpeg():
    r = _buscar("ffmpeg", [
        r"Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg.exe",
        r"ffmpeg\bin\ffmpeg.exe",
    ])
    if not r:
        sys.exit("No encuentro ffmpeg. Instalalo con:  winget install --id Gyan.FFmpeg --exact")
    return r


def ffprobe():
    f = ffmpeg()
    alt = os.path.join(os.path.dirname(f), "ffprobe.exe")
    return alt if os.path.exists(alt) else (shutil.which("ffprobe") or alt)


def ytdlp():
    r = shutil.which("yt-dlp")
    if r:
        return r
    base = os.path.dirname(sys.executable)
    for alt in (os.path.join(base, "Scripts", "yt-dlp.exe"), os.path.join(base, "yt-dlp")):
        if os.path.exists(alt):
            return alt
    sys.exit("No encuentro yt-dlp. Instalalo con:  python -m pip install yt-dlp")


def correr(cmd):
    return subprocess.run(cmd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def leer_json(origen):
    """JSON de un archivo local o de una URL https (las que sube el workbench)."""
    if os.path.exists(origen):
        return json.load(open(origen, encoding="utf-8"))
    if not origen.startswith("https://"):
        sys.exit(f"No es ni un archivo ni una URL https: {origen}")
    pet = urllib.request.Request(origen, headers={"User-Agent": "kit-estudio-mercado"})
    with urllib.request.urlopen(pet, timeout=60) as r:   # sigue la redireccion a R2
        return json.loads(r.read().decode("utf-8"))


def urls_video(origen):
    """{shortcode: url del mp4} de scripts/remoto/urls_video.py (archivo o URL)."""
    if not origen:
        return {}
    datos = leer_json(origen)
    return {sc: (v.get("video") if isinstance(v, dict) else v)
            for sc, v in datos.items() if v}


BLOQUEO = ("rate-limit", "login page", "login required", "401", "429")


def bajar_video(sc, dst, urls=None):
    """Baja el reel `sc` a `dst`. Primero la URL directa si la hay (--urls); si no,
    yt-dlp. Devuelve None si todo fue bien o el motivo del fallo."""
    if (urls or {}).get(sc):
        try:
            pet = urllib.request.Request(urls[sc], headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(pet, timeout=120) as r, open(dst, "wb") as f:
                shutil.copyfileobj(r, f)
            if os.path.getsize(dst) > 0:
                return None
        except Exception as ex:   # la URL caduca a las pocas horas: probamos yt-dlp
            if os.path.exists(dst):
                os.remove(dst)
            fallo = f"la URL directa falló ({ex}); "
        else:
            fallo = ""
    else:
        fallo = ""
    r = correr([ytdlp(), "--no-warnings", "-o", dst, "-f", "mp4/best",
                f"https://www.instagram.com/reel/{sc}/"])
    if os.path.exists(dst):
        return None
    if any(b in r.stderr for b in BLOQUEO):
        return (fallo + "Instagram bloquea la descarga anónima por exceso de peticiones. "
                "Saca las URL de los videos con scripts/remoto/urls_video.py y vuelve a "
                "ejecutar con --urls <url>.")
    return fallo + (r.stderr.strip().splitlines() or ["yt-dlp no dijo nada"])[-1][-300:]


# --- datos -------------------------------------------------------------

def jload(p):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def jdump(p, datos):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)


# --- formato -----------------------------------------------------------

MESES = "ene feb mar abr may jun jul ago sep oct nov dic".split()


def e(s):
    return html.escape(str(s or ""), quote=True)


def miles(n):
    return f"{n:,}".replace(",", ".") if isinstance(n, int) else "—"


def coma(x, d=2):
    return f"{x:.{d}f}".replace(".", ",")


def fecha_larga(f):
    if not f or len(f) != 8:
        return "—"
    return f"{int(f[6:8])} {MESES[int(f[4:6]) - 1]} {f[:4]}"


def mediana(xs):
    xs = sorted(xs)
    n = len(xs)
    return 0 if not n else (xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2)
