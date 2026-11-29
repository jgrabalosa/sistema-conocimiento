# Lo que escribe el robot, y dónde

## En la ficha del libro

Bajo `## Subrayados`, un bloque por capítulo, **en el orden del libro** (`### Capítulo N — Título`, o `####` bajo `### Parte`):

```markdown
### Capítulo 3 — Título del capítulo
*Idea del capítulo:* 2-4 frases con la idea central.
*Tu idea:* tu frase de la pregunta de la mañana (cuando la contestas).

> [estrella] Subrayado limpio. (p. 45) ^c03-s01
> Otro subrayado. (p. 46) ^c03-s02
> [entero] Pasaje completo, tal cual. (p. 47) ^c03-s03

*Tu apunte:* lo que comentaste, tal cual.

**Feedback:** valoración · lo que cubre · hasta 3 huecos con su página · un consejo.
**Sobre tus apuntes:** qué se hizo con cada uno.
```

- Los identificadores `^c03-s01` los pone el código; las ideas enlazan a ellos.
- En papel, las correcciones dudosas llevan «⚠ duda de dictado».
- Una ampliación va al final del bloque, con `*Ampliación (fecha):*`.
- Al terminar el libro: `## Mapa del libro` (Mermaid), `procesado: hecho`, `estado: leido` y `fecha_fin`.
- En PDF, cada noche: `avance` (la página por la que vas).

## Notas nuevas

| Qué | Dónde | Cuándo |
|---|---|---|
| Fichas de libros nuevos | `30 Conocimiento/Libros/` (o `Técnicos/`) | Al ver un PDF nuevo en Zotero o el primer dictado de un libro |
| Ideas (`estado: nueva`, `hecho_por: api`) | `30 Conocimiento/Ideas/` | Al procesar un capítulo |
| Conceptos y pensadores que faltan | `30 Conocimiento/Conceptos/` y `Autores/` | Mantenimiento |
| Borrador de Canvas | junto al concepto | Cuando un concepto pasa de 5 ideas |
| Tarjetas y resúmenes | `20 Áreas/Estudio/` | Modo estudio |

## Cambios en notas que ya existen

- **Ideas:** las amplía con lo nuevo de un capítulo. Si estaba `lista`, pasa a `borrador`. Nunca toca una `descartada`. Pone `repaso_proximo`.
- **Conceptos:** `Relacionados` en los dos sentidos, la rama si está vacía, «Qué dice cada autor» **solo entre sus marcas**.
- **Mapas:** coloca cada concepto o pensador nuevo en su tema.
- **Enlaces:** corrige los que no llevan a ninguna nota por mayúsculas, tildes o sinónimos (`[[Nombre|texto]]`).

## En `99 Sistema/API/`

| Fichero | Qué es |
|---|---|
| `Registro/AAAA-MM-DD.md` | Lo que pasó cada noche, con avisos |
| `consumos.csv` | Cada petición: modelo, tokens, coste estimado y versión del prompt |
| `estado.json` | El estado del robot (modo «acumulando», lotes en vuelo…) |
| `repaso.json` | El banco de preguntas del repaso |
| `PAUSA.md` | La creas tú para pararlo |

## Lo que nunca hace

- Borrar nada.
- Tocar `.obsidian/`, `40 Referencias` ni `99 Sistema/Subrayado bruto/`.
- Escribir en una nota que has tocado hace menos de 15 minutos (lo deja para la pasada siguiente, sin volver a pagar).
- Cambiar el `estado` de una idea, salvo `lista` → `borrador` al ampliarla.
