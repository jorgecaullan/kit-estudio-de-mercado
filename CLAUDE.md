# Kit de estudios de mercado en Instagram

Esto es el **kit**, no un estudio. Aquí viven los scripts; los datos de cada estudio van
en su propia carpeta, fuera de aquí.

El estudio es una cantera de ideas de video: referentes que le hablan al mismo cliente que
el usuario (competidores y proveedores de ese cliente) y, de cada uno, sus videos más
vistos que el usuario puede producir sin productora y adaptar a su nicho. Cualquier regla
nueva tiene que servir a eso y valer para cualquier nicho.

Si alguien abre una sesión en esta carpeta pidiendo hacer un estudio, lo primero es
crear el estudio y seguir trabajando allí:

```bash
python scripts/nuevo_estudio.py "C:/Users/<usuario>/OneDrive/Desktop/<nombre del estudio>"
```

Eso crea la carpeta con su `estudio.json`, su `familias.json`, su `produccion.json`, su `referentes.json` y un
`CLAUDE.md` con el flujo completo. A partir de ahí se trabaja en esa carpeta, no en esta.

## Qué hay aquí

| Archivo | Para qué |
|---|---|
| `scripts/comun.py` | rutas, carga de `estudio.json`, localización de ffmpeg y yt-dlp, descarga de videos (`bajar_video`), formato |
| `scripts/comprobar_entorno.py` | dice qué falta instalar y con qué comando |
| `scripts/nuevo_estudio.py` | crea la carpeta de un estudio nuevo; con `--desde`, la versión siguiente de otro |
| `scripts/remoto/reels_cuenta.py` | bloque que se pega en el workbench de Composio: baja los reels y el perfil de una cuenta |
| `scripts/remoto/urls_video.py` | bloque para el workbench: URL del mp4 y caption de unos reels, para cuando Instagram bloquea `yt-dlp` (`--urls`) |
| `scripts/remoto/anuncios_cuenta.py` | bloque para el workbench: anuncios en video de una marca en la Biblioteca de anuncios de Meta |
| `scripts/importar_anuncios.py` | trae esos anuncios a `<Carpeta>/anuncios/anuncios.json` |
| `scripts/elegir_anuncios.py` | elige los anuncios extra de una marca por días activo y versiones, con la misma revisión que los reels |
| `scripts/procesar_anuncios.py` | frame 0, audio y transcripción de los anuncios elegidos |
| `scripts/importar_reels.py` | trae ese resultado a `<Carpeta>/reels.json` y da de alta la cuenta en `referentes.json` |
| `scripts/metricas.py` | reglas de la búsqueda: reel pagado, likes ocultos, fijados, media de la cuenta, elección de videos |
| `scripts/analizar_cuenta.py` | views y ER promedio de cada cuenta en sus últimos 12 reels no pagados |
| `scripts/elegir_videos.py` | elige los 5 videos de una cuenta entre sus últimos 80 reels, con los candidatos ya revisados |
| `scripts/revisar_candidatos.py` | baja los candidatos pendientes y les saca una tira de fotogramas para juzgar si se pueden replicar |
| `scripts/nuevo_referente.py` | descarga los reels de un referente (links o `--seleccion`) y lanza el procesado |
| `scripts/procesar.py` | frame 0, audio, transcripción con Whisper y metadata |
| `scripts/comprimir.py` | reduce los mp4 para poder publicarlos en el artifact |
| `scripts/generar_web.py` | construye `_web/index.html`, con conclusiones si está completo |
| `scripts/generar_excel.py` | el mismo contenido en hoja de cálculo |
| `plantillas/` | lo que se copia a cada estudio nuevo |

Todos los scripts aceptan `--estudio <ruta>`; sin él usan la carpeta actual.

## Si vas a tocar los scripts

- Las rutas y los ajustes salen de `estudio.json`, nunca escritas a pelo en el código.
  Los umbrales de la búsqueda también: `reels_promedio`, `reels_seleccion`, `er_pagado`,
  `min_referentes_ingles`, `min_referentes_mismo_cliente`, `produccion_maxima` y
  `min_videos_replicables`.
- Las reglas de qué es pagado y qué se elige viven solo en `metricas.py`. Lo que no se
  puede decidir con cifras (nivel de producción, si el video es replicable) lo escribe
  Claude en `<Carpeta>/revision.json` y `metricas.py` solo lo aplica. Si cambian,
  cámbialas ahí y en la explicación de `plantillas/CLAUDE.md`, que es lo que lee Claude.
  Ese archivo también dice qué tareas de juicio (revisar candidatos, escribir fichas,
  clasificar) se delegan a subagentes Sonnet; si añades una tarea de ese tipo, ponla allí.
- `scripts/remoto/*.py` no corren en local: usa `run_composio_tool` y
  `upload_local_file`, que solo existen en el workbench de Composio.
- `generar_web.py` genera HTML plano: los gráficos son barras en HTML y CSS, no SVG,
  para que el texto siga siendo legible a 400 px de ancho.
- La página declara las capacidades `db` y `user` del artifact: las notas (y las views
  promedio, cuando la cuenta no viene de la búsqueda) que escribe el usuario se guardan ahí, no en el HTML. Si cambias la
  estructura de la página, no toques los `data-doc` ni los `data-campo`, que son las
  claves con las que se guardan.
- Los colores salen todos de tokens definidos en `:root`, con su variante oscura. No
  metas colores literales en las reglas de los componentes.
