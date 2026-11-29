# Seguridad

## Tus claves

El sistema usa tres secretos: la clave de la API de Anthropic, el token del bot de Telegram y el número de tu chat. **Solo van en variables de entorno de tu usuario de Windows** ([paso 5](docs/guia/05-claves-y-telegram.md)). Nunca en `config.toml`, en la bóveda, en un chat ni en un repositorio.

- El `.gitignore` del robot deja fuera `.env`, `*.key`, `datos/` y `logs/`.
- El robot nunca imprime las claves; los errores de Telegram se muestran sin la dirección, que lleva el token.
- El bot solo atiende a tu chat.

Si una clave se filtra: desactívala en la Claude Console o pide un token nuevo a @BotFather (`/revoke`) y guarda la nueva.

## Tu bóveda

- La copia de seguridad va a un repositorio **privado**. No hagas pública tu bóveda: tiene tus lecturas, tus apuntes y tus subrayados.
- Si publicas una adaptación de este sistema, publica la plantilla, no tu bóveda.

## Avisar de un fallo de seguridad

Si encuentras un fallo de seguridad en este repositorio, no abras un issue público: usa **Security → Report a vulnerability** en GitHub.
