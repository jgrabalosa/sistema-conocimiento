# Parar el robot

| Para | Haz |
|---|---|
| **Una noche o unos días** | Crea la nota `99 Sistema/API/PAUSA` (vale desde el móvil) o escribe `/pausa` al bot. Para volver, borra la nota o escribe `/seguir` |
| **Del todo** | En la carpeta `robot`: `powershell -ExecutionPolicy Bypass -File .\windows\instalar.ps1 -Desactivar`. Desactiva las dos tareas; no borra nada |
| **Un trabajo concreto** | En `config.toml`, `[trabajos]`, ponlo a `false` |
| **La copia diaria** | `powershell -ExecutionPolicy Bypass -File .\scripts\instalar-copia-diaria.ps1 -Desactivar` |

Para volver a encender las tareas, vuelve a lanzar `instalar.ps1` (o actívalas en el Programador de tareas).

En pausa, el robot no gasta ni escribe, pero no pierde nada: al volver, se pone al día.
