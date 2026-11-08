# Estudio de mercado en Instagram

Esta carpeta es un estudio. Las herramientas viven aparte, en el kit:

```
{{KIT}}
```

El usuario irá pasando los links de los videos más vistos de cada referente, una tanda
por mensaje. Por cada video hay que acabar teniendo: foto del cuadro 0, views,
engagement rate, el guion en español, un resumen breve y la web del referente.

Antes de la primera tanda, comprueba el entorno una vez:

```bash
python "{{KIT}}/scripts/comprobar_entorno.py"
```

## Flujo por referente

**1. Descarga y procesa** (va en segundo plano, tarda unos minutos):

```bash
python -I "{{KIT}}/scripts/nuevo_referente.py" --estudio "." NombreCarpeta <link1> <link2> ...
```

Esto descarga los mp4, saca el frame 0, extrae el audio, lo transcribe con Whisper en
local, guarda `datos.json` y crea la plantilla `views.json`. Avisa en pantalla de links
repetidos, de si faltan videos y de qué videos no tienen voz.

**2. En paralelo, pide las views y el perfil a Composio.** Instagram no da las views ni
por `yt-dlp` ni raspando la página pública: el campo viene siempre vacío y la página sin
sesión no muestra el contador. Se sacan con el tool `SCRAPECREATORS_GET_INSTAGRAM_POST`
(`include_play_count: true`), que las devuelve en
`data.xdt_shortcode_media.video_play_count`. Cuesta unos 0,001 $ por video. Lanza los
5 en paralelo con `COMPOSIO_MULTI_EXECUTE_TOOL` y, en la misma llamada,
`SCRAPECREATORS_GET_INSTAGRAM_PROFILE` para seguidores, bio y web.

La respuesta completa se guarda en un archivo del sandbox remoto; sácala con
`COMPOSIO_REMOTE_BASH_TOOL` y `jq`, porque el preview que viene en línea trunca los
campos. Pide a la vez `shortcode`, `video_play_count`, likes, comentarios, duración,
`taken_at_timestamp`, `owner.username` y el caption.

**3. Escribe `views.json`** del referente con los play counts.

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
      "autor": "handle",           // solo si lo publica otra cuenta
      "idioma_original": "inglés",  // solo si hubo que traducir
      "likes_ocultos": true,        // solo si la cuenta oculta el contador
      "nota": "Avisos sobre este video"
    }
  }
}
```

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

## Lo que hay que comprobar en cada tanda

Estos cinco casos aparecieron en un estudio real de 49 videos. Compruébalos siempre:

- **Links repetidos.** El script avisa. Si la tanda trae menos videos únicos de los
  esperados, dilo al usuario y pide los que falten; no lo des por cerrado en silencio.
- **Videos sin voz.** Música con rótulos. El script los marca. Saca una tira de
  fotogramas y lee el texto en pantalla, no dejes el guion vacío:
  `ffmpeg -i x.mp4 -vf "fps=1/3,scale=300:-1,tile=6x1" -frames:v 1 tira.jpg`.
  Si los rótulos van palabra a palabra, muestrea más denso y recorta la banda del texto.
- **Posts de otra cuenta.** Mira `owner.username`: muchas veces el video lo publica el
  gimnasio, el atleta o un medio, no la marca. Ponlo en `autor` y tenlo en cuenta al
  leer los números: esas views son de la audiencia del otro.
- **Likes ocultos.** Si una cuenta oculta el contador, la API devuelve un número falso
  y pequeño (un 3, por ejemplo) con muchos más comentarios que likes. Confírmalo
  abriendo la página pública: si no aparece ninguna cifra de likes, es que están
  ocultos. Marca `likes_ocultos` y no calcules el ER.
- **Whisper se come los nombres propios.** Marcas, personas y ciudades salen mal.
  Contrasta siempre el guion con el caption antes de dar el resumen por bueno, y anota
  en `nota` lo que quede dudoso en el audio. Si inventa una línea al final
  («Subtítulos realizados por la comunidad de Amara.org»), bórrala.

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

Los textos de los cuatro hallazgos están escritos a mano dentro de `generar_web.py`
(función `conclusiones`). Las cifras se calculan solas, pero la redacción hay que
revisarla para que diga lo que de verdad muestra este estudio.

## Métricas

Engagement rate = (likes + comentarios) ÷ views × 100. Se calcula sobre views, no sobre
seguidores, porque es lo comparable entre cuentas de tamaños muy distintos. Los videos
con likes ocultos quedan fuera de todas las medias.
