# 6. Instalar el robot

Al terminar este paso tendrás el robot instalado, probado a mano y corriendo solo cada noche, y el bot de Telegram encendido.

Necesitas haber hecho los pasos 1, 2 y 5.

## 1. Configurar las rutas

Abre `robot\config.toml` con un editor de texto (el Bloc de notas vale) y cambia la sección `[rutas]`:

```toml
[rutas]
boveda = "C:/Users/TU_USUARIO/Documents/Conocimiento"   # tu bóveda
instalacion = ""                                        # vacío = la carpeta robot
zotero = "C:/Users/TU_USUARIO/Zotero"                    # el directorio de datos de Zotero
```

Usa barras `/`, no `\`. Si no usas Zotero, deja `zotero = ""`.

Revisa también:

- `[topes]`: cuánto puede gastar por noche y por mes. Empieza bajo.
- `[trabajos]`: qué hace cada noche. Si no vas a usar el modo estudio, pon `estudio = false`.
- Las horas del repaso, el aviso y el examen.

Todas las opciones: [configuración](../referencia/configuracion.md).

## 2. Instalar el entorno (sin tareas)

En PowerShell, desde la carpeta del repositorio:

```powershell
cd C:\Users\TU_USUARIO\Documents\sistema-conocimiento\robot
powershell -ExecutionPolicy Bypass -File .\windows\instalar.ps1 -SinTareas
```

El instalador:

1. comprueba Python 3.12 o superior;
2. crea el entorno `.venv` e instala lo necesario;
3. pasa los tests (si alguno falla, para);
4. mira si existen las tres variables de entorno (sin enseñarlas).

Con `-SinTareas` no crea todavía las tareas programadas.

## 3. Probar a mano

En el orden de la tabla. Ninguna de las tres primeras gasta nada.

| Orden | Qué comprueba |
|---|---|
| `.\.venv\Scripts\python -m robot_conocimiento estado` | Que lee la configuración y la bóveda |
| `.\.venv\Scripts\python -m robot_conocimiento noche --simular` | Qué haría esta noche, sin gastar ni escribir |
| `.\.venv\Scripts\python -m robot_conocimiento probar-telegram` | Que te llega un mensaje del bot |
| `.\.venv\Scripts\python -m robot_conocimiento prueba-api` | Que la clave funciona (gasta una fracción de céntimo) |

Si todo va bien, haz una noche de verdad:

```powershell
.\.venv\Scripts\python -m robot_conocimiento noche
```

La primera vez, si no hay nada que procesar, no llama a la API. Los resultados de un lote tardan: los recoge la pasada siguiente (o vuelve a lanzar `noche` al cabo de un rato).

## 4. Crear las tareas programadas

```powershell
powershell -ExecutionPolicy Bypass -File .\windows\instalar.ps1
```

Crea dos tareas en el Programador de tareas de Windows (sin arrancarlas):

| Tarea | Cuándo | Qué hace |
|---|---|---|
| **Conocimiento API** | 22:30, 23:30 y al iniciar sesión | La pasada de la noche: manda el lote y recoge el anterior |
| **Conocimiento Telegram** | Al iniciar sesión; se reinicia si se cae | El bot: aviso, repaso, examen y órdenes |

Y deja Zotero abriéndose (minimizado) al iniciar Windows, para que lo subrayado en la tablet llegue al PC.

Para arrancar el bot ya, sin reiniciar: abre el Programador de tareas, busca **Conocimiento Telegram** y pulsa **Ejecutar**. Escríbele `/estado` en Telegram.

## Comprobar

- En Telegram, `/ayuda` te da la lista de órdenes y `/estado` cómo está todo.
- Tras la primera noche con algo que hacer, mira el registro en la bóveda: `99 Sistema/API/Registro/AAAA-MM-DD.md`.
- Lo gastado está en `99 Sistema/API/consumos.csv` (estimado) y en la Console (real).

## Actualizar el robot

Cuando haya cambios en el repositorio: `git pull` en la carpeta del repositorio y vuelve a lanzar `instalar.ps1` (rehace el entorno, pasa los tests y rehace las tareas). Si cambió el bot, reinicia la tarea **Conocimiento Telegram**.

Siguiente: [7. Copia de seguridad](07-copia-de-seguridad.md).
