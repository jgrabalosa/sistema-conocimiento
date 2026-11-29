# Telegram: horario y órdenes

El bot solo atiende a tu chat (`TELEGRAM_CHAT_ID`). Corre en tu PC: si el PC está apagado, no contesta, y al encenderlo se pone al día.

## Horario

| Cuándo | Qué te llega |
|---|---|
| Cada día, 8:00 | **Pregunta de generación** («*Libro*, cap. N: ¿cuál es la idea en una frase?», como mucho 2 al día; caduca a los 10 días) y el **resumen de la noche**: ideas nuevas, valoración del subrayado, huecos con su página, respuesta a tus apuntes, dudas de dictado sin confirmar, tarjetas nuevas, fallos y cuántas ideas tienes por revisar |
| Miércoles, 8:00 | Además, el **tema del examen** y qué repasar |
| Cada día, 20:44 | **Repaso**: hasta 6 preguntas, una a una |
| Sábado, 12:00 | **Examen**: 5 de test, 1 de relacionar autores y 1 Feynman |

Las horas se cambian en `config.toml`.

## Cómo son las preguntas del repaso

- **Qué entra:** las ideas en `lista` y las tarjetas del modo estudio. Mazos: `biblioteca`, `tecnicos` y `estudio/<asignatura>`.
- **La primera vez**, test: 4 opciones con botones.
- **Después**, abiertas: 4 de cada 10, y 7 de cada 10 cuando ya la sabes. Las corrige el modelo en el momento (Otra vez · Difícil · Bien · Fácil). Si la API falla, te enseña la respuesta y te pones tú la nota.
- **1 de cada 4 abiertas** es Feynman: «explícaselo a alguien de 10 años».
- Puedes contestar con el teclado de voz: no cuentan las faltas.

## Órdenes

| Orden | Qué hace |
|---|---|
| `/repaso` | Una tanda de repaso ahora |
| `/repaso tecnicos` · `/repaso estudio` · `/repaso <asignatura>` | Una tanda de ese mazo |
| `/saltar` | Pasa la pregunta actual (o la de generación) |
| `/parar` | Termina el repaso |
| `/examen` | Cómo va el examen de la semana |
| `/examen <asignatura> <AAAA-MM-DD>` | Modo examen de estudio hasta esa fecha: sus preguntas primero y más retención |
| `/examenes` | Ver los exámenes de estudio |
| `/resumen <asignatura>` | Esta noche, un resumen de la asignatura |
| `/pausa` · `/seguir` | Parar o reanudar el robot |
| `/estado` | Cómo está el robot |
| `/ayuda` | La lista de órdenes |
