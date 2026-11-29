# Configuración del robot (`robot/config.toml`)

Las claves **no** van aquí: van en variables de entorno (ver [paso 5](../guia/05-claves-y-telegram.md)). Después de cambiar algo, prueba con `noche --simular`.

## `[rutas]`

| Opción | Qué es |
|---|---|
| `boveda` | La carpeta de tu bóveda, con barras `/` |
| `instalacion` | Dónde van `datos/` y `logs/`. Vacío = la carpeta `robot` |
| `zotero` | El directorio de datos de Zotero (donde está `zotero.sqlite`). Vacío si no usas Zotero |

## `[topes]`

| Opción | Por defecto | Qué es |
|---|---|---|
| `noche_usd` | `3.0` | Lo que puede gastar en una noche. Se estima antes de mandar; lo que no cabe, va otra noche |
| `mes_usd` | `30.0` | Lo que puede gastar en un mes. Pon además el mismo límite en la Console |
| `dia_renueva_credito` | `10` | El día del mes en que se renueva tu crédito o tu factura (para contar el mes) |

Si se acaba el saldo o se llega a un tope, el robot entra en modo **«acumulando»**: no se pierde nada, hace una prueba mínima cada noche y, cuando vuelve la API, se pone al día (respetando el tope del mes). Te avisa por Telegram al entrar y al salir.

## `[modelos]`

| Opción | Por defecto | Para qué |
|---|---|---|
| `capitulo` | `claude-opus-5-5` | Capítulos, mapas, conceptos, pensadores y «Qué dice cada autor» |
| `esfuerzo_capitulo` | `high` | Cuánto piensa el modelo con cada capítulo |
| `ficha` | `claude-sonnet-5-5` | Completar la ficha de un libro nuevo |
| `repaso` | `claude-sonnet-5-5` | Preguntas de test, corrección de las abiertas, examen |
| `estudio` | `claude-sonnet-5-5` | Tarjetas del modo estudio |
| `resumen` | `claude-opus-5-5` | Resúmenes del modo estudio |
| `prueba` | `claude-haiku-5-5` | La prueba mínima del modo «acumulando» |

Si cambias de modelo, añade su precio en `[precios.modelos.<modelo>]`.

## `[busqueda]`

| Opción | Por defecto | Qué es |
|---|---|---|
| `herramienta` | `web_search_20260318` | La versión de la herramienta de búsqueda web de la API |
| `max_usos_capitulo` | `3` | Búsquedas por capítulo (huecos, citas dudosas, ideas de investigación) |
| `max_usos_ficha` | `2` | Búsquedas para completar una ficha |
| `tokens_resultados` | `15000` | Lo que se suma a la estimación por cada petición con búsqueda |

## `[trabajos]`

Qué hace cada noche. `true` o `false`.

| Opción | Qué hace |
|---|---|
| `capitulos` | Fichas, capítulos, ampliaciones y mapas de libro |
| `estudio` | Modo estudio: tarjetas y resúmenes |
| `repaso` | Preguntas de test, generación y examen |
| `mantenimiento` | Enlaces rotos, conceptos y pensadores nuevos, relacionados, «Qué dice cada autor», Canvas |
| `pildoras` | Apagado: las píldoras se hacen en el chat |

## `[zotero]`

| Opción | Por defecto | Qué es |
|---|---|---|
| `coleccion_libros` | `Libros` | La colección de Zotero con tus libros |
| `subcoleccion_tecnicos` | `Técnicos` | La subcolección de libros técnicos (sus ideas son `tecnico`) |
| `coleccion_estudio` | `Estudio` | La colección del modo estudio (una subcolección por asignatura) |

## `[libros]`

| Opción | Por defecto | Qué es |
|---|---|---|
| `dias_cierre` | `7` | Días sin subrayar en un libro para cerrar el capítulo en el que vas |
| `fraccion_fin` | `0.9` | Qué parte del libro tienes que haber leído para darlo por terminado |
| `max_ideas` | `4` | Ideas de lectura por capítulo, como mucho. La Guía de uso no pone tope: súbelo si tus libros son densos |
| `max_caracteres_capitulo` | `200000` | Por encima, del texto del capítulo solo van las páginas con subrayados y sus vecinas |

## `[repaso]`, `[aviso]` y `[examen]`

| Opción | Por defecto | Qué es |
|---|---|---|
| `repaso.hora` | `20:44` | Hora del repaso diario |
| `repaso.preguntas` | `6` | Preguntas por tanda |
| `repaso.retencion` | `0.90` | La probabilidad de recordar que busca FSRS |
| `repaso.retencion_examen` | `0.95` | La misma, en modo examen de estudio |
| `aviso.hora` | `08:00` | Hora del aviso y la pregunta de generación |
| `examen.dia_anuncio` | `2` | Día en que se anuncia el tema (0 = lunes … 2 = miércoles) |
| `examen.hora` | `12:00` | Hora del examen del sábado |

## `[estudio]`

`carpeta`: dónde escribe las tarjetas y los resúmenes (`20 Áreas/Estudio`).

## `[precios]`

Precios de la API en dólares por millón de tokens, sin lote, y los multiplicadores de lote y caché. Sirven para estimar el gasto y respetar los topes; **el gasto real es el de la Console**. Compruébalos en la [página de precios](https://www.anthropic.com/pricing) de vez en cuando.
