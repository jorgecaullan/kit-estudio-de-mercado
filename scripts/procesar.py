# -*- coding: utf-8 -*-
"""Frame 0, audio, transcripcion y metadata de los videos de un referente.

  python scripts/procesar.py --estudio "ruta/del/estudio" Boxmagic
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
from metricas import fecha_compacta


def frame0(src, dst, ffmpeg):
    if os.path.exists(dst):
        return "ya existia"
    r = c.correr([ffmpeg, "-y", "-loglevel", "error", "-i", src,
                  "-frames:v", "1", "-q:v", "2", dst])
    return "ok" if os.path.exists(dst) else "ERROR " + r.stderr[:200]


def audio(src, dst, ffmpeg):
    if os.path.exists(dst):
        return "ya existia"
    r = c.correr([ffmpeg, "-y", "-loglevel", "error", "-i", src,
                  "-vn", "-ac", "1", "-ar", "16000", dst])
    return "ok" if os.path.exists(dst) else "ERROR " + r.stderr[:200]


def meta(shortcode, ytdlp):
    for ruta in ("reel", "p"):
        r = c.correr([ytdlp, "--no-warnings", "--dump-json",
                      f"https://www.instagram.com/{ruta}/{shortcode}/"])
        if r.returncode == 0 and r.stdout.strip():
            d = json.loads(r.stdout.splitlines()[0])
            return {
                "shortcode": shortcode,
                "url": f"https://www.instagram.com/reel/{shortcode}/",
                "cuenta": d.get("channel"),
                "nombre_cuenta": d.get("uploader"),
                "fecha": d.get("upload_date"),
                "caption": d.get("description"),
                "likes": d.get("like_count"),
                "comentarios": d.get("comment_count"),
                "views": None,   # Instagram no las da aqui: ver CLAUDE.md
            }
    return {"shortcode": shortcode,
            "url": f"https://www.instagram.com/reel/{shortcode}/",
            "error": "metadata no disponible"}


def completar(m, r):
    """Mezcla lo que dio yt-dlp con lo que trajo la busqueda (reels.json).

    Likes y comentarios se toman de reels.json porque son de la misma lectura que las
    views; el caption, de yt-dlp, que lo da entero (reels.json lo guarda recortado)."""
    if not r:
        return m
    m.pop("error", None)
    m["likes"] = r.get("likes") if r.get("likes") is not None else m.get("likes")
    m["comentarios"] = r.get("coms") if r.get("coms") is not None else m.get("comentarios")
    m["cuenta"] = m.get("cuenta") or r.get("autor")
    m["fecha"] = m.get("fecha") or fecha_compacta(r.get("fecha"))
    m["caption"] = m.get("caption") or r.get("caption")
    if r.get("autor"):
        m["autor"] = r["autor"]
    return m


def main():
    p = c.argumentos("Procesa los videos de un referente",
                     [(["referente"], {"help": "Nombre de la carpeta del referente"})])
    a = p.parse_args()
    est = c.estudio(a.estudio)
    cfg = c.config(est)
    ffmpeg, ytdlp = c.ffmpeg(), c.ytdlp()

    base = os.path.join(est, a.referente)
    if not os.path.isdir(base):
        sys.exit(f"No existe la carpeta del referente: {base}")
    for sub in ("frames", "guiones", "audio"):
        os.makedirs(os.path.join(base, sub), exist_ok=True)

    vids = sorted(f for f in os.listdir(base) if f.lower().endswith((".mp4", ".mov", ".webm")))
    print(f"[{a.referente}] {len(vids)} videos")
    if not vids:
        sys.exit("No hay videos que procesar. Usa nuevo_referente.py para descargarlos.")

    from faster_whisper import WhisperModel
    modelo = cfg["modelo_whisper"]
    print(f"cargando whisper '{modelo}'...", flush=True)
    model = WhisperModel(modelo, device="cpu", compute_type="int8")

    conocidos = (c.jload(os.path.join(base, "reels.json")) or {}).get("reels", {})
    # idioma y duracion de lo ya transcrito: de este datos.json o del estudio anterior
    previos = {}
    anterior = c.estudio_anterior(est)
    for d in ([os.path.join(anterior, a.referente)] if anterior else []) + [base]:
        for v in (c.jload(os.path.join(d, "datos.json")) or {}).get("videos", []):
            previos[v.get("shortcode")] = v
    datos = []
    for v in vids:
        sc = os.path.splitext(v)[0]
        src = os.path.join(base, v)
        print(f"\n--- {sc}", flush=True)
        print("  frame0:", frame0(src, os.path.join(base, "frames", sc + ".jpg"), ffmpeg), flush=True)
        wav = os.path.join(base, "audio", sc + ".wav")
        print("  audio :", audio(src, wav, ffmpeg), flush=True)

        gpath = os.path.join(base, "guiones", sc + ".txt")
        if os.path.exists(gpath):
            texto = open(gpath, encoding="utf-8").read()
            pv = previos.get(sc) or {}
            idioma, dur = pv.get("idioma_audio") or "?", pv.get("duracion_s")
            print("  guion : ya existia", flush=True)
        else:
            segs, info = model.transcribe(wav, beam_size=5, vad_filter=True)
            texto = " ".join(s.text.strip() for s in segs).strip()
            idioma, dur = info.language, info.duration
            open(gpath, "w", encoding="utf-8").write(texto)
            aviso = "   <-- SIN VOZ: hay que leer los rotulos" if len(texto) < 25 else ""
            print(f"  guion : {idioma} / {dur:.0f}s / {len(texto)} chars{aviso}", flush=True)

        m = completar(meta(sc, ytdlp), conocidos.get(sc))
        m.update({"idioma_audio": idioma, "duracion_s": dur,
                  "frame": f"frames/{sc}.jpg", "guion_crudo": texto})
        print(f"  likes={m.get('likes')} coments={m.get('comentarios')} fecha={m.get('fecha')}",
              flush=True)
        datos.append(m)

    salida = os.path.join(base, "datos.json")
    c.jdump(salida, {"referente": a.referente, "videos": datos})
    print("\nguardado:", salida)

    mudos = [d["shortcode"] for d in datos if len(d.get("guion_crudo", "")) < 25]
    if mudos:
        print("\nSIN GUION HABLADO -> saca una tira de fotogramas y lee los rotulos:")
        for sc in mudos:
            print(f"  {sc}")


if __name__ == "__main__":
    main()
