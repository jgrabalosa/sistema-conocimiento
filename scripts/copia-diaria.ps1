# Copia diaria de la boveda de Obsidian a un repositorio PRIVADO de GitHub.
# 0. Copia los subrayados de Zotero a la boveda (si Zotero esta abierto).
# 1. Guarda los cambios del dia con un commit.
# 2. Sube todo lo pendiente (tambien lo de dias anteriores que no llego a subir).
# Lo lanza la tarea programada "Copia de la boveda" (ver instalar-copia-diaria.ps1).

. (Join-Path $PSScriptRoot "rutas.ps1")   # $Boveda y $Registro
$fecha = Get-Date -Format "yyyy-MM-dd HH:mm"
Set-Location $Boveda

# 0. Subrayados de Zotero
try { & (Join-Path $PSScriptRoot "exportar-subrayados.ps1") }
catch { Add-Content $Registro "$fecha  Subrayados: error inesperado: $($_.Exception.Message)" }

# 1. Guardar los cambios de hoy (si los hay)
git add -A
if (git status --porcelain) {
    git commit -m ("Copia diaria " + (Get-Date -Format "yyyy-MM-dd")) | Out-Null
}

# 2. Subir todo lo pendiente
$pendientes = [int](git rev-list --count "@{u}..HEAD")
if ($pendientes -gt 0) {
    $salida = git push 2>&1 | Out-String
    if ($LASTEXITCODE -eq 0) { Add-Content $Registro "$fecha  OK: $pendientes copia(s) subida(s)" }
    else                     { Add-Content $Registro "$fecha  ERROR al subir: $($salida.Trim())" }
} else {
    Add-Content $Registro "$fecha  Sin cambios"
}
