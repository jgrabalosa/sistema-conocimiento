# Formato del dictado de papel

Lo escribe Claude (con la skill `dictado-de-papel`) cuando dices «capítulo finalizado». El robot lo lee esa noche. **No se toca nunca más**: si se te olvidó algo, se dicta aparte y entra como ampliación.

## Dónde

```text
99 Sistema/Subrayado bruto/Papel/<Título - Autor>/<AAAA-MM-DD HHMM> - cap <id>.md
```

Ejemplo: `99 Sistema/Subrayado bruto/Papel/De la brevedad de la vida - Séneca/2026-11-29 2130 - cap 3.md`

## Qué lleva

```markdown
---
tipo: dictado
libro: "De la brevedad de la vida - Séneca"
capitulo: c03
titulo_capitulo: "Título del capítulo"
fin_libro: false
fecha: 2026-11-29
---
> [estrella] Texto del subrayado, limpio y sin recortar. (p. 45)
> Un subrayado normal, sin marca. (p. 45)
> [entero] Un pasaje que se conserva completo. (p. 46)
> [paso 1] Primer paso del argumento. (p. 47)
> [paso 2] Segundo paso. (p. 47)
*Tu apunte:* lo que comentaste a mitad.

**Dudas del dictado:**
- «simétrico» → «asimétrico» (confirmado)
```

## Reglas

| Campo | Valores |
|---|---|
| `libro` | `Título - Autor`, igual que el nombre de la ficha |
| `capitulo` | `c03` · `intro` · con partes: `p1-c02` · `p1-intro` |
| `titulo_capitulo` | el título, si lo tiene |
| `fin_libro` | `true` solo en el último capítulo |
| Marcas | `[estrella]` · `[duda]` · `[no]` · `[sí]` · `[entero]` · `[paso N]` o ninguna |
| Página | al final de cada subrayado: `(p. 45)` |
| Apuntes | una línea por apunte, empezando por `*Tu apunte:*` |
| Dudas | las correcciones que cambian el sentido, con «(confirmado)» si las confirmaste |

Claude corrige los errores evidentes del dictado (una palabra mal oída), pero **no recorta ni resume**: el recorte lo hace el robot, que conserva siempre los pasajes `entero`.
