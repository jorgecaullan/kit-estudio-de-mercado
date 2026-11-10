# -*- coding: utf-8 -*-
"""Comprueba que esten las herramientas que necesita el kit.

  python scripts/comprobar_entorno.py
"""
import importlib.util
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

FALTA = []


def ok(etiqueta, valor, arreglo=None):
    if valor:
        print(f"  OK    {etiqueta}")
    else:
        print(f"  FALTA {etiqueta}")
        if arreglo:
            FALTA.append(arreglo)


def main():
    print("Herramientas externas:")
    ok("ffmpeg", shutil.which("ffmpeg") or _winget_ffmpeg(),
       "winget install --id Gyan.FFmpeg --exact --accept-package-agreements")
    base = os.path.dirname(sys.executable)
    ok("yt-dlp", shutil.which("yt-dlp") or any(os.path.exists(os.path.join(base, *p)) for p in (
        ("Scripts", "yt-dlp.exe"), ("yt-dlp",))),
       "python -m pip install yt-dlp")

    print("\nPaquetes de Python:")
    for mod, arreglo in (("faster_whisper", "python -m pip install faster-whisper"),
                         ("av", 'python -m pip install "av<16"'),
                         ("openpyxl", "python -m pip install openpyxl"),
                         ("PIL", "python -m pip install Pillow")):
        ok(mod, importlib.util.find_spec(mod) is not None, arreglo)

    # faster-whisper 1.2.x rompe con av>=16
    try:
        import av
        mayor = int(av.__version__.split(".")[0])
        if mayor >= 16:
            print(f"\n  AVISO av {av.__version__} es incompatible con faster-whisper.")
            FALTA.append('python -m pip install "av<16"')
    except Exception:
        pass

    if FALTA:
        print("\nEjecuta esto para dejarlo listo:")
        for linea in dict.fromkeys(FALTA):
            print("  " + linea)
        sys.exit(1)
    print("\nTodo listo.")


def _winget_ffmpeg():
    base = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet", "Packages")
    if not os.path.isdir(base):
        return None
    for d in os.listdir(base):
        if d.lower().startswith("gyan.ffmpeg"):
            return os.path.join(base, d)
    return None


if __name__ == "__main__":
    main()
