# La bóveda: carpetas, notas y propiedades

## Carpetas

| Carpeta | Qué guarda | ¿Escribe el robot? |
|---|---|---|
| `Inicio.md` | Tu panel | No |
| `00 Bandeja/` | Notas nuevas sin clasificar | No |
| `10 Proyectos/Píldoras app/` | Las píldoras | No (las haces en el chat) |
| `20 Áreas/Estudio/Tarjetas/` · `Resúmenes/` | Modo estudio | Sí |
| `30 Conocimiento/Libros/` (y `Técnicos/`) | Una ficha por libro | Sí |
| `30 Conocimiento/Ideas/` | Una nota por idea | Sí |
| `30 Conocimiento/Conceptos/` | Una nota por concepto (y sus `.canvas`) | Sí |
| `30 Conocimiento/Autores/` | Una nota por persona | Sí |
| `30 Conocimiento/Mapas/` | Un mapa por rama y las notas de categoría | Sí (coloca conceptos y pensadores) |
| `40 Referencias/` | Resúmenes ajenos e investigaciones | **Nunca** |
| `90 Archivo/` | Lo terminado | No |
| `99 Sistema/Plantillas/` · `Bases/` · `Anexos/` | Sistema de Obsidian | No |
| `99 Sistema/Subrayado bruto/` | Copia literal de Zotero y dictados de papel | **Nunca** (lo escriben el script de Zotero y Claude) |
| `99 Sistema/API/` | Registro, consumos, estado, banco del repaso, `PAUSA` | Sí |
| `.obsidian/` | Ajustes de Obsidian | **Nunca** |

## Libro

`30 Conocimiento/Libros/Título - Autor.md`

| Propiedad | Valores | Quién la pone |
|---|---|---|
| `categories` | `"[[Libros]]"` | Plantilla |
| `autor` | enlaces a autores | Robot o tú |
| `rama` | `mente` · `filosofia` · `productividad` · `finanzas` · `cuerpo-salud` · `historia` · `ciencia` · `otros` · `tecnico` | Robot (la propone) o tú |
| `estado` | `pendiente` · `leyendo` · `leido` | Robot o tú |
| `subrayado` | `true` · `false` | Plantilla |
| `formato` | `papel` · `pdf` | Robot |
| `zotero` | enlace `zotero://…` al PDF | Robot |
| `procesado` | `pendiente` · `en-curso` · `hecho` | Robot |
| `avance` | página por la que vas (PDF) | Robot, cada noche |
| `polimatas` | enlace a un resumen ajeno del libro en `40 Referencias` (opcional) | Tú |
| `paginas` · `editorial` | | Robot (busca en la web) |
| `valoracion` | 1-5 | Tú |
| `fecha_fin` | fecha | Robot |
| `hecho_por` | `api` si la creó el robot | Robot |

Cuerpo: `## Idea principal del libro` · `## Subrayados` (un `### Capítulo N — Título` por capítulo, con su idea, tus subrayados limpios, tu idea, tus apuntes, el feedback y el hilo) · `## Mapa del libro` · `## Ideas de este libro`.

## Idea

`30 Conocimiento/Ideas/<frase que afirma la idea>.md`

| Propiedad | Valores |
|---|---|
| `categories` | `"[[Ideas]]"` |
| `rama` | una de la lista; puede ser distinta de la del libro |
| `conceptos` | enlaces a conceptos |
| `fuente` | enlace al libro |
| `subrayados` | enlaces a los subrayados que la sostienen (`"[[Libro#^c03-s01]]"`) |
| `origen` | `lectura` (tus subrayados) · `investigacion` (fuente web) |
| `estado` | `nueva` · `borrador` · `lista` · `descartada` |
| `creado` | fecha |
| `hecho_por` | `api` |
| `duda_dictado` | `true` si sale de una corrección de dictado sin confirmar |
| `repaso_proximo` | fecha del próximo repaso (la pone el robot) |

Cuerpo: el texto (3-6 líneas) · `## Pregunta` · `## Respuesta` · `## Visual (opcional)` · `## Relacionadas`.

| Estado | Repaso | Examen | Píldoras | Si el robot la amplía |
|---|---|---|---|---|
| `nueva` | No | No | No | Sigue `nueva` |
| `borrador` | No (pausada) | No | No | Sigue `borrador` |
| `lista` | Sí | Sí | Sí | Pasa a `borrador` |
| `descartada` | No | No | No | Nunca la amplía ni la propone |

## Concepto

`30 Conocimiento/Conceptos/<Sustantivo en singular>.md`

| Propiedad | Valores |
|---|---|
| `categories` | `"[[Conceptos]]"` |
| `aliases` | sinónimos |
| `rama` | la de la mayoría de sus ideas |

Cuerpo: definición · `## Qué dice cada autor` (entre `<!-- api:que-dice-cada-autor -->` y `<!-- api:fin -->` si la escribe el robot) · `## Relacionados` (primera línea `Mapa: [[Mapa de …]]`) · `## Mapa conceptual` · `## Ideas sobre este concepto` · `## Píldoras de la app sobre este concepto`.

## Autor

`30 Conocimiento/Autores/<Nombre completo>.md` — `categories: "[[Autores]]"`, `aliases`, y `tags: [personaje-historico]` para los pensadores que aparecen en los libros.

## Mapa

`30 Conocimiento/Mapas/Mapa de <Rama>.md` — una sección `##` por tema con los conceptos, `## Pensadores`, y las vistas de conceptos y libros de la rama. No cambies los títulos `## Pensadores`, `## Todos los conceptos de esta rama` ni `## Libros de esta rama`: el robot se guía por ellos.

## Píldora

`10 Proyectos/Píldoras app/<nombre corto y afirmativo>.md`

| Propiedad | Valores |
|---|---|
| `titulo_app` | el título que ve el público (puede ser pregunta), ≤ 60 caracteres |
| `tipo` | `concepto` · `hilo` |
| `rama` | de la lista, nunca `tecnico` |
| `ruta` | la ruta a la que pertenece (lista cerrada que defines tú) |
| `nivel` | `1` · `2` · `3` |
| `estructura` | `historia` · `mito-refutacion` · `pregunta-respuesta` · `autores-chocan` · `experimento-mental` |
| `aplicar_hoy` | `true` · `false` |
| `refuta_mito` | `true` · `false` |
| `visual` | `ninguno` · `linea-tiempo` · `comparacion` · `causa-efecto` · `proceso` · `espectro` · `esquema` · `grafico` |
| `audio` | `ninguno` · `voz-propia` · `voz-ia` |
| `conceptos` · `autores` · `libros` · `ideas` | enlaces |
| `minutos` | número |
| `estado` | `borrador` · `aprobada` · `publicada` · `descartada` |

## Reglas que no se pueden romper

- Una propiedad tiene el **mismo tipo en toda la bóveda** (los tipos están en `.obsidian/types.json`).
- Los enlaces dentro de propiedades, **entre comillas**: `"[[Nombre]]"`.
- Sin propiedades anidadas. Nombres de propiedad sin tildes.
- Títulos sin `: ? * " < > | / \ # ^ [ ]`.
