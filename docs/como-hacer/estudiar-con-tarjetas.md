# Estudiar una asignatura con tarjetas

El **modo estudio** es para apuntes de clase u oposiciones: subrayas y el robot hace tarjetas de pregunta y respuesta. Sin ideas, fichas, feedback ni píldoras.

1. En `config.toml`, deja `estudio = true` en `[trabajos]`.
2. En Zotero, dentro de la colección `Estudio`, crea una subcolección por asignatura y mete ahí los PDF (cada PDF, un tema).
3. Subraya como siempre.

Cada noche, con los subrayados nuevos, el robot escribe tarjetas en `20 Áreas/Estudio/Tarjetas/<asignatura>.md`. Puedes corregirlas o borrarlas: manda el fichero.

## Por Telegram

| Orden | Qué hace |
|---|---|
| `/repaso estudio` o `/repaso <asignatura>` | Una tanda de tarjetas |
| `/examen <asignatura> <AAAA-MM-DD>` | Modo examen hasta esa fecha: sus tarjetas primero y más retención |
| `/resumen <asignatura>` | Esa noche, un resumen en `20 Áreas/Estudio/Resúmenes/` |

Las tarjetas entran en el repaso diario, pero no en el examen semanal.
