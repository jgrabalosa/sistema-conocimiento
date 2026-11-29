# El robot por dentro

## Por qué un robot y no el chat

Procesar capítulos a mano en un chat es lento y se olvida. El robot lo hace cada noche, sin que tengas que acordarte, y usa la **API por lotes**, que cuesta la mitad. Tú te quedas con lo que enseña: leer, subrayar, recordar y decidir.

## La noche, de punta a punta

| Hora | Qué pasa |
|---|---|
| 22:00 | La copia de seguridad guarda la bóveda en GitHub, **antes** de que escriba el robot |
| 22:30 | **Conocimiento API:** recoge el lote de la noche anterior y lo escribe; lleva tus frases de Telegram a las fichas; lee Zotero (una copia de la base, solo lectura) y los dictados de papel; calcula por dónde vas; hace el mantenimiento gratuito; prepara las peticiones (fichas, capítulos, ampliaciones, mapas, tarjetas, conceptos, pensadores, «Qué dice cada autor», preguntas y examen) y las manda en **un solo lote** |
| 23:30 y al encender | Recoge el lote y escribe |
| 8:00 | Telegram: aviso y pregunta de generación |
| 20:44 | Telegram: el repaso |

Una noche sin nada que hacer no llama a la API.

## Principios

1. **El modelo propone; el código decide y escribe.** Los identificadores, los nombres de fichero, los enlaces y las propiedades los pone el código.
2. **Un solo tiro, nunca un agente.** Cada trabajo es una petición con su respuesta en JSON, validada contra un esquema. Si no vale, se reintenta una vez; si vuelve a fallar, se aparta con un aviso (no se paga más). La única herramienta del modelo es la búsqueda web, con un máximo de búsquedas.
3. **Nadie borra nada.** El subrayado en bruto (Zotero y papel) no se toca nunca.
4. **No pisa lo que estás editando.** Si tocaste una nota hace menos de 15 minutos, la escribe en la pasada siguiente. Cada respuesta buena de la API se guarda en `datos/resultados/` antes de escribirla, así que no se vuelve a pagar.
5. **Un botón de parar** que funciona desde el móvil: la nota `PAUSA` o `/pausa`.

## Las barreras (en el código, no en el prompt)

| Barrera | Qué evita |
|---|---|
| Tope de ideas por capítulo (`max_ideas`), contando ampliaciones | Que inunde la bóveda |
| Introducciones y prólogos sin ideas, salvo justificación | Ideas de relleno |
| Un pasaje `entero` se conserva completo; si el modelo lo recorta, va el original | Perder lo que te gustó |
| Ideas de investigación sin fuente web: fuera | Inventar |
| Libro técnico → ideas siempre `tecnico`; idea de otro libro → nunca `tecnico` | Que algo de tu oficio acabe en una píldora |
| Ramas solo de la lista | Categorías inventadas |
| Títulos válidos; nunca se pisa una nota existente | Romper enlaces o perder notas |
| Ideas `descartada`: ni se amplían ni se proponen | Insistir en lo que no quieres |
| Conceptos nuevos: solo relacionados que existen | Enlaces rotos |
| «Qué dice cada autor», solo entre sus marcas | Pisar lo que escribiste tú |
| Topes de gasto por noche y por mes, estimados antes de mandar | Sustos en la factura |

## El modo «acumulando»

Si se acaba el saldo o se llega a un tope, el robot no falla: entra en modo «acumulando». Sigue leyendo y apuntando lo pendiente, hace una prueba mínima cada noche (una fracción de céntimo) y, cuando la API vuelve, se pone al día de golpe, respetando el tope del mes. Te avisa por Telegram al entrar y al salir.

## Modelos

| Trabajo | Modelo |
|---|---|
| Capítulo, mapa del libro, conceptos, pensadores, «Qué dice cada autor», resúmenes de estudio | El más capaz (Opus) |
| Ficha, preguntas de test, corrección, generación, examen, tarjetas | El intermedio (Sonnet) |
| Criba de nombres sin nota, prueba mínima | El más barato (Haiku) |

El prompt del sistema y las secciones de la guía van en caché, así que cada capítulo reutiliza buena parte de la entrada. Cada petición queda apuntada en `consumos.csv` con la versión de su prompt.

## La guía manda

El prompt del capítulo incluye cuatro secciones de la guía de la bóveda («Cómo subrayar», «Al terminar cada capítulo», «Libros técnicos» y «10. Guía de estilo»), leídas cada noche. Si cambias esas secciones, cambias el robot sin tocar el código.

## Limitaciones conocidas

- **Las ideas del robot no siempre cumplen la Guía de uso.** El prompt del capítulo pide ideas con título-afirmación, porqué, pregunta y respuesta, pero todavía no exige una sola afirmación por idea, ni que cada «por eso» salga de los subrayados, ni que la respuesta salga del texto. A veces escribe resúmenes con varias afirmaciones. Por eso **revisar cada idea es parte del sistema**, no un extra. Ver [la idea y el hilo](la-idea-y-el-hilo.md).
- **El tope de ideas** (`max_ideas = 4`) tiende a comprimir los capítulos densos. La Guía de uso no pone tope; súbelo si lo necesitas.
- **El robot no escribe el hilo** de cada capítulo. Lo escribes tú (o con Claude) al revisar.
- **Solo Windows.** Las tareas programadas y el instalador son de Windows.
- **Los PDF necesitan índice** (marcadores) para saber dónde empieza cada capítulo.
