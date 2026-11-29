# Sistema de conocimiento - Obsidian - PC y Android

De los libros que lees a ideas que recuerdas, y de ahí a contenido que puedes explicar a otros.

Lees y subrayas, en papel o en PDF. Cada noche, un robot en tu PC convierte los capítulos terminados en **ideas atómicas** dentro de Obsidian, te dice qué se te ha escapado al subrayar y, por Telegram, te pregunta lo que has leído con **repaso espaciado** y un **examen semanal**. Tú solo lees, subrayas y decides qué ideas son tuyas.

Este repositorio es el sistema completo, listo para copiar: el método, la bóveda de Obsidian, el robot, los scripts, las skills para Claude y una guía de principio a fin. **No incluye ninguna lectura ni ninguna idea**: la bóveda viene vacía.

> Es un sistema personal, con opiniones. Coge lo que te sirva y adáptalo.

## Cómo funciona

```mermaid
flowchart LR
  A[Lees y subrayas<br/>PDF o papel] --> B[El robot, cada noche<br/>ideas y feedback]
  B --> C[Revisas las ideas<br/>lista o descartada]
  C --> D[Telegram<br/>repaso y examen]
  C --> E[Píldoras<br/>opcional]
```

El sistema tiene tres partes: **leer**, **aprender** y **explicar**.

1. **Lees y subrayas** (tú)
   - **PDF:** subrayas en Zotero, en el PC o en la tablet, con colores (clave, duda, desacuerdo).
   - **Papel:** al acabar cada capítulo, le dictas a Claude lo que subrayaste y él lo guarda en la bóveda.
2. **Cada noche, el robot trabaja** (en tu PC)
   - Detecta los capítulos que has terminado.
   - Limpia tus subrayados y los pasa a la ficha del libro.
   - Escribe las **ideas** del capítulo: una nota por idea, con su pregunta y su respuesta.
   - Te dice qué se te escapó al subrayar, con la página.
   - Crea los conceptos y autores que faltan y los coloca en su mapa.
3. **Revisas las ideas** (tú). Cada idea llega como `nueva` y decides: `lista` (es tuya) o `descartada`. Solo las `lista` entran en el repaso.
4. **Recuerdas, por Telegram**
   - **8:00:** «¿cuál era la idea de este capítulo?», antes de mirar la ficha.
   - **20:44:** repaso espaciado de tus ideas.
   - **Sábados:** un examen sobre un tema.
5. **Explicas a otros** (opcional). Con las ideas revisadas, haces con Claude píldoras de 2-4 minutos.

## Qué necesitas

- **Un PC con Windows 10 u 11** que esté encendido alguna vez por la noche (o al día siguiente: el robot se pone al día solo). **Solo funciona en Windows.**
- Un móvil o una tablet (Android) si quieres leer o subrayar fuera del PC.
- Una cuenta en la **Claude Console** con saldo para la API de Anthropic. Con el ritmo de lectura de una persona, del orden de 15 a 25 dólares al mes; el robot trae topes de gasto.
- Una cuenta de **Telegram**.
- Una cuenta de **GitHub** para la copia de seguridad (opcional, pero recomendada).
- Unas **3 horas** para montarlo todo la primera vez.

Todo lo demás es gratis: Obsidian, Zotero, Syncthing, Python, Git y Calibre.

## Empieza aquí

La guía va en orden. Cada paso deja algo funcionando.

| Paso | Qué consigues |
|---|---|
| [0. Antes de empezar](docs/guia/00-antes-de-empezar.md) | Entender las piezas y decidir qué partes quieres |
| [1. Instalar los programas](docs/guia/01-instalar-programas.md) | Obsidian, Zotero, Syncthing, Python, Git y Calibre |
| [2. Crear la bóveda](docs/guia/02-crear-la-boveda.md) | Tu bóveda de Obsidian con carpetas, plantillas y vistas |
| [3. Móvil y tablet](docs/guia/03-sincronizar-movil-y-tablet.md) | La bóveda y los PDF en todos tus dispositivos |
| [4. Leer y subrayar](docs/guia/04-leer-y-subrayar.md) | Subrayar en PDF con Zotero y dictar los libros en papel |
| [5. Claves y Telegram](docs/guia/05-claves-y-telegram.md) | La clave de la API, tu bot de Telegram y dónde se guardan |
| [6. Instalar el robot](docs/guia/06-instalar-el-robot.md) | El robot corriendo cada noche |
| [7. Copia de seguridad](docs/guia/07-copia-de-seguridad.md) | Tu bóveda guardada cada día en GitHub |
| [8. El día a día](docs/guia/08-el-dia-a-dia.md) | Qué haces tú cada día y cada semana |
| [9. De ideas a píldoras](docs/guia/09-de-ideas-a-pildoras.md) | Explicar lo aprendido a otros |

Después: [recetas cortas](docs/como-hacer/), [referencia](docs/referencia/) y [el porqué de cada decisión](docs/por-que/). El mapa completo está en [`docs/`](docs/README.md).

## Qué hay en el repositorio

| Carpeta | Qué es |
|---|---|
| [`docs/`](docs/README.md) | La guía, las recetas, la referencia y la explicación |
| [`boveda-plantilla/`](boveda-plantilla/) | La bóveda de Obsidian vacía, lista para copiar |
| [`robot/`](robot/README.md) | El robot en Python, con su instalador y sus tests |
| [`scripts/`](scripts/) | Copiar los subrayados de Zotero y la copia diaria a GitHub |
| [`skills/`](skills/README.md) | Skills para Claude: dictar libros en papel, revisar ideas y hacer píldoras |

## En qué se basa

Nada de esto es invento nuestro. Es la unión de métodos de toma de notas que ya funcionan y de lo que la investigación dice sobre cómo se aprende:

| De dónde | Qué dice | Qué cogemos |
|---|---|---|
| **Zettelkasten** (Niklas Luhmann; Sönke Ahrens, *How to Take Smart Notes*) | Los subrayados son material de paso: hay que convertirlos en notas propias y enlazarlas | De subrayados a ideas propias, enlazadas |
| **Notas *evergreen*** (Andy Matuschak) | Una nota, una sola idea pero entera, con un título que la afirma; organizadas por concepto, no por libro | La idea atómica y los conceptos |
| **Steph Ango** (CEO de Obsidian) | Propiedades, vistas de Bases, plantillas y enlazar mucho, en Markdown estándar | Cómo está montada la bóveda |
| **PARA** (Tiago Forte) y **mapas de contenido** (Nick Milo) | Carpetas por grado de acción y notas-mapa que reúnen otras | Las carpetas y un mapa por rama |
| **Cómo marcar un libro** (Mortimer Adler) | Marcas de margen: clave, duda, desacuerdo, pasos del argumento | Las palabras reservadas y los colores |
| **Técnica de Feynman** | Si no puedes explicarlo fácil, no lo entiendes | Las preguntas Feynman y las píldoras |
| **Ciencia del aprendizaje** (Dunlosky; Roediger y Karpicke; FSRS…) | Recordar y repasar espaciado funcionan; subrayar y releer, poco | Preguntas en cada idea, repaso espaciado y examen |

Todo explicado, con sus fuentes: [el sistema de notas](docs/por-que/sistema-de-notas.md) y [la investigación](docs/por-que/investigacion.md).

## Principios

- **Tú generas, el robot ordena.** Generar enseña más que recibir: aunque el robot escriba, tú siempre pones algo tuyo (la idea del capítulo, las respuestas, las explicaciones).
- **Nada se afirma sin un subrayado detrás.** Las ideas salen de lo que marcaste, no de lo que la IA sabe del libro.
- **Practicar recordando y repasar espaciado**, las dos técnicas de estudio con más respaldo.
- **El modelo propone; el código decide.** Las reglas que importan (no borrar nunca, no inventar fuentes, no tocar lo que estás editando) están en el código, no en el prompt.
- **Tus notas son ficheros de texto en tu PC.** Sin servicios en la nube para la bóveda.

## Licencia

[MIT](LICENSE). Úsalo, cámbialo y compártelo como quieras.
