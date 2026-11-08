# Kit de estudios de mercado en Instagram

Esto es el **kit**, no un estudio. Aquí viven los scripts; los datos de cada estudio van
en su propia carpeta, fuera de aquí.

Si alguien abre una sesión en esta carpeta pidiendo hacer un estudio, lo primero es
crear el estudio y seguir trabajando allí:

```bash
python scripts/nuevo_estudio.py "C:/Users/<usuario>/OneDrive/Desktop/<nombre del estudio>"
```

Eso crea la carpeta con su `estudio.json`, su `familias.json` y un `CLAUDE.md` con el
flujo completo. A partir de ahí se trabaja en esa carpeta, no en esta.

## Qué hay aquí

| Archivo | Para qué |
|---|---|
| `scripts/comun.py` | rutas, carga de `estudio.json`, localización de ffmpeg y yt-dlp, formato |
| `scripts/comprobar_entorno.py` | dice qué falta instalar y con qué comando |
| `scripts/nuevo_estudio.py` | crea la carpeta de un estudio nuevo |
| `scripts/nuevo_referente.py` | descarga los reels de un referente y lanza el procesado |
| `scripts/procesar.py` | frame 0, audio, transcripción con Whisper y metadata |
| `scripts/comprimir.py` | reduce los mp4 para poder publicarlos en el artifact |
| `scripts/generar_web.py` | construye `_web/index.html`, con conclusiones si está completo |
| `scripts/generar_excel.py` | el mismo contenido en hoja de cálculo |
| `plantillas/` | lo que se copia a cada estudio nuevo |

Todos los scripts aceptan `--estudio <ruta>`; sin él usan la carpeta actual.

## Si vas a tocar los scripts

- Las rutas y los ajustes salen de `estudio.json`, nunca escritas a pelo en el código.
- `generar_web.py` genera HTML plano: los gráficos son barras en HTML y CSS, no SVG,
  para que el texto siga siendo legible a 400 px de ancho.
- La página declara las capacidades `db` y `user` del artifact: las notas y las views
  promedio que escribe el usuario se guardan ahí, no en el HTML. Si cambias la
  estructura de la página, no toques los `data-doc` ni los `data-campo`, que son las
  claves con las que se guardan.
- Los colores salen todos de tokens definidos en `:root`, con su variante oscura. No
  metas colores literales en las reglas de los componentes.
