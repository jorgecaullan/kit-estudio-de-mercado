# -*- coding: utf-8 -*-
"""Frame 0, audio y transcripcion de los anuncios elegidos de una marca.

  python -I scripts/procesar_anuncios.py --estudio "." Carpeta

Toma los elegidos de <Carpeta>/anuncios/seleccion.json (elegir_anuncios.py), mueve su mp4
desde anuncios/candidatos/ (o lo baja de la Biblioteca si no esta), y deja en
<Carpeta>/anuncios/ los frames, el audio, la transcripcion y datos.json. La ficha de cada
anuncio se escribe a mano en <Carpeta>/anuncios/fichas.json, con el mismo formato que la de
los reels ("videos": {"<id>": {"titulo", "formato", "resumen", "guion_es", ...}}).
"""
import os
import shutil
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
from procesar import audio, frame0


def main():
    p = c.argumentos("Procesa los anuncios elegidos de una marca", [
        (["carpeta"], {"help": "Carpeta del referente o de la marca"}),
    ])
    a = p.parse_args()
    est = c.estudio(a.estudio)
    cfg = c.config(est)
    ffmpeg = c.ffmpeg()
    base = c.carpeta_anuncios(est, a.carpeta)
    sel = c.jload(os.path.join(base, "seleccion.json"))
    if not sel or sel.get("provisional"):
        sys.exit(f"{a.carpeta}: la selección de anuncios falta o es provisional. Termina "
                 f"elegir_anuncios.py.")
    ads = (c.jload(os.path.join(base, "anuncios.json")) or {}).get("anuncios", {})
    datos_ant = {x["id"]: x for x in
                 (c.jload(os.path.join(base, "datos.json")) or {}).get("anuncios", [])}
    for sub in ("frames", "audio", "guiones"):
        os.makedirs(os.path.join(base, sub), exist_ok=True)

    from faster_whisper import WhisperModel
    print(f"cargando whisper '{cfg['modelo_whisper']}'...", flush=True)
    model = WhisperModel(cfg["modelo_whisper"], device="cpu", compute_type="int8")

    salida = []
    for x in sel["elegidos"]:
        i, ad = x["id"], ads.get(x["id"], {})
        mp4 = os.path.join(base, i + ".mp4")
        cand = os.path.join(base, "candidatos", i + ".mp4")
        if not os.path.exists(mp4):
            if os.path.exists(cand):
                shutil.move(cand, mp4)
            elif ad.get("video"):
                pet = urllib.request.Request(ad["video"], headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(pet, timeout=120) as r, open(mp4, "wb") as f:
                    shutil.copyfileobj(r, f)
        if not os.path.exists(mp4):
            print(f"  {i}: ERROR, no está el video")
            continue
        print(f"\n--- {i}", flush=True)
        print("  frame0:", frame0(mp4, os.path.join(base, "frames", i + ".jpg"), ffmpeg))
        wav = os.path.join(base, "audio", i + ".wav")
        print("  audio :", audio(mp4, wav, ffmpeg))
        gpath = os.path.join(base, "guiones", i + ".txt")
        previo = datos_ant.get(i) or {}
        if os.path.exists(gpath):
            texto = open(gpath, encoding="utf-8").read()
            idioma, dur = previo.get("idioma_audio") or "?", previo.get("duracion_s")
        else:
            segs, info = model.transcribe(wav, beam_size=5, vad_filter=True)
            texto = " ".join(s.text.strip() for s in segs).strip()
            idioma, dur = info.language, info.duration
            open(gpath, "w", encoding="utf-8").write(texto)
        aviso = "   <-- SIN VOZ: lee los rótulos" if len(texto) < 25 else ""
        print(f"  guion : {idioma} / {dur or 0:.0f}s / {len(texto)} chars{aviso}", flush=True)
        salida.append({
            "id": i, "url": ad.get("url"), "anunciante": ad.get("pagina"),
            "inicio": ad.get("inicio"), "fin": ad.get("fin"), "dias": ad.get("dias"),
            "activo": ad.get("activo"), "versiones": ad.get("versiones"),
            "texto": ad.get("texto"), "cta": ad.get("cta"), "idioma_audio": idioma,
            "duracion_s": dur, "frame": f"frames/{i}.jpg", "guion_crudo": texto,
        })
    c.jdump(os.path.join(base, "datos.json"), {"carpeta": a.carpeta, "anuncios": salida})
    print(f"\nguardado: {os.path.join(base, 'datos.json')} ({len(salida)} anuncios)")
    print(f"Escribe sus fichas en {a.carpeta}/anuncios/fichas.json y regenera la web.")


if __name__ == "__main__":
    main()
