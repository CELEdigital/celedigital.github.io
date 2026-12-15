#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Actualiza todo el Observatorio, de la planilla de Google a los gráficos.

    python3 scripts/actualizar_observatorio.py

Hace, en orden:

  1. DESCARGA   las planillas de Google y las limpia -> static/data/*.csv
  2. NORMALIZA  la columna «Objetivo legítimo» de los CSV según la taxonomía
                de content/es/observatorio-legislativo/objetivos-legitimos.md
  3. GENERA     los JSON que leen los gráficos

Los tres pasos tienen que correr juntos. El filtro cruzado de la tabla
(`documentation.js`) compara el valor que emite el gráfico contra la columna del
CSV, así que si se regenera el JSON sin normalizar el CSV (o al revés), hacer
clic en una porción del sunburst deja de devolver filas.

Opciones:
    --sin-descarga    saltea el paso 1 y trabaja con los CSV que ya están en
                      disco (para reprocesar sin volver a bajar todo).
    --solo-descarga   baja los CSV y no toca nada más.
    --dry-run         no escribe nada, solo informa.
    --todos-objetivos cuenta también los objetivos secundarios en
                      objetivos_drilldown (ver nota más abajo).
    --detalle         lista completas las novedades (por defecto se recortan
                      a 30 filas por categoría).
    --reportes DIR    carpeta del reporte de errores (default: reportes/).

En cada corrida se escribe «reportes/Reportes de error AAAA-MM-DD.md»: lo que
tienen que corregir quienes cargan las planillas (fechas ilegibles, años que
faltan o no son un año, países vacíos o fuera de data/paises.yaml, objetivos fuera de la taxonomía,
«¿Limita o promueve?» con otro valor, encabezados cambiados, filas caídas), con
un link a cada celda. Sin descarga no hay números de fila: se identifica cada
registro por país y número. Con --dry-run no se escribe.

Al final de cada corrida con descarga se informan las novedades: filas nuevas,
modificadas (con las columnas que cambiaron) y que ya no están, comparando lo
bajado contra el CSV que había en disco, o sea contra la corrida anterior.

Las tres pestañas están configuradas en GOOGLE_SHEETS; el paso 1 hace también
toda la limpieza (columnas auxiliares, filas de relleno, sí/no, fechas a ISO),
así que lo que queda en static/data/*.csv es directamente lo publicable.

Reemplaza a normalize_objetivos.py, regenerate_charts.py y a la descarga que
vivía aparte en observatorio_matriz/build_matriz_csv.py.
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import io
import json
import pathlib
import re
import sys
import unicodedata
import urllib.request

REPO = pathlib.Path(__file__).resolve().parent.parent
DATA = REPO / "static/data"
CHARTS = REPO / "static/charts/interactive"


# ─────────────────────────────────────────────────────────────────────────────
# 1. DESCARGA Y LIMPIEZA
# ─────────────────────────────────────────────────────────────────────────────
# Dos planillas: una con proyectos y leyes, otra con las normas de IA.
# Para cada destino hace falta el id de la planilla y el gid de la pestaña.
#
#   id  : docs.google.com/spreadsheets/d/ ESTO /edit#gid=...
#   gid : ...#gid= ESTO   (la pestaña; la primera suele ser gid=0)
#
# Las planillas tienen que ser visibles con el link ("cualquiera con el enlace
# puede ver"): el endpoint gviz no manda credenciales.
PLANILLA_LDE = "1OMiqjPYh8SXjhy_4rP-W9XjewoTxF15wH8awbUk73K8"  # Matriz LibExp
PLANILLA_IA = "18XJ6_OpfN4sN-osRMx9ChwtitndIjHM5VEN041Zgb7k"   # Matriz de IA

GOOGLE_SHEETS = {
    "proyectos_clean.csv": {"id": PLANILLA_LDE, "gid": "870209020", "perfil": "lde"},
    "leyes_clean.csv":     {"id": PLANILLA_LDE, "gid": "1261135058", "perfil": "lde"},
    "ai_clean.csv":        {"id": PLANILLA_IA,  "gid": "145452991", "perfil": "ia"},
}

# Se usa /export y no /gviz/tq: gviz infiere un tipo por columna y devuelve
# vacías las celdas que no encajan, así que en las columnas mixtas se come los
# datos (en «Año» de proyectos: 1608 celdas con dato en vez de 2362).
EXPORT_URL = "https://docs.google.com/spreadsheets/d/{id}/export?format=csv&gid={gid}"

# Lo que baja de Sheets no sirve tal cual: hay columnas auxiliares, filas de
# relleno y respuestas escritas de diez maneras. Cada perfil describe cómo se
# limpia su planilla. El resultado es lo que espera el paso 2 (normalización de
# objetivos legítimos), así que download -> normalizar -> generar tiene que
# correr en ese orden.
#
#   si_no          par (sí, no) con el que se escriben las respuestas booleanas
#   si_no_prefijo  normaliza además el sí/no inicial de respuestas anotadas
#                  ("Sí, penales" -> "Si, penales")
#   renombrar      renombres de columna, para que el nombre publicado no dependa
#                  de cómo se llame la columna en la planilla
#   claves         una fila necesita al menos una de estas con dato para valer
#   canonicos      grafía canónica de una columna, comparada sin acentos ni caso
PERFILES = {
    "lde": {
        "si_no": ("SI", "NO"),
    },
    "ia": {
        "si_no": ("Si", "No"),
        "si_no_prefijo": True,
        "renombrar": {"Año radicación": "Año"},
        "claves": ("Número", "Objeto", "Autor"),
        "canonicos": {"Tipo": ("Proyecto de ley", "Ley")},
    },
}

# Columnas auxiliares que no forman parte del dataset publicado.
COLUMNAS_FUERA = {"Archivo en Drive", "Nota de descarga"}

# Columnas que tienen que quedar en ISO (YYYY-MM-DD). Se aplica por nombre, así
# que da igual en qué planilla aparezcan.
COLUMNAS_FECHA = {
    "Fecha de sanción",
    "Fecha de derogación o modificación",
    "Fecha de entrada",
    "Fecha de caducidad",
}

VACIOS = {"N/A", "NA", "N/D", "S/D", "-", "--"}
SI_TOKENS = {"SI", "SÍ", "S", "YES"}
NO_TOKENS = {"NO", "N", "NOT"}

# Fechas guardadas como número de serie de Sheets (celdas que quedaron con
# formato numérico). El rango acotado evita confundir un año suelto con fecha.
EPOCA_SHEETS = dt.date(1899, 12, 30)
SERIE_MIN, SERIE_MAX = 20000, 60000   # 1954-10-03 .. 2064-04-05

MESES = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10,
    "noviembre": 11, "diciembre": 12,
}


def limpiar_celda(v: str) -> str:
    v = re.sub(r"\s+", " ", (v or "").replace("\r", " ").replace("\n", " ")).strip()
    return "" if v.upper() in VACIOS else v


def limpiar_si_no(v: str, perfil: dict) -> str:
    si, no = perfil["si_no"]
    plano = v.upper().rstrip(".")
    if plano in SI_TOKENS:
        return si
    if plano in NO_TOKENS:
        return no
    if perfil.get("si_no_prefijo"):
        # Respuestas anotadas ("Sí, penales"): se normaliza solo el sí/no
        # inicial, para que no queden dos variantes de la misma respuesta.
        m = re.match(r"(sí|si|no)(?=\W)", v, re.IGNORECASE)
        if m:
            return (si if plegar(m.group(1)) == "si" else no) + v[m.end():]
    return v


def limpiar_canonico(v: str, opciones: tuple) -> str:
    if not v:
        return v
    return next((o for o in opciones if plegar(o) == plegar(v)), v)


def _iso(a: int, m: int, d: int):
    if not (1 <= m <= 12 and 1 <= d <= 31 and 1000 <= a <= 2999):
        return None
    return f"{a:04d}-{m:02d}-{d:02d}"


def a_iso(v: str):
    """Fecha suelta -> ISO. None si no se puede parsear (se deja el original)."""
    if not v:
        return ""
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        return v
    if re.fullmatch(r"\d{5}", v) and SERIE_MIN <= int(v) <= SERIE_MAX:
        return (EPOCA_SHEETS + dt.timedelta(days=int(v))).isoformat()

    # 20/08/1997, 5/3/2012, 06/07/15 -- día/mes/año, con la salvedad de que
    # algunas filas vienen cargadas como mes/día/año (p. ej. "4/21/21").
    m = re.fullmatch(r"(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})", v)
    if m:
        p, s, a = (int(g) for g in m.groups())
        a = a if a >= 100 else 2000 + a   # no hay siglo XX con dos dígitos
        return _iso(a, s, p) or _iso(a, p, s)

    # "2 de junio de 2026", "18 DE NOVIEMBRE DE 1970"
    m = re.fullmatch(r"(\d{1,2})\s+de\s+([a-záéíóúñ]+)\s+de\s+(\d{4})", v, re.I)
    if m:
        d, mes, a = m.groups()
        if MESES.get(plegar(mes)):
            return _iso(int(a), MESES[plegar(mes)], int(d))

    # 23/032018 -- separador faltante por error de tipeo.
    m = re.fullmatch(r"(\d{2})/(\d{2})(\d{4})", v)
    if m:
        d, mes, a = (int(g) for g in m.groups())
        return _iso(a, mes, d)
    return None


def repite_encabezado(valores: list, encabezado: list) -> bool:
    """True si toda celda con dato repite el nombre de su propia columna.

    La pestaña «Matriz» de la planilla de IA arrastra ~800 filas de relleno que
    son el encabezado copiado hacia abajo, a veces recortado («Tema» en la
    columna «Tema 3») o ampliado («Test tripartito de la sanción»).
    """
    con_dato = [(h, v) for h, v in zip(encabezado, valores) if v]
    if not con_dato:
        return False
    return all(plegar(h).startswith(plegar(v)) or plegar(v).startswith(plegar(h))
               for h, v in con_dato)


def limpiar(filas: list, perfil: dict) -> tuple:
    """(encabezado, filas limpias, reporte). No reordena ni deduplica."""
    crudo = filas[0]
    renombrar = perfil.get("renombrar", {})
    quedan = [i for i, h in enumerate(crudo)
              if h.strip() and h.strip() not in COLUMNAS_FUERA]
    encabezado = [renombrar.get(crudo[i].strip(), crudo[i].strip()) for i in quedan]

    faltan = [c for c in perfil.get("claves", ()) if c not in encabezado]
    if faltan:
        raise SystemExit(f"faltan las columnas clave {faltan}: "
                         "¿les cambiaron el nombre en la planilla?")
    i_claves = [encabezado.index(c) for c in perfil.get("claves", ())]
    i_fechas = [i for i, h in enumerate(encabezado) if h in COLUMNAS_FECHA]
    i_canon = {i: perfil["canonicos"][h] for i, h in enumerate(encabezado)
               if h in perfil.get("canonicos", {})}

    salida, vacias, relleno, sin_clave, sin_fecha = [], 0, 0, 0, []
    # Número de fila en la planilla de cada fila que queda (la 1 es el
    # encabezado), para que el reporte de errores pueda señalar la celda.
    filas_hoja, sin_clave_filas = [], []
    for n_hoja, fila in enumerate(filas[1:], start=2):
        v = [limpiar_celda(fila[i]) if i < len(fila) else "" for i in quedan]
        if not any(v):
            vacias += 1
            continue
        if repite_encabezado(v, encabezado):
            relleno += 1
            continue
        if i_claves and not any(v[i] for i in i_claves):
            sin_clave += 1
            sin_clave_filas.append(n_hoja)
            continue
        v = [limpiar_si_no(x, perfil) for x in v]
        for i, opciones in i_canon.items():
            v[i] = limpiar_canonico(v[i], opciones)
        for i in i_fechas:
            iso = a_iso(v[i])
            if iso is None:
                sin_fecha.append((encabezado[i], v[i]))
            else:
                v[i] = iso
        salida.append(v)
        filas_hoja.append(n_hoja)

    return encabezado, salida, {"vacias": vacias, "relleno": relleno,
                                "sin_clave": sin_clave, "sin_fecha": sin_fecha,
                                "filas_hoja": filas_hoja, "col_hoja": quedan,
                                "sin_clave_filas": sin_clave_filas}


# ── Novedades: qué cambió respecto de la corrida anterior ───────────────────
# La línea de base es el CSV que está en disco antes de pisarlo, o sea lo que
# dejó la última corrida. Una fila se identifica por país + número; con eso se
# separan las altas de las modificaciones. La matriz tiene números repetidos
# (p. ej. varios proyectos mexicanos con el mismo expediente), así que primero
# se descartan las filas idénticas y recién después se aparean por clave.
IDENTIDAD = {
    "proyectos_clean.csv": {"clave": ("País", "N° de expediente"), "texto": "Extracto"},
    "leyes_clean.csv":     {"clave": ("País", "N° de ley"),        "texto": "Extracto"},
    "ai_clean.csv":        {"clave": ("País", "Número"),           "texto": "Objeto"},
}
MAX_DETALLE = 30   # filas listadas por categoría si no se pide --detalle


def normalizar_filas(filename: str, encabezado: list, cuerpo: list) -> list:
    """Copia de las filas con objetivos y país ya normalizados (como en el paso 2).

    El CSV en disco ya pasó por el paso 2 y lo recién bajado todavía no: sin
    esto, cada objetivo o país escrito con otra grafía en la planilla aparecería
    como una modificación.
    """
    idxs = ([i for i, h in enumerate(encabezado) if "bjetivo" in h]
            if filename in COLUMNAS_OBJETIVO else [])
    i_pais = encabezado.index(COLUMNA_PAIS) if COLUMNA_PAIS in encabezado else None
    if not idxs and i_pais is None:
        return cuerpo
    salida = []
    for fila in cuerpo:
        fila = list(fila)
        for i in idxs:
            if i < len(fila) and fila[i].strip():
                fila[i] = normalizar_objetivo(fila[i])[0]
        if i_pais is not None and i_pais < len(fila) and fila[i_pais].strip():
            fila[i_pais] = normalizar_pais(fila[i_pais])[0]
        salida.append(fila)
    return salida


def comparar(filename: str, previas: list, encabezado: list, cuerpo: list) -> dict:
    """{'altas': [...], 'bajas': [...], 'cambios': [(fila, [(col, antes, ahora)])]}"""
    ident = IDENTIDAD.get(filename, {"clave": (), "texto": ""})
    viejo_enc, viejas = previas[0], previas[1:]
    comunes = [h for h in encabezado if h in viejo_enc]

    def como_dict(enc, fila):
        return {h: (fila[i] if i < len(fila) else "") for i, h in enumerate(enc)}

    def firma(d):
        return tuple(d.get(h, "") for h in comunes)

    def key(d):
        return tuple(plegar(d.get(c, "")) for c in ident["clave"])

    nuevas = [como_dict(encabezado, f) for f in cuerpo]
    viejas = [como_dict(viejo_enc, f) for f in viejas]

    # 1. Filas idénticas en las dos versiones: no cambiaron.
    pendientes = collections.Counter(firma(d) for d in viejas)
    solo_nuevas = []
    for d in nuevas:
        if pendientes[firma(d)]:
            pendientes[firma(d)] -= 1
        else:
            solo_nuevas.append(d)
    solo_viejas = []
    for d in viejas:
        if pendientes[firma(d)]:
            pendientes[firma(d)] -= 1
            solo_viejas.append(d)

    # 2. Lo que queda se aparea por país + número.
    por_clave = collections.defaultdict(list)
    for d in solo_viejas:
        por_clave[key(d)].append(d)
    altas, cambios = [], []
    for d in solo_nuevas:
        candidatas = por_clave.get(key(d)) if any(key(d)) else None
        if not candidatas:
            altas.append(d)
            continue
        # entre varias con la misma clave, la que difiere en menos columnas
        antes = min(candidatas, key=lambda v: sum(v.get(h) != d.get(h) for h in comunes))
        candidatas.remove(antes)
        dif = [(h, antes.get(h, ""), d.get(h, "")) for h in comunes
               if antes.get(h, "") != d.get(h, "")]
        cambios.append((d, dif))
    bajas = [d for lista in por_clave.values() for d in lista]
    return {"altas": altas, "bajas": bajas, "cambios": cambios, "ident": ident}


def _etiqueta(d: dict, ident: dict) -> str:
    partes = [d.get(c, "").strip() for c in ident["clave"]]
    partes = [p for p in partes if p] or ["(sin país ni número)"]
    anio = d.get("Año", "").strip()
    return " · ".join(partes) + (f" ({anio})" if anio else "")


def _corto(s: str, n: int) -> str:
    s = (s or "").strip()
    return s if len(s) <= n else s[:n - 1] + "…"


def informar_novedades(novedades: dict, detalle: bool) -> None:
    print("\nNovedades respecto de la corrida anterior")
    if not novedades:
        print("  (no hubo descarga: nada que comparar)")
        return
    tope = None if detalle else MAX_DETALLE
    recortado = False

    def listar(items, render):
        nonlocal recortado
        for it in items[:tope]:
            print(render(it))
        if tope is not None and len(items) > tope:
            recortado = True
            print(f"      (+{len(items) - tope} más)")

    for filename, nov in novedades.items():
        if nov is None:
            print(f"  {filename}: no había CSV anterior; todo es nuevo")
            continue
        ident = nov["ident"]
        a, c, b = len(nov["altas"]), len(nov["cambios"]), len(nov["bajas"])
        if not (a or c or b):
            print(f"  {filename}: sin cambios")
            continue
        print(f"  {filename}: {a} nuevas, {c} modificadas, {b} que ya no están")
        if a:
            print("    Nuevas:")
            listar(nov["altas"], lambda d: f"      + {_etiqueta(d, ident)} — "
                                           f"{_corto(d.get(ident['texto'], ''), 80)}")
        if c:
            print("    Modificadas:")
            # Un cambio masivo (una columna reescrita entera en la planilla) se
            # ve mejor como resumen por columna que fila por fila.
            por_col = collections.Counter(h for _, dif in nov["cambios"] for h, _, _ in dif)
            if c > 5:
                print("      columnas tocadas: " + ", ".join(
                    f"{h} ({n})" for h, n in por_col.most_common()))

            def render_cambio(it):
                d, dif = it
                cols = "; ".join(f"{h}: «{_corto(x, 30)}» → «{_corto(y, 30)}»"
                                 for h, x, y in dif[:3])
                if len(dif) > 3:
                    cols += f"; (+{len(dif) - 3} columnas)"
                return f"      ~ {_etiqueta(d, ident)}: {cols}"
            listar(nov["cambios"], render_cambio)
        if b:
            print("    Ya no están en la planilla:")
            listar(nov["bajas"], lambda d: f"      - {_etiqueta(d, ident)} — "
                                           f"{_corto(d.get(ident['texto'], ''), 80)}")
    if recortado:
        print("  (listas recortadas; correr con --detalle para verlas completas)")


# ── Reporte de errores para quienes cargan las planillas ────────────────────
# Lo que el script no puede arreglar solo (una fecha ilegible, un año que falta,
# un objetivo fuera de la taxonomía) termina en reportes/Reportes de error
# AAAA-MM-DD.md, con el número de fila y un link a la celda de la planilla. Si
# se corre dos veces el mismo día, el reporte se reescribe con lo último.
REPORTES = REPO / "reportes"

NOMBRES_PLANILLA = {
    "proyectos_clean.csv": "Matriz de libertad de expresión · Proyectos",
    "leyes_clean.csv":     "Matriz de libertad de expresión · Leyes",
    "ai_clean.csv":        "Matriz de IA",
}

COLUMNA_IMPACTO = "¿Limita o promueve el discurso?"
IMPACTOS_VALIDOS = {"limita", "promueve", "limita/promueve"}
ANIO_MIN = 1800

# Qué se le pide a quien corrige, por tipo de problema. El orden es el del reporte.
PROBLEMAS = {
    "fecha_ilegible": ("Fechas que no se pudieron leer",
                       "Escribir la fecha sola, como DD/MM/AAAA. Las aclaraciones van en "
                       "otra columna; si hay varias fechas, dejar la más reciente."),
    "fecha_imposible": ("Fechas que no existen",
                        "Revisar día y mes (p. ej. 31 de junio o 30 de febrero)."),
    "anio_falta": ("Filas sin año",
                   "Completar el año. Sin año la fila no se puede filtrar en los gráficos."),
    "anio_invalido": ("Años que no son un número de cuatro cifras",
                      "Escribir sólo el año (p. ej. 2024), sin texto ni rangos."),
    "anio_rango": ("Años fuera de rango",
                   f"El año tiene que estar entre {ANIO_MIN} y el año próximo."),
    "pais_falta": ("Filas sin país", "Completar el país."),
    "pais_desconocido": ("Países fuera de la lista del Observatorio",
                         "Escribir el país como figura en la lista de países monitoreados "
                         "(p. ej. «República Dominicana», «Panamá»). Si es un país nuevo, "
                         "avisar al equipo del sitio."),
    "objetivo": ("Objetivos legítimos fuera de la taxonomía",
                 "Usar una de las categorías de «Objetivos legítimos» del sitio. "
                 "Si ninguna sirve, avisar al equipo del sitio en vez de inventar una."),
    "impacto": ("«¿Limita o promueve el discurso?» con otro valor",
                "Escribir Limita, Promueve o Limita/Promueve."),
}


def _letra_columna(i: int) -> str:
    """0 -> A, 25 -> Z, 26 -> AA."""
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def _md(s: str) -> str:
    """Escapa lo que rompe una celda de tabla Markdown."""
    return (s or "").replace("\\", "\\\\").replace("|", "\\|").strip()


class Reporte:
    def __init__(self):
        self.problemas: list[dict] = []
        self.avisos: dict[str, list[str]] = collections.defaultdict(list)
        self.con_filas: set[str] = set()   # archivos revisados con nros. de fila

    def aviso(self, filename: str, texto: str) -> None:
        self.avisos[filename].append(texto)

    def problema(self, filename, tipo, fila_hoja, col_hoja, registro, columna, valor):
        self.problemas.append({"archivo": filename, "tipo": tipo, "fila": fila_hoja,
                               "col": col_hoja, "registro": registro,
                               "columna": columna, "valor": valor})

    def __len__(self):
        return len(self.problemas) + sum(len(v) for v in self.avisos.values())

    def _celda(self, filename: str, p: dict) -> str:
        if p["fila"] is None:
            return "—"
        cfg = GOOGLE_SHEETS.get(filename)
        if not cfg or p["col"] is None:
            return str(p["fila"])
        celda = f"{_letra_columna(p['col'])}{p['fila']}"
        url = (f"https://docs.google.com/spreadsheets/d/{cfg['id']}/edit"
               f"#gid={cfg['gid']}&range={celda}")
        return f"[{celda}]({url})"

    def markdown(self, fecha: str) -> str:
        out = [f"# Reportes de error {fecha}", "",
               "Problemas encontrados en las planillas del Observatorio Legislativo al "
               "actualizar el sitio. Se generan con `scripts/actualizar_observatorio.py`; "
               "cada corrida reescribe el reporte del día.", ""]
        if not len(self):
            out += ["**Sin errores.** No hay nada que corregir en las planillas.", ""]
            return "\n".join(out)

        por_archivo = collections.defaultdict(list)
        for p in self.problemas:
            por_archivo[p["archivo"]].append(p)
        archivos = [f for f in NOMBRES_PLANILLA if f in por_archivo or f in self.avisos]

        out += ["## Resumen", "", "| Planilla | Problemas |", "|---|---:|"]
        for f in archivos:
            out.append(f"| {NOMBRES_PLANILLA[f]} | "
                       f"{len(por_archivo[f]) + len(self.avisos.get(f, []))} |")
        out.append("")

        for f in archivos:
            out += [f"## {NOMBRES_PLANILLA[f]}", ""]
            cfg = GOOGLE_SHEETS.get(f)
            if cfg:
                out += [f"Planilla: <https://docs.google.com/spreadsheets/d/{cfg['id']}"
                        f"/edit#gid={cfg['gid']}>", ""]
            if f not in self.con_filas:
                out += ["> Esta corrida no bajó la planilla (se usó el CSV del sitio), así "
                        "que no hay números de fila: buscar cada registro por país y número.",
                        ""]
            for aviso in self.avisos.get(f, []):
                out.append(f"- **Atención:** {aviso}")
            if self.avisos.get(f):
                out.append("")

            for tipo, (titulo, pedido) in PROBLEMAS.items():
                items = sorted((p for p in por_archivo[f] if p["tipo"] == tipo),
                               key=lambda p: (p["fila"] or 0, p["columna"]))
                if not items:
                    continue
                out += [f"### {titulo} ({len(items)})", "", pedido, "",
                        "| Celda | Registro | Columna | Valor actual |",
                        "|---|---|---|---|"]
                for p in items:
                    valor = f"`{_md(p['valor'])}`" if p["valor"] else "*(vacía)*"
                    out.append(f"| {self._celda(f, p)} | {_md(p['registro'])} | "
                               f"{_md(p['columna'])} | {valor} |")
                out.append("")
        return "\n".join(out)

    def escribir(self, carpeta: pathlib.Path, dry_run: bool) -> pathlib.Path:
        fecha = dt.date.today().isoformat()
        destino = carpeta / f"Reportes de error {fecha}.md"
        if not dry_run:
            carpeta.mkdir(parents=True, exist_ok=True)
            destino.write_text(self.markdown(fecha), encoding="utf-8")
        return destino


def revisar_filas(reporte: Reporte, filename: str, encabezado: list, cuerpo: list,
                  filas_hoja: list | None = None, col_hoja: list | None = None) -> None:
    """Anota en el reporte los problemas de cada fila.

    Corre sobre lo que se baja (con número de fila de la planilla) o, si no hubo
    descarga, sobre el CSV en disco (sin número de fila).
    """
    ident = IDENTIDAD.get(filename, {"clave": (), "texto": ""})
    idx = {h: i for i, h in enumerate(encabezado)}
    i_objetivos = [idx[c] for c in COLUMNAS_OBJETIVO.get(filename, []) if c in idx]
    i_fechas = [i for h, i in idx.items() if h in COLUMNAS_FECHA]
    anio_max = dt.date.today().year + 1
    if filas_hoja is not None:
        reporte.con_filas.add(filename)

    for n, fila in enumerate(cuerpo):
        celda = (lambda i: fila[i].strip() if i is not None and i < len(fila) else "")
        d = {h: celda(i) for h, i in idx.items()}
        registro = " · ".join(d.get(c, "") for c in ident["clave"] if d.get(c)) \
            or _corto(d.get(ident["texto"], ""), 60) or "(sin datos de identificación)"
        fila_hoja = filas_hoja[n] if filas_hoja else None

        def anotar(tipo, columna, valor):
            col = col_hoja[idx[columna]] if col_hoja is not None else None
            reporte.problema(filename, tipo, fila_hoja, col, registro, columna, valor)

        if "Año" in idx:
            anio = d["Año"]
            if not anio:
                anotar("anio_falta", "Año", anio)
            elif not re.fullmatch(r"\d{4}", anio):
                anotar("anio_invalido", "Año", anio)
            elif not ANIO_MIN <= int(anio) <= anio_max:
                anotar("anio_rango", "Año", anio)

        if "País" in idx and not d["País"]:
            anotar("pais_falta", "País", "")
        elif "País" in idx and not normalizar_pais(d["País"], filename)[1]:
            anotar("pais_desconocido", "País", d["País"])

        for i in i_fechas:
            v = celda(i)
            if not v:
                continue
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
                anotar("fecha_ilegible", encabezado[i], v)
                continue
            try:
                dt.date.fromisoformat(v)
            except ValueError:
                anotar("fecha_imposible", encabezado[i], v)

        for i in i_objetivos:
            v = celda(i)
            if v and not normalizar_objetivo(v)[1]:
                anotar("objetivo", encabezado[i], v)

        if COLUMNA_IMPACTO in idx:
            v = d[COLUMNA_IMPACTO]
            if v and plegar(v) not in IMPACTOS_VALIDOS:
                anotar("impacto", COLUMNA_IMPACTO, v)


def descargar(dry_run: bool, novedades: dict | None = None,
              reporte: Reporte | None = None) -> bool:
    """Baja cada pestaña configurada, la limpia y la escribe. False si no hay config.

    Si se pasa `novedades`, deja ahí la comparación de cada CSV contra el que
    había en disco (None si no había archivo anterior).
    """
    if not GOOGLE_SHEETS:
        print("  GOOGLE_SHEETS está vacío: no hay planillas configuradas todavía.")
        print("  (completar el diccionario arriba, o correr con --sin-descarga)")
        return False

    for filename, cfg in GOOGLE_SHEETS.items():
        destino = DATA / filename
        url = EXPORT_URL.format(**cfg)
        with urllib.request.urlopen(url, timeout=120) as resp:
            crudo = resp.read().decode("utf-8")
        if crudo.lstrip().startswith("<"):
            raise SystemExit(
                f"{filename}: Google devolvió HTML en vez de CSV. Casi seguro la "
                "planilla dejó de estar compartida por link: abrila y revisá los permisos.")

        bajadas = list(csv.reader(io.StringIO(crudo, newline="")))
        if len(bajadas) < 2:
            raise SystemExit(f"{filename}: la planilla vino vacía ({len(bajadas)} filas)")

        encabezado, cuerpo, rep = limpiar(bajadas, PERFILES[cfg["perfil"]])
        filas = [encabezado] + cuerpo

        # Se compara contra el CSV actual antes de pisarlo: una caída de filas
        # o un cambio de encabezados casi siempre es un error de la planilla
        # (pestaña equivocada, filtro puesto), no un dato nuevo.
        if novedades is not None:
            novedades[filename] = None
        if destino.exists():
            previas = leer_csv_crudo(destino)
            if novedades is not None and previas:
                novedades[filename] = comparar(
                    filename, previas, encabezado,
                    normalizar_filas(filename, encabezado, cuerpo))
            if previas and previas[0] != filas[0]:
                nuevas = set(filas[0]) - set(previas[0])
                faltan = set(previas[0]) - set(filas[0])
                print(f"  ¡OJO! {filename}: cambiaron los encabezados")
                if nuevas:
                    print(f"        nuevas en la planilla: {sorted(nuevas)}")
                if faltan:
                    print(f"        ya no están: {sorted(faltan)}")
                if reporte is not None:
                    partes = []
                    if nuevas:
                        partes.append("columnas nuevas: " + ", ".join(
                            f"«{h}»" for h in sorted(nuevas)))
                    if faltan:
                        partes.append("columnas que ya no están: " + ", ".join(
                            f"«{h}»" for h in sorted(faltan)))
                    reporte.aviso(filename, "cambiaron los encabezados respecto de la "
                                  "corrida anterior (" + ("; ".join(partes) or "orden") +
                                  "). Si no fue a propósito, restaurar el nombre original.")
            caida = len(previas) - len(filas)
            if caida > 0:
                print(f"  ¡OJO! {filename}: {caida} filas menos que el CSV actual")
                if reporte is not None:
                    reporte.aviso(filename, f"la planilla tiene {caida} filas menos que en "
                                  "la corrida anterior. Revisar que no haya un filtro "
                                  "puesto ni filas borradas por error.")

        if not dry_run:
            escribir_csv_crudo(destino, filas)
        print(f"  {filename}: {len(cuerpo)} filas")
        detalle = []
        if rep["vacias"]:
            detalle.append(f"{rep['vacias']} vacías")
        if rep["relleno"]:
            detalle.append(f"{rep['relleno']} de relleno")
        if rep["sin_clave"]:
            detalle.append(f"{rep['sin_clave']} sin columna clave")
        if detalle:
            print(f"        filas descartadas: {', '.join(detalle)}")
        if reporte is not None:
            if rep["sin_clave_filas"]:
                claves = ", ".join(f"«{c}»" for c in PERFILES[cfg["perfil"]]["claves"])
                filas_txt = ", ".join(str(n) for n in rep["sin_clave_filas"][:40])
                if len(rep["sin_clave_filas"]) > 40:
                    filas_txt += f" (+{len(rep['sin_clave_filas']) - 40} más)"
                reporte.aviso(filename, f"{rep['sin_clave']} filas tienen datos pero "
                              f"ninguna de las columnas {claves}, así que no se publican "
                              f"(filas {filas_txt}).")
            revisar_filas(reporte, filename, encabezado, cuerpo,
                          rep["filas_hoja"], rep["col_hoja"])
        if rep["sin_fecha"]:
            vistas = sorted({f"[{c}] {v}" for c, v in rep["sin_fecha"]})
            print(f"        {len(rep['sin_fecha'])} fechas que no pude pasar a ISO "
                  "(quedaron con el texto original):")
            for t in vistas[:5]:
                print(f"          {t[:90]}")
            if len(vistas) > 5:
                print(f"          (+{len(vistas) - 5} más)")
    return True


# ─────────────────────────────────────────────────────────────────────────────
# 2. NORMALIZACIÓN DE PAÍSES Y OBJETIVOS LEGÍTIMOS
# ─────────────────────────────────────────────────────────────────────────────
# Los países monitoreados viven en data/paises.yaml, que también leen
# boletin_desde_doc.py y el build de Hugo. La columna «País» se lleva a la
# grafía de ese archivo cuando sólo difiere en mayúsculas, tildes o espacios:
# «Panama» y «Panamá» partirían el país en dos en los gráficos, y el filtro de
# la tabla (documentation.js) compara strings. Lo que no está en la lista no se
# toca y se reporta.
PAISES_YAML = REPO / "data" / "paises.yaml"
COLUMNA_PAIS = "País"
ARCHIVO_IA = "ai_clean.csv"


def leer_paises() -> tuple[dict[str, str], set[str]]:
    """({clave: grafía canónica}, {canónicos que sólo valen en IA}).

    Se parsea a mano, como etiquetas.yaml en boletin_desde_doc.py, para no
    depender de PyYAML.
    """
    bloques: list[dict] = []
    for linea in PAISES_YAML.read_text(encoding="utf-8").splitlines():
        if not linea.strip() or linea.lstrip().startswith("#"):
            continue
        if not linea.startswith(" "):
            bloques.append({})
        elif bloques:
            k, _, v = linea.strip().partition(":")
            bloques[-1][k.strip()] = v.strip()
    canon, solo_ia = {}, set()
    for b in bloques:
        if not b.get("es"):
            continue
        canon[clave(b["es"])] = b["es"]
        if b.get("solo_ia") == "true":
            solo_ia.add(b["es"])
    if not canon:
        raise SystemExit(f"{PAISES_YAML}: no tiene ningún país")
    return canon, solo_ia


def normalizar_pais(crudo: str, filename: str = ARCHIVO_IA) -> tuple[str, bool]:
    """(valor normalizado, es un país válido para ese archivo).

    Sin `filename` se acepta cualquier país de la lista (sirve para normalizar);
    con un CSV de libertad de expresión, los `solo_ia` cuentan como desconocidos.
    """
    hit = PAISES.get(clave(crudo))
    if not hit:
        return crudo.strip(), False
    return hit, filename == ARCHIVO_IA or hit not in PAISES_SOLO_IA


# Espejo de content/es/observatorio-legislativo/objetivos-legitimos.md.
# Si se edita ese .md hay que editar esto también.
TAXONOMIA = {
    "Discriminación, violencia y discursos de odio": [
        "Discriminación", "Violencia de género", "Violencia", "Discurso de odio",
        "Acoso", "Apología", "Derechos de las mujeres",
        "Instigación al suicidio y autolesión"],
    "Acceso a la información": ["Acceso a la información", "Transparencia"],
    "Libertad de expresión y derechos políticos": [
        "Libertad de expresión", "Libertad de prensa", "Libertad electoral",
        "Derecho a la protesta", "Derecho de reunión", "Seguridad ciudadana"],
    "Libertad de conciencia y de religión": ["Libertad de culto", "Libertad de conciencia"],
    "Honor y reputación": [
        "Honor y reputación", "Derecho al olvido", "Calumnia e injurias",
        "Derecho de rectificación o réplica"],
    "Privacidad y derechos ARCO": ["Privacidad", "Datos personales", "Identidad digital"],
    "DESC": [
        "Derechos laborales", "Discapacidad", "Derecho a la cultura",
        "Participación ciudadana", "Derechos de los pueblos indígenas",
        "Derechos de los terceros", "Salud", "Movimientos sociales", "Trabajo sexual"],
    "Propiedad intelectual": ["Derechos de autor", "Propiedad intelectual"],
    "Derechos del consumidor": ["Publicidad comercial"],
    "Moderación de contenidos y responsabilidad de intermediarios": [
        "Moderación de contenidos", "Responsabilidad de intermediarios",
        "Etiquetado", "Pornografía", "Regulación de medios"],
    "Inteligencia artificial": ["Regular la inteligencia artificial"],
    "Acceso a internet e infraestructura": [
        "Neutralidad de red", "Acceso a internet", "Telecomunicaciones"],
    "Ciberseguridad": ["Delitos informáticos", "Seguridad digital"],
    "Gobierno digital": [
        "Administración de justicia", "Gobierno digital", "Impulsar el contenido nacional"],
    "Moral pública": ["Orden público"],
    "Desinformación": [],
    "Publicidad oficial": [],
    # El .md lista estas dos como términos de Ciberseguridad. Se tratan como
    # categorías propias: son 156 y 434 filas, plegarlas dejaría a
    # Ciberseguridad como un cajón de sastre.
    "Seguridad nacional": [],
    "Derechos de los niños": [],
}

# Variantes que no figuran literalmente en el .md -> entrada de la taxonomía.
ALIAS = {
    "violencia y discursos de odio": "Discriminación, violencia y discursos de odio",
    "no discriminacion": "Discriminación",
    "igualdad y no discriminacion": "Discriminación",
    "hostigamiento": "Acoso",
    "reputacion y honor": "Honor y reputación",
    "derecho a la intimidad": "Privacidad",
    "proteccion de datos personales": "Datos personales",
    "neutralidad de la red": "Neutralidad de red",
    "moderacion de contenido": "Moderación de contenidos",
    "regular la ia": "Regular la inteligencia artificial",
    "regulacion de tecnologias": "Regular la inteligencia artificial",
    "derechos de terceros": "Derechos de los terceros",
    "libertad de reunion y asociacion": "Derecho de reunión",
    "elecciones": "Libertad electoral",
    "derechos politicos": "Libertad de expresión y derechos políticos",
    "promocion de la cultura": "Derecho a la cultura",
    "salud publica": "Salud",
    "defensa del consumidor": "Derechos del consumidor",
    "derechos del consumidor derecho a la informacion": "Derechos del consumidor",
    "desc discapacidad": "Discapacidad",
    "desc salud": "Salud",
    "proteccion de menores": "Derechos de los niños",
    "telecomunicaciones acceso a internet e infraestructura": "Telecomunicaciones",
    "fake news": "Desinformación",
    "propaganda": "Desinformación",
    "opinion publica": "Desinformación",
    "delitos informaticos ciberseguridad por el objetivo declarado de combatir "
    "el uso fraudulento de sim": "Delitos informáticos",
}


def clave(s: str) -> str:
    """Clave de comparación: sin acentos, sin puntuación, en minúsculas."""
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def plegar(s: str) -> str:
    """Como clave() pero conservando la puntuación: solo pliega grafías."""
    s = unicodedata.normalize("NFD", (s or "").strip())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s.lower()).strip()


# clave -> categoría. Las categorías se cargan primero para ganarle a un
# término homónimo (p. ej. «Seguridad nacional»).
PAISES, PAISES_SOLO_IA = leer_paises()

BUSQUEDA = {clave(cat): cat for cat in TAXONOMIA}
for _cat, _terminos in TAXONOMIA.items():
    for _t in _terminos:
        BUSQUEDA.setdefault(clave(_t), _cat)
for _variante, _destino in ALIAS.items():
    assert clave(_destino) in BUSQUEDA, f"alias fuera de la taxonomía: {_destino}"
    BUSQUEDA.setdefault(_variante, BUSQUEDA[clave(_destino)])


def normalizar_objetivo(crudo: str) -> tuple[str, bool]:
    """(valor normalizado, mapeó). Si no mapea devuelve el original."""
    hit = BUSQUEDA.get(clave(crudo))
    return (hit, True) if hit else (crudo.strip(), False)


COLUMNAS_OBJETIVO = {
    "proyectos_clean.csv": ["Objetivo legítimo",
                            "Otros objetivos legítimos (2)",
                            "Otros objetivos legítimos (3)"],
    "leyes_clean.csv": ["Objetivo legítimo",
                        "Objetivo legítimo (2)",
                        "Objetivo legítimo (3)"],
}


def leer_csv_crudo(path: pathlib.Path) -> list[list[str]]:
    return list(csv.reader(io.StringIO(path.read_text(encoding="utf-8"), newline="")))


def escribir_csv_crudo(path: pathlib.Path, filas: list[list[str]]) -> None:
    """Round-trip byte a byte: CRLF, comillas mínimas, sin BOM."""
    buf = io.StringIO(newline="")
    csv.writer(buf, lineterminator="\r\n").writerows(filas)
    path.write_bytes(buf.getvalue().encode("utf-8"))


def normalizar_paises(dry_run: bool) -> None:
    """Paso 2a: la columna País de los tres CSV, a la grafía de data/paises.yaml."""
    for filename in NOMBRES_PLANILLA:
        path = DATA / filename
        if not path.exists():
            continue
        filas = leer_csv_crudo(path)
        encabezado, cuerpo = filas[0], filas[1:]
        if COLUMNA_PAIS not in encabezado:
            print(f"  {filename}: no tiene columna «{COLUMNA_PAIS}»")
            continue
        i = encabezado.index(COLUMNA_PAIS)
        cambios = 0
        for fila in cuerpo:
            if i < len(fila) and fila[i].strip():
                nuevo = normalizar_pais(fila[i])[0]
                if nuevo != fila[i]:
                    fila[i] = nuevo
                    cambios += 1
        # Sólo se escribe si cambió algo: ai_clean.csv no pasa por el paso de
        # objetivos y así no se lo reescribe en cada corrida.
        if cambios and not dry_run:
            escribir_csv_crudo(path, filas)
        print(f"  {filename}: {cambios} países reescritos")


def paises_sin_filas() -> list[str]:
    """Países monitoreados sin ninguna fila en proyectos ni en leyes."""
    presentes = set()
    for filename in COLUMNAS_OBJETIVO:
        path = DATA / filename
        if path.exists():
            presentes |= {(d.get(COLUMNA_PAIS) or "").strip() for d in leer_dicts(filename)}
    return [p for p in PAISES.values() if p not in PAISES_SOLO_IA and p not in presentes]


def normalizar(dry_run: bool) -> collections.Counter:
    sin_mapear: collections.Counter = collections.Counter()
    for filename, columnas in COLUMNAS_OBJETIVO.items():
        path = DATA / filename
        filas = leer_csv_crudo(path)
        encabezado, cuerpo = filas[0], filas[1:]
        idxs = [i for i, h in enumerate(encabezado) if "bjetivo" in h]
        if not idxs:
            raise SystemExit(f"{filename}: no encontré columnas de objetivo legítimo")

        cambios = 0
        for fila in cuerpo:
            for i in idxs:
                if i >= len(fila) or not fila[i].strip():
                    continue
                nuevo, ok = normalizar_objetivo(fila[i])
                if not ok:
                    sin_mapear[fila[i].strip()] += 1
                if nuevo != fila[i]:
                    fila[i] = nuevo
                    cambios += 1

        if not dry_run:
            escribir_csv_crudo(path, filas)
        distintos = {fila[i].strip() for fila in cuerpo for i in idxs
                     if i < len(fila) and fila[i].strip()}
        print(f"  {filename}: {cambios} celdas reescritas, {len(distintos)} valores distintos")
    return sin_mapear


# ─────────────────────────────────────────────────────────────────────────────
# 3. GENERACIÓN DE LOS JSON DE LOS GRÁFICOS
# ─────────────────────────────────────────────────────────────────────────────
FUENTES_LDE = [
    ("Proyectos", "proyectos_clean.csv", {
        "norma": "N° de expediente",
        "estado": "¿Estado parlamentario?",
        "objetivos": COLUMNAS_OBJETIVO["proyectos_clean.csv"],
    }),
    ("Leyes", "leyes_clean.csv", {
        "norma": "N° de ley",
        "estado": "¿Sigue vigente?",
        "objetivos": COLUMNAS_OBJETIVO["leyes_clean.csv"],
    }),
]

# ai_clean.csv -> ai_database.json (mapeo verificado contra el archivo anterior)
CAMPOS_IA = {
    "pais": "País", "anio": "Año", "norma": "Número", "tipo": "Origen",
    "estado": "Estado", "objetivo": "Tema", "impacto": "Test tripartito",
    "resumen": "Objeto", "autor": "Autor", "sanciones": "Incluye sanciones",
    "moderacion": "Regula moderación de contenido",
}


def grafias_canonicas(valores) -> dict[str, str]:
    """{grafía plegada: la más frecuente}. Para las capas sin taxonomía."""
    cuentas: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for v in valores:
        if (v or "").strip():
            cuentas[plegar(v)][v.strip()] += 1
    return {k: c.most_common(1)[0][0] for k, c in cuentas.items()}


def leer_dicts(filename: str) -> list[dict]:
    with open(DATA / filename, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def construir_lde(todos_objetivos: bool):
    crudas = [(ds, cfg, fila) for ds, fn, cfg in FUENTES_LDE for fila in leer_dicts(fn)]

    grafia = {
        "tipo": grafias_canonicas(f.get("Tipo") for _, _, f in crudas),
        "impacto": grafias_canonicas(
            f.get("¿Limita o promueve el discurso?") for _, _, f in crudas),
        "estado": grafias_canonicas(f.get(c["estado"]) for _, c, f in crudas),
    }

    registros, drill, anios = [], [], []
    sin_mapear: collections.Counter = collections.Counter()

    for dataset, cfg, fila in crudas:
        anio_txt = (fila.get("Año") or "").strip()
        anio = int(anio_txt) if anio_txt.isdigit() else None
        if anio is not None:
            anios.append(anio)

        objetivos = []
        for col in cfg["objetivos"]:
            v = (fila.get(col) or "").strip()
            if not v:
                continue
            norm, ok = normalizar_objetivo(v)
            if not ok:
                sin_mapear[v] += 1
            objetivos.append(norm)

        def limpio(campo, valor):
            valor = (valor or "").strip()
            return grafia[campo].get(plegar(valor), valor) if valor else ""

        reg = {
            "pais": (fila.get("País") or "").strip(),
            "anio": anio,
            "dataset": dataset,
            "norma": (fila.get(cfg["norma"]) or "").strip(),
            "tipo": limpio("tipo", fila.get("Tipo")),
            "estado": limpio("estado", fila.get(cfg["estado"])),
            "objetivo": objetivos[0] if objetivos else "",
            "impacto": limpio("impacto", fila.get("¿Limita o promueve el discurso?")),
            "link": (fila.get("Link") or "").strip(),
            "resumen": (fila.get("Extracto") or "").strip(),
        }
        # Sin año se omite la clave: vega-scripts.html filtra con
        # Number.isFinite, y Number(null) === 0 -> mostraría «Rango temporal: 0».
        if anio is None:
            del reg["anio"]
        registros.append(reg)

        for o in (objetivos if todos_objetivos else objetivos[:1]):
            fila_drill = {"País": reg["pais"], "Objetivo legítimo": o, "dataset": dataset}
            # el slider global filtra por año, así que el dato tiene que viajar
            if anio is not None:
                fila_drill["anio"] = anio
            drill.append(fila_drill)

    # Los objetivos que no mapean quedan verbatim; al menos se colapsan sus
    # variantes de mayúsculas («Dignidad» / «DIGNIDAD»).
    grafia_obj = grafias_canonicas([r["objetivo"] for r in registros]
                                   + [d["Objetivo legítimo"] for d in drill])
    for r in registros:
        if r["objetivo"]:
            r["objetivo"] = grafia_obj.get(plegar(r["objetivo"]), r["objetivo"])
    for d in drill:
        d["Objetivo legítimo"] = grafia_obj.get(
            plegar(d["Objetivo legítimo"]), d["Objetivo legítimo"])

    return registros, drill, sin_mapear, anios


def construir_ia():
    registros = []
    for fila in leer_dicts("ai_clean.csv"):
        tipo = (fila.get("Tipo") or "").strip()
        reg = {"pais": "", "anio": None, "dataset": "Proyectos" if
               plegar(tipo).startswith("proyecto") else "Leyes"}
        for jf, col in CAMPOS_IA.items():
            reg[jf] = (fila.get(col) or "").strip()
        anio_txt = reg["anio"] = (fila.get("Año") or "").strip()
        reg["anio"] = int(anio_txt) if anio_txt.isdigit() else None
        if reg["anio"] is None:
            del reg["anio"]
        registros.append(reg)
    return registros


def escribir_json(path: pathlib.Path, payload, dry_run: bool) -> None:
    if not dry_run:
        path.write_text(json.dumps(payload, ensure_ascii=False,
                                   separators=(",", ":")), encoding="utf-8")


def generar(todos_objetivos: bool, dry_run: bool) -> collections.Counter:
    registros, drill, sin_mapear, anios = construir_lde(todos_objetivos)

    escribir_json(CHARTS / "observatorio_database.json", registros, dry_run)
    print(f"  observatorio_database.json : {len(registros)} registros")

    # Solo se reemplaza el bloque de datos embebido; el spec queda igual.
    spec_path = CHARTS / "objetivos_drilldown.json"
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    claves = list(spec.get("datasets", {}))
    if len(claves) != 1:
        raise SystemExit(f"objetivos_drilldown: esperaba 1 dataset, hay {len(claves)}")
    spec["datasets"][claves[0]] = drill
    escribir_json(spec_path, spec, dry_run)
    modo = "todos los objetivos" if todos_objetivos else "solo el primario"
    print(f"  objetivos_drilldown.json   : {len(drill)} filas ({modo})")

    ia = construir_ia()
    escribir_json(CHARTS / "ai_database.json", ia, dry_run)
    print(f"  ai_database.json           : {len(ia)} registros")

    # El slider de años es uno solo para toda la sección Visualizaciones
    # (ver vega-scripts.html). Los specs ya no traen su propio control: los
    # límites viven acá, y el control los lee de meta.json.
    anios_ia = [r["anio"] for r in ia if "anio" in r]
    lo, hi = min(anios + anios_ia), max(anios + anios_ia)
    escribir_json(CHARTS / "meta.json", {"anioMin": lo, "anioMax": hi}, dry_run)
    print(f"  meta.json                  : años {lo}-{hi}")

    # Los specs arrancan con el rango completo; el control los mueve después.
    for nombre in ("observatorio_drilldown.json", "objetivos_drilldown.json",
                   "ia_drilldown.json", "observatorio_sunburst.json",
                   "ia_sunburst.json"):
        path = CHARTS / nombre
        spec = json.loads(path.read_text(encoding="utf-8"))
        tocado = False
        for p in spec.get("params", []) + spec.get("signals", []):
            if p.get("name") == "yearMin" and p.get("value") != lo:
                p["value"] = lo
                tocado = True
            if p.get("name") == "yearMax" and p.get("value") != hi:
                p["value"] = hi
                tocado = True
        if tocado and not dry_run:
            path.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8")
        if tocado:
            print(f"  {nombre:27}: rango inicial -> {lo}-{hi}")

    capas = {c: len({r[c] for r in registros if r[c]})
             for c in ("objetivo", "impacto", "estado", "tipo")}
    print("  valores distintos por capa : "
          + ", ".join(f"{k}={v}" for k, v in capas.items()))

    raros = sorted({r["impacto"] for r in registros if r["impacto"]
                    and plegar(r["impacto"]) not in
                    {"limita", "promueve", "limita/promueve"}})
    if raros:
        print("\n  Impacto fuera de Limita/Promueve (revisar en la planilla):")
        for v in raros:
            print(f"    {v[:90]}")
    return sin_mapear


def informar_reporte(reporte: Reporte, carpeta: pathlib.Path, dry_run: bool) -> None:
    destino = reporte.escribir(carpeta, dry_run)
    try:
        nombre = destino.resolve().relative_to(REPO)
    except ValueError:
        nombre = destino
    cuentas = collections.Counter(PROBLEMAS[p["tipo"]][0] for p in reporte.problemas)
    print("\nReporte de errores para las planillas")
    for titulo, n in cuentas.most_common():
        print(f"  {n:4d}  {titulo}")
    n_avisos = sum(len(v) for v in reporte.avisos.values())
    if n_avisos:
        print(f"  {n_avisos:4d}  avisos generales (encabezados, filas caídas o sin clave)")
    if not len(reporte):
        print("  sin errores")
    print(f"  -> {'se escribiría' if dry_run else 'escrito en'} {nombre}")


# ─────────────────────────────────────────────────────────────────────────────
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Actualiza el Observatorio: planilla -> CSV -> JSON de gráficos.")
    ap.add_argument("--sin-descarga", action="store_true",
                    help="usa los CSV que ya están en disco")
    ap.add_argument("--solo-descarga", action="store_true",
                    help="baja los CSV y no genera nada")
    ap.add_argument("--dry-run", action="store_true", help="no escribe nada")
    ap.add_argument("--todos-objetivos", action="store_true",
                    help="cuenta también los objetivos secundarios en el drilldown")
    ap.add_argument("--detalle", action="store_true",
                    help="lista todas las novedades, sin recortar")
    ap.add_argument("--reportes", type=pathlib.Path, default=REPORTES,
                    help="carpeta del reporte de errores (default: reportes/)")
    args = ap.parse_args(argv)

    novedades: dict = {}
    reporte = Reporte()
    bajado = False
    if not args.sin_descarga:
        print("1/3 Descargando las planillas")
        bajado = descargar(args.dry_run, novedades, reporte)
        if not bajado and not args.solo_descarga:
            print("    -> sigo con los CSV que ya están en disco\n")
    else:
        print("1/3 Descarga salteada (--sin-descarga)")
    if not bajado:
        # Sin descarga se revisa lo que hay en disco, sin números de fila.
        for filename in NOMBRES_PLANILLA:
            if (DATA / filename).exists():
                filas = leer_csv_crudo(DATA / filename)
                revisar_filas(reporte, filename, filas[0], filas[1:])

    if args.solo_descarga:
        if not args.sin_descarga:
            informar_novedades(novedades, args.detalle)
        informar_reporte(reporte, args.reportes, args.dry_run)
        return 0

    print("\n2/3 Normalizando países y objetivos legítimos")
    normalizar_paises(args.dry_run)
    normalizar(args.dry_run)

    print("\n3/3 Generando los JSON de los gráficos")
    sin_mapear = generar(args.todos_objetivos, args.dry_run)

    if sin_mapear:
        print("\nObjetivos sin lugar en la taxonomía (quedaron tal cual):")
        for v, n in sin_mapear.most_common():
            print(f"  {n:3d}  {v}")

    faltan = paises_sin_filas()
    if faltan:
        print(f"\nPaíses monitoreados todavía sin filas en proyectos ni leyes "
              f"({len(faltan)}): {', '.join(faltan)}")

    if not args.sin_descarga:
        informar_novedades(novedades, args.detalle)

    informar_reporte(reporte, args.reportes, args.dry_run)

    print("\nListo." + ("  (dry-run: no se escribió nada)" if args.dry_run else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
