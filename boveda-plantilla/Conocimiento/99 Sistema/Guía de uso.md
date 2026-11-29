# Guía de uso del sistema de conocimiento

> Las reglas que cumple **todo** lo que se escribe en el sistema: tú, Claude, el robot o cualquier otra IA. Si otro documento dice otra cosa sobre cómo es una idea, un hilo, un concepto, una ruta o una píldora, **manda esta guía**. Se comprueba antes de dar algo por bueno.

**Regla de oro:** correcto y real antes que mucho. Nada se afirma sin un subrayado detrás.

---

## 1. Las piezas

| Pieza | Qué es | Dónde |
|---|---|---|
| **Subrayado** | Lo que marcaste, literal, con su página | Ficha del libro |
| **Idea** | Una afirmación con su porqué, que se entiende sola | `30 Conocimiento/Ideas/` |
| **Hilo** | Cómo encadena el autor las ideas de un capítulo: el orden y el porqué de cada paso | Ficha del libro, en cada capítulo |
| **Concepto** | El tema de varias ideas, de varios autores | `30 Conocimiento/Conceptos/` |
| **Ruta** | Un recorrido dentro de una rama (Estoicismo, Hábitos…), con niveles 1-3 | Taxonomía de píldoras |
| **Píldora** | Lo que lee el público: una tesis contada con 2-4 ideas (de concepto) o un tramo de un hilo (de hilo) | `10 Proyectos/Píldoras app/` |

## 2. La idea

**Definición:** una sola afirmación, la de su título, explicada con su porqué, que se entiende sola sin el libro y cuya pregunta se contesta con su propio texto.

**Comprobar, una a una:**
1. **Título:** la afirmación entera, en positivo, menos de 80 caracteres. Si necesita «y», son dos ideas.
2. **Texto (3-6 líneas):** la afirmación, su **porqué o cómo** y, si ayuda, un ejemplo. Nada que no sirva a la afirmación.
3. **Se entiende sola:** cada término técnico, explicado en una frase o enlazado a su concepto.
4. **Quién lo dice:** el pensador (Boecio) separado de la opinión del autor del libro («el autor sostiene…»).
5. **Pregunta:** «¿por qué…?» o «¿cómo…?», sobre esa única afirmación.
6. **Respuesta (1-3 frases):** sale **entera del texto**.
7. **Prueba:** cada frase tiene su subrayado; cada «por eso» está en el libro. Las citas, solo literales de los subrayados y breves; una frase célebre se comprueba.

**No es una idea:** un resumen del capítulo (eso es la «Idea del capítulo»), una lista de datos, una biografía o una mezcla de varias tesis.
**Sin tope:** un capítulo denso puede dar 20 ideas; lo que importa es que cada una cumpla lo de arriba. (El robot trae un tope configurable, `max_ideas`; súbelo si tus libros son densos.)

*Por qué:* una nota trata de una sola cosa, pero entera (Matuschak); si cuesta titularla, trata de varias. Ha de entenderse sin contexto y en tus palabras (Ahrens). Una pregunta comprueba una sola cosa (Wozniak). El porqué enseña (interrogación elaborativa, utilidad moderada) y resumir apenas (Dunlosky et al., 2013).

## 3. El hilo (que no se pierda la historia del autor)

Al trocear en ideas se pierde lo que mejor hace un buen autor: **cómo pasa de una idea a otra**. Un buen divulgador, en 4-5 páginas, encadena muchas ideas con un porqué. El hilo guarda eso.

**Qué es:** en la ficha del libro, debajo de cada capítulo, la secuencia de las ideas del capítulo **en el orden del autor**, con el **conector** que las une. Ejemplo (los títulos son ilustrativos):

```text
**Hilo:**
1. [[Para Boecio la felicidad verdadera es Dios, que es el bien mismo]]
2. → porque: [[Los bienes de la fortuna se pierden]]
3. → y de ahí: [[Boecio hace de puente entre la filosofía antigua y la cristiana]]
4. → pero: [[…]] (la objeción que plantea el autor)
```

**Reglas:**
1. **Conectores de una lista cerrada:** *porque* · *por eso* · *pero* · *por ejemplo* · *en cambio* (otro autor) · *y entonces* (lo que vino después) · *lo que lleva a la pregunta*.
2. **Cada paso es un enlace a una idea.** Si falta un eslabón, se escribe la idea que falta (de los subrayados), no se inventa el puente.
3. **El hilo es del autor**, en su orden. La relación entre autores distintos va en el concepto («Qué dice cada autor»).
4. **El repaso pregunta también por los pasos:** «¿qué lleva de A a B?».

*Por qué:* Luhmann encadenaba notas en secuencias de pensamiento que luego se convertían en textos; las notas de estructura ordenan notas con su relación (zettelkasten.de); el texto sale de ordenar títulos y unirlos (Matuschak). Las historias se entienden y se recuerdan mejor que la exposición (Mar et al., 2021), y quien sabe poco necesita las conexiones dichas (McNamara et al., 1996).

## 4. El concepto

1. **Título:** sustantivo en singular («Dicotomía del control»), con sus sinónimos en `aliases`.
2. **Definición breve**, en lenguaje sencillo.
3. **Qué dice cada autor** (con ideas de dos libros o más): la postura de cada uno y si **coinciden, chocan o se completan**.
4. **Relacionados** en los dos sentidos y su mapa.

*Por qué:* las notas se ordenan por concepto, no por libro, para que se vean las conexiones entre autores (Matuschak); sintetizar varios textos es compararlos y saber quién dice qué.

## 5. La ruta

1. Vive dentro de **una rama** y agrupa varios conceptos; cada píldora pertenece a una.
2. Tiene píldoras de **nivel 1, 2 y 3**. El nivel 2 se abre con la mitad del 1 hecha (mínimo 3); el 3, igual sobre el 2.
3. **Una ruta puede seguir un hilo:** sus píldoras, en el orden del autor, cuentan una historia que continúa de una a otra.

*Por qué:* el aprendizaje por dominio funciona, con un bloqueo suave porque la divulgación se apoya menos en sí misma que las matemáticas (Kulik et al., 1990).

## 6. La píldora

**Para quién:** gente **novata en el tema**. Se cuenta **como a un niño de 10 años**, en todos los niveles: el nivel cambia la **profundidad**, nunca el lenguaje.

**Dos maneras de montarla** (`tipo`):
- **De concepto:** **una tesis + 2-4 ideas `lista`**, cada una con su **relación con la tesis** dicha (causa, ejemplo, contraste, consecuencia, matiz, mito refutado). Varios autores.
- **De hilo:** un **tramo de 2-4 pasos de un hilo**, contado como historia, con los conectores del autor. Termina abriendo la pregunta que contesta la siguiente píldora de la ruta.

**Comprobar:**
1. **Una sola idea final**, que la tarjeta final deja clara.
2. **Gancho** que abre un hueco (una pregunta o una contradicción) y la píldora lo cierra.
3. **Conexiones dichas** (*porque*, *pero*, *por eso*). En nivel 3 se puede dejar una para el lector, y el reto se la pide.
4. **Analogías con su límite** («hasta aquí se parece»). Si hay un mito popular: mito → por qué no → lo que sí.
5. **Nada que distraiga:** si quitar un dato no empeora la explicación, fuera.
6. **Largo:** nivel 1, ~2 min (350-400 palabras, 5 tarjetas); nivel 2, 2-3 min (450-550, 6); nivel 3, hasta 4 min (650-750, 7-8). 90 palabras por tarjeta como mucho.
7. **Forma:** apertura (gancho) → tarjetas → tarjeta final (la idea en una frase, y «cómo aplicarlo hoy» si lo lleva) → cierre → reto inmediato.
8. **3 retos:** 1 inmediato y 2 para repasar más tarde; una sola respuesta correcta, que está en la píldora; las opciones falsas, creíbles.
9. **Visual:** como mucho uno, y solo si explica algo que el texto solo no explica.
10. **Audio:** guion para el oído (frases cortas, sin paréntesis, cifras con palabras).
11. **Fuentes:** autores y libros de cada idea; nada sin idea `lista` detrás.

*Por qué:* la memoria de trabajo sostiene 3-4 bloques (Cowan, 2001); historias mejor que exposición (Mar et al., 2021); la curiosidad nace de un hueco (Loewenstein; Kang et al., 2009); refutar mitos ayuda, g = 0,41 (Schroeder y Kucera, 2022); los detalles seductores restan (Rey, 2012); un buen gráfico ayuda, g = 0,39, y el decorativo resta (Guo et al., 2020); espaciar los retos fija (FSRS). Lenguaje claro: ISO 24495-1; legibilidad medida (Fernández Huerta).

## 7. Cómo se escribe (todo)

- **Explicar, no sentenciar.** Las valoraciones, atribuidas a quien las hace. No juzgar épocas pasadas con criterios de hoy.
- **Lenguaje sencillo:** frases cortas, una idea por frase, cada término técnico explicado la primera vez.
- **Títulos:** ideas, afirmación; conceptos, sustantivo singular; libros, «Título - Autor»; autores, nombre completo. Sin `: ? * " < > | / \ # ^ [ ]`.
- **Negrita:** 1-3 por idea, solo lo clave. Sin resaltado.
- **Derechos de autor:** texto propio; como mucho una cita breve; nunca la estructura de un libro copiada.
- **La IA exagera la ciencia:** «en un estudio con estudiantes» no es «la gente»; vigilar el tiempo verbal y el alcance (Peters y Chin-Yee, 2025).

## 8. Quién comprueba qué

| Qué | Quién |
|---|---|
| Formato, largo, legibilidad, valores de las categorías, enlaces, una cita como mucho | **Código** (barreras) |
| Una afirmación por idea, respuesta en el texto, hilo sin eslabones inventados, nada sin subrayado, exageraciones | **IA revisora aparte** (no la que escribió) |
| Si es verdad, si es su idea, si se entiende | **Tú**: nada pasa a `lista`, ni se publica, sin tu sí |

**Estados de una idea:** `nueva` (sin revisar) → `lista` (revisada) o `descartada`; `borrador` = era `lista` y se le añadió algo. Solo las `lista` van al repaso, al examen y a las píldoras.

---

**Fuentes:** Matuschak, notas *evergreen* y «How to write good prompts» · zettelkasten.de, atomicidad y notas de estructura · Ahrens, *How to Take Smart Notes* (2017) · Wozniak, *20 reglas* (1999) · Dunlosky et al. (2013) · Cowan (2001) · McNamara et al. (1996) · Mar et al. (2021) · Kang et al. (2009) · Schroeder y Kucera (2022) · Rey (2012) · Guo et al. (2020) · Kulik et al. (1990) · Peters y Chin-Yee (2025) · ISO 24495-1:2023.
