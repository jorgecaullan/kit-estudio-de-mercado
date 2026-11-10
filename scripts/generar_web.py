# -*- coding: utf-8 -*-
"""Genera _web/index.html a partir de los JSON de cada referente."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
from comun import coma, e, fecha_larga, jload, miles

BASE = ""   # carpeta del estudio: la fija main()
WEB = ""


def recoger():
    familias = jload(os.path.join(BASE, "familias.json")) or {}
    lista = c.lista_referentes(BASE)
    refs = []
    for d in sorted(os.listdir(BASE)):
        carpeta = os.path.join(BASE, d)
        if not os.path.isdir(carpeta) or d.startswith("_"):
            continue
        datos = jload(os.path.join(carpeta, "datos.json"))
        if not datos:
            continue
        fichas = jload(os.path.join(carpeta, "fichas.json")) or {}
        views = jload(os.path.join(carpeta, "views.json")) or {}
        vids = []
        for v in datos["videos"]:
            sc = v["shortcode"]
            fi = fichas.get("videos", {}).get(sc, {})
            vw = views.get(sc)
            likes, coms = v.get("likes") or 0, v.get("comentarios") or 0
            ocultos = bool(fi.get("likes_ocultos"))
            if ocultos:
                likes = None
            vids.append({
                "likes_ocultos": ocultos,
                "sc": sc, "url": v["url"], "carpeta": d,
                "titulo": fi.get("titulo") or sc,
                "formato": fi.get("formato", ""),
                "resumen": fi.get("resumen", ""),
                "guion": fi.get("guion_es") or v.get("guion_crudo", ""),
                "nota": fi.get("nota", ""), "autor": fi.get("autor", ""),
                "familia": familias.get(f"{d}/{sc}", ""),
                "idioma": fi.get("idioma_original", ""),
                "views": vw, "likes": likes, "coms": coms,
                "er": round((likes + coms) / vw * 100, 2) if (vw and not ocultos) else None,
                "fecha": v.get("fecha", ""),
                "dur": round(v["duracion_s"]) if v.get("duracion_s") else None,
            })
        vids.sort(key=lambda x: x["views"] or 0, reverse=True)
        # medias de la cuenta del paso 3 de la busqueda, si el referente salio de ahi
        metricas = (c.ficha_cuenta(lista, carpeta=d) or {}).get("metricas") or {}
        vp = metricas.get("views_promedio")
        for v in vids:
            v["veces"] = round(v["views"] / vp, 1) if (vp and v["views"]) else None
        refs.append({
            "metricas": metricas,
            "carpeta": d,
            "nombre": fichas.get("referente", d),
            "cuenta": fichas.get("cuenta") or datos["videos"][0].get("cuenta", ""),
            "desc": fichas.get("nombre", ""),
            "seguidores": fichas.get("seguidores"),
            "web": fichas.get("web", ""),
            "videos": vids,
        })
    return refs


def barras(filas, unidad="", ancho_lab="190px", decimales=0, nota=""):
    """filas: [(etiqueta, valor, texto_valor, titulo_hover)]"""
    tope = max((f[1] for f in filas), default=1) or 1
    items = ""
    for etq, val, txt, hover in filas:
        pct = max(1.2, val / tope * 100)
        items += (f'<li><span class="b-lab">{e(etq)}</span>'
                  f'<span class="b-track" title="{e(hover)}">'
                  f'<span class="b-fill" style="width:{pct:.1f}%"></span></span>'
                  f'<span class="b-val">{txt}</span></li>')
    pie = f'<p class="chart-foot">{e(nota)}</p>' if nota else ""
    return (f'<ol class="bars" style="--lab:{ancho_lab}">{items}</ol>{pie}')


def conclusiones(refs):
    vids = [v for r in refs for v in r["videos"]]
    con_er = [v for v in vids if v["er"] is not None]
    terceros = [v for v in vids if v["autor"]]
    propios = [v for v in vids if not v["autor"]]

    def med(xs):
        xs = sorted(xs)
        n = len(xs)
        return 0 if not n else (xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2)

    def er_medio(g):
        g = [v["er"] for v in g if v["er"] is not None]
        return sum(g) / len(g) if g else 0

    # A — alcance del mejor video frente a la base de seguidores
    fa = []
    for r in refs:
        mx = max((v["views"] or 0) for v in r["videos"])
        seg = r["seguidores"] or 0
        pct = mx / seg * 100 if seg else 0
        fa.append((r["nombre"], pct, f"{pct:,.0f} %".replace(",", "."),
                   f"{r['nombre']}: {miles(mx)} views con {miles(seg)} seguidores"))
    fa.sort(key=lambda x: -x[1])

    # B — ER medio por tipo de contenido
    fams = {}
    for v in vids:
        fams.setdefault(v["familia"] or "Sin clasificar", []).append(v)
    fb = []
    for f, g in fams.items():
        er = er_medio(g)
        fb.append((f"{f} ({len(g)})", er, coma(er) + " %",
                   f"{len(g)} videos · views medianas {miles(int(med([v['views'] or 0 for v in g])))}"))
    fb.sort(key=lambda x: -x[1])

    # C — quién publica
    fc = [("Lo publica un tercero", med([v["views"] or 0 for v in terceros]),
           miles(int(med([v["views"] or 0 for v in terceros]))),
           f"{len(terceros)} videos · ER medio {coma(er_medio(terceros))} %"),
          ("Lo publica la marca", med([v["views"] or 0 for v in propios]),
           miles(int(med([v["views"] or 0 for v in propios]))),
           f"{len(propios)} videos · ER medio {coma(er_medio(propios))} %")]

    peor = fb[-1]
    # Textos escritos a mano: cada estudio puede traer los suyos en conclusiones.json
    # (titulo, intro, graficos.{alcance,familias,autor}.{titulo,sub,nota}, hallazgos).
    # Lo que falte usa los textos de abajo.
    t = jload(os.path.join(BASE, "conclusiones.json")) or {}
    g = t.get("graficos") or {}

    def gt(clave, campo, defecto):
        return (g.get(clave) or {}).get(campo, defecto)

    if t.get("hallazgos"):
        hallazgos = ('<div class="hallazgos">' + "".join(
            f'<article><h3>{e(h["titulo"])}</h3><p>{e(h["texto"])}</p></article>'
            for h in t["hallazgos"]) + "</div>")
    else:
        hallazgos = f"""<div class="hallazgos">
    <article>
      <h3>El tamaño de la cuenta no predice nada</h3>
      <p>NFIT tiene 3.885 seguidores y su mejor video alcanza a 10.083 personas, el 260 % de su base.
      ClassPass tiene 388.792 y no pasa de 22.266, un 6 %. Los dos referentes con más seguidores del
      estudio, ClassPass y Mindbody, son los dos que peor convierten su audiencia en visionados.
      Lo que marca la diferencia no es cuánta gente te sigue, es dónde se publica el video.</p>
    </article>
    <article>
      <h3>Quince de los cuarenta y nueve los publica otro</h3>
      <p>Y son los que más llegan: {miles(int(med([v["views"] or 0 for v in terceros])))} views medianas
      frente a {miles(int(med([v["views"] or 0 for v in propios])))} de los que publica la marca, con mejor
      engagement además ({coma(er_medio(terceros))} % frente a {coma(er_medio(propios))} %). El récord de
      alcance del estudio, 71.449 views, es de una atleta de jiu-jitsu en el stand de Wodify. El récord de
      likes, 2.533, es de un dueño de box agradeciendo que Wodify le mandara gente a configurarle el software.</p>
    </article>
    <article>
      <h3>Hablar de funcionalidades es el formato que menos rinde</h3>
      <p>Los 12 videos que explican el producto promedian {coma(peor[1])} % de engagement, por debajo de
      todos los demás tipos. Los cinco videos con mejor ER del estudio no mencionan ninguna función:
      son una dueña presentando su estudio, un dueño contando cómo llegó a cinco sedes, dos testimonios
      de clientes y el detrás de cámaras de un evento. Stenfit y Trainerize, los dos que más explican su
      software, son los dos de peor ER medio.</p>
    </article>
    <article>
      <h3>Cuidado con el engagement que ves</h3>
      <p>Stenfit pide comentar una palabra clave en tres de sus cinco videos y Trainerize hace lo mismo:
      hay posts con más comentarios que likes, todos repitiendo la misma palabra. Y dos referentes,
      Trainerize y Glofox, ocultan el contador de likes en parte de sus posts, así que su ER real no se
      puede calcular. En esta página esos videos aparecen marcados y no entran en ninguna media.</p>
    </article>
  </div>"""

    return f"""
<section class="conclu" id="conclusiones">
  <header class="conclu-head">
    <h2>{e(t.get('titulo', 'Lo que dicen los 49 videos'))}</h2>
    <p>{e(t.get('intro', 'Tres cosas se repiten en los diez referentes y ninguna tiene que ver con el tamaño de la cuenta.'))}</p>
  </header>

  <dl class="global cifras">
    <div><dt>Referentes</dt><dd>{len(refs)}</dd></div>
    <div><dt>Videos</dt><dd>{len(vids)}</dd></div>
    <div><dt>Publicados por terceros</dt><dd>{len(terceros)}</dd></div>
    <div><dt>ER medio del estudio</dt><dd>{coma(er_medio(con_er))} %</dd></div>
  </dl>

  <div class="charts">
    <figure class="chart">
      <figcaption>{e(gt('alcance', 'titulo', 'Tener seguidores no es tener alcance'))}</figcaption>
      <p class="chart-sub">{e(gt('alcance', 'sub', 'Views del mejor video de cada referente, como porcentaje de sus seguidores.'))}</p>
      {barras(fa, ancho_lab="150px",
              nota=gt('alcance', 'nota', 'ClassPass tiene 100 veces más seguidores que NFIT y llega a 40 veces menos gente en proporción.'))}
    </figure>

    <figure class="chart">
      <figcaption>{e(gt('familias', 'titulo', 'Explicar el producto es lo que peor funciona'))}</figcaption>
      <p class="chart-sub">{e(gt('familias', 'sub', 'Engagement rate medio por tipo de contenido. Entre paréntesis, cuántos videos hay de cada tipo.'))}</p>
      {barras(fb, ancho_lab="230px",
              nota=gt('familias', 'nota', '«Humor» son solo 2 videos, los dos de Boxmagic: el dato es demasiado pequeño para sacar conclusiones.'))}
    </figure>

    <figure class="chart">
      <figcaption>{e(gt('autor', 'titulo', 'El contenido que más llega no lo publican ellos'))}</figcaption>
      <p class="chart-sub">{e(gt('autor', 'sub', 'Views medianas según quién sube el video: la marca o un gimnasio, atleta o medio.'))}</p>
      {barras(fc, ancho_lab="190px",
              nota=gt('autor', 'nota', 'Pasa en cinco de los diez referentes: su video más visto sale de otra cuenta.'))}
    </figure>
  </div>

  {hallazgos}
</section>"""


def tarjeta(v, er_max):
    pct = min(100, (v["er"] or 0) / er_max * 100) if er_max else 0
    media = f"media/{v['carpeta']}/{v['sc']}"
    dur = f"{v['dur']//60}:{v['dur']%60:02d}" if v["dur"] else ""
    nota = (f'<p class="nota">{e(v["nota"])}</p>') if v["nota"] else ""
    if v["likes_ocultos"]:
        bloque_er = ('<div class="er sin-dato"><div class="er-top">'
                     '<span>Engagement rate</span><b>n/d</b></div>'
                     '<p class="aviso">La cuenta oculta el contador de likes en este post, '
                     'así que el ER no se puede calcular de forma comparable.</p></div>')
        celda_likes = '<dd class="oculto">oculto</dd>'
    else:
        er_txt = coma(v["er"]) + " %" if v["er"] is not None else "—"
        bloque_er = (
            f'<div class="er"><div class="er-top"><span>Engagement rate</span><b>{er_txt}</b></div>'
            f'<div class="meter" role="img" aria-label="ER {er_txt} sobre un máximo de '
            f'{coma(er_max)} % en el estudio"><span style="width:{pct:.1f}%"></span></div></div>')
        celda_likes = f'<dd>{miles(v["likes"])}</dd>'
    clave = f"{v['carpeta']}__{v['sc']}"
    etiquetas = ""
    if v["autor"]:
        etiquetas += (f'<span class="tag colab">Lo publica '
                      f'<a href="https://www.instagram.com/{e(v["autor"])}/" target="_blank" '
                      f'rel="noopener">@{e(v["autor"])}</a></span>')
    if v["idioma"]:
        etiquetas += f'<span class="tag idioma">Traducido del {e(v["idioma"])}</span>'
    colab = f'<p class="tags">{etiquetas}</p>' if etiquetas else ""
    return f"""
<article class="card" data-views="{v['views'] or 0}" data-er="{v['er'] or 0}"
         data-fecha="{v['fecha'] or 0}" data-likes="{v['likes']}"
         data-coms="{v['coms']}" data-dur="{v['dur'] or 0}">
  <div class="screen">
    <video class="clip" preload="none" playsinline controls
           poster="{media}.jpg" aria-label="{e(v['titulo'])}">
      <source src="{media}.mp4" type="video/mp4">
    </video>
    {f'<span class="dur">{dur}</span>' if dur else ''}
  </div>
  <div class="body">
    {colab}
    <p class="formato">{e(v['formato'])}</p>
    <h3>{e(v['titulo'])}</h3>
    <p class="meta"><time>{fecha_larga(v['fecha'])}</time> · <a href="{e(v['url'])}" target="_blank" rel="noopener">ver en Instagram</a>{f' · <span title="Views de este video entre las views promedio de la cuenta">×{coma(v["veces"], 1)} su media</span>' if v.get('veces') else ''}</p>

    <dl class="stats">
      <div><dt>Views</dt><dd class="big">{miles(v['views'])}</dd></div>
      <div><dt>Likes</dt>{celda_likes}</div>
      <div><dt>Coment.</dt><dd>{miles(v['coms'])}</dd></div>
    </dl>

    {bloque_er}

    <details class="disc"><summary>Resumen</summary><div class="disc-in"><p>{e(v['resumen'])}</p>{nota}</div></details>
    <details class="disc"><summary>Guion completo</summary><div class="disc-in"><p class="guion">{e(v['guion'])}</p></div></details>
    <details class="disc edit" data-doc="notas/{e(clave)}">
      <summary>Mis notas <span class="dot" hidden aria-label="tiene notas"></span></summary>
      <div class="disc-in">
        <textarea class="campo" rows="4" data-campo="notas"
                  id="n-{e(clave)}" placeholder="Qué me llevo de este video…"></textarea>
      </div>
    </details>
  </div>
</article>"""


def cuenta_media(r, cid):
    """Views y ER promedio de la cuenta. Si salen del paso 3 de la busqueda se pintan
    calculados; si no, queda el campo para escribirlas a mano (se guarda en la db)."""
    mt = r.get("metricas") or {}
    if not mt.get("views_promedio"):
        return f"""<div class="editable">
        <dt><label for="vp-{cid}">Views promedio</label></dt>
        <dd><input class="campo num" type="text" inputmode="numeric" id="vp-{cid}"
                   data-campo="views_promedio" placeholder="añadir"></dd>
      </div>"""
    n = mt.get("reels_considerados") or ""
    titulo = f"Media de sus últimos {n} reels sin contar los pagados"
    er = coma(mt["er_promedio"]) + " %" if mt.get("er_promedio") is not None else "n/d"
    return (f'<div title="{e(titulo)}"><dt>Views prom. cuenta</dt>'
            f'<dd>{miles(mt["views_promedio"])}</dd></div>'
            f'<div title="{e(titulo)}"><dt>ER prom. cuenta</dt><dd>{er}</dd></div>')


def seccion(r, er_max):
    ers = [x["er"] for x in r["videos"] if x["er"] is not None]
    er_med = sum(ers) / len(ers) if ers else 0
    web = (f'<a class="web" href="{e(r["web"])}" target="_blank" rel="noopener">'
           f'{e(r["web"].replace("https://", "").replace("http://", "").rstrip("/"))}</a>') if r["web"] else ""
    cards = "".join(tarjeta(v, er_max) for v in r["videos"])
    cid = e(r["carpeta"])
    return f"""
<section class="ref" id="{e(r['carpeta'].lower())}">
  <header class="ref-head" data-doc="cuentas/{cid}">
    <div class="ref-id">
      <h2>{e(r['nombre'])}</h2>
      <p class="handle"><a href="https://www.instagram.com/{e(r['cuenta'])}/" target="_blank" rel="noopener">@{e(r['cuenta'])}</a></p>
      <p class="desc">{e(r['desc'])}</p>
      {web}
    </div>
    <dl class="ref-stats">
      <div><dt>Seguidores</dt><dd>{miles(r['seguidores'])}</dd></div>
      <div><dt>ER de los videos</dt><dd>{coma(er_med)} %</dd></div>
      <div><dt>Videos</dt><dd>{len(r['videos'])}</dd></div>
      {cuenta_media(r, cid)}
    </dl>
    <details class="disc edit obs">
      <summary>Observaciones de la cuenta <span class="dot" hidden aria-label="tiene notas"></span></summary>
      <div class="disc-in">
        <textarea class="campo" rows="3" data-campo="notas" id="on-{cid}"
                  placeholder="Posicionamiento, tono, frecuencia, qué les funciona…"></textarea>
      </div>
    </details>
  </header>
  <div class="grid">{cards}</div>
</section>"""


CSS = """
/* Muro de monitorización: fichas verticales 9:16 en rejilla, papel + tinta + un azul señal */
:root{
  --bg:#EDEEEA; --surface:#FFFFFF; --sunk:#E3E4DF;
  --ink:#14161A; --ink-2:#55595F; --ink-3:#848890;
  --line:#D6D7D1; --accent:#1F46D1; --accent-soft:#E6E9FB;
  --data:#2a78d6; --track:#DBDCD6; --ok:#1baf7a;
  --display:"Bricolage Grotesque","Trebuchet MS",sans-serif;
  --body:"Instrument Sans",system-ui,sans-serif;
  --mono:"DM Mono",ui-monospace,"SFMono-Regular",monospace;
}
@media (prefers-color-scheme:dark){ :root:not([data-theme="light"]){
  --bg:#121311; --surface:#1C1D1B; --sunk:#232421;
  --ink:#F0EFEC; --ink-2:#B3B4AC; --ink-3:#85867F;
  --line:#2F302C; --accent:#8CA0FF; --accent-soft:#232744;
  --data:#3987e5; --track:#32332F; --ok:#199e70; color-scheme:dark;
}}
:root[data-theme="dark"]{
  --bg:#121311; --surface:#1C1D1B; --sunk:#232421;
  --ink:#F0EFEC; --ink-2:#B3B4AC; --ink-3:#85867F;
  --line:#2F302C; --accent:#8CA0FF; --accent-soft:#232744;
  --data:#3987e5; --track:#32332F; --ok:#199e70; color-scheme:dark;
}
*{box-sizing:border-box}
body{background:var(--bg);color:var(--ink);font-family:var(--body);line-height:1.55;
     -webkit-font-smoothing:antialiased}
.wrap{max-width:1580px;margin:0 auto;
      padding-left:max(16px,env(safe-area-inset-left,0px));
      padding-right:max(16px,env(safe-area-inset-right,0px))}
a{color:var(--accent)}
h1,h2,h3{font-family:var(--display);text-wrap:balance;margin:0;letter-spacing:-.02em}

.top{border-bottom:1px solid var(--line);background:var(--surface)}
.top .wrap{padding-block:28px 22px;display:flex;flex-wrap:wrap;gap:20px;
           align-items:flex-end;justify-content:space-between}
.top h1{font-size:clamp(1.6rem,4vw,2.3rem);font-weight:700}
.top .sub{color:var(--ink-2);font-size:.95rem;margin:6px 0 0;max-width:52ch}
.global{display:flex;gap:22px;flex-wrap:wrap}
.global div{min-width:0}
.global dt{font-size:.68rem;text-transform:uppercase;letter-spacing:.09em;color:var(--ink-3)}
.global dd{margin:2px 0 0;font-family:var(--mono);font-size:1.3rem;
           font-variant-numeric:tabular-nums}

/* barra de control */
.nav{border-bottom:1px solid var(--line);background:var(--bg);
     position:sticky;top:env(safe-area-inset-top,0px);z-index:10}
.nav .wrap{padding-block:10px;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.nav a{font-size:.82rem;text-decoration:none;color:var(--ink-2);
       border:1px solid var(--line);border-radius:999px;padding:4px 11px;background:var(--surface)}
.nav a:hover{color:var(--accent);border-color:var(--accent)}
.lbl{font-size:.68rem;text-transform:uppercase;letter-spacing:.09em;color:var(--ink-3)}
.orden{margin-left:auto;display:flex;align-items:center;gap:7px}
.orden select{font-family:var(--body);font-size:.82rem;color:var(--ink);
              background:var(--surface);border:1px solid var(--line);
              border-radius:7px;padding:5px 9px}
.estado{font-size:.72rem;color:var(--ink-3);font-family:var(--mono);min-width:0}
.estado[data-s="guardando"]{color:var(--accent)}
.estado[data-s="guardado"]{color:var(--ok)}
.estado[data-s="error"]{color:#e34948}
body::before{content:"";position:fixed;inset:0 0 auto;height:env(safe-area-inset-top,0px);
             z-index:11;background:var(--surface)}

/* conclusiones */
.conclu{border-bottom:1px solid var(--line);padding-block:38px 44px}
.conclu-head{max-width:62ch}
.conclu-head h2{font-size:clamp(1.5rem,3.6vw,2.1rem);font-weight:700}
.conclu-head p{margin:8px 0 0;color:var(--ink-2)}
.cifras{margin:24px 0 32px;gap:30px}
.charts{display:grid;gap:26px;grid-template-columns:repeat(auto-fit,minmax(330px,1fr))}
.chart{margin:0;background:var(--surface);border:1px solid var(--line);
       border-radius:10px;padding:18px 18px 16px;min-width:0}
.chart figcaption{font-family:var(--display);font-size:1.05rem;font-weight:600;
                  letter-spacing:-.01em;text-wrap:balance}
.chart-sub{margin:5px 0 16px;font-size:.82rem;color:var(--ink-2);text-wrap:pretty}
.chart-foot{margin:14px 0 0;font-size:.76rem;color:var(--ink-3);line-height:1.5;
            border-top:1px solid var(--line);padding-top:10px;text-wrap:pretty}
.bars{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:11px}
.bars li{display:grid;grid-template-columns:var(--lab,170px) 1fr auto;gap:12px;align-items:center}
.b-lab{font-size:.82rem;color:var(--ink-2);min-width:0}
.b-track{height:10px;background:var(--track);border-radius:5px;min-width:0}
.b-fill{display:block;height:100%;background:var(--data);border-radius:5px}
.b-val{font-family:var(--mono);font-size:.82rem;font-variant-numeric:tabular-nums;
       white-space:nowrap}
@media (max-width:620px){
  .bars li{grid-template-columns:1fr auto;gap:4px 10px}
  .b-lab{grid-column:1/-1}
}
.hallazgos{display:grid;gap:22px 34px;margin-top:34px;
           grid-template-columns:repeat(auto-fit,minmax(290px,1fr))}
.hallazgos article{min-width:0}
.hallazgos h3{font-size:1rem;font-weight:600;color:var(--accent)}
.hallazgos p{margin:7px 0 0;font-size:.9rem;color:var(--ink-2);text-wrap:pretty}

.ref{border-top:1px solid var(--line)}
.ref:first-of-type{border-top:0}
.ref-head{padding-block:34px 20px;display:flex;flex-wrap:wrap;gap:20px 26px;
          justify-content:space-between;align-items:flex-start}
.ref-id{min-width:0;flex:1 1 320px}
.ref-head h2{font-size:clamp(1.5rem,3.4vw,2rem);font-weight:700}
.handle{margin:3px 0 0;font-family:var(--mono);font-size:.9rem}
.handle a{text-decoration:none}
.desc{margin:8px 0 0;color:var(--ink-2);font-size:.95rem;max-width:56ch}
.web{display:inline-block;margin-top:10px;font-family:var(--mono);font-size:.84rem;
     background:var(--accent-soft);padding:4px 10px;border-radius:5px;text-decoration:none}
.ref-stats{display:flex;gap:26px;flex-wrap:wrap;margin:0}
.ref-stats div{min-width:0}
.ref-stats dt{font-size:.68rem;text-transform:uppercase;letter-spacing:.09em;color:var(--ink-3)}
.ref-stats dd{margin:2px 0 0;font-family:var(--mono);font-size:1.15rem;
              font-variant-numeric:tabular-nums}
.ref-stats .editable dt{color:var(--accent)}
.obs{flex:1 1 100%;border-top:1px solid var(--line);margin-top:4px}

/* campos editables */
.campo{font-family:var(--body);font-size:.88rem;color:var(--ink);background:var(--sunk);
       border:1px solid var(--line);border-radius:7px;padding:8px 10px;width:100%;
       resize:vertical;line-height:1.55}
.campo:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.campo.num{font-family:var(--mono);font-size:1.15rem;font-variant-numeric:tabular-nums;
           padding:2px 8px;width:7.5ch;resize:none;background:transparent;
           border:1px dashed var(--line)}
.campo.num:hover{border-color:var(--accent)}
.campo[readonly]{opacity:.6;cursor:not-allowed}
.dot{width:6px;height:6px;border-radius:50%;background:var(--accent);display:inline-block}

.grid{display:grid;gap:18px;padding-bottom:40px;
      grid-template-columns:repeat(auto-fill,minmax(270px,1fr))}
.card{background:var(--surface);border:1px solid var(--line);border-radius:10px;
      overflow:hidden;display:flex;flex-direction:column;min-width:0}
.screen{position:relative;background:#000;aspect-ratio:9/16;max-width:100%}
.clip{width:100%;height:100%;object-fit:cover;display:block}
.dur{position:absolute;right:8px;bottom:8px;background:rgba(0,0,0,.72);color:#fff;
     font-family:var(--mono);font-size:.72rem;padding:1px 6px;border-radius:4px;
     pointer-events:none}
.body{padding:14px 15px 15px;display:flex;flex-direction:column;gap:9px;flex:1;min-width:0}
.formato{margin:0;font-size:.68rem;text-transform:uppercase;letter-spacing:.09em;
         color:var(--ink-3)}
.tags{margin:0;display:flex;flex-wrap:wrap;gap:6px}
.tag{font-size:.72rem;padding:2px 8px;border-radius:999px;line-height:1.5}
.tag a{text-decoration:none;font-family:var(--mono);font-size:.7rem}
.colab{background:var(--accent-soft);color:var(--ink-2)}
.idioma{background:var(--sunk);color:var(--ink-3)}
.card h3{font-size:1.02rem;font-weight:600;line-height:1.3}
.meta{margin:0;font-size:.8rem;color:var(--ink-2)}
.meta a{text-decoration:none}

.stats{display:flex;gap:16px;margin:4px 0 0;padding-top:10px;border-top:1px solid var(--line)}
.stats div{min-width:0}
.stats dt{font-size:.64rem;text-transform:uppercase;letter-spacing:.08em;color:var(--ink-3)}
.stats dd{margin:1px 0 0;font-family:var(--mono);font-size:.95rem;
          font-variant-numeric:tabular-nums}
.stats .big{font-size:1.2rem}

.er-top{display:flex;justify-content:space-between;align-items:baseline;
        font-size:.7rem;text-transform:uppercase;letter-spacing:.08em;color:var(--ink-3)}
.er-top b{font-family:var(--mono);font-size:.95rem;color:var(--ink);
          text-transform:none;letter-spacing:0;font-variant-numeric:tabular-nums}
.meter{height:6px;background:var(--track);border-radius:3px;overflow:hidden;margin-top:5px}
.meter span{display:block;height:100%;background:var(--data);border-radius:3px}
.oculto{color:var(--ink-3);font-style:italic;font-family:var(--body) !important;font-size:.82rem !important}
.sin-dato .er-top b{color:var(--ink-3)}
.aviso{margin:5px 0 0;font-size:.74rem;color:var(--ink-3);line-height:1.45}

.disc{border-top:1px solid var(--line);padding-top:8px}
.disc summary{cursor:pointer;font-size:.8rem;font-weight:600;color:var(--accent);
              list-style:none;display:flex;align-items:center;gap:6px}
.disc summary::-webkit-details-marker{display:none}
.disc summary::before{content:"+";font-family:var(--mono);font-size:.95rem;width:10px}
.disc[open] summary::before{content:"−"}
.disc summary:focus-visible{outline:2px solid var(--accent);outline-offset:3px;border-radius:3px}
.disc-in{padding:9px 0 3px;font-size:.88rem;color:var(--ink-2)}
.disc-in p{margin:0}
.guion{background:var(--sunk);padding:11px 12px;border-radius:7px;line-height:1.65;
       max-height:19em;overflow-y:auto}
.nota{margin-top:8px !important;font-size:.8rem;color:var(--ink-3);font-style:italic}
.edit summary{color:var(--ink-2)}
.edit summary:hover{color:var(--accent)}

footer{border-top:1px solid var(--line);background:var(--surface)}
footer .wrap{padding-block:22px 30px;font-size:.8rem;color:var(--ink-3)}
footer p{margin:0 0 4px}
@media (prefers-reduced-motion:reduce){*{animation:none !important;transition:none !important}}
"""

JS = """
// --- ordenacion -------------------------------------------------------
var ORDENES = {
  views:  function(a,b){ return n(b,'views') - n(a,'views') },
  er:     function(a,b){ return n(b,'er') - n(a,'er') },
  nuevos: function(a,b){ return n(b,'fecha') - n(a,'fecha') },
  viejos: function(a,b){ return n(a,'fecha') - n(b,'fecha') },
  likes:  function(a,b){ return n(b,'likes') - n(a,'likes') },
  coms:   function(a,b){ return n(b,'coms') - n(a,'coms') },
  dur:    function(a,b){ return n(b,'dur') - n(a,'dur') }
};
function n(el,k){ return parseFloat(el.dataset[k]) || 0 }

function ordenar(clave){
  var fn = ORDENES[clave] || ORDENES.views;
  document.querySelectorAll('.grid').forEach(function(g){
    Array.prototype.slice.call(g.children).sort(fn).forEach(function(c){ g.appendChild(c) });
  });
  try { localStorage.setItem('orden', clave) } catch (_) {}
}

var sel = document.getElementById('orden');
sel.addEventListener('change', function(){ ordenar(sel.value) });
try {
  var guardado = localStorage.getItem('orden');
  if (guardado && ORDENES[guardado]) { sel.value = guardado; ordenar(guardado) }
} catch (_) {}

// --- estado de guardado ----------------------------------------------
var estado = document.getElementById('estado');
var borrar;
function marcar(s, txt){
  estado.dataset.s = s; estado.textContent = txt;
  clearTimeout(borrar);
  if (s === 'guardado') borrar = setTimeout(function(){
    if (estado.dataset.s === 'guardado'){ estado.dataset.s = ''; estado.textContent = '' }
  }, 2000);
}

function soloLectura(motivo){
  document.querySelectorAll('.campo').forEach(function(c){ c.readOnly = true });
  marcar('', motivo);
}

// --- almacenamiento ---------------------------------------------------
(async function(){
  marcar('', 'conectando…');
  var db, usuario;
  try { db = await claude.use('db'); usuario = await claude.use('user') } catch (_) {}
  if (!db){ soloLectura('sin guardado en esta vista'); return; }

  var puedeEscribir = true;
  try { if (usuario && (await usuario.can('data.write')) === false) puedeEscribir = false } catch (_) {}
  if (!puedeEscribir) soloLectura('solo lectura');

  var espera = setTimeout(function(){
    if (estado.textContent === 'conectando…') marcar('', 'no se alcanzan los datos');
  }, 10000);

  // nodos por ruta de documento
  var nodos = {};
  document.querySelectorAll('[data-doc]').forEach(function(el){ nodos[el.dataset.doc] = el });

  function pinta(ruta, datos){
    var el = nodos[ruta]; if (!el) return;
    el.querySelectorAll('.campo').forEach(function(c){
      if (c === document.activeElement) return;          // no pisar lo que se escribe
      var v = datos ? datos[c.dataset.campo] : null;
      c.value = (v === null || v === undefined) ? '' : String(v);
    });
    var marca = el.querySelector('.dot');
    if (marca) marca.hidden = !(datos && datos.notas && String(datos.notas).trim());
  }

  function escucha(coleccion){
    db.collection(coleccion).onSnapshot(function(snap){
      clearTimeout(espera);
      if (estado.textContent === 'conectando…') marcar('', '');
      snap.docs.forEach(function(d){ pinta(coleccion + '/' + d.id, d.data()) });
    }, function(err){
      clearTimeout(espera);
      soloLectura(err.code === 'revoked' ? 'guardado no disponible' : 'error al leer');
    });
  }
  escucha('cuentas');
  escucha('notas');

  // una escritura cada vez por documento
  var colas = {};
  function guarda(ruta, cuerpo){
    var previa = colas[ruta] || Promise.resolve();
    colas[ruta] = previa.then(function(){
      marcar('guardando', 'guardando…');
      return db.doc(ruta).set(cuerpo);
    }).then(function(){
      marcar('guardado', 'guardado');
    }, function(err){
      if (err && err.code === 'invalid_argument' && !soloLectura.hecho){
        soloLectura.hecho = true; soloLectura('solo lectura');
      } else { marcar('error', 'no se pudo guardar'); }
    });
  }

  function cuerpoDe(el){
    var cuerpo = {};
    el.querySelectorAll('.campo').forEach(function(c){
      var v = c.value.trim();
      if (c.dataset.campo === 'views_promedio'){
        var num = parseInt(v.replace(/[^0-9]/g, ''), 10);
        cuerpo.views_promedio = isNaN(num) ? null : num;
      } else { cuerpo[c.dataset.campo] = v; }
    });
    return cuerpo;
  }

  var temporizadores = {};
  document.querySelectorAll('[data-doc] .campo').forEach(function(c){
    var el = c.closest('[data-doc]'), ruta = el.dataset.doc;
    c.addEventListener('input', function(){
      if (c.readOnly) return;
      var marca = el.querySelector('.dot');
      if (marca && c.dataset.campo === 'notas') marca.hidden = !c.value.trim();
      clearTimeout(temporizadores[ruta]);
      temporizadores[ruta] = setTimeout(function(){ guarda(ruta, cuerpoDe(el)) }, 800);
    });
    c.addEventListener('blur', function(){
      if (c.readOnly) return;
      clearTimeout(temporizadores[ruta]);
      guarda(ruta, cuerpoDe(el));
    });
  });
})();
"""


def main():
    global BASE, WEB
    a = c.argumentos("Genera la web del estudio").parse_args()
    BASE = c.estudio(a.estudio)
    WEB = c.carpeta_web(BASE)
    cfg = c.config(BASE)

    refs = recoger()
    todos = [v for r in refs for v in r["videos"]]
    er_max = max([v["er"] for v in todos if v["er"] is not None] or [1])
    ers = [v["er"] for v in todos if v["er"] is not None]

    # El resumen grafico solo se monta cuando el estudio esta completo.
    esperados = cfg["referentes_esperados"]
    completo = len(refs) >= esperados
    bloque_conclu = conclusiones(refs) if completo else ""

    nav = (('<a href="#conclusiones">Conclusiones</a>' if completo else "")
           + "".join(f'<a href="#{e(r["carpeta"].lower())}">{e(r["nombre"])}</a>' for r in refs))
    cuerpo = "".join(seccion(r, er_max) for r in refs)

    doc = f"""<title>{e(cfg["titulo"])}</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,700&family=Instrument+Sans:wght@400;500;600&family=DM+Mono:wght@400;500&display=swap">
<style>{CSS}</style>

<div class="top"><div class="wrap">
  <div>
    <h1>{e(cfg["titulo"])}</h1>
    <p class="sub">{e(cfg["subtitulo"])}</p>
  </div>
  <dl class="global">
    <div><dt>Referentes</dt><dd>{len(refs)}</dd></div>
    <div><dt>Videos</dt><dd>{len(todos)}</dd></div>
    <div><dt>ER medio</dt><dd>{coma(sum(ers) / len(ers)) if ers else '—'} %</dd></div>
  </dl>
</div></div>

<nav class="nav"><div class="wrap">
  <span class="lbl">Referentes</span>{nav}
  <span class="orden">
    <label class="lbl" for="orden">Ordenar</label>
    <select id="orden">
      <option value="views">Más vistos</option>
      <option value="er">Mayor ER</option>
      <option value="nuevos">Más recientes</option>
      <option value="viejos">Más antiguos</option>
      <option value="likes">Más likes</option>
      <option value="coms">Más comentarios</option>
      <option value="dur">Más largos</option>
    </select>
    <span class="estado" id="estado" role="status" aria-live="polite"></span>
  </span>
</div></nav>

<main class="wrap">{bloque_conclu}{cuerpo}</main>

<footer><div class="wrap">
  <p>Engagement rate = (likes + comentarios) ÷ views × 100. Las barras comparan cada video con el ER más alto del estudio ({coma(er_max)} %).</p>
  <p>Views obtenidas del play count público de cada reel. Las medias de cada cuenta salen de sus últimos reels sin contar los pagados (ER por debajo del {coma(cfg["er_pagado"], 1)} % o colaboración pagada); las notas las escribes tú y se guardan en la página. Guiones transcritos del audio y corregidos a mano; los videos están recomprimidos y cada ficha enlaza al original.</p>
</div></footer>
<script>{JS}</script>
"""
    os.makedirs(WEB, exist_ok=True)
    out = os.path.join(WEB, "index.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(doc)
    print("web:", out, f"({len(doc)/1024:.0f} KB)")
    print("referentes:", len(refs), "| videos:", len(todos), "| ER max:", round(er_max, 2))
    if completo:
        print("Estudio completo: incluido el resumen grafico con las conclusiones.")
    else:
        print(f"Faltan {esperados - len(refs)} referentes para generar las conclusiones.")


if __name__ == "__main__":
    main()
