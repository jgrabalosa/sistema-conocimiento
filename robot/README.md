# El robot de conocimiento

Un programa en Python que corre cada noche en tu PC con Windows. Lee tus subrayados (Zotero y los dictados de papel), manda los capítulos terminados a la API de Anthropic **por lotes** y escribe el resultado en tu bóveda de Obsidian: subrayados limpios, ideas, feedback, conceptos y mapas. Por Telegram te hace la pregunta de la mañana, el repaso espaciado y el examen semanal.

**El modelo propone; el código escribe y aplica las barreras.**

- Cómo instalarlo, paso a paso: [`docs/guia/06-instalar-el-robot.md`](../docs/guia/06-instalar-el-robot.md).
- Qué hace cada noche y por qué: [`docs/por-que/el-robot-por-dentro.md`](../docs/por-que/el-robot-por-dentro.md).
- Configuración: [`docs/referencia/configuracion.md`](../docs/referencia/configuracion.md).

## Qué hay aquí

| Pieza | Dónde |
|---|---|
| Configuración (rutas, topes de gasto, modelos, horas, trabajos encendidos) | `config.toml` |
| La pasada de la noche: pausa, bloqueo, modo «acumulando», registro | `robot_conocimiento/noche.py` |
| La prueba mínima y los errores de la API | `robot_conocimiento/api.py` |
| El modo «acumulando» (sin saldo o en el tope) | `robot_conocimiento/acumulando.py` |
| Coste de cada petición, `consumos.csv` y los topes | `robot_conocimiento/consumos.py` |
| El bot de Telegram: aviso de la mañana, repaso, órdenes | `robot_conocimiento/bot.py`, `telegram.py` |
| Zotero (copia de la base, solo lectura) y los capítulos de los PDF | `zotero.py`, `pdf.py` |
| Dictados de papel, avance por libro, fichas | `material.py`, `avance.py`, `libros.py` |
| Peticiones, esquemas JSON, lote y escritura con barreras | `peticiones.py`, `lote.py`, `escribir.py` |
| Repaso FSRS, examen semanal y modo estudio | `repaso.py`, `examen.py`, `estudio.py` |
| Mantenimiento: conceptos, pensadores, mapas, relacionados, Canvas | `mantenimiento.py` |
| Los prompts (versionados: su resumen va a `consumos.csv`) | `prompts/` |
| Instalador de Windows (entorno, tests y tareas programadas) | `windows/instalar.ps1` |
| Tests (con una bóveda, un Zotero, un PDF y una API falsos) | `tests/` |

## Claves

Solo en **variables de entorno de usuario de Windows**. Nunca en `config.toml`, en la bóveda, en el chat ni en el repositorio:

| Variable | Qué es |
|---|---|
| `ANTHROPIC_API_KEY_CONOCIMIENTO` | La clave de la API (mejor de un espacio de trabajo propio con límite de gasto) |
| `TELEGRAM_TOKEN_CONOCIMIENTO` | El token de tu bot de Telegram |
| `TELEGRAM_CHAT_ID` | El número de tu chat con el bot (el bot solo te contesta a ti) |

## Órdenes

Desde la carpeta `robot`, en PowerShell:

```powershell
.\.venv\Scripts\python -m robot_conocimiento estado              # cómo está todo
.\.venv\Scripts\python -m robot_conocimiento noche --simular     # la noche sin gastar ni escribir
.\.venv\Scripts\python -m robot_conocimiento noche               # la noche de verdad
.\.venv\Scripts\python -m robot_conocimiento prueba-api --simular
.\.venv\Scripts\python -m robot_conocimiento prueba-api          # gasta una fracción de céntimo
.\.venv\Scripts\python -m robot_conocimiento probar-telegram     # te manda un mensaje de prueba
.\.venv\Scripts\python -m robot_conocimiento probar-acumulando   # entra a propósito en «acumulando»
.\.venv\Scripts\python -m robot_conocimiento bot                 # el bot (lo lanza la tarea)
.\.venv\Scripts\python -m pytest -q                              # los tests
```

## Parar

- **Un rato:** crea la nota `99 Sistema/API/PAUSA` en la bóveda (vale desde el móvil) o escribe `/pausa` al bot. `/seguir` para volver.
- **Del todo:** `powershell -ExecutionPolicy Bypass -File .\windows\instalar.ps1 -Desactivar`.

## Dónde escribe

- **En la bóveda:** fichas de libros, ideas, conceptos, autores, mapas, `20 Áreas/Estudio/` y `99 Sistema/API/` (registro, consumos, estado y banco del repaso). Nunca borra nada ni toca `.obsidian/`, `40 Referencias` ni el subrayado en bruto.
- **Fuera de la bóveda** (en esta carpeta, sin subir a GitHub): `datos/` (copia de Zotero, resultados, bloqueos, estado del bot) y `logs/`.
