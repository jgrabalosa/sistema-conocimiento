# 2. Crear la bóveda

Al terminar este paso tendrás tu bóveda de Obsidian con las carpetas, las plantillas, las vistas y las dos guías del sistema.

## 1. Copiar la plantilla

Copia la carpeta `boveda-plantilla\Conocimiento` del repositorio al sitio que elegiste en el paso 0, por ejemplo:

```powershell
Copy-Item -Recurse "C:\Users\TU_USUARIO\Documents\sistema-conocimiento\boveda-plantilla\Conocimiento" "C:\Users\TU_USUARIO\Documents\Conocimiento"
```

Copia, no muevas: así el repositorio queda limpio para actualizarlo.

## 2. Abrirla en Obsidian

1. Abre Obsidian.
2. Elige **«Abrir carpeta como bóveda»** y selecciona la carpeta que acabas de copiar.
3. Si Obsidian pregunta si confías en el autor, di que sí: la plantilla no trae plugins de la comunidad, solo ajustes.

Abre `Inicio`: es tu panel. Las vistas saldrán vacías hasta que haya libros e ideas.

## 3. Comprobar los ajustes

La plantilla ya trae esto configurado. Compruébalo en **Ajustes**:

| Dónde | Valor |
|---|---|
| Archivos y enlaces → Ubicación de las notas nuevas | `00 Bandeja` |
| Archivos y enlaces → Ubicación de los adjuntos | `99 Sistema/Anexos` |
| Plugins principales → Plantillas → Ubicación de las plantillas | `99 Sistema/Plantillas` |
| Plugins principales | Bases, Canvas, Plantillas y Propiedades, activados |

## 4. Leer las dos guías

Están dentro de la bóveda, en `99 Sistema`:

- **Guía de uso:** cómo es una idea, un hilo, un concepto y una píldora. Es la regla que manda.
- **Guía del sistema de conocimiento:** cómo funciona todo, las palabras reservadas, la guía de estilo. **El robot lee de aquí cuatro secciones** («Cómo subrayar», «Al terminar cada capítulo», «Libros técnicos» y «10. Guía de estilo»): puedes cambiar su contenido para ajustar el robot, pero no cambies esos títulos.

## Qué hay en la bóveda

```text
Inicio.md          tu panel
00 Bandeja/        notas nuevas sin clasificar
10 Proyectos/      tus proyectos; Píldoras app/ guarda las píldoras
20 Áreas/          tus áreas; Estudio/ es para el modo estudio
30 Conocimiento/   Libros · Ideas · Conceptos · Autores · Mapas
40 Referencias/    Resúmenes ajenos · Investigaciones
90 Archivo/        lo terminado
99 Sistema/        Plantillas · Bases · Anexos · Subrayado bruto · API · las guías
```

Detalle de cada nota y sus propiedades: [referencia de la bóveda](../referencia/boveda.md).

## Si ya tienes una bóveda

Puedes usar una bóveda aparte solo para esto (lo más sencillo) o copiar dentro de la tuya las carpetas `30 Conocimiento`, `99 Sistema` y la nota `Inicio`. El robot necesita exactamente esas rutas.

Siguiente: [3. Móvil y tablet](03-sincronizar-movil-y-tablet.md).
