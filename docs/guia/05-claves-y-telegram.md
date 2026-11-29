# 5. Claves y Telegram

Al terminar este paso tendrás la clave de la API con su límite de gasto, tu bot de Telegram y las tres claves guardadas donde las busca el robot.

**Las claves nunca van** en `config.toml`, en la bóveda, en un chat ni en un repositorio. Solo en variables de entorno de tu usuario de Windows.

## 1. La clave de la API de Anthropic

1. Entra en la [Claude Console](https://console.anthropic.com) y añade saldo (**Billing**).
2. Crea un **espacio de trabajo** solo para esto (por ejemplo, `conocimiento`). Así tiene su propio límite de gasto y sus claves.
3. En ese espacio de trabajo, pon un **límite de gasto mensual** (por ejemplo, 30 dólares). Es el muro de verdad: aunque el robot tenga sus propios topes, la Console corta ahí.
4. Crea una **clave de API** dentro de ese espacio de trabajo. Cópiala: solo se enseña una vez.

Cómo se hace cada cosa en la Console: [ayuda de los espacios de trabajo](https://support.claude.com/en/articles/9796807-creating-and-managing-workspaces).

## 2. El bot de Telegram

1. En Telegram, abre una conversación con **@BotFather**.
2. Escribe `/newbot`, elige un nombre (el que verás) y un usuario que acabe en `bot`.
3. BotFather te da un **token**. Es la contraseña del bot: no lo compartas.
4. Abre la conversación con tu bot y escríbele «hola». Lo necesitas para el paso siguiente.

## 3. Guardar las claves

Abre PowerShell y pega estas líneas **una a una**. Cada `Read-Host` te pide el valor sin enseñarlo en pantalla:

```powershell
function Guardar($nombre) {
    $s = Read-Host "Pega $nombre" -AsSecureString
    $v = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))
    [Environment]::SetEnvironmentVariable($nombre, $v, "User")
}
Guardar "ANTHROPIC_API_KEY_CONOCIMIENTO"
Guardar "TELEGRAM_TOKEN_CONOCIMIENTO"
```

Ahora averigua el número de tu chat con el bot (con el «hola» que le mandaste):

```powershell
$t = [Environment]::GetEnvironmentVariable("TELEGRAM_TOKEN_CONOCIMIENTO", "User")
(Invoke-RestMethod "https://api.telegram.org/bot$t/getUpdates").result | ForEach-Object { $_.message.chat.id } | Select-Object -Unique
```

Sale un número (por ejemplo, `123456789`). Guárdalo:

```powershell
[Environment]::SetEnvironmentVariable("TELEGRAM_CHAT_ID", "123456789", "User")
```

El bot solo atiende a ese chat: si otra persona le escribe, no le contesta.

## Comprobar

**Cierra PowerShell y abre uno nuevo** (las variables nuevas solo se ven en ventanas nuevas) y comprueba que existen, sin enseñar los valores:

```powershell
"ANTHROPIC_API_KEY_CONOCIMIENTO", "TELEGRAM_TOKEN_CONOCIMIENTO", "TELEGRAM_CHAT_ID" | ForEach-Object {
    "$_ : " + [bool][Environment]::GetEnvironmentVariable($_, "User")
}
```

Las tres tienen que decir `True`.

## Si una clave se filtra

- **API:** en la Console, desactiva o borra la clave y crea otra. Guárdala otra vez con `Guardar`.
- **Telegram:** en @BotFather, `/revoke` te da un token nuevo.

Siguiente: [6. Instalar el robot](06-instalar-el-robot.md).
