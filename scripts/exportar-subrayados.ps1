# Exporta los subrayados de Zotero a notas de texto en la boveda ("subrayado bruto").
# Lo llama copia-diaria.ps1 antes de subir a GitHub. Necesita Zotero abierto.
# Solo LEE de Zotero. Solo ESCRIBE notas dentro de las carpetas de $destinos. No borra nada.
# Con -Aviso (icono "Exportar subrayados") muestra el resultado en pantalla.

param([switch]$Aviso)

. (Join-Path $PSScriptRoot "rutas.ps1")   # $Boveda y $Registro
$vault = $Boveda
$log   = $Registro
$api   = "http://localhost:23119/api/users/0"

# Coleccion principal de Zotero -> carpeta de la boveda donde van sus notas.
# Para anadir otra coleccion, se anade una linea aqui.
$destinos = @{
    "Libros"  = "99 Sistema\Subrayado bruto\Libros"
    "Estudio" = "99 Sistema\Subrayado bruto\Estudio"
}

# Codigo de colores (marcas de Adler): tabla de palabras reservadas de la guia
$colores = @{ "#ffd400" = "amarillo"; "#ff6666" = "★ clave (rojo)"; "#a28ae5" = "? duda (morado)"; "#aaaaaa" = "no, desacuerdo (gris)";
              "#5fb236" = "verde"; "#2ea8e5" = "azul"; "#e56eee" = "magenta"; "#f19837" = "naranja" }

function Get-Zotero($ruta) {
    $r = Invoke-WebRequest -UseBasicParsing -UserAgent "subrayados" -TimeoutSec 30 `
         -Headers @{ "Zotero-Allowed-Request" = "1" } -Uri "$api/$ruta"
    # Leer como UTF-8 (si no, PowerShell 5.1 rompe los acentos)
    $texto = [Text.Encoding]::UTF8.GetString($r.RawContentStream.ToArray())
    return ($texto | ConvertFrom-Json)
}

function Get-Todo($ruta) {
    $todo = @(); $inicio = 0
    $sep = if ($ruta.Contains("?")) { "&" } else { "?" }
    do {
        $pagina = @(Get-Zotero "$ruta${sep}limit=100&start=$inicio")
        $todo += $pagina; $inicio += 100
    } while ($pagina.Count -eq 100)
    return ,$todo
}

function Limpiar($t) { if ($t) { return ($t -replace '\s+', ' ').Trim() } else { return "" } }

$fecha = Get-Date -Format "yyyy-MM-dd HH:mm"
try {
    $colecciones = @{}
    foreach ($c in (Get-Todo "collections")) { $colecciones[$c.data.key] = $c.data }
    $anotaciones = Get-Todo "items?itemType=annotation"
} catch {
    Add-Content $log "$fecha  Subrayados: no exportados (Zotero cerrado o sin respuesta): $($_.Exception.Message)"
    if ($Aviso) { Write-Host "Zotero esta cerrado. Abrelo, espera a que sincronice y vuelve a pulsar." -ForegroundColor Red }
    return
}

$porPdf = @($anotaciones | Group-Object { $_.data.parentItem })
$escritas = 0; $sinDestino = 0; $errores = 0

foreach ($grupo in $porPdf) {
  try {
    $pdfKey = $grupo.Name
    $pdf = (Get-Zotero "items/$pdfKey").data
    $titulo = $pdf.title
    $cols = @($pdf.collections)
    if ($pdf.parentItem) {   # PDF dentro de una ficha: titulo y colecciones son de la ficha
        $ficha = (Get-Zotero "items/$($pdf.parentItem)").data
        $titulo = $ficha.title; $cols = @($ficha.collections)
    }

    # Ruta de colecciones hasta la principal; usar la primera que tenga destino
    $carpeta = $null; $asignatura = ""
    foreach ($k in $cols) {
        $camino = @(); $c = $colecciones[$k]
        while ($c) {
            $camino = @($c.name) + $camino
            if ($c.parentCollection) { $c = $colecciones[$c.parentCollection] } else { $c = $null }
        }
        if ($camino.Count -gt 0 -and $destinos.ContainsKey($camino[0])) {
            $carpeta = Join-Path $vault $destinos[$camino[0]]
            if ($camino.Count -gt 1) { $carpeta = Join-Path $carpeta ($camino[1..($camino.Count - 1)] -join "\") }
            $asignatura = $camino[-1]
            break
        }
    }
    if (-not $carpeta) { $sinDestino++; continue }

    $lista = @($grupo.Group | Sort-Object { $_.data.annotationSortIndex })
    $ultima = $lista | ForEach-Object { $_.data.dateModified } | Sort-Object | Select-Object -Last 1
    $actualizado = ([datetime]$ultima).ToString("yyyy-MM-dd HH:mm")

    $nl = "`n"
    $sb = New-Object Text.StringBuilder
    [void]$sb.Append("---$nl")
    [void]$sb.Append("tipo: subrayado-bruto$nl")
    [void]$sb.Append("coleccion: `"$asignatura`"$nl")
    [void]$sb.Append("pdf: `"$($titulo -replace '"', "'")`"$nl")
    [void]$sb.Append("total_subrayados: $($lista.Count)$nl")
    [void]$sb.Append("actualizado: $actualizado$nl")
    [void]$sb.Append("zotero: `"zotero://open-pdf/library/items/$pdfKey`"$nl")
    [void]$sb.Append("---$nl$nl")
    [void]$sb.Append("> Subrayado en bruto, copiado de Zotero cada noche. No editar: se sobrescribe.$nl$nl")

    foreach ($a in $lista) {
        $d = $a.data
        $color = $null
        if ($d.annotationColor) { $color = $colores[$d.annotationColor.ToLower()]; if (-not $color) { $color = "otro color" } }
        $enlace = "zotero://open-pdf/library/items/${pdfKey}?annotation=$($d.key)"
        $pagina = if ($d.annotationPageLabel) { "p. $($d.annotationPageLabel)" } else { "sin página" }
        $cabecera = "**[$pagina]($enlace)**"
        # Nota adhesiva = tu apunte; si no, el color (marca de Adler)
        if ($d.annotationType -eq "note") { $cabecera += " · apunte" } elseif ($color) { $cabecera += " · $color" }
        [void]$sb.Append("$cabecera$nl")
        $texto = Limpiar $d.annotationText
        $nota  = Limpiar $d.annotationComment
        if ($texto) { [void]$sb.Append("> $texto$nl") }
        elseif (-not $nota) { [void]$sb.Append("> _($($d.annotationType) sin texto: verlo en Zotero)_$nl") }
        if ($nota) { [void]$sb.Append("Nota: $nota$nl") }
        [void]$sb.Append($nl)
    }

    $nombre = ($titulo -replace '[\\/:*?"<>|]', '-') + ".md"
    [void][IO.Directory]::CreateDirectory($carpeta)
    $ruta = Join-Path $carpeta $nombre
    $nuevo = $sb.ToString()
    $viejo = if ([IO.File]::Exists($ruta)) { [IO.File]::ReadAllText($ruta, [Text.Encoding]::UTF8) } else { "" }
    if ($nuevo -ne $viejo) {
        [IO.File]::WriteAllText($ruta, $nuevo, (New-Object Text.UTF8Encoding($false)))
        $escritas++
    }
  } catch {
    $errores++
    Add-Content $log "$fecha  Subrayados: error con el PDF $($grupo.Name): $($_.Exception.Message)"
  }
}

$resumen = "$fecha  Subrayados: $($porPdf.Count) PDF con subrayados, $escritas notas actualizadas"
if ($sinDestino) { $resumen += ", $sinDestino fuera de las carpetas configuradas" }
if ($errores)    { $resumen += ", $errores con error" }
Add-Content $log $resumen
if ($Aviso) { Write-Host "Listo: $($porPdf.Count) PDF con subrayados, $escritas notas actualizadas." -ForegroundColor Green }
