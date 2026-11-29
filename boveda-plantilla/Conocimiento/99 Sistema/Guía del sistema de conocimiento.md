# Guía del sistema de conocimiento

> **Base de actuación.** Todo lo que se hace en esta bóveda sigue esta guía. **El robot de conocimiento lee de aquí las secciones «Cómo subrayar», «Al terminar cada capítulo», «Libros técnicos» y «10. Guía de estilo»**: si las cambias, cambia lo que hace el robot. No cambies esos cuatro títulos.
> Las reglas de cómo es una idea, un hilo, un concepto y una píldora están en [[Guía de uso]], que manda sobre esta guía en esos temas.

---

## 1. Principios (de dónde sale todo)

**Zettelkasten (Sönke Ahrens, *How to Take Smart Notes*)**
- Flujo: leer → nota de lectura → sintetizar → nota permanente → enlazar.
- Los subrayados son material de paso: hay que procesarlos, no acumularlos.

**Notas evergreen (Andy Matuschak)**
- **Atómicas:** una sola idea por nota, pero completa.
- **Orientadas a concepto:** se organizan por idea, no por libro ni por autor; así salen las conexiones entre libros.
- **Densamente enlazadas**, **asociativas y no jerárquicas**.
- **Títulos que afirman algo**, en frase completa.

**Estilo de Steph Ango (CEO de Obsidian)**
- Propiedad `categories` y vistas de Bases; toda nota nace de una plantilla.
- Enlazar mucho; los enlaces sin nota son «migas de pan». Markdown estándar y fechas `AAAA-MM-DD`.

**Carpetas: PARA (Tiago Forte) y mapas (Nick Milo)**
- Primer nivel por grado de acción (Proyectos, Áreas, Referencias, Archivo); dentro de Conocimiento, notas planas y mapas que las reúnen.

**Ciencia del aprendizaje**
- **Subrayar, releer y resumir rinden poco** (Dunlosky et al., 2013). Lo que más funciona: **practicar recuperando** (preguntas) y **repasar espaciado**.
- **Preguntas «¿por qué?»** (interrogación elaborativa): mejora moderada del aprendizaje.
- **Efecto test** (Roediger y Karpicke, 2006): examinarse retiene más a largo plazo que volver a estudiar. Las preguntas abiertas rinden más que las de test cuando ya se recuerda algo (Smith y Karpicke, 2014): primero test, luego más abiertas.
- **Generar enseña más que recibir** (Schindler y Richter, 2023; Ponce, Mayer y Méndez, 2023). Usar IA sin salvaguardas empeora el aprendizaje cuando se retira (Bastani et al., 2025). **Por eso, aunque el robot escriba, tú siempre generas algo:** la idea del capítulo con tus palabras, las respuestas abiertas y las explicaciones Feynman.
- **Palabras e imágenes** mejor que solo palabras (Mayer), **pero solo imágenes que explican**: lo decorativo perjudica (principio de coherencia).
- **Mapas conceptuales**: efecto moderado y probado (Nesbit y Adesope, 2006); **crearlos** ayuda más que solo mirarlos (Schroeder et al., 2018).
- **Subrayar bien sí ayuda, sobre todo a recordar** (Ponce, Mayer y Méndez, 2022). El fallo típico es **subrayar demasiado**, y cuanto menos sabes del tema, más marcas. Subrayar sin revisar lo marcado puede ir peor que no subrayar; con revisión, el daño casi desaparece (Leopold y Leutner, 2015). De ahí el **feedback por capítulo**.
- **Autoexplicación** (Chi et al., 1989): en libros técnicos, explicarse cada paso de un ejemplo resuelto rinde más que marcarlo.
- **Repaso espaciado con FSRS:** el algoritmo de repaso de Anki desde 2023; predice el recuerdo mejor que SM-2 y pide menos repasos para la misma memoria.

**Explicar a otros (Richard Feynman)**
- Si no puedes explicar algo de forma sencilla, todavía no lo entiendes.
- El sistema tiene **tres partes:** leer y subrayar → aprender (ideas, repaso y examen) → **explicar a los demás** (píldoras). Feynman es el filtro de la tercera y también una de las preguntas del repaso.

👉 **Dos capas:** la nota atómica (**Idea**) es para pensar y aprender; la **Píldora** es para divulgar y se construye con varias ideas. Las notas para uno mismo y el contenido para el público son cosas distintas (Matuschak).

---

## 2. La bóveda

```text
Inicio.md               panel principal: repaso pendiente, bandeja, libros por procesar, ideas por revisar, píldoras por aprobar
00 Bandeja/             notas nuevas sin clasificar (carpeta por defecto)
10 Proyectos/           tus proyectos; Píldoras app/ guarda las píldoras
20 Áreas/               tus áreas; Estudio/ (Tarjetas y Resúmenes) lo escribe el robot si usas el modo estudio
30 Conocimiento/        Libros (con Libros/Técnicos aparte) · Ideas · Conceptos · Autores · Mapas
40 Referencias/         Resúmenes ajenos (consulta, nunca fuente de ideas) · Investigaciones
90 Archivo/             lo terminado
99 Sistema/             Plantillas · Bases · Anexos · Subrayado bruto (no se edita) · API (lo del robot) · las guías
```

- **Sincronización:** solo Syncthing (PC, móvil y tablet).
- **El robot** escribe solo donde dice la sección 4. Nunca toca `.obsidian/` ni `40 Referencias`. Nunca borra nada.
- **Configuración fijada:** imágenes pegadas → `99 Sistema/Anexos`; notas nuevas → `00 Bandeja`; plantillas → `99 Sistema/Plantillas`; tipos de propiedad en `.obsidian/types.json`.

---

## 3. Tipos de nota (plantillas en `99 Sistema/Plantillas`)

### Libro — `30 Conocimiento/Libros/Título - Autor.md`
```yaml
categories: ["[[Libros]]"]
autor: ["[[Nombre del autor]]"]
rama: filosofia            # rama · tecnico = solo para ti, nunca va a una píldora
tags: []
estado: leyendo            # pendiente | leyendo | leido
subrayado: true
formato: papel             # papel | pdf
zotero: "zotero://open-pdf/library/items/…"   # solo PDF
procesado: pendiente       # pendiente | en-curso | hecho
avance: "35"               # por dónde vas (lo pone el robot cada noche, en PDF)
polimatas: "[[…]]"         # enlace a un resumen ajeno del libro en 40 Referencias, si lo tienes
paginas: 241
editorial:
valoracion: 4
fecha_fin: 2026-07-02
```
Cuerpo: Idea principal del libro · Subrayados por capítulo (con el **hilo** de cada capítulo, ver [[Guía de uso]]) · Mapa del libro (Mermaid, al terminar) · Ideas de este libro (vista automática). Las fichas nuevas las crea el robot (`hecho_por: api`).

### Idea — `30 Conocimiento/Ideas/<frase que afirma la idea>.md`
La unidad de **conocimiento**: para ti, para pensar y para repasar. Cómo tiene que ser: [[Guía de uso]], sección 2.
```yaml
categories: ["[[Ideas]]"]
rama: ciencia
conceptos: ["[[Velocidad de la luz]]"]
fuente: "[[Título - Autor]]"
subrayados: ["[[Título - Autor#^c02-s01]]"]
origen: lectura            # lectura (tus subrayados) | investigacion (con fuente web)
estado: nueva              # nueva | borrador | lista | descartada
creado: 2026-11-24
hecho_por: api             # la escribió el robot
duda_dictado: true         # solo si viene de una corrección de dictado sin confirmar
repaso_proximo:            # lo pone el robot (repaso espaciado)
```
Cuerpo: la idea (3-6 líneas) · Pregunta («¿por qué…?» o «¿cómo…?») · Respuesta · Visual opcional (Mermaid) · Relacionadas.

**Estados:**

| Estado | Qué significa | Repaso | Examen semanal | Píldoras | El robot la amplía |
|---|---|---|---|---|---|
| `nueva` | La creó el robot; aún no la has revisado | No | No | No | Sí, y sigue `nueva` |
| `borrador` | Era `lista` y el robot le añadió algo: hay que repasarla | No (pausada, sin perder el progreso) | No | No | Sí |
| `lista` | Revisada y tuya | **Sí** | **Sí** | **Sí** | Sí, y pasa a `borrador` |
| `descartada` | No la quieres | No | No | No | Nunca; tampoco se vuelve a proponer |

### Concepto — `30 Conocimiento/Conceptos/`
El **mapa para pensar**: reúne ideas de distintos libros. Es también la **entrada para consultar** («¿qué es X?»): todo término técnico tiene su concepto, con sus sinónimos en `aliases`.
Definición breve · **Qué dice cada autor** (con ideas de dos libros o más: la postura de cada uno y en qué coinciden o chocan; si la escribe el robot va entre `<!-- api:que-dice-cada-autor -->` y `<!-- api:fin -->`; si quitas las marcas, el robot ya no la toca) · **Relacionados** (primera línea: `Mapa: [[Mapa de …]]`; debajo, los conceptos vecinos, siempre en los dos sentidos) · Mapa conceptual (Canvas: borrador del robot cuando pasa de 5 ideas) · Ideas sobre este concepto · Píldoras sobre este concepto.

### Ramas y mapas — `30 Conocimiento/Mapas/Mapa de <Rama>.md`
Las **ramas** (una sola lista para la bóveda y el robot): `mente` (cómo funciona la mente) · `filosofia` · `productividad` (qué hacer con ello en el día a día) · `finanzas` · `cuerpo-salud` · `historia` · `ciencia`. Regla entre Mente y Productividad: si **explica cómo funcionamos**, Mente; si dice **qué hacer con eso**, Productividad. Aparte, `otros` (lo que aún no encaja) y `tecnico` (libros de tu oficio, que nunca van a una píldora).
**Cada idea lleva su rama:** la del libro es la de partida, pero una idea sobre dinero de un libro de Mente va a Finanzas. Las ideas de un libro técnico son siempre `tecnico`, y una idea de otro libro nunca lo es. El concepto lleva la rama de la mayoría de sus ideas.
Un **mapa por rama** (los MOC de Nick Milo): agrupa los conceptos por temas (una sección `##` por tema) y los pensadores en `## Pensadores`. El robot coloca cada concepto o pensador nuevo en su tema, o crea el tema. Las ideas **no** se organizan con carpetas ni etiquetas: cuelgan de cuatro ejes, concepto, pensador, libro y rama.

### Píldora — `10 Proyectos/Píldoras app/`
La unidad de **contenido**: pública, de 2 a 4 minutos. Cómo se hace: [[Guía de uso]], sección 6, y la guía de píldoras del repositorio.

### Autor — `30 Conocimiento/Autores/`
Una nota por persona: quien escribe los libros y los pensadores que aparecen en ellos (estos con `tags: [personaje-historico]`). Una línea de quién es · Ideas sobre este autor · Libros. Los que faltan los crea el robot.

```text
LIBRO ── subrayados + hilo ──▶ IDEA (para ti) ──▶ CONCEPTO (para pensar)
                                  │
                                  ▼
                        PÍLDORA (pública) = 2-4 ideas lista, o un tramo de un hilo
```

**Reglas:** sin título `#` dentro de la nota. Cada valor de `categories` tiene su nota de categoría en `Mapas`. Nombres de propiedad sin tildes. Enlaces en propiedades entre comillas. Sin propiedades anidadas. Las citas literales se quedan en la nota del libro; **lo que va a una píldora es siempre texto propio**.

---

## 4. Cómo trabajamos (roles)

**Tú: lees, subrayas y revisas las ideas** (`nueva` → `lista` o `descartada`). Además contestas en Telegram la pregunta de la mañana, el repaso y el examen del sábado, relees los huecos si quieres y apruebas las píldoras.
**El robot** (en tu PC, con la API de Anthropic, cada noche): fichas, avance, subrayados limpios, ideas, feedback, mapas, conceptos, pensadores, tarjetas de estudio, preguntas y avisos.
**Claude, en el chat** (un proyecto de Claude con la skill de dictado): recibe el dictado de los libros en papel y lo guarda en la bóveda; te ayuda a revisar ideas y a hacer píldoras.

### Al empezar un libro
- **PDF:** mételo en Zotero (`Libros/Divulgación` o `Libros/Técnicos`) con el título `Título - Autor`. Esa noche el robot crea la ficha y busca en la web autor, editorial y páginas.
- **Papel:** dicta el primer capítulo; si el libro no tiene ficha, el robot la crea.

### Palabras reservadas (papel y PDF)

| Marca | Papel (se dice a Claude) | PDF (Zotero) |
|---|---|---|
| Estrella · duda · desacuerdo · acuerdo | «estrella», «duda», «no», «sí» | rojo, morado, gris (amarillo = normal) |
| Pasos de un argumento | «uno», «dos»… | comentario «1», «2»… |
| **Pasaje entero** (no se recorta) | «entero» | comentario «entero» |
| **Tu apunte** | cualquier otra cosa que digas a mitad | cualquier otro comentario, o nota adhesiva |

### Cómo subrayar
Regla común: **la frase subrayada se entiende sola**, sin mirar la página. Lee el apartado entero y subraya después, no en la primera pasada. Marcas de margen (Adler): línea vertical = importante, estrella = clave del capítulo (con moderación), números = pasos de un argumento, «?» = duda, «no» = desacuerdo. Al dictar, se dice la marca; en Zotero, con el color o el comentario (tabla de arriba). Cuando un capítulo es un argumento, numera cada premisa («paso 1», «paso 2»…) para ver si falta un eslabón.

| Tipo de libro | Qué subrayar | Cuánto |
|---|---|---|
| **Divulgación sencilla** | la idea clave de cada pensador o tema, el ejemplo que la explica y la crítica que recibe | 3-6 por capítulo |
| **Ensayo de argumentos** | la tesis; los argumentos numerados en el margen; «sí» o «no» según estés de acuerdo | 5-10 por capítulo |
| **Libro que reúne ideas de otros autores** | la tesis del propio autor; de cada libro citado, **una sola frase** con su ejemplo más claro | 4-8 por capítulo |
| **Técnico** (química, física, matemáticas, programación) | solo definiciones, leyes, fórmulas y supuestos; en los ejemplos resueltos, **dictar o comentar por qué se hace cada paso** (autoexplicación) | poco subrayado, mucha explicación |

### Al terminar cada capítulo
**Cuándo:** en papel, cuando dictas el capítulo a Claude y dices «capítulo finalizado»; en PDF, cuando el avance pasa la última página del capítulo (índice del PDF) o tras 7 días sin subrayar en el libro. Esa noche el robot procesa el capítulo **una sola vez**. Un subrayado nuevo en un capítulo ya escrito es una **ampliación**.

**El dictado (papel):** puede ir en varios mensajes; Claude solo contesta «Recibido» o dudas breves. Lo que comentas a mitad es **tu apunte**, no un subrayado. Al cerrar, Claude pregunta juntas las dudas que cambian el sentido y guarda el dictado limpio **sin recortar** en `99 Sistema/Subrayado bruto/Papel/`.

**Lo que se hace con el capítulo (el robot, con estas reglas):**
- **Subrayados limpios** a la ficha del libro, con página y marca. **Si sobra subrayado, se quita lo que claramente no aporta** (frases de transición, contexto sin idea, repeticiones) y se ajusta la frase si queda sin referente. **Concisión:** cuanto más denso el libro, más se recorta. **Excepción:** los pasajes marcados «entero» se conservan completos. Se corrigen los errores evidentes del dictado y **se señalan los que cambian el sentido** («simétrico»/«asimétrico», «no tiene»/«no impide») si no los confirmaste.
- **Idea principal del capítulo.**
- **Introducciones y prólogos:** subrayados e idea del capítulo, pero **no salen ideas**, salvo que planteen una tesis que el libro no vaya a desarrollar después.
- **Agrupar por ideas, no por subrayados** (varios subrayados → una idea; algunos → ninguna). Cada idea cumple la [[Guía de uso]]: una sola afirmación con su porqué, que se entiende sola, con título-afirmación, texto de 3-6 líneas, pregunta «¿por qué?» o «¿cómo?», respuesta que sale del texto, conceptos y conexiones con ideas de otros libros. **Nada se afirma sin un subrayado detrás.** Si la idea ya existe, se amplía en vez de duplicarla.
- **Ideas de investigación** (como mucho 2): huecos importantes que no subrayaste, solo con una fuente web consultada (`origen: investigacion`).
- **Feedback del subrayado**, breve: valoración (bien / se queda corto / demasiado), qué cubre, **como mucho 3 cosas que pueden faltar** (con su página) y un consejo de técnica. Se contrasta con el texto del capítulo (PDF), con el resumen ajeno si existe y con la web (como mucho 3 búsquedas).
- **Si falta algo, no se añade:** se dice qué es y dónde está. **Tú decides** si lo relees.
- **Tus apuntes:** se guardan siempre en la ficha y para cada uno se decide: sale una idea, amplía una, se contesta (si era una pregunta) o nada.

**Lo que te llega:** a las 8:00, por Telegram, primero la **pregunta de generación** («*Libro*, cap. N: ¿cuál es la idea en una frase?»; tu frase queda en la ficha como `*Tu idea:*`) y después el resumen: ideas nuevas, valoración, huecos con página, respuesta a tus apuntes y cuántas ideas tienes por revisar. Las ideas llegan como `nueva`.

### Libros en PDF (Zotero)
- **Subraya en Zotero** (PC o tablet) con el **código de colores** (tabla de palabras reservadas). Nota adhesiva o comentario libre = apunte.
- **Zotero se abre al iniciar Windows** (lo deja así el instalador del robot): lo subrayado en la tablet solo llega a la base del PC cuando Zotero está abierto en el PC y sincroniza.
- **Copia en bruto:** cada noche, los subrayados se copian a `99 Sistema/Subrayado bruto/Libros/`; no se editan.
- **Solo PDF, nunca EPUB** (la app de Zotero para Android no abre EPUB y el EPUB no tiene páginas). Un EPUB se convierte a PDF con Calibre. Una descarga a medias (`.crdownload`) no se procesa.

### Libros técnicos
Libros de tu oficio, en `30 Conocimiento/Libros/Técnicos/` y en Zotero en `Libros/Técnicos`, con `rama: tecnico`. Siguen **el sistema completo** con la regla de libro **técnico** de «Cómo subrayar»: definiciones, principios y decisiones de diseño con sus pros y contras; poco subrayado y mucha explicación. Sus ideas llevan `rama: tecnico`: **son solo para ti y nunca entran en una píldora.** Tienen su propio mazo en el repaso y **no entran en el examen semanal**.

### Estudio (opcional)
Los apuntes de una asignatura se subrayan en Zotero (`Estudio/<asignatura>`) solo para estudiar: sin ideas, fichas, feedback ni píldoras. Cada noche el robot convierte los subrayados nuevos en **tarjetas** (pregunta y respuesta) en `20 Áreas/Estudio/Tarjetas/<asignatura>.md`; puedes corregirlas o borrarlas (manda el fichero). Por Telegram: `/examen <asignatura> <AAAA-MM-DD>` (modo examen hasta esa fecha) y `/resumen <asignatura>` (resumen esa noche en `20 Áreas/Estudio/Resúmenes/`).

### Al terminar un libro
Papel: di «fin del libro» al dictar el último capítulo. PDF: el robot lo da por terminado cuando has leído el 90 %, todo está escrito y pasan 7 días sin subrayar. El robot hace el **mapa del libro** (Mermaid) y pone `procesado: hecho`, `estado: leido` y `fecha_fin`.

### Mantenimiento (cada noche, lo hace el robot)
Enlaces que no llevan a ninguna nota (se corrigen si es cuestión de mayúsculas, tildes o sinónimos; si no, se crea el concepto o el pensador que falta, colocado en su mapa) · `Relacionados` en los dos sentidos · rama del concepto por mayoría de sus ideas · «Qué dice cada autor» cuando un concepto tiene ideas de dos libros o más · borrador de Canvas cuando un concepto pasa de 5 ideas · avisos en el registro (ideas sin concepto, conceptos sin mapa).

---

## 5. Repaso, generación y examen: por Telegram

- **8:00 · Pregunta de generación** (como mucho 2 al día): «¿cuál es la idea de este capítulo en una frase?», antes de mirar la ficha. El robot la compara con la suya; tu frase queda en la ficha (`*Tu idea:*`).
- **20:44 · Repaso diario** (FSRS): hasta 6 preguntas, una a una, mezclando libros y temas, **sin decir el tema**. Entran las ideas en **`lista`** y las tarjetas de estudio. La primera vez, test (4 opciones con botones); después, abiertas (4 de cada 10, y 7 de cada 10 cuando la idea ya se sabe), corregidas por el modelo; 1 de cada 4 abiertas es tipo Feynman («explícaselo a alguien de 10 años»). Si no contestas, se acumulan sin agobiar.
- **Examen semanal:** el **miércoles**, con el aviso de la mañana, el robot elige un tema (un concepto con al menos 2 ideas en `lista`, mejor de varios libros), rotando por ramas, y dice qué repasar. Consejo: primero intenta recordar y después relee. El **sábado a las 12:00**, examen por Telegram: **5 de test y 2 abiertas** (una de relacionar autores y una Feynman). Nota final y qué repasar; las respuestas cuentan para el repaso espaciado.
- **Dónde:** banco de preguntas en `99 Sistema/API/repaso.json`; en cada idea, `repaso_proximo`.

---

## 6. La capa visual

| Nivel | Visual | Herramienta | Cuándo |
|---|---|---|---|
| Idea | Diagrama sencillo (proceso, causa-efecto, comparación) | Mermaid (nativo de Obsidian) | Solo si la idea lo pide; nunca decorativo |
| Libro | Mapa mental del libro | Mermaid (mindmap) | Al terminar el libro (lo hace el robot) |
| Concepto | Mapa conceptual con conexiones entre libros | Canvas | Cuando pasa de 5 ideas: borrador del robot que tú reorganizas |

---

## 7. Herramientas

- **Robot de conocimiento** (carpeta `robot/` del repositorio): Python en tu PC, API de Anthropic por lotes. Tareas de Windows: «Conocimiento API» (22:30, 23:30 y al iniciar sesión) y «Conocimiento Telegram» (el bot). Topes en `config.toml`. Parar: nota `99 Sistema/API/PAUSA` o `/pausa` en Telegram.
- **Telegram:** aviso de la mañana, generación, repaso, examen y órdenes.
- **Zotero** para subrayar PDF en el PC y en la tablet; se abre al iniciar Windows.
- **Papel:** dictado a Claude, en un proyecto con la skill `dictado-de-papel`.
- **Obsidian** con plugins oficiales: Bases, Canvas y Plantillas. Mermaid es nativo.
- **Syncthing** como única sincronización.
- **Copia de seguridad:** repositorio privado de GitHub con una tarea diaria a las 22:00, antes de que escriba el robot.

---

## 8. Reglas técnicas de Obsidian (documentación oficial)

- Propiedades en YAML; **una propiedad tiene el mismo tipo en toda la bóveda**.
- **Enlaces `[[...]]` dentro de propiedades, entre comillas.** No hay propiedades anidadas.
- Identificadores de bloque: solo letras, números y guiones; **no funcionan fuera de Obsidian** (los resuelve el robot).
- Un enlace solo funciona con el nombre del fichero: los `aliases` ayudan al buscador, pero `[[sinónimo]]` no lleva a la nota (por eso el robot lo reescribe como `[[Nombre|sinónimo]]`).
- **Bases:** vistas tipo base de datos en `99 Sistema/Bases`; un `.base` embebido usa `this` para referirse a la nota que lo contiene.

---

## 9. Lo que el robot nunca hace

- Borrar una nota o un fichero.
- Tocar `.obsidian/`, `40 Referencias` ni el subrayado en bruto.
- Cambiar el `estado` de una idea, salvo `lista` → `borrador` cuando la amplía.
- Escribir en una nota que has tocado hace menos de 15 minutos (lo deja para la pasada siguiente).

---

## 10. Guía de estilo (cómo se escribe cada nota)

Principios: el formato sirve para **señalar lo esencial**, no para decorar. Markdown estándar siempre que se pueda, porque el robot tiene que leerlo fuera de Obsidian.

### Títulos (= nombres de fichero)

| Tipo | Regla | Ejemplo |
|---|---|---|
| Idea | Frase completa que **afirma** una idea, en positivo, en mayúscula solo la primera letra, sin punto final, menos de 80 caracteres | `Solo merece tu energía lo que depende de ti` |
| Píldora | Nombre de fichero corto y afirmativo; el título real (puede ser pregunta) va en `titulo_app` | `El Sol que ves es de hace 8 minutos` |
| Concepto | Sustantivo o término en singular, mayúscula inicial | `Dicotomía del control` |
| Libro | `Título - Autor`, con el título como en la portada | `De la brevedad de la vida - Séneca` |
| Autor | Nombre completo | `Lucio Anneo Séneca` |

- El título funciona como una «API» de la nota (Matuschak): debe poder usarse como enlace dentro de una frase.
- **Prohibido en títulos:** `: ? * " < > | / \` (Windows no los admite) y `# ^ [ ]` (rompen los enlaces). Las preguntas nunca van en el título, van en la sección *Pregunta*.

### Encabezados

- **Sin `#` (H1):** Obsidian ya muestra el nombre del fichero como título.
- **`##` (H2):** solo las secciones fijas de cada plantilla.
- **`###` (H3):** capítulos dentro de *Subrayados* (`### Capítulo 3 — La percepción`). Los capítulos sin número van con su título (`### Prólogo`).
- **Libros con partes:** `### Parte 1 — Título` y, dentro, `#### Capítulo 1 — Título`. La unidad de trabajo sigue siendo el capítulo.
- Dentro del texto de una idea no se usan encabezados.

### Negrita, cursiva y resaltado

- **Negrita:** **1-3 por idea**: el concepto clave en su primera aparición y, si hace falta, la frase que resume la idea. Nunca párrafos enteros.
- *Cursiva:* títulos de obras, términos en otro idioma y, muy de vez en cuando, énfasis.
- `==Resaltado==` y subrayado HTML: **no se usan**.

### Citas y subrayados

- En la nota del **Libro**, cada subrayado va como cita: `> [marca] Texto (p. 45) ^c03-s01`. Es el único sitio con texto literal del autor. Debajo de la idea del capítulo puede ir `*Tu idea:*` y, al final del bloque, `*Tu apunte:*`, `**Feedback:**` y `**Sobre tus apuntes:**`.
- En una **Idea** o **Píldora**, como mucho **una cita breve** (una frase) entre comillas angulares y con su autor. El resto, siempre con palabras propias.

### Puntuación (norma española)

- Signos de apertura siempre: ¿…? ¡…!
- Comillas angulares «…» en primer nivel; “…” dentro de ellas.
- Raya (—) para incisos; guion (-) solo en compuestos y en `Título - Autor`.
- Coma decimal (3,5) y espacio en miles (10 000).

### Listas, enlaces y otros

- El texto de una idea es **prosa** (3-6 líneas). Lista solo si hay 3 o más elementos paralelos; como mucho una por nota.
- **Enlaces:** se enlaza la **primera mención** de cada concepto, autor o libro; no se repite el enlace en la misma nota.
- Sin emojis ni callouts en ideas, conceptos, libros y píldoras (sí en `Inicio` y en notas de sistema).
- Pregunta: una sola frase «¿por qué…?» o «¿cómo…?». Respuesta: 1-3 frases.
- **Explicar, no sentenciar.** No se juzga una época pasada con criterios de hoy; las valoraciones se atribuyen («el autor lo considera…»).

---

## Fuentes

**Obsidian:** [Propiedades](https://obsidian.md/help/properties) · [Enlaces](https://obsidian.md/help/links) · [Bases](https://obsidian.md/help/bases) · [Canvas](https://obsidian.md/help/plugins/canvas) · [Sintaxis avanzada (Mermaid)](https://obsidian.md/help/advanced-syntax) · [Steph Ango — How I use Obsidian](https://stephango.com/vault)

**Notas y organización:** [Matuschak — Evergreen notes](https://notes.andymatuschak.org/z4SDCZQeRo4xFEQ8H4qrSqd68ucpgE6LU155C) · Ahrens, *How to Take Smart Notes* (2017) · [Tiago Forte — PARA](https://buildingasecondbrain.com/para) · [Nick Milo — ACE](https://blog.linkingyourthinking.com/notes/ace-folder-framework)

**Aprendizaje:** [Dunlosky et al. (2013)](https://www.psychologicalscience.org/journals/pspi/1529100612453266/) · [Roediger y Karpicke (2006)](https://profiles.wustl.edu/en/publications/test-enhanced-learning-taking-memory-tests-improves-long-term-ret/) · [Smith y Karpicke (2014)](https://learninglab.psych.purdue.edu/downloads/2014/2014_Smith_Karpicke_Memory.pdf) · [Schindler y Richter (2023)](https://link.springer.com/article/10.1007/s10648-023-09758-w) · [Bastani et al. (2025)](https://ideas.repec.org/a/nas/journl/v122y2025pe2422633122.html) · [Benchmark de FSRS](https://expertium.github.io/Benchmark.html) · [Nesbit y Adesope (2006)](https://www.sfu.ca/~jcnesbit/research/nesbitadesope2006.htm) · [Schroeder et al. (2018)](https://link.springer.com/doi/10.1007/s10648-017-9403-9)

**Subrayado:** [Ponce, Mayer y Méndez (2022)](https://link.springer.com/10.1007/s10648-021-09654-1) · [Leopold y Leutner (2015)](https://link.springer.com/article/10.1007/s11409-014-9130-2) · [Adler — How to Mark a Book](https://pages.uoregon.edu/imcneely/Ians_webpage/Marking_a_book.html) · [Chi et al. (1989)](https://serc.carleton.edu/resources/19512.html)

**Explicar:** [Farnam Street — Feynman Technique](https://fs.blog/2021/02/feynman-learning-technique/) · [Escala INFLESZ](https://recyt.fecyt.es/index.php/ASSN/article/view/1953)
