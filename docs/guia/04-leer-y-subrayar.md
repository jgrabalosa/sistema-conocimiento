# 4. Leer y subrayar

Al terminar este paso sabrás subrayar de forma que el robot te entienda, en PDF y en papel, y tendrás listo el proyecto de Claude para dictar los libros en papel.

## La regla común

- **La frase subrayada se entiende sola**, sin mirar la página.
- Lee el apartado entero y subraya después, no en la primera pasada.
- Subraya poco. El fallo típico es subrayar demasiado. Cuánto, según el tipo de libro, está en la guía del sistema (sección «Cómo subrayar»).
- Si un capítulo es un argumento, numera cada paso («uno», «dos»…) para ver si falta un eslabón.

## Las marcas

| Marca | En papel (lo dices al dictar) | En PDF (Zotero) |
|---|---|---|
| Importante | (nada) | amarillo |
| **Clave** del capítulo | «estrella» | rojo |
| **Duda**: no lo entiendes | «duda» | morado |
| **Desacuerdo** | «no» | gris |
| **Acuerdo** fuerte | «sí» | (no hay color: si quieres, escríbelo en un comentario, que cuenta como tu apunte) |
| **Pasos** de un argumento | «uno», «dos»… | comentario «1», «2»… |
| **Pasaje entero**, que no se recorta | «entero» | comentario «entero» |
| **Tu apunte** | cualquier otra cosa que digas a mitad | cualquier otro comentario, o una nota adhesiva |

Tabla completa: [palabras reservadas](../referencia/palabras-reservadas.md).

## Libros en PDF (Zotero)

1. Mete el PDF en Zotero, en `Libros/Divulgación` o `Libros/Técnicos`.
2. Ponle de título `Título - Autor` (es el nombre que tendrá su ficha).
3. Subraya en el PC o en la tablet, con los colores y comentarios de la tabla.
4. **Nada más.** El robot ve cada noche por dónde vas. Cuando pasas la última página de un capítulo (según el índice del PDF), o llevas 7 días sin subrayar en ese libro, lo procesa.

**Solo PDF.** Si tienes un EPUB, conviértelo antes: [EPUB a PDF](../como-hacer/epub-a-pdf.md). El PDF necesita un índice (marcadores) para que el robot sepa dónde empieza cada capítulo; casi todos los libros lo traen.

## Libros en papel (dictado a Claude)

Lees con lápiz y, al acabar cada capítulo, le dictas a Claude lo que subrayaste. Claude lo guarda en la bóveda tal cual, con un formato fijo, y esa noche el robot lo procesa.

### Preparar el proyecto de Claude (una sola vez)

1. En [claude.ai](https://claude.ai), crea un **proyecto** (por ejemplo, «Lecturas»).
2. Añade la skill [`dictado-de-papel`](../../skills/dictado-de-papel/SKILL.md) a tu cuenta (ver [`skills/`](../../skills/README.md)).
3. Conecta la carpeta de tu bóveda desde la **app de escritorio de Claude** (menú **+ → Añadir carpeta**). Así Claude puede escribir el dictado en `99 Sistema/Subrayado bruto/Papel/`. El PC tiene que estar encendido con la app abierta; desde el móvil puedes dictar igual.

### Dictar un capítulo

1. Di el libro y el capítulo: «*De la brevedad de la vida*, de Séneca, capítulo 3».
2. Dicta cada subrayado con su página y su marca: «página 45, estrella: …». Puede ir en varios mensajes; Claude solo contesta «Recibido» o dudas breves.
3. Lo que comentes a mitad que no sea texto del libro es **tu apunte**.
4. Cierra con **«capítulo finalizado»**. Claude te pregunta juntas las dudas que cambian el sentido (una palabra que no entendió, por ejemplo) y guarda el dictado.
5. En el último capítulo, di **«fin del libro»**.

Receta completa: [dictar un capítulo](../como-hacer/dictar-un-capitulo.md). Formato del fichero: [formato del dictado](../referencia/formato-del-dictado.md).

## Comprobar

- **PDF:** haz unos subrayados de prueba en Zotero y, con Zotero abierto, ejecuta `scripts\Exportar subrayados.cmd` (antes edita `scripts\rutas.ps1` con tus rutas). Deberían aparecer en `99 Sistema/Subrayado bruto/Libros/`.
- **Papel:** dicta dos frases de prueba y comprueba que aparece el fichero en `99 Sistema/Subrayado bruto/Papel/<Título - Autor>/`. Bórralo después si era solo una prueba.

Siguiente: [5. Claves y Telegram](05-claves-y-telegram.md).
