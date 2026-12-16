# CELEdigital — Memoria de trabajo para Claude

## El proyecto
Sitio web estático en Hugo con soporte multilingüe (ES/EN). Contenidos en `content/es/` y `content/en/`. Layouts en `layouts/`. CSS en `assets/css/components/`. JS en `static/data/`.

## Referencia principal
Leer siempre **`notas_sitio_web_cele.md`** antes de tocar front matter de posts. Documenta el sistema de `placements`, hubs, bloques, temas/topics e `issues`.

---

## Lo que ya está hecho

### 1. Placements de temas en posts ES
- Todos los posts en `content/es/posts/` (≈174) tienen entradas `placements` con `hub: temas/SLUG`.
- Formato correcto: `hub: temas/libertad-de-expresion` (con prefijo `temas/`, sin él el partial no lo reconoce).
- El único archivo con indentación 2-espacios en placements es `community-in-the-digital-realm.md` — ya está corregido.

### 2. content_type: mesa
Los siguientes 25 posts tienen `content_type: [mesa]` (cambiado desde `[blog]`):
- take-it-down-act, abril-const-art-19, brito-cruz, caso-sin-vs-facebook, casos-netchoice-y-murthy-ante-la-corte-suprema-eeuu, codigo-buenas-practicas, content-moderation-policies, gobernanza-de-las-plataformas-digitales-de-la-unesco, ley-de-seguridad-en-linea-del-reino-unido, ley-de-uso-indebido-de-computadoras-y-ciberdelitos, ley-libertad-de-prensa-de-la-union-europea, ley-seguridad-sri-lanka, leyes-de-california-y-texas-sobre-redes-sociales, leyes-tecnologicas-de-bangladesh-y-espacio-digital, marco-regulatorio-electoral-de-brasil, marcos-regulatorios-de-la-inteligencia-artificial, marzo-daphne-keller, proyecto-de-ley-de-violencia-de-genero-en-la-vida-politica-en-colombia, proyecto-de-ley-noticias-falsas-brasil, proyecto-de-ley-prohibicion-de-escritos-con-contenido-religioso, proyecto-de-ley-publicidad-politica-union-europea, proyecto-de-ley-servicios-digitales-y-comercio-electronico-costa-rica, proyecto-ley-de-danos-en-linea, resumen-de-las-mesas-legislativas-del-cele-2023, transparencia-en-eeuu-y-en-la-union-europea

### 3. Sección "Mesas" en Observatorio Legislativo
Se añadió un panel "Mesas" al observatorio. Archivos modificados:

**`layouts/partials/observatory-hub.html`**
- Descubre posts con `content_type: mesa` iterando `.Site.RegularPages` (no `.RegularPages`, porque los posts están en `content/es/posts/`, no en la sección del observatorio).
- Los ordena por fecha descendente (más nuevo primero).
- Añade un link "Mesas" en la barra `observatory-links` con el mismo toggle que Boletines.
- Añade un panel `observatory-mesas-panel` con lista + botón "cargar más", idéntico al de Boletines.

**`static/data/observatory-hub.js`**
- La función `buildInlineColumns` envuelve los paneles en un grid de 2 columnas, lo que restringiría el ancho. Boletines ya tenía una excepción (línea 4). Se añadió la misma excepción para `--mesas` (línea 5) para que el panel use ancho completo.


### 4. Sección "Objetivos legítimos" en Observatorio Legislativo
Panel inline nuevo, con el mismo patrón que Metodología/Objetivos (link con `data-observatory-inline-toggle` + `<section class="observatory-inline-panel">` que inyecta el `.Content` de una subpágina).

**`content/es/observatorio-legislativo/objetivos-legitimos.md`**
- Taxonomía de objetivos legítimos: cada categoría es un `# H1`, sus términos una lista.
- Los `# H1` importan: el JS del hub (`buildInlineColumns`) parte el panel en bloques usando H1/H2, así que cambiar el nivel de encabezado rompe la grilla.

**`layouts/partials/observatory-hub.html`** — link + panel (`observatory-inline-panel--objetivos-legitimos`).
**`layouts/_default/single.html`** — `objetivos-legitimos` / `legitimate-aims` añadidos a `$isObservatorySubpage` para que la página suelta use `hub-single.html`.
**`layouts/partials/hub-single.html`** — ahora emite `hub-single--{{ .BaseFileName }}` para poder estilar páginas sueltas concretas.
**`assets/css/components/observatory-hub.css`** — 3 columnas + términos como chips, tanto en el panel del hub (grid del JS) como en la página suelta (columnas CSS, porque ahí no corre el JS).

Falta la versión EN (`content/en/observatorio-legislativo/legitimate-aims.md`): el link y el panel están guardados con `{{ if $objetivosLegitimosPage }}`, así que en EN simplemente no aparecen hasta que exista el archivo.


### 4b. Sección "Colaboradores" en Observatorio Legislativo
Mismo patrón que Objetivos legítimos: link entre «Objetivos» y «Objetivos legítimos» + panel que inyecta el `.Content` de `content/es/observatorio-legislativo/colaboradores.md`. Guardado con `{{ if $colaboradoresPage }}`: en EN no aparece hasta que exista `collaborators.md`. El texto es un solo párrafo sin encabezados, así que en `observatory-hub.js` está exceptuado de `buildInlineColumns` (como Boletines y Mesas) para que use el ancho completo en vez de media columna. `colaboradores`/`collaborators` están en `$isObservatorySubpage` de `single.html`.

### 5. Columna «Objetivo legítimo» normalizada en los CSV
Las tres columnas de objetivo legítimo de `proyectos_clean.csv` y `leyes_clean.csv` quedaron con una categoría de `objetivos-legitimos.md` por celda. De 92 valores crudos se pasó a **19 categorías**.

- Lo hace el paso 2 de `actualizar_observatorio.py` (taxonomía en `TAXONOMIA`, variantes en `ALIAS`).
- Decisión tomada con el usuario: `Seguridad nacional` y `Derechos de los niños` son **categorías propias**, no términos de Ciberseguridad, aunque el .md los liste ahí. Ciberseguridad queda solo con `Delitos informáticos` y `Seguridad digital`.
- Quedaron 9 valores sin lugar en la taxonomía, que se dejan tal cual y se reportan en cada corrida: `Libertad de trabajo`, `Dignidad`, `Desapariciones forzadas`, `Derecho a la verdad`, `Educación`, `Gasto estatal`, `COVID-20`, `Vida`.
- La escritura del CSV es round-trip byte a byte (CRLF, comillas mínimas, sin BOM), así que el diff solo toca las celdas de objetivo.

### 6. Actualización mensual: `scripts/actualizar_observatorio.py`
**Un solo comando** hace todo el circuito planilla → CSV → JSON de gráficos:

```
python3 scripts/actualizar_observatorio.py
```

Pasos, en orden (los tres tienen que correr juntos, ver el acoplamiento en la sección 7):

1. **Descarga** las planillas de Google como CSV a `static/data/`.
2. **Normaliza** la columna «Objetivo legítimo» de los CSV según la taxonomía de `objetivos-legitimos.md`.
3. **Genera** `observatorio_database.json`, los datos embebidos de `objetivos_drilldown.json`, el rango de años de `observatorio_drilldown.json` y `ai_database.json`.

Opciones: `--sin-descarga` (usa los CSV de disco), `--solo-descarga`, `--dry-run`, `--todos-objetivos`, `--detalle`.

**Novedades.** Al final de cada corrida con descarga imprime, por CSV, las filas nuevas, modificadas (con las columnas que cambiaron) y las que ya no están. La base de comparación es el CSV en disco antes de pisarlo, o sea la corrida anterior (correr dos veces seguidas da «sin cambios»). Las filas se identifican por país + número (`IDENTIDAD`); como hay números repetidos, primero se descartan las filas idénticas y después se aparea por clave. Lo bajado se compara con los objetivos ya normalizados (`normalizar_filas`), porque el CSV en disco ya pasó por el paso 2. Las listas se recortan a 30 por categoría (`--detalle` las muestra enteras) y, si hay más de 5 modificadas, se cuentan los cambios por columna, para que una columna reescrita entera en la planilla se lea de un vistazo. Funciona también con `--dry-run`, que sirve para ver las novedades antes de escribir.

**Reporte de errores.** Cada corrida escribe `reportes/Reportes de error AAAA-MM-DD.md` (carpeta configurable con `--reportes`; con `--dry-run` no se escribe) para quienes cargan las planillas: fechas que no pasan a ISO o no existen, años vacíos / no numéricos / fuera de 1800–año próximo, país vacío, objetivos fuera de la taxonomía, `¿Limita o promueve?` con otro valor, y como avisos los encabezados cambiados, las caídas de filas y las filas sin columna clave. Cada problema lleva un link a la celda (`#gid=…&range=P2302`): `limpiar()` guarda el número de fila de la planilla (`filas_hoja`) y la columna original (`col_hoja`, el índice antes de sacar `COLUMNAS_FUERA`), así que la letra apunta a la planilla y no al CSV. Las revisiones están en `revisar_filas()`; corren sobre lo bajado o, sin descarga, sobre el CSV en disco (ahí no hay números de fila). Mismo día = se reescribe el archivo.

**Falta configurar la descarga.** El diccionario `GOOGLE_SHEETS` arriba del script está vacío; hasta que se complete con los ids y gids, el paso 1 avisa y sigue con los CSV que ya están en disco. Son dos planillas: una con proyectos y leyes, otra con las normas de IA. Tienen que ser visibles con el link, porque el endpoint gviz no manda credenciales. Antes de pisar un CSV el script compara encabezados y cantidad de filas contra el archivo actual y avisa si algo se cayó (pestaña equivocada, filtro puesto en la planilla).

Detalles que importan:
- El filtro de años estaba clavado en `max: 2025`; con datos de 2026 las 411 filas nuevas quedaban invisibles. El script ajusta `yearMin`/`yearMax` al rango real.
- Las filas sin año se emiten **sin la clave `anio`**. Si se emite `null`, `vega-scripts.html` hace `Number(null) === 0` y el panel muestra «Rango temporal: 0 - 2026».
- Normaliza las cuatro capas del sunburst. `objetivo` usa la taxonomía; `impacto`/`estado`/`tipo` solo colapsan variantes de mayúsculas y acentos quedándose con la grafía más frecuente.
- Por defecto `objetivos_drilldown` cuenta **solo el objetivo primario**, como el snapshot original. Con `--todos-objetivos` cuenta las tres columnas (4986 filas en vez de 2721). Ojo: con el default `Desinformación` no aparece nunca, porque solo figura como objetivo secundario.
- El mapeo `ai_clean.csv` → `ai_database.json` está en `CAMPOS_IA` (se reconstruyó a partir del archivo anterior; `dataset` sale de la columna `Tipo`, `tipo` sale de `Origen`).
- Es idempotente. Reemplaza a `normalize_objetivos.py` y `regenerate_charts.py`, que se borraron.

Pendiente de limpiar en la planilla (el script lo reporta al correr): `impacto` tiene valores que no son Limita/Promueve (`SI`, `NO`, `**`, y una frase larga), y `tipo` tiene 59 valores distintos.

### 8. Slider de años compartido
Un único control arriba de Visualizaciones filtra por año **los cinco gráficos y las dos tablas** a la vez. Antes cada explorador traía su propio par de sliders y solo se filtraba a sí mismo.

Piezas:
- **`observatory-hub.html`** pinta el control (`.year-range`): **una sola pista con dos pulgares**, Desde a la izquierda y Hasta a la derecha, más los botones Aplicar y Ver todo. Los límites salen de `meta.json`, que escribe el script.
- **`vega-scripts.html`** guarda todas las vistas en `vistas[]` y empuja `yearMin`/`yearMax` a las que las tengan, más un evento `documentation:years` para las tablas.
- **Los specs**: los sunburst (Vega crudo) llevan dos señales y un dataset `filtrado` intercalado entre `source` y los tres agregados; `objetivos_drilldown` lleva params + un filtro y su data embebida ahora incluye `anio`; a los dos drilldown se les sacó el `bind` para que no dibujen sus sliders viejos.
- **`documentation.js` / `documentation-ai.js`** escuchan `documentation:years`.

**Los sliders no aplican solos: hace falta apretar Aplicar.** Mientras hay cambios pendientes el control toma la clase `year-range--pendiente` y el estado dice «Sin aplicar: X–Y». Dos razones: con 150 años de rango, recalcular en cada paso del arrastre trababa los cinco gráficos, y así se puede fijar Desde y Hasta antes de que se recalcule nada.

**El doble pulgar, y por qué esta vez sí.** El primer intento superponía los dos `<input type=range>` nativos sobre la misma pista. Con el rango 1874–2026 en ~840px un año son ~5px: los dos pulgares (16px) se pisaban en el extremo derecho y era imposible agarrar el que uno quería. Parecía que el gráfico no respondía, pero el slider nunca cambiaba de valor. **Esa idea sigue prohibida**: dos `<input type=range>` superpuestos no sirven, porque el que decide cuál agarrás es el hit-testing del navegador y ahí gana el z-order.

La versión actual (`initYearRangeSlider` en `observatory-hub.js`) no usa inputs superpuestos: los pulgares son divs con `role="slider"` y quien elige cuál responde es `elegirPulgar()`:
- fuera del rango no hay ambigüedad (a la izquierda de Desde mueve Desde, a la derecha de Hasta mueve Hasta);
- adentro gana el más cercano;
- **si los dos valores coinciden devuelve `null`** y la decisión se difiere hasta el primer movimiento del arrastre: para la izquierda es Desde, para la derecha es Hasta. Esto es lo que arregla el caso que mató a la versión vieja — con los dos pulgares apilados en 2026, arrastrar hacia la izquierda vuelve a abrir el rango. Verificado con arrastres reales del mouse.

Los dos `<input type=range>` **siguen existiendo, ocultos** (`.year-range__native`, `tabindex="-1"`, `aria-hidden`): son el contrato con `conectarSliderDeAnios()` en `vega-scripts.html`, que lee `.min`/`.max`/`.value` y escucha `input`. El control custom los escribe y emite `input`; el resto de la cadena no cambió. Por eso también hubo que agregar el `dispatchEvent("input")` en el handler de **Ver todo**: escribía `.value` a mano y los pulgares se quedaban donde estaban.

Teclado en cada pulgar: flechas ±1, PageUp/PageDown ±10, Home/End a los extremos. El `RADIO = 9` del JS tiene que seguir igual al margen negativo del pulgar en el CSS, o los extremos quedan corridos.

Tres cosas que costaron y conviene no re-romper:
1. El panel del sunburst leía `view.data("source")` (sin filtrar). Ahora lee `"filtrado"`.
2. Ese panel **no puede repintarse desde `addSignalListener`**: cuando el listener corre, el dataflow todavía no recalculó los datasets derivados y el panel queda un paso atrás. Se repinta desde `view.__repintarPanel()` después de que resuelve `runAsync()`.
3. El rango vive en `state.years`, **fuera de `state.external`**: `applyExternalFilters` reconstruye ese objeto entero en cada clic sobre un gráfico y se llevaba puesto el rango.

El script del punto 6 solo toca el `value` inicial de esas señales y la data embebida, así que volver a correrlo no deshace nada de esto (verificado: los specs quedan byte a byte iguales).

**Las dos tarjetas de totales también siguen el slider.** Antes eran un número fijo que Hugo calculaba contando filas del CSV. Ahora:
- `observatory-hub.html` calcula además un histograma año→cantidad por dataset (los cuatro: proyectos y leyes de LDE, proyectos y leyes de IA) con `partial "observatory-year-counts.html"`, y lo emite en `data-counts` junto con `data-total`.
- `observatory-hub.js` (`initYearCountCards`) escucha el mismo evento `documentation:years` que las tablas y resuelve el número sumando los baldes del rango.
- **Las filas sin año se suman siempre**, no solo con el filtro abierto. Es lo que hacen el sunburst (`!isValid(datum.anio)`) y la tabla (`Number.isFinite`); si se descartaran, la tarjeta diría menos que las filas listadas abajo. Son 3 filas en `proyectos_clean.csv`, 0 en el resto.
- El histograma sale de un regex y no de partir la línea por comas, porque el año está en la columna 1 en proyectos/leyes y en la 3 en IA. El patrón saltea los campos previos tolerando comillas. Verificado contra el módulo `csv` de Python: los cuatro histogramas dan exacto.
- No se dispara nada al cargar la página: hasta que no se aprieta Aplicar, las tarjetas muestran el total que pintó Hugo.

Al probar el slider desde la consola, ojo con el clamp de `leer()`: si se sube `Desde` por encima de `Hasta` sin foco en el input, la función lo revierte y el rango que se aplica no es el que uno cree. Mover primero `Hasta`.

### 7. De dónde saca los datos cada visualización
Auditado. Todo lo que está publicado sale de los CSV:

| Visualización | Fuente |
|---|---|
| Tarjetas de totales del hub | `readFile` de Hugo sobre los CSV |
| `observatorio_sunburst` + `observatorio_drilldown` | `observatorio_database.json` (generado) |
| `objetivos_drilldown` | datos embebidos en el propio spec (generados) |
| Tabla `documentation` | `fetch` de los CSV en runtime |
| `ia_sunburst` + `ia_drilldown` | `ai_database.json` (en sync con `ai_clean.csv`) |
| Tabla `documentation-ai` | `fetch` de `ai_clean.csv` |
| `observatorio-mes` (boletines) | `readFile` de Hugo sobre los CSV |

**Acoplamiento no obvio:** `documentation.js` filtra la tabla comparando el valor que emite el gráfico contra la columna del CSV. Es una comparación de strings, así que gráfico y CSV tienen que coincidir. Se agregó `fold()` en `documentation.js` (sin mayúsculas ni acentos) para que aguante el colapso de grafías que hace `regenerate_charts.py`; sin eso, clic en «Proyecto de ley» devolvía 971 filas cuando el gráfico decía 1573. `fold()` también mapea «Sin dato» a la celda vacía. Lo que `fold()` **no** salva es la falta de normalización de la taxonomía: por eso el normalizador de CSV no es opcional.

**Archivos muertos: borrados.** Se eliminaron `country_year_explorer.json`, `observatorio_sunburst_hierarchy.json` y los 13 `.svg` de `static/charts/`: ninguna página los referenciaba y traían el snapshot viejo. Están en el historial de git si hacen falta. Quedan solo los 7 archivos vivos de `static/charts/interactive/`.

El shortcode `chart` (`layouts/shortcodes/chart.html`) sigue existiendo pero ya no lo usa ninguna página y no queda ningún SVG. Si nunca se vuelve a usar, se puede borrar también.

### 9. Boletines: el editorial va en el cuerpo, los bullets van como datos
Un boletín es **un solo `.md`** en `content/es/observatorio-legislativo/`. La
cronología país por país vive en el front matter (`paises` → `entradas`), no en
el cuerpo, porque cada bullet es siempre el mismo registro: fecha, tipo,
expediente, link, texto y hasta 3 etiquetas. Como texto suelto las etiquetas no
se pueden filtrar ni traducir y las fechas se tipean a mano.

**El detalle completo está en la sección 10 de `notas_sitio_web_cele.md`.** Lo
que conviene tener presente acá:

- `{{< boletin-paises >}}` **no lleva parámetros**: lee `.Page.Params.paises` de
  su propia página. Por eso no hubo que tocar `single.html` — importa, porque
  ese layout lo usan ~700 páginas.
- El cálculo está en `partials/func/boletin-entradas.html`, que usan la versión
  web y la de email. Si tocás una sola de las dos plantillas, se desincronizan.
- Cada shortcode nuevo tiene su `.email.html` en tablas con estilos inline. En
  esas plantillas, **las pilas de fuentes van sin comillas** (`Fira Sans, Arial,
  …`): con comillas el sanitizador de Go descarta la declaración entera y
  escribe `font-family:ZgotmplZ` en el correo. Mismo motivo que en
  `observatorio-mes.email.html`.
- `exp` se **verifica** contra los CSV, no se lee de ahí. Se prueba la forma
  escrita y la misma sin la etiqueta inicial, porque cada país guarda el
  expediente distinto: Brasil `PL 4113/2026`, Perú `32716` pelado y en una
  columna que se llama `N° de ley`. Sin esa tolerancia, escribir «Ley 32716»
  —que es lo natural— daba un aviso falso.
- Las 17 etiquetas están en `data/etiquetas.yaml`. **No son** la columna
  «Objetivo legítimo» de la matriz (19 categorías, en `objetivos-legitimos.md`).
  Comparten temas, clasifican cosas distintas: no unificarlas sin decidirlo.
- En el CMS los campos cuelgan del ancla `&boletines_fields`, así que existen
  sólo en las colecciones de boletines (ES y EN). No agregarlos a `*posts_fields`.
- `scripts/boletin_desde_doc.py` convierte el documento de Drive del mes al
  `.md`. Reporta lo que no pudo resolver y lo marca con `TODO`; el resultado hay
  que leerlo antes de publicar.
- Los países que reconoce el script salen de `data/paises.yaml` (ver sección 16).

**Los 61 boletines viejos (feb 2021 – feb 2026) también están en este formato**
(ES y EN; los EN son copia en castellano). Venían de WordPress con un bloque
base64 de un mapa, tablas rotas, negritas partidas alrededor de los links y
links a `observatoriolegislativocele.com`, que ya no responde. Al convertirlos:
- **El país de cada entrada es inferido**: la importación de WordPress había
  borrado los encabezados de país (salvo en feb–may 2021). Se dedujo de los
  dominios de los links, los formatos de expediente y nombres propios, forzando
  que cada país sea un bloque contiguo. Puede haber alguna entrada en el país
  equivocado, sobre todo notas regionales (CIDH, SIP, ONU).
- Las etiquetas viejas (texto libre en mayúsculas) se mapearon a los 17 slugs.
  Las que no tienen equivalente (desinformación, honor, ciberseguridad, etc.)
  se mapearon a `libertad-de-expresion` o se descartaron.
- `exp` sólo se completó cuando el número aparece en la matriz; si no, el link
  queda escrito entero en el texto.
- ~40 entradas de feb–may 2021 no tienen `fecha` porque el original no la
  decía: el build las avisa, es esperado.
- Las tablas de estadísticas de arriba (proyectos por país, temas %) quedaron
  como tablas Markdown en el cuerpo, antes de `{{< boletin-paises >}}`.
- Se sacaron las dos imágenes del cuerpo (gráfico de marzo 2021, imagen de
  WhatsApp de mayo 2021), ambas alojadas en el sitio viejo.

### 10. Dominio propio: `celeup.org`
El sitio se publica en **https://celeup.org** (custom domain configurado en
GitHub Pages; el repo sigue llamándose `celedigital.github.io` y GitHub redirige
las URLs viejas de `celedigital.github.io` al dominio nuevo).

Qué se tocó:
- `config.toml` → `baseURL = "https://celeup.org/"`. De ahí salen canonical,
  sitemap, robots.txt y los links absolutos de las plantillas `.email.html`
  (`single.email.html` arma `$base` con `site.BaseURL`).
- `static/CNAME` → `celeup.org`. Con deploy vía Actions el dominio vive en la
  configuración del repo, no en este archivo, pero se deja como red de seguridad
  por si alguna vez se vuelve a publicar desde una rama.
- `.github/workflows/hugo.yml` → el build es `hugo --minify` a secas. **Se sacó
  el `--baseURL "${{ steps.pages.outputs.base_url }}/"`**: mientras GitHub no
  termina de emitir el certificado del dominio propio, esa salida puede venir
  como `http://`, y el sitio se publicaba con canonical y sitemap en http.
- Los dos posts `sexta-edicion-del-taller-regional-...` (ES y EN) tenían un link
  absoluto a `celedigital.github.io`; ahora apuntan a `celeup.org`.

Lo que **no** se cambia: `repo: CELEdigital/celedigital.github.io` y
`site_domain: celedigital.netlify.app` en `static/admin/config.yml`. El primero
es el nombre del repositorio y el segundo es el proxy de OAuth de Netlify para el
CMS — ninguno de los dos es el dominio del sitio, y tocarlos rompe el login del
admin.


### 11. Niñez / Children (antes «Prohibiciones e incentivos»): mapa de bloques

**Nombre visible: «Niñez» / «Children»** (dic. 2026). Sólo cambió lo que se lee
—`title` de las dos páginas, `$bansLabel` en `observatory-hub.html` y la etiqueta
del bloque en `static/admin/index.html`—. Las URLs, los archivos y los
identificadores (`bans-nudges`, `bn_*`) siguen igual. En EN la URL sale del
título, así que la página lleva `slug: bans-and-nudges`: sin eso pasa a
`/children/` y se rompen los links que ya circulan.

El bloque (`layouts/partials/bans-nudges.html` + `static/data/bans-nudges.js` +
`assets/css/components/bans-nudges.css`) tiene un treemap **debajo de los
filtros**, entre la franja de distribución y la lista. Un control «Agrupar por»
elige qué se cuenta, y son dos vistas distintas:

- **Por jurisdicción** (la de entrada): regiones anidadas, **una celda por
  instrumento**, color por estado. Es el mapa de dónde está cada norma; un clic
  en una celda abre su ficha.
- **Por región, tipo, mecanismo, estado u origen de la definición**: **un bloque
  por categoría, sin celdas**. El área y el tono son la cantidad, y el bloque
  lleva el nombre y el total. Un clic aplica esa categoría como filtro y otro
  clic la saca. Cuenta, no lista.

Las dos dibujan el mismo array `visible`, así que los filtros y la agrupación se
combinan (Europa + agrupar por mecanismo = 5 bloques).

- Las dimensiones están en `DIMENSIONS`: cada una dice cómo agrupar, cómo se
  llama la categoría y qué `<select>` toca el clic. `tier` es la excepción:
  muestra los cuatro tipos de fuente pero el filtro tiene dos valores, así que
  `filterValue()` aplica el grupo (oficial / secundaria).
- El color de las vistas agregadas es una **rampa de la paleta del sitio**:
  crema `--base-bg` → amarillo `--cele-yellow` → ámbar quemado. Acá el color es
  la cantidad, no una categoría. La excepción es agrupar por estado, que usa la
  paleta semántica de siempre. Dos cosas decididas y no accidentales: el
  amarillo va en 0,62 y no en el medio, porque repartido en partes iguales la
  mitad de los bloques salían amarillo pleno y el mapa gritaba más que la
  página; y la rampa se queda en la familia cálida a propósito, porque verde,
  rojo y azul ya son estados en la franja que está justo arriba.
- La tinta o el blanco de la etiqueta salen de la **luminancia** del paso, con
  el corte en 0,25: es el punto donde las dos opciones empatan, o sea el mejor
  piso de contraste posible en una rampa continua (3,5:1 en el peor paso, con
  negrita y halo; 6:1 o más en todos los tamaños de bloque reales).
- El reparto lo hace `squarify()` (Bruls, Huizing & van Wijk): sin él los
  bloques salen como tiras. Las separaciones son huecos de superficie, no
  bordes: un borde sobre un bloque de 8px se come el bloque.
- **Las cajas tienen que ser `box-sizing: border-box`.** El script escribe el
  rectángulo exacto en `width`/`height`; con content-box el padding de la
  etiqueta la agranda 8px y el nombre se sale del bloque, encima del vecino.
- Las etiquetas se **miden**, no se estiman (`fitLabel`): primero baja el cuerpo
  hasta 9px, después saca la parte prescindible —el total en la vista anidada,
  el nombre en las agregadas— y recién ahí rota. Dos trampas ya pisadas: hay que
  mirar el desborde de los **hijos** del label, porque el nombre es un flex item
  que se encoge y desborda adentro; y de esos hijos hay que mirar **sólo el
  ancho**, porque el alto de una línea redondea para arriba y borraba etiquetas
  enteras que entraban perfecto.
- En la vista anidada la etiqueta se ancla en la celda más grande, no en el
  centro: centrada sobre dos celdas, el hueco que las separa cruza el texto y
  parece tachado.
- El tooltip necesita `.bn-map__tip[hidden] { display: none; }`, porque
  `display: grid` le gana a la regla del navegador para `[hidden]`.
- **No tiene leyenda propia**: la clave de colores de la vista anidada y de la
  de estados es la leyenda de la franja (`bn-strip-legend`), que queda justo
  arriba y además trae los totales.
- El reparto depende del ancho: hay un `ResizeObserver` que lo rehace. Al
  probarlo desde la consola, ojo con que en una pestaña en segundo plano no
  corren ni `requestAnimationFrame` ni el observer, y parece que estuviera roto;
  y con que el LiveReload de `hugo server` puede recargar la página en medio de
  un script y dar lecturas incoherentes.
- `static/data/bans_nudges.json` lo genera `build_bans_nudges_site.py` en otro
  proyecto: no editarlo a mano. El partial, el JS y el CSS sí son del sitio.

### 12. Hub del Taller: flyer, fecha, subtítulo y subsecciones
El hub `/taller/` (`layouts/partials/workshop-hub.html`) lee del front matter de
`content/es/taller/_index.md` (y su espejo `content/en/workshop/_index.md`):

| Campo | Qué es |
|---|---|
| `flyer` | Ruta dentro de `static/` (hoy `/flyers/placa2026.jpg`). Si queda vacío, no se dibuja nada |
| `flyer_alt` | Texto alternativo del flyer; si falta, usa el título |
| `location` | Lugar. Se imprime **antes** de la fecha, como «lugar \| fecha» |
| `event_date` | Fecha (y hora) de la edición en curso. **No usar `date`**: es un campo reservado de Hugo |
| `subtitle` | Lema de la edición. Lleva el subrayado rojo del sitio |

El header quedó como en el resto de los hubs: columna de texto (título, fecha,
subtítulo, description) y la ilustración de `image` a la derecha.

**El flyer no va adentro del header.** Es un `<figure>` suelto entre
`</header>` y las subsecciones, así que cae debajo de la franja crema y justo
arriba de «Agenda», a ancho completo (tope 62rem). Ya se probó meterlo en el
header, debajo del título: ahí queda encajonado en la columna de texto y, para
que ocupe el ancho, hay que sacarlo —y sacar el `<h1>`— del
`div.section-hub__header-text` y hacerlos filas propias del grid, lo que además
obliga a repetirles a mano el padding lateral de los breakpoints de 900px y
600px. No hace falta: fuera del header no necesita nada de eso.

Debajo del header hay una subsección fija, **Agenda**, antes de la barra de
años. Su cuerpo sale del parámetro `agenda` del mismo `_index.md` y acepta
markdown; si está vacío muestra el programa (`program*.md`) o, si no hay,
«Próximamente.» / «Coming soon.». Hubo una segunda, **Participantes**, que se
sacó a pedido (nov. 2026) porque sólo mostraba «Próximamente».

La barra de años lleva encima un **`<h1>` «Ediciones anteriores»** / «Past
editions» (clases `section-hub__title workshop-hub__editions-title`). Lleva la
tipografía del título del hub y la **misma franja crema a ancho completo que el
header** (`#f6f2e9`, con un filete de 6px en `--cele` arriba; mismo truco de márgenes negativos y mismos breakpoints de
900px y 600px), para que marque el corte entre la edición en curso y el
archivo. Es un `h1` a pedido, así que la página tiene dos: el título de la
sección y éste. Agenda sigue siendo `h2`. Quedó envuelta junto con él en un `section.workshop-hub__editions`
para que el título y la barra compartan el espaciado en vez de separarse con el
`gap: 2rem` del grid del hub. Envolverla es inofensivo: `workshop-hub.js` busca
los links y los paneles con `querySelectorAll` sobre `.workshop-hub` entera, no
sobre el padre de la barra (verificado: el toggle de años sigue andando).

Ojo con dos cosas:
- La lista de subsecciones está codificada en `$infoBlocks` dentro del partial,
  con el nombre del parámetro y el título por idioma. Agregar otra es
  sumar una entrada ahí.
- Esto es el **hub**, no las ediciones. Cada año sigue leyendo su propio
  `subtitle`/`description` desde `workshop-subhub-content.html`; ese camino no
  se tocó.

El CSS está arriba de `assets/css/components/workshop-hub.css`.

**Programa de la edición en curso.** En ES la edición 2026 no tiene carpeta
de año: vive en la raíz del hub, y su programa es `content/es/taller/program2026.md`.
Es **una tabla por día** (`### Jueves 29 de octubre`) con columnas
`Horario | Track 1: … | Track 2: … | Track 3: …`, una fila por franja horaria.
Salió de unir dos fuentes: el documento de sesiones (descripciones y
bibliografía) y `tracks.md` (horarios y tracks). Convenciones de las celdas:
- Sesión: `<details><summary><strong>Título</strong><em>Personas</em></summary>Descripción</details>`.
  Sin descripción, sólo `<strong>Título</strong><em>Personas</em>`.
  En la descripción, `<br><br>` separa párrafos y
  `<strong>Bibliografía sugerida:</strong><br>• …<br>• …` se dibuja como lista.
- Fila con contenido **sólo en el Track 1** y `-` en los demás = ocupa el ancho
  completo. Si el título empieza con `SESIÓN PLENARIA #n:` va con franja crema y
  filete rojo; si empieza con `Evento abierto:`, ese prefijo pasa a rótulo.
- Texto sin `<strong>` (Almuerzo, Pausa para el café, Registro) = fila de pausa,
  chica y gris.
- Ojo con los links que traen `\(` `\)` del export de Google Docs: dentro de la
  tabla la barra termina codificada como `%5C` y el link se rompe. Escribir
  `%28` y `%29`.

Dos piezas de código:
- `workshop-hub.html` toma los `program*.md` sueltos al lado de `_index.md` y
  los muestra como cuerpo de **Agenda** cuando el parámetro `agenda` está vacío.
- `layouts/_default/_markup/render-table.html` convierte **sólo esas tablas** en
  la grilla (`div.programa`): encabezado con los tracks, una fila por franja, y
  debajo de 1000px los tracks se apilan y cada sesión muestra el suyo. Cualquier
  otra tabla del sitio —incluidos los programas de ediciones anteriores, que
  siguen con `workshop-tables.js`— sale igual que antes (verificado comparando
  el build completo: sólo cambian las dos páginas del programa).
- Cada sesión lleva `style="--col: N"` con la columna de su track, así que un
  track vacío (`-`) en una franja paralela deja el hueco en su lugar en vez de
  correr las sesiones siguientes a la izquierda. Debajo de 1000px se ignora.
- El desborde de la franja de las plenarias es con `box-shadow`, no con márgenes
  negativos: entre 900 y 1330px el hub no tiene margen lateral y un margen
  negativo generaba scroll horizontal.

El hub además tiene márgenes laterales propios en pantallas chicas y entre
900 y 1330px: los hubs le sacan el padding a `main.container` y antes todo lo que
estaba debajo del header quedaba pegado al borde.

Cuando la edición termine, el programa pasa a su carpeta de año
(`taller/2026/program2026.md`) y desde ahí se ve como tabla común.

### 13. Boletines viejos: dos migraciones y cuál quedó
Los 61 boletines viejos se migraron **dos veces**, en paralelo: una en local
(la de la sección 9) y otra en el remoto con `scripts/migrar_boletines_viejos.py`.
El merge del 28/09/2026 (`989962e`) commiteó los 122 archivos (ES + EN) con
marcadores de conflicto y el build se cayó. **Quedó la versión local**
(`7c4ce66`), más estos arreglos:

- **Cuerpo**: se conservan las tablas históricas de proyectos por país y temas,
  tal como se publicaron. **No** se usa `{{< observatorio-mes >}}` en los
  boletines viejos (eso era de la versión del script).
- **Colas de etiquetas**: ~100 entradas todavía tenían las etiquetas viejas en
  mayúsculas pegadas al final del texto («… ciudadanía. SEGURIDAD NACIONAL»).
  Se sacaron con `separar_cola()` del script y se sumaron a `etiquetas` (máx. 3);
  las que no tienen slug se descartaron, con el mismo criterio de `ALIAS`.
- **Entradas pegadas**: 38 entradas juntaban dos o tres noticias
  («… LIBERTAD DE EXPRESION 24/01 El Tribunal Supremo…»). Se partieron en ese
  corte: cada trozo se lleva las etiquetas que tenía detrás, y la fecha `dd/mm`
  si la había (si no, hereda la de la entrada).
- **Países**: 20 entradas cambiaron de país tras revisarlas una por una (entre
  otras: Salta/La Rioja → Argentina, Lasso → Ecuador, la comisión chilena contra
  la desinformación → Chile, ley de ONG → Paraguay). La que queda dudosa es la
  del balance regional de la SIP en abril 2023, que sigue en Guatemala.
- Se borraron restos de HTML (`/span>`) y espacios de ancho cero.

`migrar_boletines_viejos.py` sigue en el repo, pero **no volver a correrlo**
sobre estos archivos: saltea los que ya tienen `paises`, y su salida pegaba más
entradas que la local y dejaba links a `observatoriolegislativocele.com`.

Siguen valiendo: las entradas de feb–jun 2021 sin `fecha` (avisos esperados del
build), `exp` sólo cuando el expediente está en la matriz, y que desinformación
no tiene slug.

### 14. Galería de imágenes en posts: `{{< galeria >}}`
`{{< galeria carpeta="img/galerias/NOMBRE" pie="…" columnas="3" >}}` muestra
todas las imágenes de esa carpeta de `static/` (jpg, jpeg, png, webp, gif,
avif), en orden alfabético: numerar los archivos con ceros (`01-`, `02-`…).
- La lista sale de `partials/func/galeria-fotos.html`, compartido por
  `galeria.html` y `galeria.email.html` (tabla de 2 columnas, URLs absolutas).
- Carpeta inexistente o vacía = aviso en el build, no error.
- `paginar="true"` (y `por_pagina`, default 12) muestra la grilla de a páginas.
  Lo hace el JS: sin JS se ven todas, el visor recorre todas las fotos y al
  cerrarlo la grilla salta a la página de la última vista. El email no pagina.
- Visor: `static/data/galeria.js` (un `<dialog>` compartido, flechas, Esc).
  Sin JS cada miniatura es un link a la imagen. CSS en `galeria.css`.
- Las miniaturas son las imágenes originales con `loading="lazy"`: Hugo no
  procesa imágenes de `static/`, así que conviene subirlas ya achicadas
  (~1600px de ancho).
- En el CMS es el bloque «Galería de imágenes».

### 15. «Inteligencia Artificial y Libertad de Expresión» (Regulación y tecnología)
Página suelta `content/es/temas/regulacion-y-tecnologia/ia-y-libertad-de-expresion.md`
con encabezado de hub, un `h1` «Mapeo temático» y un mapa de cajas interactivo.

- **Se enruta con `layout: ia-mapa`** → `layouts/_default/ia-mapa.html`. No pasa
  por `single.html`. No tiene `placements`, así que no aparece en los bloques del
  hub.
- **Los datos están en `data/mapa_ia.yaml`**: ejes > subtemas > temas (con un
  cuarto nivel opcional) + `conexiones`. Salen de `static/files/mapa.pdf`, leídos
  de los **vectores** del PDF (texto y líneas punteadas, con PyMuPDF), no a ojo.
  Son 10 conexiones. Una conexión puede apuntar a un subtema entero (`vigilancia`),
  como en el PDF. Si el PDF cambia, se actualiza el YAML; los ids tienen que ser
  únicos.
- **Partials:** `ia-mapa.html` arma el índice inverso nodo → conexiones;
  `ia-mapa-tema.html` es recursivo; `ia-mapa-marca.html` dibuja el número de
  temas vinculados. Sin JS se lee como listas anidadas.
- **JS:** `static/data/ia-mapa.js`. Un clic resalta y dibuja conectores SVG; un
  chip de la leyenda resalta la conexión entera; hover = vista previa; Esc o un
  clic en el fondo limpian. El `ResizeObserver` rehace los conectores. Debajo de
  600px no hay conectores.
- **CSS:** `assets/css/components/ia-mapa.css`. Trampa ya pisada: el `:not()` de
  la regla que apaga cuenta en la especificidad, así que las reglas que
  re-encienden repiten `.ia-mapa__tema…:not(…)`. Se apagan hojas y títulos, nunca
  cajas, porque un hijo no puede volver a opacidad 1 dentro de un padre apagado.
- **Links en hubs de tema: `hub_links`.** Es un front matter nuevo de
  `section-hub.html`: lista de `{label, url}` que se dibuja como la barra del
  Observatorio (`observatory-links`). Cada link aparece sólo si la página existe
  en ese idioma.
- **Versión EN:** `content/en/temas/regulacion-y-tecnologia/ai-and-freedom-of-expression.md`,
  con `url: /en/topics/regulation-and-technology/ai-and-freedom-of-expression/`.
  La URL va explícita porque el hub EN también la lleva; sin eso saldría bajo
  `/en/temas/…`. Comparte `translationKey` con la ES. Las etiquetas EN están en
  el mismo YAML (`titulo_en`, `nombre_en`); si falta una, se muestra la española.
  La única frase que arma el JS («se conecta con» / «is linked to») viene en
  `data-txt-conecta`.

### 16. Países monitoreados: `data/paises.yaml`
Desde noviembre de 2026, con IPANDETEC, el Observatorio sigue **16 países**: los
9 originales más Costa Rica, Cuba, El Salvador, Honduras, Nicaragua, Panamá y
República Dominicana. Los datos de los nuevos se cargan en **las mismas pestañas
de la planilla**. Gráficos, tablas, tarjetas y `observatorio-mes` toman los países
de los CSV, así que no hubo que tocar JS ni partials para que aparezcan.

`data/paises.yaml` es la lista única (`es` = grafía canónica de la planilla, `en`,
y `solo_ia: true` para Bolivia, que existe en `ai_clean.csv` pero no se monitorea
en proyectos/leyes ni en los boletines). La leen:
- **`actualizar_observatorio.py`**: el paso 2 lleva la columna `País` a la grafía
  canónica cuando sólo difiere en mayúsculas, tildes o espacios («Panama» →
  «Panamá»). Sin eso el país queda partido en dos en los gráficos y el filtro de la
  tabla, que compara strings, no lo encuentra. También en `normalizar_filas()`, para
  que las novedades no marquen cambios falsos. Lo que no está en la lista se reporta
  como `pais_desconocido`. Al final de cada corrida imprime los países monitoreados
  que todavía no tienen filas: sirve para ver cuándo empieza a entrar la carga nueva.
- **`boletin_desde_doc.py`**: reconoce los `## PAÍS` del documento. Un H2 entre
  países que no está en la lista **se reporta y se descarta**. Antes sus bullets se
  pegaban en silencio al país anterior: pasó con Cuba, Panamá y RD en noviembre de
  2026.
- **`boletin-entradas.html`**: `warnf` si un boletín usa un `pais` que no está.

El `select` de país del CMS (`static/admin/config.yml`) es una **copia a mano**,
porque el CMS no puede leer `data/`. Un país nuevo va en los dos lados.

`objetivos_drilldown.json` colorea por país: pasó de `tableau10` a `tableau20`,
porque con más de 10 países los colores se repetían. El script no toca el
`scheme`. Los sunburst ya usaban `tableau20`.

Los países sin novedades en el mes se nombran en una frase del editorial, no como
bloques vacíos.

### 17. Header con elementos de palermo.edu/cele
De https://www.palermo.edu/cele/ se tomaron la franja negra, los dos logos, la
tipografía y el comportamiento de los menús. **El fondo del header sigue siendo el
rojo del sitio** (`var(--cele)`), a pedido. Los menús son los de este sitio.
- **Franja negra** (`partials/header-topbar.html`): va **arriba de todo**, antes de
  la franja roja de redes (`social-icons-section.html`), en `baseof.html`. Tiene
  email y teléfono, que salen de `[params]` en `config.toml` (`contact_email`,
  `contact_phone`, `contact_phone_tel`). Debajo de 1070px no se muestra, como en la
  UP.
- **Logos**: `static/img/logo_up_filete.png` (enlaza a `up_url`) y, al lado, el
  logo actual del CELE (`params.logo` = `img/logo_cele.svg`). El de la UP es una
  copia a 330px de `static/logos/logo-UP-con-filete.png` (el original pesa 500 KB
  y mide 5686px): cuadrado negro con filete blanco, opaco. Si cambia el original,
  regenerar con `sips -Z 330`. Se dejó de usar el SVG `logo_up.svg` porque no tiene
  filete: el cuadrado negro llega al borde y sobre rojo no se ve ningún marco.
  Cada `.site-logo` lleva `padding: 8px`. Alto: 110px, 92px en escritorio angosto
  y 62px en móvil; el header deja más padding abajo (1,5rem) que arriba.
- **Menú de primer nivel**: Hind, blanco, sin mayúsculas. El hover es **el del
  sitio viejo**: recuadro blanco con texto rojo (`var(--cele)`), también en el ítem
  abierto. **Sin subrayado**, decidido (se probó y se descartó). Como ya
  no hay `text-transform: uppercase`, los nombres del menú ES en `config.toml` van
  con mayúscula inicial («Temas», «Observatorio legislativo»).
- **Desplegables y panel móvil, como en la UP**: blancos, con filete rojo arriba,
  separadores `#eee`, texto `#444` y hover con fondo `#eaeaea` y texto rojo
  `#cb1a20`. El panel lateral móvil también es blanco.
- **Búsqueda**: una lupa al final del menú despliega el campo. Mismo
  `<form action=/posts/ ?q=>` que antes. Sin JS (`html.no-js`) el campo se ve
  siempre; en el panel móvil también.
- **No se copiaron** los botones «Inscripción» / «Más información» (admisión de la
  UP) ni el Google Translate (el sitio tiene ES/EN propios).
- **Hind** está autoalojada en `static/fonts/Hind-*-latin.woff2` (SIL OFL, sólo el
  subconjunto latino) con `@font-face` propio. Es la **única** fuente del sitio con
  `@font-face`: Inter, Jost y Source Sans se nombran en el CSS pero no se cargan, y
  el navegador cae a lo que tenga instalado.
- CSS: `assets/css/components/site-header.css`. Las reglas viejas del header se
  sacaron de `layout.css`. El JS de los desplegables y del panel móvil no cambió;
  `observatory-hub.js` mide `.site-header` en vivo para el offset del scroll.


### 18. Footer: réplica del de palermo.edu/cele
`layouts/partials/footer.html` + `assets/css/components/footer.css` copian el
`#footer.dark` de https://www.palermo.edu/cele/ con las medidas del original
(contenedor de 1170px, fondo `#333`, Hind 14px `#ccc`, títulos de 18px en
mayúsculas, franja inferior `rgba(0,0,0,.2)`). El HTML del footer de la UP **sólo
aparece si se pide la página con un user agent de navegador**: a un scraper le
llega sin footer.
- **Columnas**: Universidad de Palermo (Informes: Av. Córdoba 3501, (5411)
  4964-4600, informes@palermo.edu) · CELE (de `params.contact_*`) · Secciones ·
  Solicitar información.
- **Secciones** apunta a **este sitio**, no a palermo.edu/cele: Facultad de Derecho
  (UP) + los ítems de primer nivel de `Menus.main` + el hijo «Contacto»/«Contact».
  Sigue al idioma solo.
- **Solicitar información** no copia el formulario de admisión de la UP (manda
  datos personales al sistema de inscripción de la UP). Es un botón al formulario
  real, `palermo.edu/form_ins.html`. Decidido.
- **Franja inferior, completa por decisión del usuario**: QR de Data Fiscal (AFIP)
  de la Fundación UP, con el mismo link `qr.afip.gob.ar/?qr=…` que la UP;
  Términos/Privacidad de la UP; «Todos los derechos reservados. Fundación
  Universidad de Palermo.»; Botón de arrepentimiento / Libro de quejas / Defensa
  del Consumidor (páginas de la UP). Si la UP cambia el QR, hay que copiar el
  `qr=` nuevo de su footer.
- **Redes de la UP** (TikTok, Instagram, LinkedIn, YouTube, X, Facebook, WhatsApp
  de Informes), Facebook incluido. Son los PNG de la UP, en pares gris/blanco
  (`static/img/up-footer/`): la caja de 56px tiene `overflow: hidden` y el hover
  sube el par, igual que el original. No se copió el botón flotante «Chateá con
  Informes» ni el «volver arriba».
- Los textos de interfaz tienen versión EN; los nombres de los links de defensa
  del consumidor quedan en castellano, porque son figuras legales argentinas.
- Se sacó de `layout.css` una regla vieja `.site-footer { opacity: .8 }` que
  apagaba todo el footer.

---

## Convenciones importantes

| Cosa | Regla |
|------|-------|
| Dominio | `celeup.org` (custom domain de GitHub Pages). `baseURL` en `config.toml` + `static/CNAME`; el workflow ya no pisa el baseURL |
| Hub de temas | Siempre `hub: temas/SLUG` — con prefijo `temas/` |
| Bloques disponibles | `destacado`, `ultimas_noticias_analisis`, `publicaciones`, `eventos` |
| `issues` | Etiquetas temáticas para filtros: `Erosión democrática`, `Plataformas`, `Regulación y tecnología`, `Violencias`. (El antiguo `Empresas y DDHH` se subsumió en `Plataformas`; su tema `temas/empresas-y-derechos-humanos` redirige a `temas/plataformas` vía alias.) |
| Países | `data/paises.yaml` (16 + Bolivia sólo IA). Copia en el `select` del CMS |
| `content_type` | Campo de formato del post. Valores usados: `blog`, `mesa`, `boletin` |
| Etiquetas de boletín | Slugs de `data/etiquetas.yaml` (17). Distintas de «Objetivo legítimo» |
| CSS de boletines | `assets/css/components/boletin.css` (registrado en `head.html`) |
| Traducción automática ES→EN | `scripts/make_en_stubs.py` (workflow `en-stub.yml`). **Los shortcodes nunca se traducen**: se reemplazan por tokens antes de DeepL y, si alguno no vuelve idéntico, el post queda como borrador sin traducir. Un borrador en ES genera un borrador en EN. No crea EN si ya existe: editar el ES no actualiza el EN |
| JS del observatorio | Está en `static/data/observatory-hub.js` (no en `assets/`) |
| CSS del observatorio | `assets/css/components/observatory-hub.css` |

---

## Tareas pendientes
_(actualizar a medida que se completen)_

- [ ] Traducir el boletín de julio 2026 al EN y cargar el de junio 2026.
- [ ] Verificar visualmente que el panel Mesas funciona bien en el build de Hugo.
- [ ] Decidir si agregar las mismas mesas al equivalente EN (`content/en/`).
- [ ] Traducir "Objetivos legítimos" al EN (`content/en/observatorio-legislativo/legitimate-aims.md`).
- [ ] Decidir dónde van los 9 valores de objetivo legítimo sin mapear (ver sección 5).
- [ ] Limpiar en los CSV los valores de `¿Limita o promueve el discurso?` que no son Limita/Promueve (`SI`, `NO`, `**`).
- [ ] Decidir si `objetivos_drilldown` debería contar los objetivos secundarios (`--all-objetivos`).
