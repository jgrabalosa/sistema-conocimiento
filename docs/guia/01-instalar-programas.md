# 1. Instalar los programas

Al terminar este paso tendrás instalado en el PC todo lo que usa el sistema. Instala solo lo que vayas a usar (ver [paso 0](00-antes-de-empezar.md)).

## En el PC

| Programa | Dónde | Notas |
|---|---|---|
| **Obsidian** | [obsidian.md/download](https://obsidian.md/download) | Instalación normal |
| **Python 3.12 o superior** | [python.org/downloads](https://www.python.org/downloads/) | Deja marcado **«py launcher»**: el instalador del robot lo usa |
| **Git** | [git-scm.com/download/win](https://git-scm.com/download/win) | Las opciones por defecto valen |
| **Zotero** | [zotero.org/download](https://www.zotero.org/download/) | Si lees en PDF. Probado con Zotero 10 |
| **Syncthing** | [syncthing.net/downloads](https://syncthing.net/downloads/) | Si quieres la bóveda en el móvil o la tablet. Hay instaladores para Windows en la lista de integraciones de su web |
| **Calibre** | [calibre-ebook.com/download](https://calibre-ebook.com/download) | Solo si te llegan libros en EPUB |

Comprueba en PowerShell (una ventana **nueva**, para que vea lo recién instalado):

```powershell
py -3 --version
git --version
```

## Configurar Zotero

1. Crea una cuenta gratuita en [zotero.org](https://www.zotero.org/user/register) y entra con ella en Zotero (**Editar → Ajustes → Sincronización**). Así lo que subrayes en la tablet llega al PC. El almacenamiento gratuito es de 300 MB: guarda en Zotero solo los libros que estás leyendo.
2. Activa la API local, que usa el script que copia tus subrayados: **Editar → Ajustes → Avanzado → «Permitir que otras aplicaciones de este ordenador se comuniquen con Zotero»** («Allow other applications on this computer to communicate with Zotero»).
3. Crea estas colecciones:
   - `Libros`, y dentro `Divulgación` y `Técnicos`.
   - `Estudio`, y dentro una subcolección por asignatura (solo si vas a usar el modo estudio).

El robot lee la base de datos de Zotero de tu PC (solo lectura, sobre una copia). Busca dónde está: **Editar → Ajustes → Avanzado → Ficheros y carpetas → Directorio de datos**. Normalmente es `C:\Users\TU_USUARIO\Zotero`. Lo necesitarás en el paso 6.

## Descargar este repositorio

Con Git, en la carpeta que elegiste en el paso 0:

```powershell
cd C:\Users\TU_USUARIO\Documents
git clone https://github.com/jgrabalosa/sistema-conocimiento
```

O descárgalo como ZIP desde GitHub (botón **Code → Download ZIP**) y descomprímelo ahí.

## En el móvil y la tablet (Android)

| App | Dónde | Para qué |
|---|---|---|
| **Obsidian** | Google Play | Ver y editar la bóveda |
| **Syncthing-Fork** | [F-Droid](https://f-droid.org/packages/com.github.catfriend1.syncthingfork/) | Sincronizar la bóveda (la app oficial de Syncthing para Android ya no se mantiene) |
| **Zotero** | Google Play | Leer y subrayar los PDF en la tablet |
| **Telegram** | Google Play | El repaso y el examen |

En iPhone o iPad, Obsidian, Zotero y Telegram existen; para Syncthing hace falta una app de terceros como Möbius Sync. No lo hemos probado.

Siguiente: [2. Crear la bóveda](02-crear-la-boveda.md).
