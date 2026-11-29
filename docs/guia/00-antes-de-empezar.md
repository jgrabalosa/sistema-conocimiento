# 0. Antes de empezar

En este paso entiendes las piezas del sistema y decides cuáles quieres. No instalas nada todavía.

## Las piezas

| Pieza | Para qué | ¿Imprescindible? |
|---|---|---|
| **Obsidian** | La bóveda: tus libros, ideas y conceptos, en ficheros de texto | Sí |
| **Zotero** | Leer y subrayar PDF en el PC y en la tablet | Si lees en PDF |
| **Claude** (un proyecto con la skill de dictado) | Dictar lo que subrayas en los libros en papel | Si lees en papel |
| **El robot** (Python) | Convertir cada noche tus subrayados en ideas, feedback, conceptos y preguntas | Sí, es el corazón |
| **API de Anthropic** | El modelo que usa el robot | Sí |
| **Telegram** | La pregunta de la mañana, el repaso y el examen | Sí |
| **Syncthing** | Llevar la bóveda al móvil y a la tablet | Si quieres la bóveda fuera del PC |
| **Git y GitHub** | Copia de seguridad diaria de la bóveda | Recomendado |
| **Calibre** | Convertir un EPUB en PDF | Solo si te llegan EPUB |

## Qué haces tú y qué hace el robot

| Tú | El robot |
|---|---|
| Lees y subrayas, con las marcas de la guía | Detecta qué capítulos has terminado |
| Dictas los libros en papel a Claude | Limpia los subrayados y los pasa a la ficha del libro |
| Contestas en Telegram: la idea del capítulo, el repaso y el examen | Escribe las ideas como `nueva`, con su pregunta y su respuesta |
| Revisas cada idea y la pasas a `lista` o `descartada` | Te dice qué se te escapó al subrayar, con la página |
| Si quieres, escribes píldoras para explicar lo aprendido | Crea los conceptos y los autores que faltan y los coloca en su mapa |
| | Te hace las preguntas con repaso espaciado y el examen del sábado |

## Lo que cuesta

- **Dinero:** solo la API de Anthropic. Cada capítulo cuesta unos céntimos (va por lotes, a mitad de precio). Leyendo un par de libros a la vez, del orden de 15 a 25 dólares al mes. El robot trae dos topes en `config.toml` (por noche y por mes), y además conviene poner un límite de gasto en la Claude Console.
- **Tiempo de montaje:** unas 3 horas la primera vez.
- **Tiempo al día:** contestar en Telegram (5-10 minutos) y revisar las ideas nuevas (unos minutos por idea).

## Requisitos del PC

- **Windows 10 u 11.** El robot usa tareas programadas de Windows y PowerShell. No funciona en Mac ni en Linux tal como está.
- Que esté encendido alguna vez por la noche. Si no lo está, el robot corre al iniciar sesión al día siguiente.
- Unos 2 GB libres (Python, el entorno del robot y tus PDF).

## Antes de seguir

- Decide **dónde vivirá la bóveda**, por ejemplo `C:\Users\TU_USUARIO\Documents\Conocimiento`. La usarás en varios pasos.
- Decide **dónde vivirá este repositorio**, por ejemplo `C:\Users\TU_USUARIO\Documents\sistema-conocimiento`. Mejor fuera de la bóveda, para que Syncthing no lo lleve al móvil.

Siguiente: [1. Instalar los programas](01-instalar-programas.md).
