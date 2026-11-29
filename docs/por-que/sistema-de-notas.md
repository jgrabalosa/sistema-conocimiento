# El sistema de notas

De dónde sale cada pieza de la bóveda, quién lo propuso y qué cogemos de cada uno.

## El esquema

```mermaid
flowchart LR
  S[Subrayados<br/>en la ficha del libro] --> I[Ideas<br/>una nota por idea]
  S -. orden del autor .-> H[Hilo<br/>en la ficha]
  I --> C[Conceptos<br/>ideas de varios autores]
  C --> M[Mapas<br/>uno por rama]
  I --> P[Píldoras<br/>para el público]
  H --> P
```

- **Subrayado:** lo que marcaste, literal y con su página. Vive en la ficha del libro. Es material de paso.
- **Idea:** una sola afirmación con su porqué, en tus palabras, que se entiende sin el libro. Es la unidad para pensar y para repasar.
- **Hilo:** cómo encadena el autor las ideas de un capítulo, en su orden y con el porqué de cada paso.
- **Concepto:** el tema de varias ideas, de varios autores, con lo que dice cada uno.
- **Mapa:** una nota por rama (Mente, Filosofía…) que reúne sus conceptos por temas.
- **Píldora:** lo que lee el público. Se construye con ideas revisadas.

Dos capas, como propone Matuschak: las **notas para ti** (ideas, conceptos) y el **contenido para los demás** (píldoras) son cosas distintas.

## De quién es cada parte

### Zettelkasten: Niklas Luhmann y Sönke Ahrens

**Quiénes:** Niklas Luhmann, sociólogo alemán, escribió unas 90 000 fichas enlazadas entre sí, su *Zettelkasten* («caja de fichas»), y con ellas decenas de libros. Sönke Ahrens explicó el método en *How to Take Smart Notes* (2017).

**Qué dicen:**
- El flujo es **leer → nota de lectura → nota permanente → enlazar**.
- Los subrayados y las notas de lectura son **material de paso**: si no los conviertes en notas propias, se acumulan y no sirven.
- La nota permanente es **atómica** (una idea), **autónoma** (la entiende cualquiera sin más contexto) y **en tus palabras**, como si la escribieras para otra persona.
- Luhmann encadenaba fichas en **secuencias de pensamiento** a las que volvía y que ampliaba; con el tiempo, esas cadenas se convertían en textos.

**Qué cogemos:** subrayado → idea propia → enlaces. Las citas literales se quedan en la ficha del libro. El **hilo** sale de las secuencias de Luhmann.

### Notas *evergreen*: Andy Matuschak

**Quién:** investigador independiente sobre herramientas para pensar y aprender; publica sus propias notas en abierto.

**Qué dice:**
- **Atómicas:** una sola cosa, pero entera. Si se fragmentan demasiado, también se rompe la red de enlaces.
- **Un título nítido es la prueba:** si cuesta titular una nota, trata de varias cosas o el pensamiento está confuso.
- **Títulos que afirman**, en frase completa, que funcionan como una «API»: se pueden usar como enlace dentro de una frase.
- **Orientadas a concepto**, no a libro ni a autor: así salen las conexiones entre fuentes.
- **Densamente enlazadas** y **asociativas**, no jerárquicas.
- Un texto largo sale de **ordenar títulos** de notas y escribir las que faltan.

**Qué cogemos:** la definición de idea, los títulos-afirmación, los conceptos que reúnen a varios autores y la forma de pasar de ideas a píldoras.

### El principio de atomicidad: zettelkasten.de

**Quiénes:** Christian Tietze y Sascha Fast, autores de zettelkasten.de.

**Qué dicen:** juntar lo que va junto y separar los asuntos; cada nota, una unidad de conocimiento. Es una brújula, no una ley. Además proponen **notas de estructura**: notas que ordenan otras notas y dicen cómo se relacionan.

**Qué cogemos:** el hilo es una nota de estructura dentro de la ficha del libro, y el enfoque de cada píldora también.

### Cómo se monta en Obsidian: Steph Ango

**Quién:** CEO de Obsidian. Explica su forma de trabajar en *How I use Obsidian*.

**Qué dice:** una propiedad `categories` en cada nota; vistas tipo base de datos (Bases); toda nota nace de una plantilla; enlazar mucho, aunque la nota enlazada aún no exista; Markdown estándar y fechas `AAAA-MM-DD`; pocas carpetas.

**Qué cogemos:** las plantillas, las propiedades, las notas de categoría con su vista, `Inicio` como panel y el Markdown estándar, que el robot puede leer fuera de Obsidian.

### Las carpetas: Tiago Forte (PARA) y Nick Milo (mapas)

**Quiénes:** Tiago Forte, autor de *Building a Second Brain*, propone **PARA**: Proyectos, Áreas, Recursos y Archivo, ordenados por grado de acción. Nick Milo propone los **mapas de contenido** (MOC): notas que reúnen y ordenan otras notas.

**Qué cogemos:** el primer nivel de carpetas (`10 Proyectos`, `20 Áreas`, `40 Referencias`, `90 Archivo`) y, dentro de `30 Conocimiento`, notas planas reunidas por mapas: uno por rama, con los conceptos agrupados por temas. Las ideas no se ordenan con carpetas ni etiquetas: cuelgan de cuatro ejes, que son concepto, pensador, libro y rama.

### Cómo marcar un libro: Mortimer Adler

**Quién:** filósofo y autor de *Cómo leer un libro* y del ensayo *How to Mark a Book*.

**Qué dice:** un libro se hace tuyo marcándolo. Propone marcas de margen: subrayar lo importante, una línea vertical para pasajes largos, estrellas para lo más importante, números para los pasos de un argumento, y anotar preguntas y desacuerdos.

**Qué cogemos:** las palabras reservadas (estrella, duda, no, sí, uno-dos, entero) y los colores de Zotero.

### Explicar para entender: Richard Feynman

**Quién:** físico, premio Nobel, famoso por explicar lo difícil con palabras sencillas.

**Qué dice** (la «técnica de Feynman», como se la conoce): si no puedes explicar algo de forma sencilla, todavía no lo entiendes. Explícalo como a un niño y vuelve al libro donde te atasques.

**Qué cogemos:** una de cada cuatro preguntas abiertas del repaso es «explícaselo a alguien de 10 años», y las píldoras se escriben así.

### Las preguntas: Piotr Wozniak

**Quién:** creador de SuperMemo, el primer programa de repaso espaciado. Escribió *Effective learning: Twenty rules of formulating knowledge* (1999).

**Qué dice:** cada tarjeta comprueba **una sola cosa**. Si una pregunta compleja se recuerda a medias, el repaso se programa mal.

**Qué cogemos:** una pregunta por idea, sobre su única afirmación, cuya respuesta sale del propio texto.

## Las reglas que salen de todo esto

Están en la bóveda, en `99 Sistema/Guía de uso.md`, y mandan sobre todo lo demás. Lo esencial:

- **Idea:** una sola afirmación, la de su título, explicada con su porqué, que se entiende sola sin el libro y cuya pregunta se contesta con su propio texto.
- **Nada se afirma sin un subrayado detrás.**
- **Concepto:** sustantivo en singular, definición breve y «qué dice cada autor».
- **Hilo:** las ideas del capítulo en el orden del autor, con conectores de una lista cerrada; si falta un eslabón, se escribe la idea que falta, no se inventa el puente.

Los errores que nos llevaron a estas reglas: [la idea y el hilo](la-idea-y-el-hilo.md).

## Fuentes

- Ahrens, S. (2017). *How to Take Smart Notes*.
- [Matuschak, *Evergreen notes*](https://notes.andymatuschak.org/z4SDCZQeRo4xFEQ8H4qrSqd68ucpgE6LU155C), y sus notas sobre títulos, atomicidad y escritura.
- [zettelkasten.de](https://zettelkasten.de): *The Principle of Atomicity*, notas de estructura.
- [Steph Ango, *How I use Obsidian*](https://stephango.com/vault).
- [Tiago Forte, PARA](https://buildingasecondbrain.com/para) · [Nick Milo, ACE y mapas de contenido](https://blog.linkingyourthinking.com/notes/ace-folder-framework).
- [Adler, *How to Mark a Book*](https://pages.uoregon.edu/imcneely/Ians_webpage/Marking_a_book.html).
- [Farnam Street, *The Feynman Technique*](https://fs.blog/2021/02/feynman-learning-technique/).
- Wozniak, P. (1999). *Effective learning: Twenty rules of formulating knowledge* (supermemo.com).
