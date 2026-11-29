# Sistema de conocimiento

De los libros que lees a ideas que recuerdas, y de ahí a contenido que puedes explicar a otros.

Lees y subrayas, en papel o en PDF. Cada noche, un robot en tu PC convierte los capítulos terminados en **ideas atómicas** dentro de Obsidian, te dice qué se te ha escapado al subrayar y, por Telegram, te pregunta lo que has leído con **repaso espaciado** y un **examen semanal**. Tú solo lees, subrayas y decides qué ideas son tuyas.

Este repositorio es el sistema completo, listo para copiar: el método, la bóveda de Obsidian, el robot, los scripts, las skills para Claude y una guía de principio a fin. **No incluye ninguna lectura ni ninguna idea**: la bóveda viene vacía.

> Es un sistema personal, con opiniones. Coge lo que te sirva y adáptalo.

## Cómo funciona

```text
   TÚ                         EL ROBOT (cada noche)                    TÚ
   ───                        ─────────────────────                    ───
   Lees y subrayas  ───────▶  Subrayados limpios                 ───▶  Revisas las ideas
   · PDF en Zotero            Ideas atómicas (estado «nueva»)          («lista» o «descartada»)
   · Papel, dictado a Claude  Feedback: qué se te escapó
                              Conceptos, autores y mapas         ───▶  Telegram:
                              Preguntas de repaso                      · 8:00  ¿cuál era la idea?
                                                                       · 20:44 repaso espaciado
                                                                       · sábado: examen
```

Con las ideas revisadas, el método de las **píldoras** te ayuda a explicarlas a otros en 2-4 minutos.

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

## Principios

- **Tú generas, el robot ordena.** Generar enseña más que recibir: aunque el robot escriba, tú siempre pones algo tuyo (la idea del capítulo, las respuestas, las explicaciones).
- **Nada se afirma sin un subrayado detrás.** Las ideas salen de lo que marcaste, no de lo que la IA sabe del libro.
- **Practicar recordando y repasar espaciado**, las dos técnicas de estudio con más respaldo.
- **El modelo propone; el código decide.** Las reglas que importan (no borrar nunca, no inventar fuentes, no tocar lo que estás editando) están en el código, no en el prompt.
- **Tus notas son ficheros de texto en tu PC.** Sin servicios en la nube para la bóveda.

Más en [`docs/por-que/`](docs/por-que/).

## Licencia

[MIT](LICENSE). Úsalo, cámbialo y compártelo como quieras.
