# Kit de estudios de mercado en Instagram

Herramientas para montar un estudio de la competencia en Instagram: cuentas qué buscas
y Claude encuentra los referentes y elige sus videos, o le pasas tú los links de los más
vistos de cada uno. El objetivo es salir con ideas de video probadas que puedas copiar o
adaptar a tu nicho y grabar tú mismo, sin una productora. Sale una web navegable con el video
reproducible, las métricas, el guion traducido y, al completar el estudio, un resumen
gráfico con las conclusiones.

## Instalación, una sola vez

```bash
winget install --id Gyan.FFmpeg --exact
```

```bash
python -m pip install -r requirements.txt
```

```bash
python scripts/comprobar_entorno.py
```

## Empezar un estudio

```bash
python scripts/nuevo_estudio.py "C:/Users/tu-usuario/OneDrive/Desktop/mi estudio" --titulo "Competencia en Reels"
```

Abre esa carpeta con Claude y cuéntale qué buscas y cómo quieres posicionarte, con alguna
cuenta de ejemplo si la tienes. Si ya sabes quiénes son tus referentes, pásale los links
del primero. El `CLAUDE.md` que queda dentro tiene el flujo completo y los casos raros
que hay que vigilar.

## Cómo se buscan los referentes

1. Claude te pregunta por tu oferta, tu cliente y tu posicionamiento.
2. Te propone 3 referentes con sus cifras reales y, con lo que le digas, completa 10.
   Al menos 6 hablan en inglés y al menos 5 le hablan a tu mismo cliente: competidores
   o proveedores de ese cliente (quien le vende equipamiento, software, servicios…).
3. De cada cuenta calcula las views y el ER promedio de sus últimos 12 reels, sin contar
   los pagados (ER por debajo del 1,5 % o colaboración pagada).
4. Cuenta a cuenta, entre sus últimos 80 reels, elige los 5 más vistos con un ER no
   inferior a su media. Nunca entra un video por debajo de las views promedio: si no
   llegan a 5, primero se flexibiliza el ER. Claude mira cada candidato (una tira de
   fotogramas y el caption) y solo entran los replicables: los que puedes volver a hacer
   tú, sin productora, hablándole a tu cliente. Cada uno lleva su «Cómo adaptarlo». Una
   cuenta con menos de 3 replicables se descarta y se busca otra.
5. Con esa lista, cada referente pasa por el análisis de siempre.

## Rehacer un estudio

```bash
python scripts/nuevo_estudio.py "ruta/estudio v2" --desde "ruta/estudio"
```

Crea la versión siguiente sin tocar la anterior: hereda el brief, las cuentas con sus
reels ya bajados y las clasificaciones, y reutiliza los videos ya transcritos que vuelvan
a salir elegidos.

## Qué hace cada comando

Todos aceptan `--estudio <ruta>`; sin él usan la carpeta actual.

```bash
python scripts/importar_reels.py --estudio "." GaryVee <url que imprime el workbench>
python scripts/analizar_cuenta.py --estudio "." --todas
python scripts/revisar_candidatos.py --estudio "." GaryVee
python scripts/elegir_videos.py --estudio "." GaryVee
```
La búsqueda de referentes. Los reels se bajan pegando `scripts/remoto/reels_cuenta.py` en
el workbench de Composio; estos scripts los traen, calculan las medias de cada
cuenta y eligen sus videos. Si Instagram bloquea la descarga anónima, `scripts/remoto/urls_video.py`
saca las URL de los mp4 y se pasan con `--urls` a `revisar_candidatos.py` y
`nuevo_referente.py`.

Videos extra de anuncios: `scripts/remoto/anuncios_cuenta.py` baja los anuncios en video de
una marca de la Biblioteca de anuncios de Meta, `importar_anuncios.py` los trae,
`elegir_anuncios.py` elige los que más tiempo lleva activos (con `revisar_candidatos.py
--anuncios` para revisarlos) y `procesar_anuncios.py` los transcribe. Van en
`<Carpeta>/anuncios/` y salen aparte en la web y el Excel.

```bash
python scripts/nuevo_referente.py --estudio "." Boxmagic https://instagram.com/p/XXX ...
python scripts/nuevo_referente.py --estudio "." GaryVee --seleccion
```
Descarga los reels, saca el frame 0, extrae el audio, lo transcribe en local con
faster-whisper y guarda `datos.json`. Avisa de links repetidos y de videos sin voz.

```bash
python scripts/comprimir.py --estudio "."
```
Deja los mp4 en `_web/media/` a un tamaño publicable. Un estudio de 50 videos ronda los
70 MB.

```bash
python scripts/generar_web.py --estudio "."
```
Construye `_web/index.html`. Cuando hay tantos referentes como dice `estudio.json`,
añade la sección de conclusiones con los gráficos.

```bash
python scripts/generar_excel.py --estudio "."
```
Lo mismo en `.xlsx`, con el frame 0 incrustado en cada fila.

## Estructura de un estudio

```
mi estudio/
├─ CLAUDE.md          las reglas del flujo
├─ estudio.json       título, nº de referentes, modelo de whisper
├─ familias.json      tipo de contenido de cada video
├─ produccion.json    dificultad de producción de cada video
├─ referentes.json    brief de la búsqueda, cuentas candidatas y sus medias
├─ Boxmagic/
│  ├─ XXXX.mp4        los videos
│  ├─ frames/         el cuadro 0 de cada uno
│  ├─ guiones/        transcripción cruda de Whisper
│  ├─ audio/          wav intermedios
│  ├─ datos.json      métricas y captions (lo escribe el script)
│  ├─ fichas.json     guion corregido, resumen y formato (lo escribes tú)
│  ├─ reels.json      los últimos reels de la cuenta (búsqueda de referentes)
│  ├─ candidatos/     mp4 y tira de fotogramas de cada candidato revisado
│  ├─ revision.json   producción y si se puede replicar cada candidato (lo escribes tú)
│  ├─ seleccion.json  los 5 elegidos y por qué
│  └─ views.json      play counts
├─ _web/              la página y los videos comprimidos
└─ Estudio de mercado - Instagram.xlsx
```

`datos.json` y `views.json` son datos; `fichas.json` es criterio. Esa es la única parte
que no se automatiza.

## Las views

Instagram no da las reproducciones de un reel ajeno: ni `yt-dlp` ni la página pública
las exponen. Se obtienen con el conector de Composio
(`SCRAPECREATORS_GET_INSTAGRAM_POST` con `include_play_count`), a unos 0,001 $ por
video. Un estudio de 10 referentes sale por unos 0,06 $.

La búsqueda de referentes usa `SCRAPECREATORS_LIST_INSTAGRAM_USER_POSTS`, que da los
play counts de 12 posts por página por unos 0,001 $. Bajar 80 reels de una cuenta son
unas 10 páginas; la búsqueda entera, descartes incluidos, ronda los 0,2 $.
