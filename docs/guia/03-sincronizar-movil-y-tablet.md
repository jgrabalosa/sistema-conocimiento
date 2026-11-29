# 3. Móvil y tablet

Al terminar este paso tendrás la bóveda sincronizada entre el PC, el móvil y la tablet con Syncthing, y los PDF de Zotero también en la tablet.

Syncthing copia la carpeta directamente entre tus dispositivos, sin pasar por ninguna nube. Por eso el PC tiene que estar encendido (o haberlo estado) para que los cambios del robot lleguen al móvil.

## 1. Syncthing en el PC

1. Abre Syncthing en el PC. Se abre su panel en el navegador (`http://127.0.0.1:8384`).
2. Haz que arranque con Windows (el instalador suele ofrecerlo; si no, pon un acceso directo en la carpeta de Inicio).
3. **Añadir carpeta:**
   - Etiqueta: `Conocimiento`.
   - Ruta: la carpeta de tu bóveda.
   - En **Ignorar patrones**, comprueba que están las líneas del fichero `.stignore` que trae la plantilla:

```text
.git
.obsidian/workspace.json
.obsidian/workspace-mobile.json
.trash
```

Por qué: `workspace.json` guarda qué paneles tienes abiertos en cada dispositivo y cambia a cada momento; si se sincroniza, salen conflictos. `.git` es la copia de seguridad, que solo vive en el PC.

## 2. Syncthing en el móvil

1. Instala **Syncthing-Fork** desde F-Droid y ábrelo.
2. En el PC, en Syncthing: **Acciones → Mostrar ID**. En el móvil: **Dispositivos → +** y escanea el código QR.
3. Acepta el dispositivo en el PC cuando lo pida.
4. En el PC, abre la carpeta `Conocimiento` → **Editar → Compartir** y marca el móvil.
5. En el móvil, acepta la carpeta y elige dónde guardarla (por ejemplo `Documents/Conocimiento`).
6. **Muy importante:** el fichero `.stignore` no viaja de un dispositivo a otro. En el móvil, abre la carpeta → **Ignorar patrones** y pega las mismas cuatro líneas.
7. En Android, quita a Syncthing-Fork la optimización de batería para que siga sincronizando con la pantalla apagada.

Repite lo mismo con la tablet.

## 3. Obsidian en el móvil

1. Abre Obsidian → **Abrir carpeta como bóveda** → elige la carpeta que sincroniza Syncthing.
2. No actives Obsidian Sync: la sincronización ya la hace Syncthing.

## 4. Zotero en la tablet

1. Instala Zotero y entra con tu cuenta. Bajará tus colecciones y PDF.
2. Subraya allí con los mismos colores y comentarios que en el PC (ver [paso 4](04-leer-y-subrayar.md)).
3. **Para que el robot vea lo subrayado en la tablet**, Zotero tiene que estar abierto en el PC y sincronizar. El instalador del robot deja Zotero abriéndose (minimizado) al iniciar Windows.

## Comprobar

- Crea una nota de prueba en el móvil y mira que aparece en el PC en unos segundos. Bórrala después.
- Si ves ficheros con `sync-conflict` en el nombre, son conflictos: casi siempre faltan los patrones de ignorar en algún dispositivo.

Siguiente: [4. Leer y subrayar](04-leer-y-subrayar.md).
