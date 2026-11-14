# -*- coding: utf-8 -*-
"""Comprime los mp4 y los posters a un tamano apto para publicar en la web.

  python scripts/comprimir.py --estudio "ruta"            (todos los referentes)
  python scripts/comprimir.py --estudio "ruta" Boxmagic   (solo uno)

Tambien los anuncios elegidos de cada marca (<Carpeta>/anuncios/), en media/<Carpeta>/anuncios/.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c

LIMITE = 15e6   # bytes: el artifact admite hasta 16 MB por archivo


def comprimir_carpeta(carpeta, destino, rotulo, ffmpeg, alto, crf):
    """Los mp4 de `carpeta` y su frame 0 (frames/<id>.jpg), reducidos, en `destino`."""
    mp4s = sorted(f for f in os.listdir(carpeta) if f.lower().endswith(".mp4"))
    if not mp4s:
        return 0
    os.makedirs(destino, exist_ok=True)
    total = 0
    for f in mp4s:
        sc = os.path.splitext(f)[0]
        dst = os.path.join(destino, sc + ".mp4")
        if not os.path.exists(dst):
            c.correr([ffmpeg, "-y", "-loglevel", "error", "-i", os.path.join(carpeta, f),
                      "-vf", f"scale=-2:{alto}", "-c:v", "libx264", "-crf", crf,
                      "-preset", "veryfast", "-profile:v", "main", "-pix_fmt", "yuv420p",
                      "-movflags", "+faststart", "-c:a", "aac", "-b:a", "64k", "-ac", "1",
                      dst])
        # el artifact no acepta archivos de mas de 16 MB: los videos largos se reducen mas
        intento = 0
        while os.path.exists(dst) and os.path.getsize(dst) > LIMITE and intento < 3:
            intento += 1
            alto_r, crf_r = str(int(int(alto) * (0.75 ** intento))), str(int(crf) + 4 * intento)
            tmp = dst + ".tmp.mp4"
            c.correr([ffmpeg, "-y", "-loglevel", "error", "-i", os.path.join(carpeta, f),
                      "-vf", f"scale=-2:{alto_r}", "-c:v", "libx264", "-crf", crf_r,
                      "-preset", "veryfast", "-profile:v", "main", "-pix_fmt", "yuv420p",
                      "-movflags", "+faststart", "-c:a", "aac", "-b:a", "48k", "-ac", "1", tmp])
            if os.path.exists(tmp):
                os.replace(tmp, dst)
        src_f = os.path.join(carpeta, "frames", sc + ".jpg")
        dst_f = os.path.join(destino, sc + ".jpg")
        if os.path.exists(src_f) and not os.path.exists(dst_f):
            c.correr([ffmpeg, "-y", "-loglevel", "error", "-i", src_f,
                      "-vf", f"scale=-2:{alto}", "-q:v", "6", dst_f])
        mb = os.path.getsize(dst) / 1e6 if os.path.exists(dst) else 0
        total += mb
        print(f"  {rotulo}/{sc}: {mb:.2f} MB")
    return total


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

    refs = [a.referente] if a.referente else \
        sorted(set(c.referentes(est)) | set(c.marcas_con_anuncios(est)))
    total = 0
    for ref in refs:
        media = os.path.join(c.carpeta_web(est), "media", ref)
        # reels del referente y, aparte, sus anuncios (media/<Carpeta>/anuncios/)
        for origen, destino, rotulo in (
                (os.path.join(est, ref), media, ref),
                (c.carpeta_anuncios(est, ref), os.path.join(media, "anuncios"), ref + "/anuncios")):
            if os.path.isdir(origen):
                total += comprimir_carpeta(origen, destino, rotulo, ffmpeg, alto, crf)
    print(f"\nTOTAL: {total:.1f} MB")
    if total > 60:
        print("Mas de 60 MB: publica el artifact en varias tandas de archivos.")


if __name__ == "__main__":
    main()
