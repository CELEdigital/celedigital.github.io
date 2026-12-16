# Reportes de error 2026-12-16

Problemas encontrados en las planillas del Observatorio Legislativo al actualizar el sitio. Se generan con `scripts/actualizar_observatorio.py`; cada corrida reescribe el reporte del día.

## Resumen

| Planilla | Problemas |
|---|---:|
| Matriz de libertad de expresión · Proyectos | 4 |
| Matriz de libertad de expresión · Leyes | 2 |

## Matriz de libertad de expresión · Proyectos

Planilla: <https://docs.google.com/spreadsheets/d/1OMiqjPYh8SXjhy_4rP-W9XjewoTxF15wH8awbUk73K8/edit#gid=870209020>

### Fechas que no se pudieron leer (1)

Escribir la fecha sola, como DD/MM/AAAA. Las aclaraciones van en otra columna; si hay varias fechas, dejar la más reciente.

| Celda | Registro | Columna | Valor actual |
|---|---|---|---|
| [H2403](https://docs.google.com/spreadsheets/d/1OMiqjPYh8SXjhy_4rP-W9XjewoTxF15wH8awbUk73K8/edit#gid=870209020&range=H2403) | México · Sin número de expediente identificado | Fecha de entrada | `Pendiente` |

### Objetivos legítimos fuera de la taxonomía (3)

Usar una de las categorías de «Objetivos legítimos» del sitio. Si ninguna sirve, avisar al equipo del sitio en vez de inventar una.

| Celda | Registro | Columna | Valor actual |
|---|---|---|---|
| [AG2403](https://docs.google.com/spreadsheets/d/1OMiqjPYh8SXjhy_4rP-W9XjewoTxF15wH8awbUk73K8/edit#gid=870209020&range=AG2403) | México · Sin número de expediente identificado | Otros objetivos legítimos (2) | `Privacidad y protección de datos` |
| [AG2404](https://docs.google.com/spreadsheets/d/1OMiqjPYh8SXjhy_4rP-W9XjewoTxF15wH8awbUk73K8/edit#gid=870209020&range=AG2404) | México · 1620-1PO3-26 | Otros objetivos legítimos (2) | `Privacidad y protección de datos` |
| [AG2405](https://docs.google.com/spreadsheets/d/1OMiqjPYh8SXjhy_4rP-W9XjewoTxF15wH8awbUk73K8/edit#gid=870209020&range=AG2405) | México · 1588-1PO3-26 | Otros objetivos legítimos (2) | `Privacidad y protección de datos` |

## Matriz de libertad de expresión · Leyes

Planilla: <https://docs.google.com/spreadsheets/d/1OMiqjPYh8SXjhy_4rP-W9XjewoTxF15wH8awbUk73K8/edit#gid=1261135058>

### Fechas que no se pudieron leer (1)

Escribir la fecha sola, como DD/MM/AAAA. Las aclaraciones van en otra columna; si hay varias fechas, dejar la más reciente.

| Celda | Registro | Columna | Valor actual |
|---|---|---|---|
| [K385](https://docs.google.com/spreadsheets/d/1OMiqjPYh8SXjhy_4rP-W9XjewoTxF15wH8awbUk73K8/edit#gid=1261135058&range=K385) | Colombia · Decreto / 0660 | Fecha de derogación o modificación | `SI` |

### «¿Limita o promueve el discurso?» con otro valor (1)

Escribir Limita, Promueve o Limita/Promueve.

| Celda | Registro | Columna | Valor actual |
|---|---|---|---|
| [U385](https://docs.google.com/spreadsheets/d/1OMiqjPYh8SXjhy_4rP-W9XjewoTxF15wH8awbUk73K8/edit#gid=1261135058&range=U385) | Colombia · Decreto / 0660 | ¿Limita o promueve el discurso? | `Ambos` |
