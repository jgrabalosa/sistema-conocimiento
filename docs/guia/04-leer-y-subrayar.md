# 4. Leer y subrayar

Al terminar este paso sabrás cómo subrayar para que el robot te entienda, en PDF o en papel, y tendrás todo preparado para empezar tu primer libro.

**La idea:** tú solo lees y marcas. Al acabar cada capítulo, el robot recoge tus marcas esa noche y a la mañana siguiente te cuenta qué ha sacado.

## PDF o papel

Puedes leer de las dos formas, incluso a la vez con libros distintos. Lo único que cambia es cómo llegan tus subrayados a la bóveda:

| | **PDF** | **Papel** |
|---|---|---|
| Dónde lees | Zotero, en el PC o en la tablet | El libro, con lápiz |
| Cómo marcas | Colores y comentarios | Marcas en el margen |
| Al acabar un capítulo | Nada: el robot se da cuenta solo | Le dictas a Claude lo que subrayaste |
| Cuándo lo procesa el robot | La noche después de pasar la última página del capítulo (o tras 7 días sin subrayar en ese libro) | La noche después de dictarlo |

## Cómo subrayar (vale para los dos)

Tres reglas:

1. **Lee el apartado entero y subraya después**, no en la primera pasada. Así marcas lo importante, no lo primero que suena bien.
2. **La frase subrayada se entiende sola**, sin mirar la página.
3. **Subraya poco.** El fallo más común es subrayar demasiado, sobre todo cuando el tema es nuevo para ti.

Cuánto, según el libro:

| Tipo de libro | Qué subrayar | Cuánto |
|---|---|---|
| **Divulgación sencilla** | La idea clave de cada tema o pensador, el ejemplo que la explica y la crítica que recibe | 3-6 por capítulo |
| **Ensayo con argumentos** | La tesis y cada paso del argumento, numerado | 5-10 por capítulo |
| **Libro que resume a otros autores** | La tesis del propio autor y, de cada libro que cita, una frase con su mejor ejemplo | 4-8 por capítulo |
| **Técnico** (programación, ciencias…) | Solo definiciones, leyes, fórmulas y supuestos. En los ejemplos resueltos, **comenta por qué se hace cada paso** | Poco subrayado, mucho comentario |

¿Por qué así? Subrayar ayuda, sobre todo a recordar, pero solo si se subraya poco y se revisa lo marcado ([la investigación](../por-que/investigacion.md#subrayar)). Por eso el robot te da **feedback de cada capítulo**.

## Las marcas

Son las de Mortimer Adler (*How to Mark a Book*). Con ellas le dices al robot qué importa más, qué no entiendes y qué no compartes.

| Quieres marcar… | En papel, dices | En PDF (Zotero) |
|---|---|---|
| Algo importante | nada, solo el texto | amarillo |
| **Lo clave** del capítulo (con moderación) | «estrella» | rojo |
| Algo que **no entiendes** | «duda» | morado |
| Algo con lo que **no estás de acuerdo** | «no» | gris |
| Algo con lo que **estás muy de acuerdo** | «sí» | (no hay color) |
| Los **pasos de un argumento** | «uno», «dos»… | comentario `1`, `2`… |
| Un pasaje que **no se puede recortar** | «entero» | comentario `entero` |
| **Un comentario tuyo** (no es texto del libro) | cualquier otra cosa que digas | cualquier otro comentario, o una nota adhesiva |

Tus comentarios no se pierden: el robot decide con cada uno si sale una idea, si amplía otra o si te contesta (cuando es una pregunta).

## Si lees en PDF

1. **Si es EPUB, conviértelo** a PDF ([receta](../como-hacer/epub-a-pdf.md)). El PDF tiene que tener índice (marcadores): el robot lo usa para saber dónde empieza cada capítulo.
2. **Mételo en Zotero**, en `Libros/Divulgación` (o `Libros/Técnicos` si es de tu oficio).
3. **Ponle de título `Título - Autor`.** Es el nombre que tendrá su ficha.
4. **Lee y subraya**, en el PC o en la tablet.

Y nada más. Cada noche el robot mira por qué página vas. Para que vea lo de la tablet, Zotero tiene que estar abierto en el PC (el instalador del robot lo deja abriéndose al iniciar Windows).

## Si lees en papel

### Una sola vez: preparar Claude

1. En [claude.ai](https://claude.ai), crea un **proyecto** (por ejemplo, «Lecturas»).
2. Añade la skill [`dictado-de-papel`](../../skills/dictado-de-papel/SKILL.md) a tu cuenta (ver [`skills/`](../../skills/README.md)).
3. Desde la **app de escritorio de Claude**, conecta la carpeta de tu bóveda (menú **+ → Añadir carpeta**). Así Claude puede guardar los dictados. El PC tiene que estar encendido con la app abierta; tú puedes dictar desde el móvil.

### Cada capítulo: dictar

1. **Di el libro y el capítulo:** «*De la brevedad de la vida* - Séneca, capítulo 3».
2. **Dicta cada subrayado** con su página y su marca: «Página 45, estrella: …». Puedes hacerlo en varios mensajes y con el teclado de voz. Claude solo contesta «Recibido».
3. **Comenta lo que quieras** a mitad: es tu apunte.
4. **Cierra con «capítulo finalizado».** Claude te pregunta juntas las dudas que cambian el sentido (una palabra que no entendió, por ejemplo) y guarda el dictado.
5. En el último capítulo, di **«fin del libro»**.

Claude no resume ni recorta nada: guarda tus subrayados tal cual. El trabajo lo hace el robot por la noche. Receta completa: [dictar un capítulo](../como-hacer/dictar-un-capitulo.md).

## Qué pasa después

1. **Esa noche**, el robot procesa el capítulo: limpia los subrayados (recorta lo que no aporta, salvo lo marcado «entero»), los pasa a la ficha del libro y escribe las ideas del capítulo como `nueva`.
2. **A las 8:00**, Telegram te pregunta: «¿cuál es la idea de este capítulo en una frase?». Contesta **antes** de mirar la ficha: generar la idea tú enseña más que leerla hecha.
3. Después te llega el **feedback del subrayado**:
   - si te has quedado corto o te has pasado;
   - qué cubres;
   - **hasta 3 cosas que se te escaparon, con su página**;
   - un consejo para el próximo capítulo.
4. **Lo que falta no se añade solo.** Si quieres, relees esas páginas y subrayas o dictas lo que falte: entra como ampliación.

Lo siguiente que haces tú es revisar las ideas nuevas ([paso 8](08-el-dia-a-dia.md)).

## Comprobar

- **PDF:** haz unos subrayados de prueba en Zotero y, con Zotero abierto, ejecuta `scripts\Exportar subrayados.cmd` (antes pon tus rutas en `scripts\rutas.ps1`). Tienen que aparecer en `99 Sistema/Subrayado bruto/Libros/`.
- **Papel:** dicta dos frases de prueba y comprueba que aparece el fichero en `99 Sistema/Subrayado bruto/Papel/<Título - Autor>/`.

Siguiente: [5. Claves y Telegram](05-claves-y-telegram.md).
