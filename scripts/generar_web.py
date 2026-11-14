# -*- coding: utf-8 -*-
"""Genera _web/index.html a partir de los JSON de cada referente."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import metricas as m
from comun import coma, e, fecha_larga, jload, miles

BASE = ""   # carpeta del estudio: la fija main()
WEB = ""


def recoger():
    familias = jload(os.path.join(BASE, "familias.json")) or {}
    # clasificaciones opcionales para los graficos de conclusiones: {"Carpeta/SHORTCODE": "tipo"}
    ganchos = jload(os.path.join(BASE, "ganchos.json")) or {}
    ctas = jload(os.path.join(BASE, "ctas.json")) or {}
    produccion = jload(os.path.join(BASE, "produccion.json")) or {}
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
        # lo que se decidio al revisar los candidatos (paso 4): produccion y adaptacion
        revision = c.revision(BASE, d)
        vids = []
        for v in datos["videos"]:
            sc = v["shortcode"]
            fi = fichas.get("videos", {}).get(sc, {})
            rv = revision.get(sc) or {}
            prod = produccion.get(f"{d}/{sc}") or (
                {"nivel": rv["nivel"], "por_que": rv.get("por_que", "")} if rv.get("nivel") else None)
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
                "gancho": ganchos.get(f"{d}/{sc}", ""),
                "cta": ctas.get(f"{d}/{sc}", ""),
                "produccion": nivel_de(prod),
                "produccion_por_que": por_que_de(prod, produccion),
                "adaptacion": fi.get("adaptacion") or rv.get("adaptacion", ""),
                "idioma": fi.get("idioma_original", ""),
                "views": vw, "likes": likes, "coms": coms,
                "er": round((likes + coms) / vw * 100, 2) if (vw and not ocultos) else None,
                "fecha": v.get("fecha", ""),
                "dur": round(v["duracion_s"]) if v.get("duracion_s") else None,
            })
        vids.sort(key=lambda x: x["views"] or 0, reverse=True)
        # medias de la cuenta del paso 3 de la busqueda, si el referente salio de ahi
        ficha = c.ficha_cuenta(lista, carpeta=d) or {}
        metricas = ficha.get("metricas") or {}
        vp = metricas.get("views_promedio")
        for v in vids:
            v["veces"] = round(v["views"] / vp, 1) if (vp and v["views"]) else None
        refs.append({
            "metricas": metricas,
            "ritmo": ritmo(d),
            "carpeta": d,
            "nombre": fichas.get("referente", d),
            "cuenta": fichas.get("cuenta") or datos["videos"][0].get("cuenta", ""),
            "desc": fichas.get("nombre", ""),
            "resumen": ficha.get("resumen", ""),
            "idioma": ficha.get("idioma", ""),
            "pais": ficha.get("pais", ""),
            "seguidores": fichas.get("seguidores"),
            "web": fichas.get("web", ""),
            "videos": vids,
            "anuncios": anuncios_de(d),
        })
    return refs


def anuncios_de(d):
    """Anuncios de Meta elegidos de la carpeta `d` (<d>/anuncios/datos.json + fichas.json),
    del que más tiempo lleva activo al que menos."""
    base = c.carpeta_anuncios(BASE, d)
    datos = jload(os.path.join(base, "datos.json"))
    if not datos:
        return []
    fichas = (jload(os.path.join(base, "fichas.json")) or {}).get("videos", {})
    revision = c.revision(BASE, os.path.join(d, "anuncios"))
    salida = []
    for x in datos.get("anuncios", []):
        i = x["id"]
        fi, rv = fichas.get(i, {}), revision.get(i) or {}
        prod = {"nivel": rv["nivel"], "por_que": rv.get("por_que", "")} if rv.get("nivel") else None
        salida.append({
            "id": i, "carpeta": d, "url": x.get("url") or "",
            "titulo": fi.get("titulo") or " ".join((x.get("texto") or i).split())[:70],
            "formato": fi.get("formato", ""), "resumen": fi.get("resumen", ""),
            "guion": fi.get("guion_es") or x.get("guion_crudo", ""),
            "nota": fi.get("nota", ""), "idioma": fi.get("idioma_original", ""),
            "adaptacion": fi.get("adaptacion") or rv.get("adaptacion", ""),
            "produccion": nivel_de(prod), "produccion_por_que": por_que_de(prod, {}),
            "dias": x.get("dias") or 0, "versiones": x.get("versiones") or 1,
            "activo": bool(x.get("activo")), "inicio": x.get("inicio") or "",
            "fin": x.get("fin") or "", "texto": x.get("texto") or "",
            "dur": round(x["duracion_s"]) if x.get("duracion_s") else None,
        })
    salida.sort(key=lambda a: (-a["dias"], -a["versiones"]))
    return salida


def solo_anuncios(refs):
    """Marcas que solo aportan anuncios (tienen <Carpeta>/anuncios/ pero no reels en el
    estudio): no son referentes ni entran en las conclusiones."""
    lista = c.lista_referentes(BASE)
    con_reels = {r["carpeta"] for r in refs}
    salida = []
    for d in c.marcas_con_anuncios(BASE):
        if d in con_reels:
            continue
        ficha = c.ficha_cuenta(lista, carpeta=d) or {}
        ads = anuncios_de(d)
        if ads:
            salida.append({"carpeta": d, "nombre": ficha.get("nombre_visible") or d,
                           "cuenta": ficha.get("cuenta", ""), "resumen": ficha.get("resumen", ""),
                           "web": ficha.get("web", ""), "anuncios": ads})
    return salida


def ritmo(carpeta):
    """Ritmo y tasa de aciertos de la cuenta, sobre sus últimos `reels_seleccion` reels
    sin pagados (reels.json). None si no hay reels suficientes."""
    cfg = c.config(BASE)
    reels = (jload(os.path.join(BASE, carpeta, "reels.json")) or {}).get("reels") or {}
    ventana = m.cronologia(list(reels.values()))[:cfg["reels_seleccion"]]
    validos = [x for x in ventana if x.get("views") and not m.motivo_pagado(x, cfg["er_pagado"])]
    if len(validos) < cfg["reels_promedio"]:
        return None
    media_v = m.media([x["views"] for x in validos])
    aciertos = sum(x["views"] >= 2 * media_v for x in validos)
    dias = max(1, (ventana[0]["fecha"] - ventana[-1]["fecha"]) / 86400)
    orden = sorted((x["views"] for x in validos), reverse=True)
    return {
        "reels": len(ventana), "validos": len(validos), "aciertos": aciertos,
        "pct": aciertos / len(validos) * 100,
        "por_semana": len(ventana) / dias * 7,
        "media": media_v,
        "top10": sum(orden[:max(1, len(orden) // 10)]) / sum(orden) * 100,
    }


NIVELES_DEFECTO = ["Muy fácil", "Fácil", "Media", "Difícil", "Muy difícil"]


def nivel_de(valor):
    """produccion.json admite "Nivel" o {"nivel": …, "por_que": …}."""
    if isinstance(valor, dict):
        return valor.get("nivel", "")
    return valor or ""


def por_que_de(valor, produccion):
    """Motivo del nivel; si el video no trae uno, la definición del nivel."""
    if isinstance(valor, dict) and valor.get("por_que"):
        return valor["por_que"]
    defs = produccion.get("_niveles")
    nivel = nivel_de(valor)
    return defs.get(nivel, "") if isinstance(defs, dict) else ""


def niveles_produccion():
    """Niveles de produccion.json en su orden (de menos a más esfuerzo)."""
    n = (jload(os.path.join(BASE, "produccion.json")) or {}).get("_niveles")
    if isinstance(n, dict):
        return list(n)
    return list(n) if n else NIVELES_DEFECTO


def clase_nivel(nivel):
    """Clase de color n0…n4 según la posición del nivel en la escala."""
    niveles = niveles_produccion()
    if nivel not in niveles:
        return ""
    i, tope = niveles.index(nivel), len(niveles) - 1
    return f"n{round(i * 4 / tope) if tope else 2}"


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

    def veces(v, r):
        vp = (r["metricas"] or {}).get("views_promedio")
        return v["views"] / vp if (vp and v["views"]) else None

    def agrupar(campo):
        grupos = {}
        for r in refs:
            for v in r["videos"]:
                if v[campo]:
                    grupos.setdefault(v[campo], []).append((v, r))
        return grupos

    # D — cuántas veces supera la media de su cuenta cada tipo de gancho (ganchos.json)
    fd = []
    for k, par in agrupar("gancho").items():
        xs = [x for x in (veces(v, r) for v, r in par) if x]
        if not xs:
            continue
        x = med(xs)
        fd.append((f"{k} ({len(par)})", x, "×" + coma(x, 1),
                   f"{len(par)} videos de {len({r['carpeta'] for _, r in par})} cuentas"
                   f" · ER medio {coma(er_medio([v for v, _ in par]))} %"))
    fd.sort(key=lambda x: -x[1])

    # E — comentarios por cada 100 likes según la llamada a la acción (ctas.json)
    fe = []
    for k, par in agrupar("cta").items():
        ratios = [v["coms"] / v["likes"] * 100 for v, _ in par if v["likes"]]
        if not ratios:
            continue
        x = med(ratios)
        xs = [x for x in (veces(v, r) for v, r in par) if x]
        fe.append((f"{k} ({len(par)})", x, coma(x, 0),
                   f"{len(par)} videos · supera la media de su cuenta ×{coma(med(xs), 1)} (mediana)"
                   f" · ER medio {coma(er_medio([v for v, _ in par]))} %"))
    fe.sort(key=lambda x: -x[1])

    # F — tasa de aciertos: % de los últimos reels de cada cuenta que dobla su media
    ff = []
    for r in refs:
        rt = r["ritmo"]
        if not rt:
            continue
        ff.append((f"{r['nombre']} · {coma(rt['por_semana'], 1)}/sem", rt["pct"], coma(rt["pct"], 0) + " %",
                   f"{rt['aciertos']} de {rt['validos']} reels doblan su media de {miles(int(rt['media']))} views"
                   f" · su 10 % mejor se lleva el {coma(rt['top10'], 0)} % de las views"))
    ff.sort(key=lambda x: -x[1])

    # G — producción frente a resultado: veces sobre su media según el esfuerzo (produccion.json)
    niveles = niveles_produccion()
    grupos_p = agrupar("produccion")
    fg = []
    for k in niveles + sorted(set(grupos_p) - set(niveles)):
        par = grupos_p.get(k)
        if not par:
            continue
        xs = [x for x in (veces(v, r) for v, r in par) if x]
        if not xs:
            continue
        x = med(xs)
        fg.append((f"{k} ({len(par)})", x, "×" + coma(x, 1),
                   f"{len(par)} videos de {len({r['carpeta'] for _, r in par})} cuentas"
                   f" · ER medio {coma(er_medio([v for v, _ in par]))} %"
                   f" · views medianas {miles(int(med([v['views'] or 0 for v, _ in par])))}"))

    # H — esfuerzo y ritmo de cada cuenta frente a su resultado (tabla)
    filas_h = []
    for r in refs:
        cuenta_niv = {}
        for v in r["videos"]:
            if v["produccion"]:
                cuenta_niv[v["produccion"]] = cuenta_niv.get(v["produccion"], 0) + 1
        xs = [x for x in (veces(v, r) for v in r["videos"]) if x]
        rt = r["ritmo"]
        if not cuenta_niv and not rt:
            continue
        orden_n = sorted(cuenta_niv, key=lambda k: (-cuenta_niv[k], -(niveles.index(k) if k in niveles else 0)))
        dominante = orden_n[0] if orden_n else ""
        reparto = " · ".join(f"{k} {cuenta_niv[k]}" for k in niveles + sorted(set(cuenta_niv) - set(niveles))
                             if k in cuenta_niv)
        filas_h.append((rt["por_semana"] if rt else -1, f"""<tr>
          <th scope="row">{e(r['nombre'])}</th>
          <td class="num">{coma(rt['por_semana'], 1) if rt else '—'}</td>
          <td title="{e(reparto)}">{f'<span class="nivel {clase_nivel(dominante)}">{e(dominante)}</span> <small>{cuenta_niv[dominante]}/{len(r["videos"])}</small>' if dominante else '—'}</td>
          <td class="num">{'×' + coma(med(xs), 1) if xs else '—'}</td>
          <td class="num">{coma(rt['pct'], 0) + ' %' if rt else '—'}</td>
        </tr>"""))
    filas_h.sort(key=lambda x: -x[0])
    tabla_h = (f"""<div class="tabla-wrap"><table class="tabla">
        <thead><tr><th scope="col">Cuenta</th><th scope="col" class="num">Reels/sem</th>
          <th scope="col">Producción</th><th scope="col" class="num" title="Mediana de sus videos del estudio">×su media</th>
          <th scope="col" class="num" title="% de sus últimos reels que doblan su media">Aciertos</th></tr></thead>
        <tbody>{"".join(f for _, f in filas_h)}</tbody></table></div>""" if filas_h else "")

    peor = fb[-1]
    # Textos escritos a mano: cada estudio puede traer los suyos en conclusiones.json
    # (titulo, intro, graficos.<clave>.{titulo,sub,nota}, hallazgos) y elegir qué gráficos
    # salen y en qué orden con "orden_graficos". Lo que falte usa los textos de abajo.
    t = jload(os.path.join(BASE, "conclusiones.json")) or {}
    g = t.get("graficos") or {}

    def gt(clave, campo, defecto):
        return (g.get(clave) or {}).get(campo, defecto)

    # clave: (filas, ancho de etiqueta, título, subtítulo y nota por defecto)
    graficos = {
        "alcance": (fa, "150px", "Tener seguidores no es tener alcance",
                    "Views del mejor video de cada referente, como porcentaje de sus seguidores.",
                    "ClassPass tiene 100 veces más seguidores que NFIT y llega a 40 veces menos gente en proporción."),
        "familias": (fb, "230px", "Explicar el producto es lo que peor funciona",
                     "Engagement rate medio por tipo de contenido. Entre paréntesis, cuántos videos hay de cada tipo.",
                     "«Humor» son solo 2 videos, los dos de Boxmagic: el dato es demasiado pequeño para sacar conclusiones."),
        "autor": (fc, "190px", "El contenido que más llega no lo publican ellos",
                  "Views medianas según quién sube el video: la marca o un gimnasio, atleta o medio.",
                  "Pasa en cinco de los diez referentes: su video más visto sale de otra cuenta."),
        "ganchos": (fd, "230px", "Cómo empiezan los videos que más superan su media",
                    "Cuántas veces supera cada video las views promedio de su cuenta (mediana), según el tipo de gancho. Entre paréntesis, cuántos videos hay de cada tipo.",
                    ""),
        "ctas": (fe, "190px", "Lo que pide el video al final",
                 "Comentarios por cada 100 likes (mediana), según la llamada a la acción. Entre paréntesis, cuántos videos la usan.",
                 ""),
        "aciertos": (ff, "200px", "Quién acierta más a menudo",
                     "Porcentaje de los últimos reels de cada cuenta que dobla sus views medias, sin los pagados. Junto al nombre, cuántos reels sube por semana.",
                     ""),
        "produccion": (fg, "150px", "Producir más no garantiza más alcance",
                       "Cuántas veces supera cada video las views promedio de su cuenta (mediana), según lo difícil que es de producir. Entre paréntesis, cuántos videos hay de cada nivel.",
                       ""),
        "esfuerzo": (tabla_h, "", "Esfuerzo, ritmo y resultado de cada cuenta",
                     "Reels que sube por semana, nivel de producción más habitual en sus videos del estudio, cuántas veces superan su media y qué parte de sus reels dobla su media.",
                     ""),
    }
    claves = [k for k in t.get("orden_graficos") or ["alcance", "familias", "autor"]
              if k in graficos and graficos[k][0]]

    def nota_grafico(clave):
        return bloque_nota(f"conclusiones/{clave}",
                           "Conclusiones · " + gt(clave, "titulo", graficos[clave][2]),
                           "Qué me dice este gráfico…")

    def figura(clave):
        filas, ancho, titulo, sub, nota = graficos[clave]
        nota = gt(clave, 'nota', nota)
        if isinstance(filas, str):          # tabla ya montada
            cuerpo = filas + (f'<p class="chart-foot">{e(nota)}</p>' if nota else "")
        else:
            cuerpo = barras(filas, ancho_lab=ancho, nota=nota)
        return f"""
    <figure class="chart">
      <figcaption>{e(gt(clave, 'titulo', titulo))}</figcaption>
      <p class="chart-sub">{e(gt(clave, 'sub', sub))}</p>
      {cuerpo}
      {nota_grafico(clave)}
    </figure>"""

    if "autor" in claves:
        tercera = ("Publicados por terceros", str(len(terceros)))
    else:
        xs = [x for x in (veces(v, r) for r in refs for v in r["videos"]) if x]
        tercera = ("Veces sobre su media (mediana)", "×" + coma(med(xs), 1) if xs else "—")

    if t.get("hallazgos"):
        hallazgos = ('<div class="hallazgos">' + "".join(
            f'<article><h3>{e(h["titulo"])}</h3><p>{e(h["texto"])}</p>'
            + bloque_nota(f"conclusiones/hallazgo-{i}",
                          "Hallazgo · " + h["titulo"],
                          "¿Estás de acuerdo? Qué harías con esto…")
            + '</article>'
            for i, h in enumerate(t["hallazgos"], 1)) + "</div>")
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
    {bloque_nota("conclusiones/general", "Conclusiones · nota general",
                 "Qué conclusiones saco yo del estudio…", rotulo="Notas sobre las conclusiones")}
  </header>

  <dl class="global cifras">
    <div><dt>Referentes</dt><dd>{len(refs)}</dd></div>
    <div><dt>Videos</dt><dd>{len(vids)}</dd></div>
    <div><dt>{e(tercera[0])}</dt><dd>{tercera[1]}</dd></div>
    <div><dt>ER medio del estudio</dt><dd>{coma(er_medio(con_er))} %</dd></div>
  </dl>

  <div class="charts">{"".join(figura(k) for k in claves)}
  </div>

  {hallazgos}
</section>"""


def bloque_nota(lugar, titulo, placeholder, rotulo="Mis notas", clase=""):
    """Desplegable con el hilo de notas de `lugar`: las notas anteriores, una debajo de
    otra, y un campo para añadir otra. Cada nota es un documento de la colección
    `comentarios` de la db (`lugar`, `texto`, `autor`, `creado`). `titulo` es el contexto
    que se ve en el panel de notas."""
    return f"""<details class="disc edit hilo {clase}" data-hilo="{e(lugar)}" data-titulo="{e(titulo)}">
      <summary>{e(rotulo)} <span class="n-hilo"></span></summary>
      <div class="disc-in">{cuerpo_hilo(placeholder)}</div>
    </details>"""


def cuerpo_hilo(placeholder):
    return f"""
        <ol class="hilo-lista"></ol>
        <div class="hilo-nueva">
          <textarea class="campo nueva" rows="2" aria-label="Nueva nota"
                    placeholder="{e(placeholder)}"></textarea>
          <p class="hilo-pie"><button type="button" class="btn hilo-add" disabled>Añadir nota</button>
            <span class="hilo-ayuda">Ctrl + Enter</span></p>
        </div>"""


def bloque_guion(clave, guion, titulo):
    """Guion editable del video. El texto de fichas.json es el original (el defaultValue
    del textarea); lo que se edita en la página se guarda en la db como `guiones/<clave>`."""
    return f"""<details class="disc edit ed-guion" data-doc="guiones/{e(clave)}" data-titulo="{e(titulo)}">
      <summary>Guion <span class="dot" hidden aria-label="guion editado"></span></summary>
      <div class="disc-in">
        <textarea class="campo guion" rows="9" data-campo="guion" id="g-{e(clave)}"
                  aria-label="Guion de «{e(titulo)}»"
                  placeholder="Este video no tiene guion. Escríbelo aquí…">{e(guion)}</textarea>
        <p class="g-pie"><button type="button" class="btn g-restaurar" hidden>Volver al original</button></p>
      </div>
    </details>"""


def tarjeta(v, er_max, nombre=""):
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
    # cifras ya formateadas para el visor
    cifras = {
        "views": miles(v["views"]),
        "likes": "oculto" if v["likes_ocultos"] else miles(v["likes"]),
        "coms": miles(v["coms"]),
        "er": "n/d" if v["likes_ocultos"] else (coma(v["er"]) + " %" if v["er"] is not None else "—"),
        "veces": "×" + coma(v["veces"], 1) if v.get("veces") else "—",
        "prod": v["produccion"] or "—",
        "prodwhy": v["produccion_por_que"],
        "adapt": v["adaptacion"],
    }
    linea_prod = (f'<p class="prod-l" title="{e(v["produccion_por_que"])}">Producción '
                  f'<b class="nivel {clase_nivel(v["produccion"])}">{e(v["produccion"])}</b></p>'
                  if v["produccion"] else "")
    data_cifras = " ".join(f'data-t-{k}="{e(x)}"' for k, x in cifras.items())
    data_cifras += f' data-nivel="{clase_nivel(v["produccion"])}"'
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
         data-coms="{v['coms']}" data-dur="{v['dur'] or 0}"
         data-media="{e(media)}" data-ig="{e(v['url'])}" data-ref="{e(nombre)}"
         {data_cifras}>
  <div class="screen">
    <button type="button" class="abrir" aria-label="Ver «{e(v['titulo'])}» con el guion">
      <img class="clip" src="{media}.jpg" alt="" loading="lazy" decoding="async">
      <span class="play" aria-hidden="true"></span>
    </button>
    {f'<span class="dur">{dur}</span>' if dur else ''}
  </div>
  <div class="body">
    {colab}
    <p class="formato">{e(v['formato'])}</p>
    <h3>{e(v['titulo'])}</h3>
    <p class="meta"><time>{fecha_larga(v['fecha'])}</time> · <a href="{e(v['url'])}" target="_blank" rel="noopener">ver en Instagram</a>{f' · <span title="Views de este video entre las views promedio de la cuenta">×{coma(v["veces"], 1)} su media</span>' if v.get('veces') else ''}</p>
    <p class="acciones">
      <button type="button" class="btn" data-copiar="link">Copiar link</button>
      <button type="button" class="btn" data-copiar="guion">Copiar guion</button>
    </p>

    <dl class="stats">
      <div><dt>Views</dt><dd class="big">{miles(v['views'])}</dd></div>
      <div><dt>Likes</dt>{celda_likes}</div>
      <div><dt>Coment.</dt><dd>{miles(v['coms'])}</dd></div>
    </dl>

    {bloque_er}
    {linea_prod}
    {f'<p class="adapt"><b>Cómo adaptarlo</b> {e(v["adaptacion"])}</p>' if v["adaptacion"] else ''}

    <details class="disc"><summary>Resumen</summary><div class="disc-in"><p>{e(v['resumen'])}</p>{nota}</div></details>
    {bloque_guion(clave, v['guion'], f"{nombre} · {v['titulo']}")}
  </div>
</article>"""


def fecha_iso_larga(f):
    return fecha_larga(f.replace("-", "")) if f else "—"


def tarjeta_anuncio(a, nombre=""):
    """Ficha de un anuncio de Meta: sin views ni likes publicos; lo que se ve es cuanto
    tiempo lo ha mantenido la marca y en cuantas versiones."""
    media = f"media/{a['carpeta']}/anuncios/{a['id']}"
    dur = f"{a['dur']//60}:{a['dur']%60:02d}" if a["dur"] else ""
    nota = (f'<p class="nota">{e(a["nota"])}</p>') if a["nota"] else ""
    estado = "Sigue activo" if a["activo"] else f"Hasta {fecha_iso_larga(a['fin'])}"
    cifras = {"views": f"{a['dias']} días", "likes": str(a["versiones"]),
              "coms": "Sí" if a["activo"] else "No", "er": "—", "veces": "—",
              "prod": a["produccion"] or "—", "prodwhy": a["produccion_por_que"],
              "adapt": a["adaptacion"]}
    rotulos = {"views": "Activo", "likes": "Versiones", "coms": "Sigue activo",
               "ig": "Ver en la Biblioteca de anuncios"}
    data = " ".join(f'data-t-{k}="{e(x)}"' for k, x in cifras.items())
    data += " " + " ".join(f'data-l-{k}="{e(x)}"' for k, x in rotulos.items())
    data += f' data-nivel="{clase_nivel(a["produccion"])}"'
    linea_prod = (f'<p class="prod-l" title="{e(a["produccion_por_que"])}">Producción '
                  f'<b class="nivel {clase_nivel(a["produccion"])}">{e(a["produccion"])}</b></p>'
                  if a["produccion"] else "")
    etiquetas = '<span class="tag anuncio">Anuncio en Meta</span>'
    if a["idioma"]:
        etiquetas += f'<span class="tag idioma">Traducido del {e(a["idioma"])}</span>'
    clave = f"{a['carpeta']}__anuncio_{a['id']}"
    return f"""
<article class="card card-anuncio" data-views="{a['dias']}" data-er="0"
         data-fecha="{e(a['inicio'].replace('-', ''))}" data-likes="{a['versiones']}"
         data-coms="0" data-dur="{a['dur'] or 0}"
         data-media="{e(media)}" data-ig="{e(a['url'])}" data-ref="{e(nombre)}" {data}>
  <div class="screen">
    <button type="button" class="abrir" aria-label="Ver el anuncio «{e(a['titulo'])}» con el guion">
      <img class="clip" src="{media}.jpg" alt="" loading="lazy" decoding="async">
      <span class="play" aria-hidden="true"></span>
    </button>
    {f'<span class="dur">{dur}</span>' if dur else ''}
  </div>
  <div class="body">
    <p class="tags">{etiquetas}</p>
    <p class="formato">{e(a['formato'])}</p>
    <h3>{e(a['titulo'])}</h3>
    <p class="meta">Desde el <time>{fecha_iso_larga(a['inicio'])}</time> · <a href="{e(a['url'])}" target="_blank" rel="noopener">ver en la Biblioteca</a></p>
    <p class="acciones">
      <button type="button" class="btn" data-copiar="link">Copiar link</button>
      <button type="button" class="btn" data-copiar="guion">Copiar guion</button>
    </p>
    <dl class="stats">
      <div title="Días entre el primer y el último día que estuvo activo"><dt>Activo</dt><dd class="big">{a['dias']} días</dd></div>
      <div title="Anuncios con este mismo video"><dt>Versiones</dt><dd>{a['versiones']}</dd></div>
      <div><dt>Estado</dt><dd>{e(estado)}</dd></div>
    </dl>
    {linea_prod}
    {f'<p class="adapt"><b>Cómo adaptarlo</b> {e(a["adaptacion"])}</p>' if a["adaptacion"] else ''}
    <details class="disc"><summary>Texto del anuncio</summary><div class="disc-in"><p>{e(a['texto'])}</p></div></details>
    <details class="disc"><summary>Resumen</summary><div class="disc-in"><p>{e(a['resumen'])}</p>{nota}</div></details>
    {bloque_guion(clave, a['guion'], f"{nombre} · {a['titulo']}")}
  </div>
</article>"""


def bloque_anuncios(nombre, anuncios, dias_min):
    if not anuncios:
        return ""
    cards = "".join(tarjeta_anuncio(a, nombre) for a in anuncios)
    return f"""
  <div class="ads-head">
    <h3>Anuncios en Meta</h3>
    <p>Los que más tiempo ha mantenido activos (desde {dias_min} días), aparte de sus reels.
    No tienen views públicas: que la marca los mantenga semanas y en varias versiones es la señal de que le funcionan.</p>
  </div>
  <div class="grid anuncios">{cards}</div>"""


def seccion_solo_anuncios(m, dias_min):
    web = (f'<a class="web" href="{e(m["web"])}" target="_blank" rel="noopener">'
           f'{e(m["web"].replace("https://", "").replace("http://", "").rstrip("/"))}</a>') if m["web"] else ""
    handle = (f'<p class="handle"><a href="https://www.instagram.com/{e(m["cuenta"])}/" target="_blank" '
              f'rel="noopener">@{e(m["cuenta"])}</a></p>') if m["cuenta"] else ""
    resumen = f'<p class="ref-res">{e(m["resumen"])}</p>' if m["resumen"] else ""
    return f"""
<section class="ref solo-anuncios" id="{e(m['carpeta'].lower())}">
  <header class="ref-head">
    <div class="ref-id">
      <p class="ref-kicker">Solo anuncios · no es referente del estudio</p>
      <h2>{e(m['nombre'])}</h2>
      {handle}{resumen}{web}
    </div>
  </header>{bloque_anuncios(m['nombre'], m['anuncios'], dias_min)}
</section>"""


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


def stat(etiqueta, valor, ayuda=""):
    t = f' title="{e(ayuda)}"' if ayuda else ""
    return f'<div{t}><dt>{e(etiqueta)}</dt><dd>{valor}</dd></div>'


def seccion(r, er_max, dias_min=14):
    ers = [x["er"] for x in r["videos"] if x["er"] is not None]
    er_med = sum(ers) / len(ers) if ers else 0
    web = (f'<a class="web" href="{e(r["web"])}" target="_blank" rel="noopener">'
           f'{e(r["web"].replace("https://", "").replace("http://", "").rstrip("/"))}</a>') if r["web"] else ""
    cards = "".join(tarjeta(v, er_max, r["nombre"]) for v in r["videos"])
    cid = e(r["carpeta"])
    mt, rt = r.get("metricas") or {}, r.get("ritmo")

    # cifras de la cuenta: las mismas que alimentan los gráficos de conclusiones
    extra = ""
    if mt.get("views_mediana"):
        extra += stat("Views mediana", miles(mt["views_mediana"]),
                      f"Mediana de sus últimos {mt.get('reels_considerados') or ''} reels sin pagados")
    seg = r["seguidores"] or 0
    mejor = max(((v["views"] or 0) for v in r["videos"]), default=0)
    if seg and mejor:
        extra += stat("Mejor video / seguid.", f"{coma(mejor / seg * 100, 0)} %",
                      f"Su video más visto ({miles(mejor)} views) como % de sus seguidores")
    if rt:
        extra += stat("Reels / semana", coma(rt["por_semana"], 1),
                      f"Ritmo de publicación en sus últimos {rt['reels']} reels")
        extra += stat("Aciertos", f"{coma(rt['pct'], 0)} %",
                      f"{rt['aciertos']} de {rt['validos']} reels (sin pagados) doblan su media de "
                      f"{miles(int(rt['media']))} views")
        extra += stat("Top 10 % se lleva", f"{coma(rt['top10'], 0)} %",
                      "Parte de todas sus views que se llevan su 10 % de reels más vistos")
    if mt.get("pagados_excluidos"):
        n = len(mt["pagados_excluidos"])
        extra += stat("Pagados fuera", str(n),
                      f"{n} de sus últimos reels no cuentan en las medias: ER por debajo del umbral "
                      f"o colaboración pagada")

    origen = " · ".join(x for x in (r.get("pais"), r.get("idioma")) if x)
    desc = r["desc"] if r["desc"] and r["desc"] != r["nombre"] else ""
    linea = " · ".join(e(x) for x in (desc, origen) if x)
    resumen = f'<p class="ref-res">{e(r["resumen"])}</p>' if r.get("resumen") else ""
    return f"""
<section class="ref" id="{e(r['carpeta'].lower())}">
  <header class="ref-head" data-doc="cuentas/{cid}" data-titulo="{e(r['nombre'])} · observaciones de la cuenta">
    <div class="ref-id">
      <h2>{e(r['nombre'])}</h2>
      <p class="handle"><a href="https://www.instagram.com/{e(r['cuenta'])}/" target="_blank" rel="noopener">@{e(r['cuenta'])}</a>{f' <span class="desc">{linea}</span>' if linea else ''}</p>
      {resumen}
      {web}
    </div>
    <dl class="ref-stats">
      {stat("Seguidores", miles(r['seguidores']))}
      {cuenta_media(r, cid)}
      {extra}
      {stat(f"ER de sus {len(r['videos'])} videos", f"{coma(er_med)} %", "ER medio de los videos elegidos para el estudio")}
    </dl>
    {bloque_nota(f"cuentas/{r['carpeta']}", f"{r['nombre']} · observaciones de la cuenta",
                 "Posicionamiento, tono, frecuencia, qué les funciona…",
                 rotulo="Observaciones de la cuenta", clase="obs")}
  </header>
  <div class="grid">{cards}</div>{bloque_anuncios(r['nombre'], r.get('anuncios'), dias_min)}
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
[hidden]{display:none !important}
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
.ref-id{min-width:0;flex:1 1 360px;max-width:64ch}
.ref-head h2{font-size:clamp(1.5rem,3.4vw,2rem);font-weight:700}
.handle{margin:3px 0 0;font-family:var(--mono);font-size:.9rem}
.handle a{text-decoration:none}
.desc{font-family:var(--body);color:var(--ink-3);font-size:.84rem;margin-left:6px}
.ref-res{margin:10px 0 0;color:var(--ink-2);font-size:.93rem;text-wrap:pretty}
.web{display:inline-block;margin-top:10px;font-family:var(--mono);font-size:.84rem;
     background:var(--accent-soft);padding:4px 10px;border-radius:5px;text-decoration:none}
.ref-stats{display:grid;gap:14px 22px;margin:0;flex:1 1 440px;max-width:680px;min-width:0;
           grid-template-columns:repeat(auto-fill,minmax(min(128px,40%),1fr))}
.ref-stats div{min-width:0;border-top:1px solid var(--line);padding-top:6px}
.ref-stats div[title]{cursor:help}
.ref-stats dt{font-size:.66rem;text-transform:uppercase;letter-spacing:.08em;color:var(--ink-3);
              white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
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
.abrir{all:unset;display:block;width:100%;height:100%;cursor:pointer;position:relative}
.abrir:focus-visible{outline:3px solid var(--accent);outline-offset:-3px}
.clip{width:100%;height:100%;object-fit:cover;display:block}
.play{position:absolute;left:50%;top:50%;width:58px;height:58px;margin:-29px 0 0 -29px;
      border-radius:50%;background:rgba(0,0,0,.55);transition:transform .15s,background .15s}
.play::after{content:"";position:absolute;left:23px;top:18px;border-style:solid;
             border-width:11px 0 11px 18px;border-color:transparent transparent transparent #fff}
.abrir:hover .play{background:rgba(0,0,0,.75);transform:scale(1.06)}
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
.anuncio{background:var(--sunk);color:var(--ink-2);font-weight:600}
.ads-head{padding:6px 0 14px;border-top:1px dashed var(--line);max-width:72ch}
.ads-head h3{font-size:1.1rem;font-weight:700;margin:16px 0 4px}
.ads-head p{margin:0;font-size:.85rem;color:var(--ink-2)}
.ref-kicker{margin:0 0 4px;font-size:.7rem;text-transform:uppercase;letter-spacing:.09em;color:var(--ink-3)}
.nav-ads{opacity:.75}
.card h3{font-size:1.02rem;font-weight:600;line-height:1.3}
.meta{margin:0;font-size:.8rem;color:var(--ink-2)}
.meta a{text-decoration:none}
.acciones{margin:0;display:flex;flex-wrap:wrap;gap:6px}
.btn{font-family:var(--body);font-size:.76rem;color:var(--ink-2);background:var(--surface);
     border:1px solid var(--line);border-radius:999px;padding:3px 10px;cursor:pointer;
     text-decoration:none;line-height:1.5}
.btn:hover:not(:disabled){color:var(--accent);border-color:var(--accent)}
.btn:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.btn:disabled{opacity:.5;cursor:not-allowed}
.btn.ok{color:var(--ok);border-color:var(--ok)}
.g-pie{margin:6px 0 0 !important;display:flex;justify-content:flex-end}
.g-pie:not(:has(.btn:not([hidden]))){display:none}

/* visor: video grande + guion editable al lado */
body:has(.visor[open]){overflow:hidden}
.visor{border:0;padding:0;margin:auto;background:var(--surface);color:var(--ink);
       width:min(1500px,calc(100vw - 32px));height:min(920px,calc(100dvh - 32px));
       border-radius:12px;overflow:hidden}
.visor[open]{display:grid;grid-template-columns:auto minmax(0,1fr)}
.visor::backdrop{background:rgba(8,9,8,.78)}
.vs-video{background:#000;height:100%;aspect-ratio:9/16;max-width:55vw}
.vs-video video{width:100%;height:100%;display:block;object-fit:contain;background:#000}
.vs-lado{display:flex;flex-direction:column;min-width:0;min-height:0;padding:20px 24px 0}
.vs-head{display:grid;gap:10px 16px;align-items:end;
         grid-template-columns:minmax(0,1fr) auto auto;grid-template-areas:"id acc x"}
.vs-id{min-width:0;grid-area:id}
.vs-head .vs-acc{grid-area:acc;margin:0;flex-wrap:nowrap}
.vs-cerrar{grid-area:x;align-self:start}
@media (max-width:1100px){
  .vs-head{grid-template-columns:minmax(0,1fr) auto;grid-template-areas:"id x" "acc acc"}
  .vs-head .vs-acc{flex-wrap:wrap}
}
.vs-fila{display:flex;flex-wrap:wrap;align-items:center;gap:8px 20px;margin:12px 0 0;
         padding:8px 0 0;border-top:1px solid var(--line)}
.vs-stats{display:flex;flex-wrap:wrap;gap:4px 22px;margin:0}
.vs-stats div{min-width:0}
.vs-stats dt{font-size:.6rem;text-transform:uppercase;letter-spacing:.08em;color:var(--ink-3)}
.vs-stats dd{margin:0;font-family:var(--mono);font-size:1.02rem;line-height:1.3;
             font-variant-numeric:tabular-nums}
.vs-stats dd.apagado{color:var(--ink-3)}
.vs-stats div[title]{cursor:help}
.vs-nav{margin-left:auto;display:flex;align-items:center;gap:6px}
.vs-pos{font-family:var(--mono);font-size:.74rem;color:var(--ink-3);min-width:5ch;text-align:center}
.vs-ref{margin:0;font-size:.72rem;text-transform:uppercase;letter-spacing:.09em;color:var(--ink-3)}
.vs-head h2{font-size:clamp(1.15rem,2.2vw,1.55rem);font-weight:700;margin-top:3px}
.vs-cerrar{flex:none;width:36px;height:36px;border-radius:50%;border:1px solid var(--line);
           background:var(--sunk);color:var(--ink);font-size:1.4rem;line-height:1;cursor:pointer}
.vs-cerrar:hover{border-color:var(--accent);color:var(--accent)}
.vs-cerrar:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.vs-lbl{margin:12px 0 0;font-size:.8rem;font-weight:600;color:var(--accent)}
.vs-lbl span{font-weight:400;color:var(--ink-3)}
.vs-panel{flex:1;min-height:0;display:flex;flex-direction:column;padding:8px 0 20px}
.vs-panel .disc-in{padding:0;flex:1;min-height:0;display:flex;flex-direction:column}
.vs-panel .campo.guion{flex:1;min-height:12em;max-height:none;font-size:1.1rem;line-height:1.75;
                 resize:none;padding:14px 16px}
.vs-panel .g-pie{flex:none}
@media (max-width:760px){
  .visor{width:100vw;height:100dvh;max-width:none;max-height:none;border-radius:0}
  .visor[open]{grid-template-columns:1fr;grid-template-rows:auto minmax(0,1fr)}
  .vs-video{height:auto;max-height:52dvh;width:100%;max-width:none;aspect-ratio:auto}
  .vs-video video{max-height:52dvh}
  .vs-lado{padding:14px 16px 0}
}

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

/* producción: etiqueta de nivel (de menos a más esfuerzo) */
.nivel{display:inline-block;font-family:var(--body);font-size:.72rem;font-weight:600;
       line-height:1.4;padding:0 7px;border-radius:999px;border:1px solid var(--line);
       color:var(--ink-2);background:var(--sunk)}
.nivel.n0{background:transparent}
.nivel.n1{background:var(--sunk);color:var(--ink)}
.nivel.n2{background:var(--accent-soft);border-color:transparent;color:var(--accent)}
.nivel.n3{background:color-mix(in srgb,var(--accent) 62%,var(--surface));border-color:transparent;color:var(--surface)}
.nivel.n4{background:var(--accent);border-color:transparent;color:var(--surface)}
.prod-l{margin:0;font-size:.74rem;color:var(--ink-3);cursor:help;align-self:flex-start}
.prod-l b{font-family:var(--mono);color:var(--ink);font-weight:500}
.prod-l b.nivel{font-family:var(--body);font-weight:600}
.prod-l b.nivel.n1{color:var(--ink)}
.prod-l b.nivel.n2{color:var(--accent)}
.prod-l b.nivel.n3,.prod-l b.nivel.n4{color:var(--surface)}
#vs-prod-c[title]:not([title=""]){cursor:help}
.vs-stats dd .nivel{font-size:.8rem;vertical-align:middle}

.tabla-wrap{overflow-x:auto;margin:0 -4px}
.tabla{width:100%;border-collapse:collapse;font-size:.82rem}
.tabla th,.tabla td{padding:6px 4px;text-align:left;border-bottom:1px solid var(--line);
                    white-space:nowrap}
.tabla thead th{font-size:.64rem;text-transform:uppercase;letter-spacing:.07em;
                color:var(--ink-3);font-weight:500}
.tabla tbody th{font-weight:500;color:var(--ink-2)}
.tabla .num{text-align:right;font-family:var(--mono);font-variant-numeric:tabular-nums}
.tabla small{color:var(--ink-3);font-family:var(--mono)}
.tabla tbody tr:last-child th,.tabla tbody tr:last-child td{border-bottom:0}

.disc{border-top:1px solid var(--line);padding-top:8px}
.disc summary{cursor:pointer;font-size:.8rem;font-weight:600;color:var(--accent);
              list-style:none;display:flex;align-items:center;gap:6px}
.disc summary::-webkit-details-marker{display:none}
.disc summary::before{content:"+";font-family:var(--mono);font-size:.95rem;width:10px}
.disc[open] summary::before{content:"−"}
.disc summary:focus-visible{outline:2px solid var(--accent);outline-offset:3px;border-radius:3px}
.disc-in{padding:9px 0 3px;font-size:.88rem;color:var(--ink-2)}
.disc-in p{margin:0}
.campo.guion{padding:11px 12px;line-height:1.65;max-height:30em}
.adapt{margin:0;padding:8px 10px;font-size:.82rem;line-height:1.45;color:var(--ink-2);
       background:var(--sunk);border-left:3px solid var(--accent);border-radius:0 4px 4px 0}
.adapt b{display:block;font-size:.66rem;text-transform:uppercase;letter-spacing:.09em;
         color:var(--accent);margin-bottom:2px}
.vs-adapt{margin:12px 0 0}
.vs-adapt[hidden]{display:none}
.nota{margin-top:8px !important;font-size:.8rem;color:var(--ink-3);font-style:italic}
.edit summary{color:var(--ink-2)}
.edit summary:hover{color:var(--accent)}

.conclu-head .edit,.chart .edit,.hallazgos .edit{margin-top:12px}
.cuenta-notas{font-family:var(--mono);font-size:.74rem;color:var(--accent)}
.panel-notas{border-bottom:1px solid var(--line);padding-block:14px}
.panel-notas>summary{cursor:pointer;list-style:none;display:flex;align-items:baseline;gap:8px}
.panel-notas>summary::-webkit-details-marker{display:none}
.panel-notas>summary::before{content:"+";font-family:var(--mono);color:var(--accent);width:10px}
.panel-notas[open]>summary::before{content:"−"}
.panel-notas>summary:focus-visible{outline:2px solid var(--accent);outline-offset:3px;border-radius:3px}
.pn-tit{font-family:var(--display);font-weight:600;font-size:1.05rem}
.pn-n{font-family:var(--mono);font-size:.8rem;color:var(--ink-3)}
.pn-sub{margin:6px 0 14px;font-size:.84rem;color:var(--ink-2)}
.pn-lista{list-style:none;margin:0;padding:0;display:grid;gap:12px;
          grid-template-columns:repeat(auto-fill,minmax(300px,1fr))}
.pn-lista li{background:var(--surface);border:1px solid var(--line);border-radius:10px;
             padding:12px 14px;min-width:0;display:flex;flex-direction:column;gap:6px}
.pn-ctx{margin:0;font-size:.78rem;font-weight:600}
.pn-ctx a{text-decoration:none}
.pn-txt{margin:0;font-size:.88rem;color:var(--ink);white-space:pre-wrap;overflow-wrap:anywhere}
.pn-meta{margin:0;font-size:.72rem;color:var(--ink-3);font-family:var(--mono)}
.pn-vacio{margin:0;font-size:.84rem;color:var(--ink-3)}
.pn-h{font-family:var(--display);font-weight:600;font-size:.95rem;margin:18px 0 0}
.pn-gen{background:var(--surface);border:1px solid var(--line);border-radius:10px;
        padding:2px 14px 14px;margin-top:12px}
.pn-gen .pn-h{margin-top:12px}
.pn-gen .pn-sub{margin-bottom:10px}

/* hilos de notas: las anteriores, una debajo de otra, y el campo para añadir otra */
.n-hilo{font-family:var(--mono);font-size:.74rem;font-weight:500;color:var(--accent)}
.hilo-lista{list-style:none;margin:0 0 10px;padding:0;display:grid;gap:8px}
.hilo-lista:empty{display:none}
.hilo-lista li{background:var(--sunk);border-radius:8px;padding:8px 10px;
               display:flex;flex-direction:column;gap:4px;min-width:0}
.hilo-pie{display:flex;align-items:center;gap:10px;margin:6px 0 0 !important}
.hilo-ayuda{font-size:.7rem;color:var(--ink-3);font-family:var(--mono)}
.campo.nueva{display:block}
.pn-meta{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 10px}
.nb-borrar{font:inherit;background:none;border:0;padding:0;color:var(--ink-3);
           cursor:pointer;text-decoration:underline;text-underline-offset:2px}
.nb-borrar:hover,.nb-borrar.seguro{color:var(--accent)}
.nb-borrar:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:2px}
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

// --- copiar al portapapeles --------------------------------------------
// el textarea del guion se muda al visor mientras está abierto: se guarda la referencia
document.querySelectorAll('.card').forEach(function(card){
  card._guion = card.querySelector('textarea.guion');
});
function guionDe(card){
  return card._guion ? card._guion.value.trim() : '';
}

// editado = distinto del original que viene en la página (su defaultValue)
function editado(c){ return c.value.trim() !== c.defaultValue.trim() }
function tieneMarca(c){ return c.dataset.campo === 'guion' && editado(c) }
function refrescaGuion(c){
  var cont = c.parentNode;
  var b = cont.querySelector('.g-restaurar');
  if (b) b.hidden = c.readOnly || !editado(c);
  var el = c._doc, marca = el && el.querySelector('.dot');
  if (marca) marca.hidden = !editado(c);
}
// .campo[data-campo] = campos de un documento; los textareas de nota nueva no lo llevan
document.querySelectorAll('[data-doc] .campo[data-campo]').forEach(function(c){
  c._doc = c.closest('[data-doc]');
});

document.addEventListener('click', function(ev){
  var b = ev.target.closest('.g-restaurar'); if (!b) return;
  var c = b.parentNode.parentNode.querySelector('textarea.guion');
  if (!c || c.readOnly) return;
  c.value = c.defaultValue;
  c.dispatchEvent(new Event('input', {bubbles: true}));   // se guarda como si lo escribieras
  c.focus();
});

async function copiar(texto){
  try { await navigator.clipboard.writeText(texto); return true } catch (_) {}
  try {                                         // por si el iframe no deja usar la API
    var t = document.createElement('textarea');
    t.value = texto; t.setAttribute('readonly', '');
    t.style.position = 'fixed'; t.style.opacity = '0';
    document.body.appendChild(t); t.select();
    var ok = document.execCommand('copy');
    t.remove(); return ok;
  } catch (_) { return false }
}

function avisa(btn, ok){
  if (!btn.dataset.txt) btn.dataset.txt = btn.textContent;
  btn.textContent = ok ? 'Copiado' : 'No se pudo copiar';
  btn.classList.toggle('ok', ok);
  clearTimeout(btn._t);
  btn._t = setTimeout(function(){ btn.textContent = btn.dataset.txt; btn.classList.remove('ok') }, 1600);
}

var visor = document.getElementById('visor');
var tarjetaAbierta = null;

document.addEventListener('click', async function(ev){
  var b = ev.target.closest('[data-copiar]'); if (!b) return;
  var card = b.closest('.card') || tarjetaAbierta; if (!card) return;
  var texto = b.dataset.copiar === 'link' ? card.dataset.ig : guionDe(card);
  avisa(b, !!texto && await copiar(texto));
});

// --- visor: video grande con el guion editable al lado --------------------
var clip = document.getElementById('vs-clip');
var panelGuion = document.getElementById('vs-p-guion');
var guionPrestado = null, guionOrigen = null;

// orden de navegación = el de la página (respeta «Ordenar» y pasa de una cuenta a otra)
function tarjetas(){ return Array.prototype.slice.call(document.querySelectorAll('.grid .card')) }

function devolverGuion(){
  if (guionPrestado && guionOrigen){
    var c = guionPrestado.querySelector('.campo');
    if (c && document.activeElement === c) c.blur();   // guarda lo pendiente
    guionOrigen.appendChild(guionPrestado);
    if (c) refrescaGuion(c);
  }
  guionPrestado = guionOrigen = null;
}

function pintaNav(card){
  var todas = tarjetas(), i = todas.indexOf(card);
  var ant = document.getElementById('vs-ant'), sig = document.getElementById('vs-sig');
  ant.disabled = i <= 0;
  sig.disabled = i < 0 || i >= todas.length - 1;
  ant.title = ant.disabled ? '' : todas[i - 1].dataset.ref + ' · ' + todas[i - 1].querySelector('h3').textContent;
  sig.title = sig.disabled ? '' : todas[i + 1].dataset.ref + ' · ' + todas[i + 1].querySelector('h3').textContent;
  document.getElementById('vs-pos').textContent = (i + 1) + '/' + todas.length;
}

function mover(paso){
  if (!tarjetaAbierta) return;
  var todas = tarjetas(), otra = todas[todas.indexOf(tarjetaAbierta) + paso];
  if (otra) abrirVisor(otra);
}

function abrirVisor(card){
  devolverGuion();                     // si ya había un video abierto
  tarjetaAbierta = card;
  pintaNav(card);
  document.getElementById('vs-ref').textContent = card.dataset.ref || '';
  document.getElementById('vs-tit').textContent = card.querySelector('h3').textContent;
  var ig = document.getElementById('vs-ig');
  ig.href = card.dataset.ig;
  if (!ig.dataset.def) ig.dataset.def = ig.textContent;
  ig.textContent = card.getAttribute('data-l-ig') || ig.dataset.def;
  document.getElementById('vs-prod-c').title = card.getAttribute('data-t-prodwhy') || '';
  ['views', 'likes', 'coms', 'er', 'veces', 'prod'].forEach(function(k){
    var dd = document.getElementById('vs-' + k);
    var dt = dd.previousElementSibling;
    if (dt && !dt.dataset.def) dt.dataset.def = dt.textContent;
    if (dt) dt.textContent = card.getAttribute('data-l-' + k) || dt.dataset.def;
    var txt = card.getAttribute('data-t-' + k) || '—';
    dd.textContent = '';
    if (k === 'prod' && card.dataset.nivel){
      var s = document.createElement('span');
      s.className = 'nivel ' + card.dataset.nivel; s.textContent = txt; dd.appendChild(s);
    } else dd.textContent = txt;
    dd.classList.toggle('apagado', txt === 'oculto' || txt === 'n/d' || txt === '—');
  });

  var adapt = document.getElementById('vs-adapt'), txtAdapt = card.getAttribute('data-t-adapt') || '';
  adapt.textContent = '';
  if (txtAdapt){
    var b = document.createElement('b'); b.textContent = 'Cómo adaptarlo';
    adapt.appendChild(b); adapt.appendChild(document.createTextNode(txtAdapt));
  }
  adapt.hidden = !txtAdapt;

  // el guion es el mismo campo de la tarjeta: se muda al visor y vuelve al cerrar
  var g = card.querySelector('.ed-guion .disc-in');
  if (g){ guionOrigen = g.parentNode; guionPrestado = g; panelGuion.appendChild(g) }

  clip.poster = card.dataset.media + '.jpg';
  clip.src = card.dataset.media + '.mp4';
  if (!visor.open) visor.showModal();
  if (card._guion) card._guion.scrollTop = 0;
  var p = clip.play(); if (p && p.catch) p.catch(function(){});
}

function alCerrar(){
  clip.pause(); clip.removeAttribute('src'); clip.load();
  devolverGuion();
  var volver = tarjetaAbierta && tarjetaAbierta.querySelector('.abrir');
  tarjetaAbierta = null;
  if (volver) volver.focus({preventScroll: true});
}

document.addEventListener('click', function(ev){
  var b = ev.target.closest('.abrir'); if (!b) return;
  abrirVisor(b.closest('.card'));
});
document.getElementById('vs-cerrar').addEventListener('click', function(){ visor.close() });
document.getElementById('vs-ant').addEventListener('click', function(){ mover(-1) });
document.getElementById('vs-sig').addEventListener('click', function(){ mover(1) });
visor.addEventListener('keydown', function(ev){
  if (ev.key !== 'ArrowLeft' && ev.key !== 'ArrowRight') return;
  if (ev.altKey || ev.ctrlKey || ev.metaKey || ev.shiftKey) return;
  if (ev.target.closest('textarea, input, select, video')) return;   // no robar el cursor ni el avance del video
  ev.preventDefault();
  mover(ev.key === 'ArrowRight' ? 1 : -1);
});
visor.addEventListener('close', alCerrar);
visor.addEventListener('click', function(ev){ if (ev.target === visor) visor.close() });  // clic fuera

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
  soloLectura.activo = true;
  document.querySelectorAll('.campo').forEach(function(c){ c.readOnly = true });
  document.querySelectorAll('.g-restaurar, .nb-borrar').forEach(function(b){ b.hidden = true });
  document.querySelectorAll('.hilo-nueva').forEach(function(b){ b.hidden = true });
  marcar('', motivo);
}

// --- almacenamiento ---------------------------------------------------
(async function(){
  marcar('', 'conectando…');
  var db, usuario;
  try { db = await claude.use('db'); usuario = await claude.use('user') } catch (_) {}
  if (!db){ soloLectura('sin guardado en esta vista'); return; }
  var miId = null;
  try { if (usuario) miId = await usuario.id() } catch (_) {}

  var puedeEscribir = true;
  try { if (usuario && (await usuario.can('data.write')) === false) puedeEscribir = false } catch (_) {}
  if (!puedeEscribir) soloLectura('solo lectura');

  var espera = setTimeout(function(){
    if (estado.textContent === 'conectando…') marcar('', 'no se alcanzan los datos');
  }, 10000);

  // nodos por ruta de documento
  var nodos = {}, orden = {}, campos = {};
  document.querySelectorAll('[data-doc]').forEach(function(el, i){
    nodos[el.dataset.doc] = el; orden[el.dataset.doc] = i;
    campos[el.dataset.doc] = Array.prototype.slice.call(el.querySelectorAll('.campo[data-campo]'));
  });

  // --- panel con todas las notas ---
  var docs = {};                       // coleccion -> {ruta: datos}
  var lista = document.getElementById('pn-lista');
  var vacio = document.getElementById('pn-vacio');
  var cuentaNav = document.getElementById('n-notas');
  var cuentaPanel = document.getElementById('pn-n');
  var panel = document.getElementById('notas');
  var pendiente, turno = 0;

  // --- hilos de notas ---------------------------------------------------
  // Cada nota es un documento de `comentarios` ({lugar, texto, autor, creado}). Las de
  // antes de los hilos eran un único texto `notas` en el documento del sitio
  // (cuentas/…, conclusiones/…): se enseñan como la primera nota de su hilo.
  var hilos = {}, ordenHilo = {};
  document.querySelectorAll('[data-hilo]').forEach(function(el, i){
    hilos[el.dataset.hilo] = el; ordenHilo[el.dataset.hilo] = i;
  });
  var comentarios = {};                // id -> datos

  function abrir(ruta){
    var el = hilos[ruta]; if (!el) return;
    if (el.matches('details')) el.open = true;
    el.scrollIntoView({block: 'center', behavior: 'smooth'});
    var c = el.querySelector('.campo.nueva');
    if (c) setTimeout(function(){ c.focus({preventScroll: true}) }, 400);
  }

  function fechaCorta(ms){
    try {
      return new Date(ms).toLocaleString('es', {day: 'numeric', month: 'short',
                                                hour: '2-digit', minute: '2-digit'});
    } catch (_) { return '' }
  }

  function todasLasNotas(){
    var out = [];
    Object.keys(docs).forEach(function(col){            // las de antes de los hilos
      Object.keys(docs[col]).forEach(function(ruta){
        var d = docs[col][ruta], txt = d && d.notas ? String(d.notas).trim() : '';
        if (txt && hilos[ruta]) out.push({id: null, ruta: ruta, txt: txt, autor: d.autor || null,
                                          creado: typeof d.editado === 'number' ? d.editado : 0});
      });
    });
    Object.keys(comentarios).forEach(function(id){
      var d = comentarios[id], txt = d && d.texto ? String(d.texto).trim() : '';
      if (txt && hilos[d.lugar]) out.push({id: id, ruta: d.lugar, txt: txt, autor: d.autor || null,
                                           creado: typeof d.creado === 'number' ? d.creado : 0});
    });
    return out;
  }

  function puedeBorrar(x){
    return puedeEscribir && !soloLectura.activo && (x.autor ? x.autor === miId : true);
  }

  async function borrar(x, boton){
    boton.disabled = true;
    marcar('guardando', 'borrando…');
    try {
      if (x.id) await db.doc('comentarios/' + x.id).delete();
      else await db.doc(x.ruta).update({notas: ''});
      marcar('guardado', 'borrada');
    } catch (_) { boton.disabled = false; marcar('error', 'no se pudo borrar') }
  }

  function itemNota(x, perfiles, conContexto){
    var li = document.createElement('li');
    if (conContexto){
      var ctx = document.createElement('p'); ctx.className = 'pn-ctx';
      var a = document.createElement('a'); a.href = '#';
      a.textContent = hilos[x.ruta].dataset.titulo || x.ruta;
      a.addEventListener('click', function(ev){ ev.preventDefault(); abrir(x.ruta) });
      ctx.appendChild(a); li.appendChild(ctx);
    }
    var p = document.createElement('p'); p.className = 'pn-txt'; p.textContent = x.txt;
    li.appendChild(p);
    var m = document.createElement('p'); m.className = 'pn-meta';
    var partes = [];
    if (x.autor){
      var pf = perfiles[x.autor];
      partes.push(pf && pf.isMe ? 'tú' : ((pf && pf.name) || 'alguien'));
    }
    if (x.creado) partes.push(fechaCorta(x.creado));
    var s = document.createElement('span'); s.textContent = partes.join(' · ');
    m.appendChild(s);
    if (!conContexto && puedeBorrar(x)){
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'nb-borrar'; b.textContent = 'Borrar';
      b.addEventListener('click', function(){         // dos clics: el primero pide confirmación
        if (!b.classList.contains('seguro')){
          b.classList.add('seguro'); b.textContent = '¿Seguro? Borrar';
          clearTimeout(b._t);
          b._t = setTimeout(function(){ b.classList.remove('seguro'); b.textContent = 'Borrar' }, 3000);
          return;
        }
        clearTimeout(b._t); borrar(x, b);
      });
      m.appendChild(b);
    }
    li.appendChild(m);
    return li;
  }

  async function pintaNotas(){
    var mio = ++turno;
    var notas = todasLasNotas();
    var ids = notas.map(function(x){ return x.autor }).filter(function(x, i, a){
      return x && a.indexOf(x) === i;
    });
    var perfiles = {};
    if (usuario && ids.length){ try { perfiles = await usuario.profiles(ids) } catch (_) {} }
    if (mio !== turno) return;          // llego otro snapshot mientras tanto

    // cada hilo, en orden de escritura
    var porHilo = {};
    notas.forEach(function(x){ (porHilo[x.ruta] = porHilo[x.ruta] || []).push(x) });
    Object.keys(hilos).forEach(function(ruta){
      var el = hilos[ruta], xs = (porHilo[ruta] || []).slice();
      xs.sort(function(a, b){ return a.creado - b.creado });
      var ol = el.querySelector('.hilo-lista');
      ol.replaceChildren.apply(ol, xs.map(function(x){ return itemNota(x, perfiles, false) }));
      var cuenta = el.querySelector('.n-hilo');
      if (cuenta) cuenta.textContent = xs.length ? '· ' + xs.length : '';
    });

    // el panel: todas menos las generales, que ya se ven en su hilo, lo más reciente primero
    var n = notas.length;
    cuentaNav.textContent = n ? String(n) : '';
    cuentaPanel.textContent = n ? '(' + n + ')' : '';
    var sueltas = notas.filter(function(x){ return x.ruta !== 'estudio/general' });
    sueltas.sort(function(a, b){ return (b.creado - a.creado) || (ordenHilo[a.ruta] - ordenHilo[b.ruta]) });
    vacio.hidden = sueltas.length > 0;
    lista.replaceChildren.apply(lista, sueltas.map(function(x){ return itemNota(x, perfiles, true) }));
  }
  function programaPanel(){ clearTimeout(pendiente); pendiente = setTimeout(pintaNotas, 150) }

  // añadir una nota al hilo
  function enviar(el){
    var c = el.querySelector('.campo.nueva'), b = el.querySelector('.hilo-add');
    var txt = c.value.trim();
    if (!txt || c.readOnly || b.disabled) return;
    b.disabled = true;
    marcar('guardando', 'guardando…');
    db.collection('comentarios').add({lugar: el.dataset.hilo, texto: txt,
                                      autor: miId, creado: Date.now()})
      .then(function(){
        if (c.value.trim() === txt) c.value = '';        // si siguió escribiendo, no se lo borro
        b.disabled = !c.value.trim();
        marcar('guardado', 'guardado');
      }, function(err){
        b.disabled = false;
        if (err && err.code === 'quota_exceeded') marcar('error', 'la base de datos está llena');
        else marcar('error', 'no se pudo guardar');
      });
  }
  Object.keys(hilos).forEach(function(ruta){
    var el = hilos[ruta], c = el.querySelector('.campo.nueva'), b = el.querySelector('.hilo-add');
    c.addEventListener('input', function(){ b.disabled = c.readOnly || !c.value.trim() });
    c.addEventListener('keydown', function(ev){
      if (ev.key === 'Enter' && (ev.ctrlKey || ev.metaKey)){ ev.preventDefault(); enviar(el) }
    });
    b.addEventListener('click', function(){ enviar(el) });
  });

  document.getElementById('ir-notas').addEventListener('click', function(){ panel.open = true });

  function pinta(ruta, datos){
    var el = nodos[ruta]; if (!el) return;
    campos[ruta].forEach(function(c){
      if (c === document.activeElement) return;          // no pisar lo que se escribe
      var v = datos ? datos[c.dataset.campo] : null;
      v = (v === null || v === undefined) ? '' : String(v);
      // un guion sin editar se guarda vacío: se ve el original de la página
      if (c.dataset.campo === 'guion' && !v.trim()) v = c.defaultValue;
      c.value = v;
      if (c.dataset.campo === 'guion') refrescaGuion(c);
    });
    var marca = el.querySelector('.dot');
    if (marca) marca.hidden = !campos[ruta].some(tieneMarca);
  }

  function escucha(coleccion){
    db.collection(coleccion).onSnapshot(function(snap){
      clearTimeout(espera);
      if (estado.textContent === 'conectando…') marcar('', '');
      docs[coleccion] = {};
      snap.docs.forEach(function(d){
        var datos = d.data();
        docs[coleccion][coleccion + '/' + d.id] = datos;
        pinta(coleccion + '/' + d.id, datos);
      });
      programaPanel();
    }, function(err){
      clearTimeout(espera);
      soloLectura(err.code === 'revoked' ? 'guardado no disponible' : 'error al leer');
    });
  }
  escucha('cuentas');
  escucha('guiones');
  escucha('conclusiones');              // solo por las notas de antes de los hilos

  db.collection('comentarios').onSnapshot(function(snap){
    clearTimeout(espera);
    if (estado.textContent === 'conectando…') marcar('', '');
    comentarios = {};
    snap.docs.forEach(function(d){ comentarios[d.id] = d.data() });
    programaPanel();
  }, function(err){
    clearTimeout(espera);
    soloLectura(err.code === 'revoked' ? 'guardado no disponible' : 'error al leer');
  });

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
    campos[el.dataset.doc].forEach(function(c){
      var v = c.value.trim();
      if (c.dataset.campo === 'views_promedio'){
        var num = parseInt(v.replace(/[^0-9]/g, ''), 10);
        cuerpo.views_promedio = isNaN(num) ? null : num;
      } else if (c.dataset.campo === 'guion'){
        cuerpo.guion = editado(c) ? c.value : '';   // vacío = el original de la página
      } else { cuerpo[c.dataset.campo] = v; }
    });
    // set() reemplaza el documento entero: conserva la nota de antes de los hilos
    var previo = (docs[el.dataset.doc.split('/')[0]] || {})[el.dataset.doc];
    if (previo && previo.notas) cuerpo.notas = previo.notas;
    cuerpo.autor = miId;                 // quien lo edito por ultima vez (id, nunca el nombre)
    cuerpo.editado = Date.now();
    return cuerpo;
  }

  var temporizadores = {};
  document.querySelectorAll('[data-doc] .campo[data-campo]').forEach(function(c){
    var el = c.closest('[data-doc]'), ruta = el.dataset.doc;
    c.addEventListener('input', function(){
      if (c.readOnly) return;
      if (c.dataset.campo === 'guion') refrescaGuion(c);
      clearTimeout(temporizadores[ruta]);
      temporizadores[ruta] = setTimeout(function(){
        temporizadores[ruta] = null; guarda(ruta, cuerpoDe(el));
      }, 800);
    });
    c.addEventListener('blur', function(){
      if (c.readOnly || !temporizadores[ruta]) return;   // solo si hay cambios sin guardar
      clearTimeout(temporizadores[ruta]); temporizadores[ruta] = null;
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
    solo_ads = solo_anuncios(refs)
    dias_min = cfg["anuncio_dias_min"]
    n_ads = sum(len(r.get("anuncios") or []) for r in refs) + sum(len(m["anuncios"]) for m in solo_ads)
    todos = [v for r in refs for v in r["videos"]]
    er_max = max([v["er"] for v in todos if v["er"] is not None] or [1])
    ers = [v["er"] for v in todos if v["er"] is not None]

    # El resumen grafico solo se monta cuando el estudio esta completo.
    esperados = cfg["referentes_esperados"]
    completo = len(refs) >= esperados
    bloque_conclu = conclusiones(refs) if completo else ""

    nav = ('<a href="#notas" id="ir-notas">Notas <span id="n-notas" class="cuenta-notas"></span></a>'
           + ('<a href="#conclusiones">Conclusiones</a>' if completo else "")
           + "".join(f'<a href="#{e(r["carpeta"].lower())}">{e(r["nombre"])}</a>' for r in refs)
           + "".join(f'<a class="nav-ads" href="#{e(m["carpeta"].lower())}">{e(m["nombre"])} · anuncios</a>'
                     for m in solo_ads))
    cuerpo = "".join(seccion(r, er_max, dias_min) for r in refs) \
        + "".join(seccion_solo_anuncios(m, dias_min) for m in solo_ads)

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
    {f'<div><dt>Anuncios</dt><dd>{n_ads}</dd></div>' if n_ads else ''}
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

<main class="wrap">
<details class="panel-notas" id="notas">
  <summary><span class="pn-tit">Notas del estudio</span> <span class="pn-n" id="pn-n"></span></summary>
  <div class="pn-gen hilo" data-hilo="estudio/general" data-titulo="Notas generales del estudio">
    <h3 class="pn-h">Notas generales</h3>
    <p class="pn-sub">Lo que sacas del estudio en conjunto, sin atarlo a una cuenta ni a un gráfico.</p>{cuerpo_hilo("Qué me llevo de este estudio…")}
  </div>
  <h3 class="pn-h">Notas en la página</h3>
  <p class="pn-sub">Lo anotado en cuentas, gráficos y hallazgos, lo más reciente primero. Haz clic en una para ir a ella.</p>
  <ol class="pn-lista" id="pn-lista"></ol>
  <p class="pn-vacio" id="pn-vacio">Todavía no hay notas.</p>
</details>
{bloque_conclu}{cuerpo}</main>

<dialog class="visor" id="visor" aria-labelledby="vs-tit">
  <div class="vs-video"><video id="vs-clip" playsinline controls preload="auto"></video></div>
  <div class="vs-lado">
    <header class="vs-head">
      <div class="vs-id">
        <p class="vs-ref" id="vs-ref"></p>
        <h2 id="vs-tit"></h2>
      </div>
      <p class="acciones vs-acc">
        <a class="btn" id="vs-ig" href="#" target="_blank" rel="noopener">Ver en Instagram</a>
        <button type="button" class="btn" data-copiar="link">Copiar link</button>
        <button type="button" class="btn" data-copiar="guion">Copiar guion</button>
      </p>
      <button type="button" class="vs-cerrar" id="vs-cerrar" aria-label="Cerrar">×</button>
    </header>
    <div class="vs-fila">
      <dl class="vs-stats">
        <div><dt>Views</dt><dd id="vs-views"></dd></div>
        <div><dt>Likes</dt><dd id="vs-likes"></dd></div>
        <div><dt>Coment.</dt><dd id="vs-coms"></dd></div>
        <div><dt>ER</dt><dd id="vs-er"></dd></div>
        <div title="Views de este video entre las views promedio de la cuenta"><dt>Vs. su media</dt><dd id="vs-veces"></dd></div>
        <div id="vs-prod-c"><dt>Producción</dt><dd id="vs-prod"></dd></div>
      </dl>
      <nav class="vs-nav" aria-label="Cambiar de video">
        <button type="button" class="btn" id="vs-ant" aria-keyshortcuts="ArrowLeft">‹ Anterior</button>
        <span class="vs-pos" id="vs-pos" aria-live="polite"></span>
        <button type="button" class="btn" id="vs-sig" aria-keyshortcuts="ArrowRight">Siguiente ›</button>
      </nav>
    </div>
    <p class="adapt vs-adapt" id="vs-adapt" hidden></p>
    <p class="vs-lbl">Guion <span>· editable, se guarda solo</span></p>
    <div class="vs-panel" id="vs-p-guion"></div>
  </div>
</dialog>

<footer><div class="wrap">
  <p>Engagement rate = (likes + comentarios) ÷ views × 100. Las barras comparan cada video con el ER más alto del estudio ({coma(er_max)} %).</p>
  <p>Views obtenidas del play count público de cada reel. Las medias de cada cuenta salen de sus últimos reels sin contar los pagados (ER por debajo del {coma(cfg["er_pagado"], 1)} % o colaboración pagada); las notas las escribes tú y se guardan en la página. Guiones transcritos del audio y corregidos a mano; puedes editarlos en la página y «Volver al original» recupera la transcripción; los videos están recomprimidos y cada ficha enlaza al original.</p>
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
