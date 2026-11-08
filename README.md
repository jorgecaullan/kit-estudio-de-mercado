# Kit de estudios de mercado en Instagram

Herramientas para montar un estudio de la competencia en Instagram: pasas los links de
los videos más vistos de cada referente y sale una web navegable con el video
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

Abre esa carpeta con Claude y pásale los links del primer referente. El `CLAUDE.md` que
queda dentro tiene el flujo completo y los casos raros que hay que vigilar.

## Qué hace cada comando

Todos aceptan `--estudio <ruta>`; sin él usan la carpeta actual.

```bash
python scripts/nuevo_referente.py --estudio "." Boxmagic https://instagram.com/p/XXX ...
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
├─ Boxmagic/
│  ├─ XXXX.mp4        los videos
│  ├─ frames/         el cuadro 0 de cada uno
│  ├─ guiones/        transcripción cruda de Whisper
│  ├─ audio/          wav intermedios
│  ├─ datos.json      métricas y captions (lo escribe el script)
│  ├─ fichas.json     guion corregido, resumen y formato (lo escribes tú)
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
