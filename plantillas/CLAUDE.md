# Estudio de mercado en Instagram

Esta carpeta es un estudio. Las herramientas viven aparte, en el kit:

```
{{KIT}}
```

## Para qué sirve

El estudio es una cantera de ideas de video: tiene que dejarle al usuario videos que ya
han funcionado y que él puede **copiar o adaptar a su nicho y grabar por su cuenta**, para
no tener que inventarse cada pieza desde cero. Todas las reglas salen de ahí:

- **Los referentes se eligen por a quién le hablan**, no solo por lo que venden. Los
  mejores son los que le hablan al mismo cliente que el usuario: sus competidores y,
  sobre todo cuando hay pocos, los **proveedores de ese cliente** (quien le vende
  equipamiento, software, servicios, ferias o formación). Ya tienen resuelto cómo
  hablarle a ese comprador, y su publicidad suele estar muy trabajada.
- **Los videos se eligen por lo que rinden y por lo que se puede copiar.** Entre los más
  vistos de cada cuenta solo entran los **replicables**: los que el usuario puede volver
  a hacer él mismo, sin productora, hablándole a su cliente.

**Replicable es la regla principal.** Un video o un referente que no da nada replicable no
le sirve al usuario, por muchas views que tenga: se descarta y se busca otro.

Por cada video del estudio hay que acabar teniendo: foto del cuadro 0, views, engagement
rate, el guion en español, un resumen breve, **cómo adaptarlo al nicho del usuario** y la
web del referente.

Hay tres maneras de empezar:

- **El usuario cuenta qué busca** («quiero posicionarme como…», quizá con alguna cuenta de
  ejemplo). Empieza por la **Fase 0**: encuentras tú los referentes y eliges sus videos.
- **El usuario pasa links de videos.** Ya trae los referentes: ve directo a la **Fase 1**.
- **El usuario quiere rehacer un estudio que ya tiene** con otras reglas o con otro
  enfoque. Lee **Versión nueva de un estudio**.

Antes de nada, comprueba el entorno una vez. En Linux o WSL el kit usa su propio entorno
virtual: sustituye `python` por `{{KIT}}/.venv/bin/python` en todos los comandos. Si no
existe ese entorno, usa
`python3` en todos los comandos de este archivo.

```bash
python "{{KIT}}/scripts/comprobar_entorno.py"
```

## Qué modelo hace cada tarea

El trabajo de juicio que se repite cuenta por cuenta lo hace **Sonnet**, en subagentes
(`Agent` con `model: "sonnet"`), una cuenta por subagente y de una en una. Tú, la sesión
principal, te quedas con lo que es conversación o decisión del estudio.

**Va a Sonnet:**

- Revisar candidatos (paso 2, comprobar que es replicable, y paso 4): abrir las tiras de
  `candidatos/`, leerlas junto al caption y escribir `revision.json`.
- Escribir `fichas.json` (Fase 1, paso 4): `titulo`, `formato`, `resumen`, `guion_es`
  (traducción y formato) y `adaptacion`.
- Clasificar en `familias.json`, `ganchos.json`, `ctas.json` y `produccion.json`.

**Se queda en la sesión principal:** hablar con el usuario, el brief, buscar y proponer
referentes, descartar cuentas, lanzar los scripts y los bloques remotos, publicar, y
escribir las conclusiones y sus hallazgos (comprueba sus cifras tú).

**Cómo se le encarga.** El subagente parte de cero, así que el encargo lleva todo lo que
necesita: la ruta del estudio y de la cuenta, el `brief` de `referentes.json` (a quién le
vende el usuario, qué puede producir, `produccion_maxima`), el formato exacto del JSON y
los criterios de «replicable», de `nivel`, de `adaptacion` y de `guion_es` tal como están
escritos en este archivo. Pídele que escriba el JSON él mismo y que devuelva solo un
resumen: cuántos replicables y cuántos descartados, con el motivo de cada uno, y lo que
dejó dudoso. **Revisa lo que escribe antes de seguir**: lee su `revision.json` o sus
fichas por encima, y si una cuenta se queda por debajo de `min_videos_replicables`,
mira tú los descartados antes de darla por mala. Si Sonnet no está disponible, haz tú
ese trabajo con el modelo de la sesión.

## Versión nueva de un estudio

Un estudio terminado no se rehace encima: se crea uno nuevo que hereda del anterior, y el
anterior queda como estaba, con su web.

```bash
python "{{KIT}}/scripts/nuevo_estudio.py" "<carpeta nueva>" --desde "<estudio anterior>"
```

Se trae el brief, todas las cuentas con su `reels.json` (no hay que volver a pagar la
descarga) y las clasificaciones. Las cuentas elegidas vuelven a `propuesto`, con lo que
eran en `anterior`; las descartadas siguen descartadas con su motivo. En `estudio.json`
queda `estudio_anterior`, y con eso `nuevo_referente.py` copia de allí el video, la
transcripción y la ficha de cada video que vuelva a salir elegido.

Después:

1. **Paso 1 otra vez, solo con lo que cambia.** Apunta en `brief.cambios` qué pide de
   distinto la versión nueva y por qué. Pregunta lo que no quede claro.
2. **Repasa las cuentas heredadas con las reglas nuevas.** Ponles `tipo` (paso 2) y
   proponle al usuario cuáles se quedan, cuáles salen y por qué. Las que se quedan pasan
   a `elegido`; las demás, a `descartado` con su `motivo_descarte`. Revisa también los
   motivos de las descartadas: alguno puede no valer con el enfoque nuevo.
3. **Completa la búsqueda** (paso 2) hasta `referentes_esperados`.
4. **Pasos 3 y 4 con todas**, también las heredadas: sus videos se vuelven a elegir con
   las reglas nuevas. Si su `reels.json` tiene más de un mes, vuelve a bajarlo.

## Fase 0: encontrar los referentes

Todo lo que se decide aquí se guarda en `referentes.json`, en la raíz del estudio: el
brief del usuario y una entrada por cuenta. Así, si la sesión se corta, la siguiente
sabe por dónde iba.

### Cómo se baja una cuenta

Las cifras salen de Composio, igual que en la Fase 1. Abre sesión una vez con
`COMPOSIO_SEARCH_TOOLS` (toolkit scrapecreators) y, para cada cuenta:

1. Lee `{{KIT}}/scripts/remoto/reels_cuenta.py`, cambia `HANDLE` y `REELS` en las dos
   primeras líneas y pega el archivo entero en `COMPOSIO_REMOTE_WORKBENCH`. Pagina el feed
   con `SCRAPECREATORS_LIST_INSTAGRAM_USER_POSTS`, se queda solo con los reels, marca los
   fijados, pide el perfil y sube el resultado. Imprime una línea JSON con `url` y
   `suma_views`. Si sale `"fin": false` con `"faltan"` mayor que 0, se ha acabado el tiempo
   de la celda: pégalo otra vez igual y sigue donde lo dejó.
2. Bájalo a local con la `url` que ha impreso:

   ```bash
   python -I "{{KIT}}/scripts/importar_reels.py" --estudio "." NombreCarpeta <url>
   ```

   Comprueba que la suma de control coincide con la `suma_views` del workbench. Deja
   `NombreCarpeta/reels.json` y da de alta la cuenta en `referentes.json` con seguidores,
   bio y web.

Cada página son 12 posts y cuesta unos 0,001 $. Con `REELS = 12` son 2 o 3 páginas por
cuenta; con `REELS = 80`, unas 10. Toda la búsqueda, descartes incluidos, ronda los 0,2 $.
`NombreCarpeta` es el nombre visible de la cuenta, sin espacios: `GaryVee`.

`SCRAPECREATORS_SEARCH_INSTAGRAM_PROFILES` y `SCRAPECREATORS_SEARCH_INSTAGRAM_REELS` no
funcionan con la cuenta instantánea de Composio. Para descubrir cuentas, usa la búsqueda
web.

Pega los bloques remotos de uno en uno. Si subes varios archivos a la vez desde hilos,
las URL que imprime el workbench se cruzan entre archivos.

**Cuando Instagram bloquea la descarga.** A partir de unas decenas de videos, `yt-dlp`
falla con «rate-limit» o «login page» y los scripts lo dicen. Entonces pega
`{{KIT}}/scripts/remoto/urls_video.py` en el workbench con los shortcodes en la primera
línea: saca la URL del mp4 y el caption entero de cada reel (unos 0,001 $ por video).
Pasa la `url` que imprime con `--urls` a `revisar_candidatos.py` o a
`nuevo_referente.py`. Las URL del mp4 caducan en unas horas: úsalas enseguida.

### Paso 1. Entender el rubro

El primer mensaje dirá qué busca el usuario y cómo quiere posicionarse. Antes de buscar,
pregunta solo lo que ese mensaje no responda, todo en una tanda (con `AskUserQuestion`
si está disponible):

- Qué vende exactamente, a qué precio y con qué modelo: proyecto, iguala mensual,
  producto más servicio.
- A quién: sector, tamaño de empresa, país e idioma del cliente.
- Cómo quiere que lo vean: marca personal del fundador o marca de empresa; técnico,
  consultor de negocio, cercano, provocador.
- Quién más le vende a su cliente: proveedores de equipamiento, software, servicios,
  ferias o formación para ese mismo comprador. Son los referentes que más ideas
  trasladables dan, sobre todo si tiene pocos competidores directos.
- Qué otros referentes le sirven: gente que vende lo mismo en nichos vecinos, creadores
  de contenido de negocio. Si prefiere cuentas grandes, que marcan tendencia, o
  medianas, con formatos que se pueden copiar.
- Qué puede producir: si graba solo con el móvil, si edita él, si tiene acceso a clientes
  para grabar con ellos. Marca hasta dónde llega `produccion_maxima`.
- Qué cuentas o tipos de cuenta no quiere: gurús genéricos, venta de cursos…
- Si dio ejemplos, qué le gusta de cada uno.

Guarda las respuestas en `brief` dentro de `referentes.json` antes de seguir.

### Paso 2. Proponer 3, calibrar y completar hasta 10

**Busca** con `WebSearch`, en inglés y en español: `site:instagram.com` con los términos
del rubro, listas de «mejores cuentas de…», invitados de podcasts del sector, webs de la
competencia que enlazan su Instagram. Usa los ejemplos del usuario como pista de lo que
quiere.

Busca también a los **proveedores del cliente**: quién expone en las ferias del sector,
quién patrocina sus eventos y sus podcasts, qué marcas de equipamiento, software o
servicios usa ese cliente. Muchas tienen una cuenta para el consumidor final y otra para
el negocio («… for business», «… commercial», «… pro»): la que sirve es la que le habla
al cliente del usuario.

Busca formatos, no solo temas: una cuenta de otro nicho vale si su forma de grabar se
puede copiar tal cual (un diálogo con un amigo que reacciona a lo que le enseñas, una
explicación en pizarra) y el usuario puede llenarla con temas de su cliente.

Ponle a cada cuenta un `tipo` en `referentes.json`:

- `competidor`: vende lo mismo, o casi, al mismo cliente.
- `proveedor`: vende otra cosa al mismo cliente.
- `vecino`: vende lo mismo a otro cliente.
- `negocio`: creador de contenido de negocio general para ese tipo de comprador.

`competidor` y `proveedor` solo si sus reels le hablan de verdad a ese cliente: una marca
de equipamiento que enseña rutinas al deportista le vende al usuario final, no al dueño
del negocio. Míralo en los captions de sus últimos 12 reels.

**Comprueba cada candidata antes de proponerla:** bájala con `REELS = 12`, impórtala y
pásala por `analizar_cuenta.py` (paso 3). Así la propuesta lleva cifras reales. Descarta
sin preguntar las cuentas privadas, las que llevan más de 30 días sin subir un reel, las
que tienen menos de 12 reels, las de medios o agregadores que no venden nada, las
que tienen un alcance testimonial respecto a sus seguidores y los proveedores con menos de
la mitad de sus últimos 12 reels dirigidos al cliente del usuario.

**Comprueba también que es replicable.** Saca la tira de sus 3 reels más vistos de los
últimos 12 y revísalos como en el paso 4 (quedan apuntados en `revision.json`):

```bash
python -I "{{KIT}}/scripts/revisar_candidatos.py" --estudio "." NombreCarpeta SC1 SC2 SC3
```

Si ninguno es replicable, descártala sin proponerla: casi todo lo que sube son piezas de
productora (anuncios rodados, eventos, podcasts con invitado) o contenido que funciona
por quién lo dice.

**Propón 3** que encajen con el brief. Explica en dos líneas cómo buscaste y, de cada
una: handle con link, idioma, seguidores, views y ER promedio, qué vende, por qué encaja
y qué tipo de reels hace. Pregunta cuáles van bien y qué cambiarías. En `referentes.json`
apunta a cada una `tipo`, `idioma`, `por_que` y `origen` (`ejemplo` si la dio el usuario,
`busqueda` si la encontraste tú, `anterior` si viene de la versión anterior).

Con la respuesta, marca `estado: "elegido"` las que valen y `estado: "descartado"` las
que no, con `motivo_descarte`. El motivo es lo que afina el resto de la búsqueda.

**Completa hasta `referentes_esperados`** (10) con el mismo procedimiento. Cuentan las ya
aprobadas y los ejemplos del usuario si encajan. Al menos `min_referentes_ingles` (6)
tienen que hablar en inglés y al menos `min_referentes_mismo_cliente` (5) tienen que ser
`competidor` o `proveedor`: la tabla de `analizar_cuenta.py` lleva las dos cuentas.

### Paso 3. Ficha de cada cuenta

```bash
python -I "{{KIT}}/scripts/analizar_cuenta.py" --estudio "." --todas
```

Por cada cuenta toma sus últimos `reels_promedio` (12) reels **sin contar los pagados**,
calcula views y ER promedio (y la mediana) y lo guarda en `metricas`. Es pagado todo
reel con ER por debajo de `er_pagado` (1,5 %) y toda colaboración pagada que marque
Instagram. Los reels fijados de hace meses no cuentan como recientes.

Revisa lo que avisa:

- **Excluidos como pagados.** Mira que tengan sentido. Un reel con ER bajo que no parece
  promoción se queda fuera igual; la regla es esa. Dilo si una cuenta pierde muchos.
- **Likes ocultos.** Si la mayoría de reels los tiene ocultos, el ER no sirve y no se puede
  detectar lo pagado por ER. Confírmalo en la página pública y avisa al usuario.
- **Pocos reels válidos.** Te dice con qué `REELS` volver a pegar el bloque remoto.

Después escribe en cada entrada de `referentes.json`, a partir de la bio, la web y los
captions de `reels.json`:

- `resumen`: qué vende, a quién, cómo se posiciona y qué reels le funcionan. Dos o tres
  frases.
- `idioma`, `pais` y `tipo`, si aún no lo tiene.

Enséñale al usuario la tabla de las 10 cuentas con su resumen de una línea y **espera su
OK antes del paso 4**: a partir de ahí empiezan las descargas.

### Paso 4. Elegir los videos, cuenta a cuenta

Una cuenta cada vez: baja sus últimos 80 reels, pegando otra vez el bloque remoto con
`REELS = 80` (sigue desde donde se quedó el paso 3), impórtalos y elige:

```bash
python -I "{{KIT}}/scripts/elegir_videos.py" --estudio "." NombreCarpeta
```

Ordena por views sus últimos `reels_seleccion` (80) reels sin los pagados: primero los que
no bajan del ER promedio de la cuenta y, detrás, el resto (**ER flexibilizado**). **Nunca
entra uno por debajo de las views promedio.** De esa lista, cada candidato tiene que
pasar por tus ojos antes de entrar, porque las cifras no dicen si un video se puede
copiar. La primera vez la elección sale **provisional** con los candidatos que hay que
revisar, en orden:

```bash
python -I "{{KIT}}/scripts/revisar_candidatos.py" --estudio "." NombreCarpeta
```

Baja cada candidato a `NombreCarpeta/candidatos/` y le saca una tira de 12 fotogramas
repartidos por todo el video. Abre cada tira con `Read`, léela junto al caption y escribe
su entrada en `NombreCarpeta/revision.json`:

```json
{
  "SHORTCODE": {"nivel": "Fácil", "por_que": "Él solo a cámara en su oficina, con subtítulos",
                "replicable": true,
                "adaptacion": "El mismo «3 errores que…», con los de los dueños de <cliente>"},
  "OTRO": {"nivel": "Muy difícil", "por_que": "Anuncio rodado con actores y dron",
           "replicable": false, "motivo": "necesita productora"}
}
```

- `nivel`: uno de los `_niveles` de `produccion.json`. Mide lo que le costaría al usuario
  hacerlo desde cero, no a esa cuenta (ver «Al completar el estudio»). `por_que` es una
  frase concreta sobre ese video.
- `replicable`: si el usuario puede hacer **el mismo video** (mismo formato, misma
  estructura, mismo tipo de gancho) cambiando el tema por uno de su cliente, con los
  medios que dice el brief y con su propia credibilidad. Sé exigente: un video bueno
  que solo se parece de lejos a lo que haría el usuario no es replicable. No lo es si:
  - lo que lo hace funcionar es algo que el usuario no tiene: la fama o la autoridad del
    creador (consejos generales que funcionan porque los dice él), un invitado, un
    evento, una noticia que ya pasó, un producto físico que solo tiene sentido enseñando
    ese producto;
  - necesita producción por encima de lo que el usuario puede hacer;
  - le habla a otro público y el tema no se puede cambiar por uno de su cliente sin que
    el video deje de ser el mismo.
- `adaptacion`: si es replicable, el mismo video hecho por el usuario en una frase: el
  gancho y el tema para su cliente, no un guion. Si no lo es, `motivo`.

Vuelve a ejecutar `elegir_videos.py`. Entran los que tienen un nivel hasta
`produccion_maxima` (por defecto «Difícil»: fuera lo que necesita productora o terceros)
y son replicables. Si aún quedan candidatos por revisar delante de los elegidos, te los
vuelve a pedir; cuando no queda ninguno, la elección es firme y guarda
`NombreCarpeta/seleccion.json`.

Revisa la salida antes de pasar a la siguiente cuenta:

- Los marcados como **ER flexibilizado**: no pasaban el filtro de ER.
- **Descartados al revisarlos**: dile al usuario cuántos ha perdido cada cuenta por
  producción y cuántos por no ser replicables.
- **Menos de `min_videos_replicables` (3)**: la cuenta no sirve. Márcala `descartado` con
  el motivo, díselo al usuario y busca otra que la sustituya (paso 2). Si el usuario
  prefiere quedársela igual (un formato que no encuentra en otra cuenta), apunta en su
  entrada de `referentes.json` `"min_videos": 2` y `"excepcion": "<por qué>"`, y vuelve a
  ejecutar `elegir_videos.py`.
- **Lo publica @otra**: es un post de otra cuenta. Sus views son de la audiencia del otro.
- **Ya está elegido en otra cuenta**: las colaboraciones salen en el feed de las dos
  cuentas. Se queda en la primera que lo elige; elige primero la cuenta que lo publica.
- **Entre 3 y 4**: díselo al usuario. No se rellena con videos por debajo del promedio
  ni con los descartados.

Cuando estén elegidas las 10 cuentas, pasa a la Fase 1 con cada una.

### Paso 5. Videos extra: anuncios en Meta

Muchas marcas que le venden al mismo cliente (proveedores, software, consultoras) hacen su
mejor publicidad en anuncios, no en reels: en Instagram sus reels salen con un ER por
debajo del 1 % porque están promocionados. Si el usuario quiere verlos, entran como videos
extra de cada marca, aparte de los 5 reels, y no cuentan para las conclusiones. Pueden ser
de un referente o de una marca que solo aporta anuncios (no es referente del estudio).

1. Pega `{{KIT}}/scripts/remoto/anuncios_cuenta.py` en el workbench con `ANUNCIANTE` (el
   nombre de la página de Facebook) y, si lo sabes, `PAGE_ID`. Mira `paginas_vistas`: si
   se ha colado otra marca, pon el `PAGE_ID` bueno y pégalo otra vez. Agrupa en una pieza
   los anuncios que usan el mismo video.
2. `python -I "{{KIT}}/scripts/importar_anuncios.py" --estudio "." Carpeta <url>`
3. `python -I "{{KIT}}/scripts/elegir_anuncios.py" --estudio "." Carpeta`. Los anuncios no
   tienen views públicas: se ordenan por días activo y versiones (que la marca lo mantenga
   semanas y lo duplique es la señal de que le funciona), desde `anuncio_dias_min` (14), y
   se quedan los `anuncios_por_referente` (3) primeros que pasan la misma revisión que los
   reels.
4. `python -I "{{KIT}}/scripts/revisar_candidatos.py" --estudio "." Carpeta --anuncios` baja
   los pendientes y les saca la tira; escribe su revisión en
   `Carpeta/anuncios/revision.json` (mismo formato) y vuelve al punto 3. Si dos anuncios
   repiten formato y oferta, el segundo va `replicable: false` con ese motivo. Las URL de
   los videos de la Biblioteca caducan: si falla la descarga, vuelve al punto 1.
5. En la Fase 1: `python -I "{{KIT}}/scripts/procesar_anuncios.py" --estudio "." Carpeta`
   (frame, audio y transcripción) y sus fichas en `Carpeta/anuncios/fichas.json`, con el
   mismo formato que las de los reels. `comprimir.py` y `generar_web.py` los recogen solos:
   la web los pone debajo de los reels de cada marca, con días activo y versiones en vez de
   views, y el Excel en una hoja «Anuncios».

## Fase 1: analizar cada referente

Una cuenta cada vez. Si viene de la Fase 0, en vez de los links usa `--seleccion` y
sáltate el paso 2: las views, los likes y los comentarios ya están en `reels.json`,
`views.json` sale relleno y `fichas.json` ya lleva la cabecera de la cuenta.

**1. Descarga y procesa** (va en segundo plano, tarda unos minutos):

```bash
python -I "{{KIT}}/scripts/nuevo_referente.py" --estudio "." NombreCarpeta --seleccion
python -I "{{KIT}}/scripts/nuevo_referente.py" --estudio "." NombreCarpeta <link1> <link2> ...
```

Esto descarga los mp4, saca el frame 0, extrae el audio, lo transcribe con Whisper en
local, guarda `datos.json` y crea la plantilla `views.json`. Avisa en pantalla de links
repetidos, de si faltan videos y de qué videos no tienen voz.

**2. Solo si los links los pasó el usuario: pide las views y el perfil a Composio.**
Instagram no da las views ni por `yt-dlp` ni raspando la página pública: el campo viene
siempre vacío y la página sin sesión no muestra el contador. Se sacan con el tool
`SCRAPECREATORS_GET_INSTAGRAM_POST` (`include_play_count: true`), que las devuelve en
`data.xdt_shortcode_media.video_play_count`. Cuesta unos 0,001 $ por video. Lanza los
5 en paralelo con `COMPOSIO_MULTI_EXECUTE_TOOL` y, en la misma llamada,
`SCRAPECREATORS_GET_INSTAGRAM_PROFILE` para seguidores, bio y web.

La respuesta completa se guarda en un archivo del sandbox remoto; sácala con
`COMPOSIO_REMOTE_BASH_TOOL` y `jq`, porque el preview que viene en línea trunca los
campos. Pide a la vez `shortcode`, `video_play_count`, likes, comentarios, duración,
`taken_at_timestamp`, `owner.username` y el caption.

**3. Escribe `views.json`** del referente con los play counts (con `--seleccion` ya está).

**4. Lee los guiones y escribe `fichas.json`.** Es la parte que no automatiza nadie: lo
que redactas tú a partir del guion crudo y del caption. Formato:

```json
{
  "referente": "Nombre visible",
  "cuenta": "handle_sin_arroba",
  "nombre": "Nombre completo de la cuenta",
  "seguidores": 12345,
  "web": "https://...",
  "bio": "Bio de la cuenta y cualquier aviso sobre este referente",
  "videos": {
    "SHORTCODE": {
      "titulo": "Título corto y descriptivo",
      "formato": "Qué tipo de pieza es",
      "resumen": "Qué cuenta y qué consigue. Dos o tres frases.",
      "guion_es": "El guion completo en español, corregido.",
      "adaptacion": "La idea llevada al nicho del usuario: gancho y ángulo, no un guion.",
      "autor": "handle",           // solo si lo publica otra cuenta
      "idioma_original": "inglés",  // solo si hubo que traducir
      "likes_ocultos": true,        // solo si la cuenta oculta el contador
      "nota": "Avisos sobre este video"
    }
  }
}
```

**Cómo se escribe `adaptacion`.** Es lo que el usuario viene a buscar: la web lo enseña
en cada video, destacado, como «Cómo adaptarlo». Una o dos frases con la idea del video
llevada a la oferta y al cliente del brief: el gancho tal como lo diría el usuario y el
ángulo. No es un guion: los guiones los escribe él. Si el video venía de la Fase 0, parte
de la `adaptacion` de `revision.json` y afínala con el guion completo. No inventes
cifras ni resultados del usuario: si la idea necesita un dato suyo, escribe «<tu dato>».

**Cómo se escribe `guion_es`.** La web lo enseña en un cuadro editable al lado del video,
con los saltos de línea tal cual. Tiene que leerse de un vistazo, no como un bloque
corrido.

*Traducción* (cuando el audio no está en español):

- Traduce el sentido, no palabra a palabra, en un español natural y del registro del
  creador: tuteo si habla de tú y voseo si el original es rioplatense.
- Antes de dar por buena una frase que no tiene sentido o contradice el resto, vuelve a
  la transcripción original (`guion_crudo` en `datos.json`). Muchas veces Whisper ha oído
  mal en el idioma original y el error se arrastra a la traducción. Corrígela con el
  contexto y el caption, y dilo en `nota`.
- Deja en el idioma original lo que pierde el sentido al traducirse: acrónimos y juegos
  de iniciales (FEAR, las 4 C), nombres de productos, comandos y palabras clave del CTA
  («comenta AIFS»). La primera vez, explícalo entre comas: «content, contenido».
- Marca `idioma_original` y anota en `nota` cada decisión dudosa: lo que se deja sin
  traducir, lo que se reconstruye porque el audio no se entiende y las cifras o nombres
  que no se han podido contrastar.

*Formato* (cambia la forma, nunca el texto):

- Un párrafo por idea, con una línea en blanco entre párrafos. Por lo general, de dos a
  cuatro frases.
- Separa en su propio párrafo el gancho del principio y el CTA del final.
- Diálogos: una línea por intervención, empezando con raya (—). Si una intervención es
  larga, pártela en párrafos.
- Si el creador numera («la primera…, la segunda…», «paso uno…»), cada elemento va en su
  párrafo con «1.», «2.»… delante, o con su rótulo («Paso dos:») al principio de línea.
- Si enumera consejos, reglas o pasos sin numerar, usa viñetas «• », una por línea, y
  deja la frase que las presenta en una línea aparte.
- Videos sin voz: `[Sin voz: …]` en la primera línea y debajo los rótulos, uno por línea.
- Comprueba al final que, quitando espacios, saltos y viñetas, el texto es el mismo que
  antes de darle formato.

**5. Comprime, regenera y publica:**

```bash
python -I "{{KIT}}/scripts/comprimir.py" --estudio "." NombreCarpeta
python -I "{{KIT}}/scripts/generar_web.py" --estudio "."
python -I "{{KIT}}/scripts/generar_excel.py" --estudio "."
```

Después publica `_web/index.html` con el tool Artifact, pasando los `.mp4` y `.jpg`
nuevos de `_web/media/<Referente>/` en `files`. La primera vez declara
`capabilities: {"db": {}, "user": {}}`; en las siguientes no hace falta repetirlo.
Reutiliza siempre el mismo `file_path` para que la URL no cambie.

Lo que el usuario escribe en la página se guarda en la base de datos del artifact (léela
con `ArtifactData`): los guiones editados en `guiones`, y las notas en `comentarios`, un
documento por nota con `lugar` (`estudio/general`, `cuentas/<Carpeta>`,
`conclusiones/<grafico>` o `conclusiones/hallazgo-<n>`), `texto`, `autor` y `creado`.

## Lo que hay que comprobar en cada tanda

Estos cinco casos aparecieron en un estudio real de 49 videos. Compruébalos siempre:

- **Links repetidos.** El script avisa. Si la tanda trae menos videos únicos de los
  esperados, dilo al usuario y pide los que falten; no lo des por cerrado en silencio.
- **Videos sin voz.** Música con rótulos. El script los marca. Saca una tira de
  fotogramas y lee el texto en pantalla, no dejes el guion vacío:
  `ffmpeg -i x.mp4 -vf "fps=1/3,scale=300:-1,tile=6x1" -frames:v 1 tira.jpg`.
  Si los rótulos van palabra a palabra, muestrea más denso y recorta la banda del texto.
- **Posts de otra cuenta.** Mira `owner.username` (en la Fase 0, el aviso «lo publica
  @otra» de `elegir_videos.py`): muchas veces el video lo publica el gimnasio, el atleta o
  un medio, no la marca. Ponlo en `autor` y tenlo en cuenta al leer los números: esas
  views son de la audiencia del otro.
- **Likes ocultos.** Si una cuenta oculta el contador, la API devuelve un número falso
  y pequeño (un 3, por ejemplo) con muchos más comentarios que likes. Confírmalo
  abriendo la página pública: si no aparece ninguna cifra de likes, es que están
  ocultos. Marca `likes_ocultos` y no calcules el ER.
- **Whisper se come los nombres propios.** Marcas, personas y ciudades salen mal.
  Contrasta siempre el guion con el caption antes de dar el resumen por bueno, y anota
  en `nota` lo que quede dudoso en el audio. Si inventa una línea al final
  («Subtítulos realizados por la comunidad de Amara.org»), bórrala.

## Cambios en la web

La web la genera `generar_web.py` del kit: no edites `_web/index.html` a mano, porque se
sobrescribe. Cuando el usuario pida un cambio visual o de interacción, decide si es
genérico (sirve a cualquier estudio: maquetación, visor, métricas, gráficos) o propio de
este estudio (textos, clasificaciones, cifras de los hallazgos):

- Lo genérico se hace en el kit, escrito para cualquier estudio, y se documenta en
  `plantillas/CLAUDE.md` si cambia el flujo. Después se regenera la web, se publica, y se
  commitea y sube el kit (`main`) para que los estudios nuevos lo tengan.
- Lo propio del estudio va en sus JSON (`conclusiones.json`, `familias.json`,
  `produccion.json`…), nunca en el código del kit.

## Al completar el estudio

Cuando haya tantos referentes como dice `referentes_esperados` en `estudio.json`,
`generar_web.py` añade solo la sección de conclusiones con tres gráficos y los
hallazgos. Antes de la última regeneración, clasifica los videos en `familias.json`,
que es lo que alimenta el gráfico de rendimiento por tipo de contenido:

```json
{ "NombreCarpeta/SHORTCODE": "Producto" }
```

Las familias previstas están listadas en `_familias` dentro de ese archivo. Puedes usar
otras si el estudio lo pide, pero mantén pocas y que no se solapen.

Clasifica también la dificultad de producción de cada video en `produccion.json`, con los
cinco niveles de `_niveles` (de «Muy fácil» a «Muy difícil», cada uno con su criterio).
Los videos que vienen de la Fase 0 ya la tienen en `revision.json` de su cuenta, y la web
la toma de ahí; en `produccion.json` solo hacen falta los que vinieron por links y los
que quieras corregir:

```json
{ "NombreCarpeta/SHORTCODE": {"nivel": "Difícil", "por_que": "B-roll buscado para cada frase…"} }
```

Mide lo que costaría hacer el video desde cero, no lo que le costó a esa cuenta: un clip
de podcast con invitado es «Muy difícil» porque hace falta el podcast y el invitado, y una
escena de película reaprovechada es «Muy fácil». Decide con el `formato` de `fichas.json`
y la primera imagen. `por_que` es una frase concreta sobre ese video (qué recursos usa y
qué lo hace fácil o difícil): es lo que se ve al pasar el ratón sobre su nivel. El nivel
alimenta los gráficos `produccion` y `esfuerzo`.

Los gráficos que salen, y en qué orden, los elige `orden_graficos` en `conclusiones.json`.
Sin esa clave salen `alcance`, `familias` y `autor`. Los disponibles:

- `alcance`: views del mejor video de cada referente, como % de sus seguidores.
- `familias`: ER medio por tipo de contenido (`familias.json`).
- `autor`: views medianas según lo publique la propia cuenta u otra.
- `ganchos`: cuántas veces supera su media cada video según cómo empieza. Clasifica la
  primera frase del guion en `ganchos.json` (mismo formato que `familias.json`).
- `ctas`: comentarios por cada 100 likes según la llamada a la acción del caption y del
  final del guion. Se clasifica en `ctas.json`.
- `aciertos`: % de los últimos `reels_seleccion` reels de cada cuenta, sin pagados, que
  dobla su media, con los reels que sube por semana. Sale de `reels.json`, sin clasificar.
- `produccion`: cuántas veces supera su media cada video según su dificultad de
  producción (`produccion.json`). Al pasar el ratón, el ER y las views de cada nivel.
- `esfuerzo`: tabla por cuenta con los reels que sube por semana, su nivel de producción
  más habitual, cuántas veces superan su media sus videos y su tasa de aciertos.

Los textos de la sección (título, entradilla, título, subtítulo y nota de cada gráfico, y
los cuatro hallazgos) se escriben en `conclusiones.json`, en la raíz del estudio. Lo que
falte usa los textos por defecto de `generar_web.py`, que son los de otro estudio. Las
cifras de los gráficos se calculan solas; las de los hallazgos las escribes tú, así que
compruébalas con los datos antes de publicar.

```json
{
  "titulo": "Lo que dicen los 50 videos",
  "intro": "…",
  "orden_graficos": ["ganchos", "familias", "ctas", "aciertos"],
  "graficos": {
    "alcance":  {"titulo": "…", "sub": "…", "nota": "…"},
    "familias": {"titulo": "…", "sub": "…", "nota": "…"},
    "autor":    {"titulo": "…", "sub": "…", "nota": "…"}
  },
  "hallazgos": [{"titulo": "…", "texto": "…"}]
}
```

## Métricas

Engagement rate = (likes + comentarios) ÷ views × 100. Se calcula sobre views, no sobre
seguidores, porque es lo comparable entre cuentas de tamaños muy distintos. Los videos
con likes ocultos quedan fuera de todas las medias.

Las medias de cada cuenta (views y ER promedio) salen de sus últimos 12 reels sin contar
los pagados: ER por debajo del 1,5 % o colaboración pagada. La web las muestra en la
cabecera de cada referente, y cada video indica cuántas veces supera esa media. Los
umbrales están en `estudio.json`: `reels_promedio`, `reels_seleccion`, `er_pagado`,
`min_referentes_ingles`, `min_referentes_mismo_cliente`, `produccion_maxima` y
`min_videos_replicables`.
