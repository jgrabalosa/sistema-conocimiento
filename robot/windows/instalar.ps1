# Robot de conocimiento: instalador para tu PC (Windows, PowerShell).
#
# Uso (en PowerShell, desde cualquier carpeta):
#   powershell -ExecutionPolicy Bypass -File C:\ruta\al\repo\robot\windows\instalar.ps1
#   ... -SinTareas     prepara el entorno y pasa los tests, pero no crea las tareas programadas
#   ... -Desactivar    desactiva las dos tareas (el robot deja de correr; nada se borra)
#
# Qué hace:
#   1. Comprueba Python 3.12 o superior.
#   2. Crea el entorno .venv en la carpeta del repo e instala lo necesario.
#   3. Pasa los tests. Si alguno falla, para y no crea las tareas.
#   4. Crea (o rehace) las dos tareas programadas, sin arrancarlas (y 5: Zotero al iniciar Windows):
#      - «Conocimiento API»: cada noche a las 22:30 y a las 23:30, y al iniciar sesión;
#        si el PC estaba apagado a esa hora, corre en cuanto se puede.
#      - «Conocimiento Telegram»: el bot, al iniciar sesión; se reinicia solo si se cae.
# No toca las claves: tienen que estar ya en las variables de entorno de usuario.

param(
    [switch]$SinTareas,
    [switch]$Desactivar
)

$ErrorActionPreference = "Stop"
$Repo = Split-Path -Parent $PSScriptRoot
$TareaApi = "Conocimiento API"
$TareaBot = "Conocimiento Telegram"

function Paso($texto) { Write-Host "`n== $texto" -ForegroundColor Cyan }

if ($Desactivar) {
    foreach ($t in $TareaApi, $TareaBot) {
        if (Get-ScheduledTask -TaskName $t -ErrorAction SilentlyContinue) {
            Stop-ScheduledTask -TaskName $t -ErrorAction SilentlyContinue
            Disable-ScheduledTask -TaskName $t | Out-Null
            Write-Host "Desactivada: $t"
        } else {
            Write-Host "No existe: $t"
        }
    }
    exit 0
}

Paso "1. Python"
$py = (Get-Command py -ErrorAction SilentlyContinue)
if (-not $py) { throw "No encuentro el lanzador 'py'. Instala Python 3.12 o superior." }
$version = & py -3 -c "import sys; print('%d.%d' % sys.version_info[:2])"
if ([version]$version -lt [version]"3.12") { throw "Hace falta Python 3.12 o superior (hay $version)." }
Write-Host "Python $version"

Paso "2. Entorno .venv"
$Venv = Join-Path $Repo ".venv"
if (-not (Test-Path (Join-Path $Venv "Scripts\python.exe"))) {
    & py -3 -m venv $Venv
    if ($LASTEXITCODE -ne 0) { throw "No se ha podido crear el entorno .venv" }
}
$Python = Join-Path $Venv "Scripts\python.exe"
$Pythonw = Join-Path $Venv "Scripts\pythonw.exe"
& $Python -m pip install --quiet --upgrade pip
& $Python -m pip install --quiet -r (Join-Path $Repo "requirements-dev.txt")
if ($LASTEXITCODE -ne 0) { throw "Ha fallado la instalación de dependencias" }
Write-Host "Dependencias instaladas en $Venv"

Paso "3. Tests"
Push-Location $Repo
try {
    & $Python -m pytest -q
    if ($LASTEXITCODE -ne 0) { throw "Hay tests que fallan: no se crean las tareas." }
} finally {
    Pop-Location
}

Paso "4. Variables de entorno (solo se mira si existen; los valores no se enseñan)"
$faltan = @()
foreach ($v in "ANTHROPIC_API_KEY_CONOCIMIENTO", "TELEGRAM_TOKEN_CONOCIMIENTO", "TELEGRAM_CHAT_ID") {
    if ([Environment]::GetEnvironmentVariable($v, "User")) { Write-Host "$v : si" }
    else { Write-Host "$v : FALTA" -ForegroundColor Yellow; $faltan += $v }
}
if ($faltan.Count -gt 0) { Write-Host "Faltan variables: las tareas se crean igual, pero fallarán hasta que existan." -ForegroundColor Yellow }

if ($SinTareas) {
    Write-Host "`nListo (sin tareas programadas)." -ForegroundColor Green
    exit 0
}

Paso "5. Tareas programadas"
$Usuario = "$env:USERDOMAIN\$env:USERNAME"
$Principal = New-ScheduledTaskPrincipal -UserId $Usuario -LogonType Interactive -RunLevel Limited

$AccionApi = New-ScheduledTaskAction -Execute $Pythonw -Argument "-m robot_conocimiento noche" -WorkingDirectory $Repo
$DisparosApi = @(
    (New-ScheduledTaskTrigger -Daily -At "22:30"),
    (New-ScheduledTaskTrigger -Daily -At "23:30"),
    (New-ScheduledTaskTrigger -AtLogOn -User $Usuario)
)
$AjustesApi = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew `
    -ExecutionTimeLimit (New-TimeSpan -Hours 1)
Register-ScheduledTask -TaskName $TareaApi -Action $AccionApi -Trigger $DisparosApi `
    -Settings $AjustesApi -Principal $Principal -Force `
    -Description "Robot de conocimiento: la pasada de la noche (repo robot-conocimiento)." | Out-Null
Write-Host "Creada: $TareaApi (22:30, 23:30 y al iniciar sesion)"

$AccionBot = New-ScheduledTaskAction -Execute $Pythonw -Argument "-m robot_conocimiento bot" -WorkingDirectory $Repo
$DisparoBot = New-ScheduledTaskTrigger -AtLogOn -User $Usuario
$AjustesBot = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew `
    -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1)
Register-ScheduledTask -TaskName $TareaBot -Action $AccionBot -Trigger $DisparoBot `
    -Settings $AjustesBot -Principal $Principal -Force `
    -Description "Robot de conocimiento: el bot de Telegram (repo robot-conocimiento)." | Out-Null
Write-Host "Creada: $TareaBot (al iniciar sesion; se reinicia si se cae)"

Paso "6. Zotero al iniciar Windows"
# Lo subrayado en la tablet solo llega a la base del PC (la que lee el robot) cuando Zotero
# esta abierto en el PC y sincroniza. Un acceso directo en Inicio lo abre minimizado.
$Inicio = [Environment]::GetFolderPath("Startup")
$Acceso = Join-Path $Inicio "Zotero.lnk"
$ZoteroExe = @("$env:ProgramFiles\Zotero\zotero.exe", "${env:ProgramFiles(x86)}\Zotero\zotero.exe",
               "$env:LOCALAPPDATA\Zotero\zotero.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (Test-Path $Acceso) {
    Write-Host "Ya estaba: Zotero se abre al iniciar Windows"
} elseif ($ZoteroExe) {
    $Shell = New-Object -ComObject WScript.Shell
    $Lnk = $Shell.CreateShortcut($Acceso)
    $Lnk.TargetPath = $ZoteroExe
    $Lnk.WindowStyle = 7   # minimizado
    $Lnk.Save()
    Write-Host "Creado: Zotero se abre (minimizado) al iniciar Windows"
} else {
    Write-Host "No encuentro zotero.exe: anade Zotero a Inicio a mano (Configuracion > Aplicaciones > Inicio)." -ForegroundColor Yellow
}

Write-Host "`nListo. Las tareas no se han arrancado: primero, la prueba a mano del README." -ForegroundColor Green
