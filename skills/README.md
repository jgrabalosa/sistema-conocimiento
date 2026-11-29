# Skills para Claude

Una *skill* es una carpeta con un `SKILL.md`: instrucciones que Claude carga cuando la tarea encaja. Estas tres cubren lo que se hace en el chat:

| Skill | Para qué |
|---|---|
| [`dictado-de-papel`](dictado-de-papel/SKILL.md) | Recibir el dictado de un capítulo de un libro en papel y guardarlo en la bóveda con el formato que lee el robot |
| [`revisar-ideas`](revisar-ideas/SKILL.md) | Repasar contigo, una a una, las ideas `nueva` con la Guía de uso |
| [`hacer-pildora`](hacer-pildora/SKILL.md) | Hacer una píldora de concepto o de hilo, con tus dos momentos de decisión |

## Instalarlas

- **En claude.ai o la app de Claude:** comprime la carpeta de la skill en un ZIP y súbela en los ajustes de tu cuenta, en el apartado de skills (consulta la [ayuda de Claude](https://support.claude.com) si no lo encuentras).
- **En Claude Code:** copia la carpeta en `.claude/skills/` de tu proyecto o de tu usuario.

Las tres necesitan que Claude pueda leer y escribir en la bóveda: conecta la carpeta desde la app de escritorio de Claude (menú **+ → Añadir carpeta**) o trabaja en Claude Code dentro de la bóveda.

## Y el robot, ¿cómo sabe lo que tiene que hacer?

El robot no usa skills: sus instrucciones son los prompts de [`robot/prompts/`](../robot/prompts/), uno por trabajo (capítulo, ficha, mapa, test, corrección, generación, examen, criba de nombres, mantenimiento, «Qué dice cada autor», tarjetas y resúmenes de estudio). El del capítulo añade cada noche cuatro secciones de la guía de la bóveda, así que cambiando la guía cambias lo que hace. Lo que no puede dejarse a la voluntad del modelo está en el código (ver [el robot por dentro](../docs/por-que/el-robot-por-dentro.md)).
