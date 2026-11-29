# Crea (o rehace) la tarea programada "Copia de la boveda": cada dia a las 22:00,
# antes de que escriba el robot. Si el PC estaba apagado a esa hora, corre en cuanto puede.
#
# Uso (PowerShell):
#   powershell -ExecutionPolicy Bypass -File .\scripts\instalar-copia-diaria.ps1
#   ... -Desactivar    desactiva la tarea (no borra nada)

param([switch]$Desactivar)

$ErrorActionPreference = "Stop"
$Tarea = "Copia de la boveda"

if ($Desactivar) {
    if (Get-ScheduledTask -TaskName $Tarea -ErrorAction SilentlyContinue) {
        Disable-ScheduledTask -TaskName $Tarea | Out-Null
        Write-Host "Desactivada: $Tarea"
    } else { Write-Host "No existe: $Tarea" }
    exit 0
}

. (Join-Path $PSScriptRoot "rutas.ps1")
if (-not (Test-Path (Join-Path $Boveda ".git"))) {
    throw "La boveda ($Boveda) no es un repositorio de Git. Sigue antes la guia: docs/guia/07-copia-de-seguridad.md"
}

$Script  = Join-Path $PSScriptRoot "copia-diaria.ps1"
$Usuario = "$env:USERDOMAIN\$env:USERNAME"
$Accion  = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$Script`""
$Disparo = New-ScheduledTaskTrigger -Daily -At "22:00"
$Ajustes = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 30)
$Quien   = New-ScheduledTaskPrincipal -UserId $Usuario -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $Tarea -Action $Accion -Trigger $Disparo -Settings $Ajustes `
    -Principal $Quien -Force -Description "Copia diaria de la boveda de Obsidian a GitHub." | Out-Null
Write-Host "Creada: $Tarea (cada dia a las 22:00)" -ForegroundColor Green
