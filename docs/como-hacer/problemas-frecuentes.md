# Resolver problemas frecuentes

Lo primero, siempre: `/estado` en Telegram, o `.\.venv\Scripts\python -m robot_conocimiento estado` en la carpeta `robot`, y el registro de la última noche en `99 Sistema/API/Registro/`.

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| El bot no contesta | El PC está apagado, o la tarea **Conocimiento Telegram** no corre | Enciende el PC; en el Programador de tareas, **Ejecutar** la tarea |
| `Faltan TELEGRAM_TOKEN_CONOCIMIENTO o TELEGRAM_CHAT_ID` | Variables sin crear, o la ventana es vieja | Repite el [paso 5](../guia/05-claves-y-telegram.md) y abre una ventana nueva |
| No procesa un capítulo en PDF | No has pasado su última página, o el PDF no tiene índice | Espera a los 7 días sin subrayar, o mira el aviso en el registro |
| No ve lo subrayado en la tablet | Zotero no estaba abierto en el PC | Abre Zotero en el PC y espera a que sincronice |
| No procesa un dictado | El nombre del libro no coincide con la ficha, o falta `capitulo` | Mira el aviso en el registro y el [formato del dictado](../referencia/formato-del-dictado.md) |
| Aviso de «acumulando» | Sin saldo, o se llegó a un tope | Añade saldo o espera al mes siguiente; no se pierde nada |
| Una nota no se actualiza | La tocaste hace menos de 15 minutos | Se escribe en la pasada siguiente, sin volver a pagar |
| Ficheros `sync-conflict` en la bóveda | Faltan los patrones de ignorar en algún dispositivo | Pon el `.stignore` en todos ([paso 3](../guia/03-sincronizar-movil-y-tablet.md)); compara y borra la copia que sobra |
| Los tests fallan al instalar | Python antiguo o dependencias a medias | Python 3.12 o superior; borra la carpeta `.venv` y vuelve a instalar |
| El script de subrayados dice «Zotero esta cerrado» | Zotero cerrado, o la API local apagada | Abre Zotero y activa la API local ([paso 1](../guia/01-instalar-programas.md)) |
