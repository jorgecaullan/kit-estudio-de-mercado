# -*- coding: utf-8 -*-
"""Comprime los mp4 y los posters a un tamano apto para publicar en la web.

  python scripts/comprimir.py --estudio "ruta"            (todos los referentes)
  python scripts/comprimir.py --estudio "ruta" Boxmagic   (solo uno)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c


def main():
    p = c.argumentos("Comprime los videos para la web", [
        (["referente"], {"nargs": "?", "help": "Solo este referente (opcional)"}),
    ])
    a = p.parse_args()
    est = c.estudio(a.estudio)
    cfg = c.config(est)
    ffmpeg = c.ffmpeg()
    alto = str(cfg["altura_video_web"])
    crf = str(cfg["crf_video_web"])

    refs = [a.referente] if a.referente else c.referentes(est)
    total = 0
    for ref in refs:
        carpeta = os.path.join(est, ref)
        destino = os.path.join(c.carpeta_web(est), "media", ref)
        os.makedirs(destino, exist_ok=True)
        for f in sorted(os.listdir(carpeta)):
            if not f.lower().endswith(".mp4"):
                continue
            sc = os.path.splitext(f)[0]
            dst = os.path.join(destino, sc + ".mp4")
            if not os.path.exists(dst):
                c.correr([ffmpeg, "-y", "-loglevel", "error", "-i", os.path.join(carpeta, f),
                          "-vf", f"scale=-2:{alto}", "-c:v", "libx264", "-crf", crf,
                          "-preset", "veryfast", "-profile:v", "main", "-pix_fmt", "yuv420p",
                          "-movflags", "+faststart", "-c:a", "aac", "-b:a", "64k", "-ac", "1",
                          dst])
            src_f = os.path.join(carpeta, "frames", sc + ".jpg")
            dst_f = os.path.join(destino, sc + ".jpg")
            if os.path.exists(src_f) and not os.path.exists(dst_f):
                c.correr([ffmpeg, "-y", "-loglevel", "error", "-i", src_f,
                          "-vf", f"scale=-2:{alto}", "-q:v", "6", dst_f])
            mb = os.path.getsize(dst) / 1e6 if os.path.exists(dst) else 0
            total += mb
            print(f"  {ref}/{sc}: {mb:.2f} MB")
    print(f"\nTOTAL: {total:.1f} MB")
    if total > 60:
        print("Mas de 60 MB: publica el artifact en varias tandas de archivos.")


if __name__ == "__main__":
    main()
