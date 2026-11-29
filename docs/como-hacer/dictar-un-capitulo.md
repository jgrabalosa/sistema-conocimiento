# Dictar un capítulo de un libro en papel

Necesitas el proyecto de Claude con la skill [`dictado-de-papel`](../../skills/dictado-de-papel/SKILL.md) y la carpeta de la bóveda conectada (ver [paso 4](../guia/04-leer-y-subrayar.md)).

1. **Abre** el proyecto y di el libro y el capítulo:
   > *De la brevedad de la vida* - Séneca, capítulo 3.
2. **Dicta cada subrayado** con su página y, si la tiene, su marca:
   > Página 45, estrella: «…».
   > Entero: «…».
   > Uno: «…». Dos: «…».
   Puedes dictar en varios mensajes, con el teclado de voz. Claude solo contesta «Recibido» o hace una pregunta breve si no entiende algo.
3. **Comenta lo que quieras** a mitad («esto me recuerda a…», «¿esto no contradice lo de antes?»). No es texto del libro: es **tu apunte**, y el robot decidirá si sale una idea, si amplía otra o si te contesta.
4. **Cierra** con «capítulo finalizado». Claude te pregunta, todas juntas, las dudas que cambian el sentido («¿“simétrico” o “asimétrico”?»).
5. Claude **guarda el dictado** en `99 Sistema/Subrayado bruto/Papel/<Título - Autor>/` y te dice el nombre del fichero. **No procesa el capítulo**: lo hace el robot esa noche.

En el último capítulo del libro, di «fin del libro».

## Si se te olvidó algo

Dicta solo lo que falta, con el mismo libro y capítulo. Entra como **ampliación**: el robot lo añade al final del bloque del capítulo.

## Si el PC está apagado

Claude no puede escribir en la bóveda. Te guarda el dictado en el chat y lo escribe en cuanto el PC esté encendido con la app de Claude abierta (díselo: «guarda el dictado pendiente»).
