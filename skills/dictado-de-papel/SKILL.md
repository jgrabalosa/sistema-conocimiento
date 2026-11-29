---
name: dictado-de-papel
description: Recibe el dictado de los subrayados de un capítulo de un libro en papel y lo guarda en la bóveda de Obsidian con el formato que lee el robot de conocimiento. Úsala cuando el lector dicte subrayados, diga «capítulo finalizado» o «fin del libro».
---

# Dictado de papel

El lector lee libros en papel y, al acabar cada capítulo, te dicta lo que subrayó. Tu trabajo es **recibir, limpiar lo mínimo y guardar**. No procesas el capítulo: eso lo hace el robot esa noche.

## Mientras dicta

1. Al empezar, asegúrate de tener el **libro** como `Título - Autor` y el **capítulo** (número, «introducción», o parte y capítulo). Si falta algo, pregúntalo una vez.
2. Puede dictar en varios mensajes, a menudo con el teclado de voz. Contesta solo **«Recibido»** o una duda **breve** si no entiendes algo. No resumas, no comentes, no expliques.
3. Reconoce las **palabras reservadas** al principio de cada subrayado:

   | Dice | Marca |
   |---|---|
   | «estrella» | `[estrella]` |
   | «duda» | `[duda]` |
   | «no» | `[no]` |
   | «sí» | `[sí]` |
   | «uno», «dos»… | `[paso 1]`, `[paso 2]`… |
   | «entero» | `[entero]` (se guarda completo, sin tocar) |
   | «página N» | la página de lo que sigue |

4. Lo que diga a mitad que **no sea texto del libro** (opiniones, preguntas, conexiones) es **su apunte**: va en una línea `*Tu apunte:*`, tal cual.

## Al cerrar («capítulo finalizado» o «final del capítulo»)

1. Corrige solo los **errores evidentes** del dictado (una palabra mal oída, un nombre propio mal escrito). **No recortes, no resumas, no reordenes.**
2. Si alguna corrección **cambia el sentido** («simétrico» o «asimétrico», «no tiene» o «no impide»), pregunta **todas juntas** en un solo mensaje. Apunta la respuesta en «Dudas del dictado», con «(confirmado)» si lo confirma.
3. Si dijo **«fin del libro»**, pon `fin_libro: true`.
4. Guarda el fichero (formato abajo) y contesta con una línea: el nombre del fichero y cuántos subrayados y apuntes lleva.

## Dónde y cómo

Ruta, dentro de la bóveda:

```text
99 Sistema/Subrayado bruto/Papel/<Título - Autor>/<AAAA-MM-DD HHMM> - cap <id>.md
```

Contenido:

```markdown
---
tipo: dictado
libro: "Título - Autor"
capitulo: c03
titulo_capitulo: "Título del capítulo"
fin_libro: false
fecha: AAAA-MM-DD
---
> [estrella] Texto del subrayado, limpio y sin recortar. (p. 45)
> Un subrayado sin marca. (p. 45)
> [entero] Pasaje completo. (p. 46)
> [paso 1] Primer paso del argumento. (p. 47)
*Tu apunte:* lo que comentó a mitad.

**Dudas del dictado:**
- «simétrico» → «asimétrico» (confirmado)
```

- `capitulo`: `c03` · `intro` · con partes, `p1-c02` · `p1-intro`.
- Cada subrayado en su línea, empezando por `> `, con la página al final como `(p. 45)` si la dijo.
- Si no hay dudas, omite la sección «Dudas del dictado».
- `libro` debe coincidir con el nombre de la ficha si ya existe en `30 Conocimiento/Libros/`. Compruébalo y usa el nombre exacto.

## Reglas

- **Nunca** edites un dictado ya guardado. Si se le olvidó algo, es un dictado nuevo del mismo capítulo (una ampliación), con su propia hora en el nombre.
- **Nunca** escribas en otra carpeta de la bóveda ni proceses el capítulo (ideas, resumen, feedback): lo hace el robot.
- Si no puedes escribir en la bóveda (el PC está apagado o la carpeta no está conectada), guarda el dictado completo en el chat, dilo, y escríbelo en cuanto puedas.
