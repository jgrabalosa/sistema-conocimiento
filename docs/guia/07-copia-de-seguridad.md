# 7. Copia de seguridad

Al terminar este paso tu bóveda se guardará cada día a las 22:00 en un repositorio **privado** de GitHub, antes de que escriba el robot. Si algo sale mal, puedes volver a cualquier día anterior.

Syncthing no es una copia de seguridad: si borras algo en el móvil, se borra en el PC.

## 1. Crear el repositorio privado

1. En GitHub, crea un repositorio nuevo, por ejemplo `mi-boveda`. **Márcalo como privado**: tus notas son tuyas.
2. No añadas README ni licencia (tiene que estar vacío).

## 2. Convertir la bóveda en un repositorio de Git

En PowerShell:

```powershell
cd C:\Users\TU_USUARIO\Documents\Conocimiento
git init -b main
git add -A
git commit -m "Primera copia"
git remote add origin https://github.com/TU_USUARIO/mi-boveda.git
git push -u origin main
```

La primera vez, Git te pedirá entrar en GitHub en el navegador. Después recuerda la sesión.

La plantilla ya trae un `.gitignore` que deja fuera la papelera de Obsidian y los ficheros de Syncthing.

## 3. Configurar los scripts

Abre `scripts\rutas.ps1` y pon tus rutas:

```powershell
$Boveda   = "C:\Users\TU_USUARIO\Documents\Conocimiento"
$Registro = "C:\Users\TU_USUARIO\Documents\copia-diaria.log"
```

## 4. Crear la tarea diaria

```powershell
cd C:\Users\TU_USUARIO\Documents\sistema-conocimiento
powershell -ExecutionPolicy Bypass -File .\scripts\instalar-copia-diaria.ps1
```

Crea la tarea **Copia de la boveda**, cada día a las 22:00. Si el PC estaba apagado, corre en cuanto se enciende. Hace tres cosas:

1. copia tus subrayados de Zotero a `99 Sistema/Subrayado bruto/Libros/` (si Zotero está abierto);
2. guarda los cambios del día con un commit;
3. sube a GitHub todo lo pendiente, también lo de días anteriores que no llegó a subir.

## Comprobar

- Lanza la tarea a mano desde el Programador de tareas (**Ejecutar**) y mira el fichero de registro: debe decir `OK` o `Sin cambios`.
- En GitHub verás un commit «Copia diaria AAAA-MM-DD».

## Volver atrás

Para recuperar una nota tal como estaba un día: en GitHub, abre la nota → **History** → elige el día → copia el texto. Con Git: `git log -- "ruta/a/la nota.md"` y `git checkout <commit> -- "ruta/a/la nota.md"`.

Siguiente: [8. El día a día](08-el-dia-a-dia.md).
