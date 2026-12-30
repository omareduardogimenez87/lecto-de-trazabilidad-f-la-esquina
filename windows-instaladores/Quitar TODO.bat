@echo off
title La Esquina - %~n0
echo ============================================
echo   La Esquina - %~n0
echo ============================================
echo.
echo  NO hagas clic dentro de esta ventana (si se frena, apreta Enter o Esc).
echo  Puede tardar hasta 1 minuto: a veces el antivirus revisa el archivo. Espera...
echo.
echo %~dp0 | findstr /i /c:"\Temp\" >nul && echo  Aviso: parece abierto desde adentro del .zip. Funciona igual, pero conviene descomprimir primero.
set "LE_BAT=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$t=[IO.File]::ReadAllText($env:LE_BAT); iex (($t -split ('#'+'PS'+'#'))[1])"
if errorlevel 1 echo  ERROR: Windows no pudo ejecutar el instalador. Saca una foto de esta ventana y mandasela a Omar.
echo.
echo  Podes cerrar esta ventana.
pause
exit /b
#PS#
$ErrorActionPreference = 'Stop'
try { Add-Type -Namespace LE -Name C -MemberDefinition '[DllImport("kernel32.dll")] public static extern IntPtr GetStdHandle(int h); [DllImport("kernel32.dll")] public static extern bool GetConsoleMode(IntPtr h, out uint m); [DllImport("kernel32.dll")] public static extern bool SetConsoleMode(IntPtr h, uint m);'
  $h = [LE.C]::GetStdHandle(-10); $m = [uint32]0
  if ([LE.C]::GetConsoleMode($h, [ref]$m)) { [void][LE.C]::SetConsoleMode($h, [uint32](([int64]$m -bor 0x80) -band -65)) } } catch { }
try {
$loc = $env:LOCALAPPDATA
$escritorio = [Environment]::GetFolderPath("Desktop")
$inicio = [Environment]::GetFolderPath("Startup")
if ([string]::IsNullOrWhiteSpace($loc) -or [string]::IsNullOrWhiteSpace($escritorio) -or [string]::IsNullOrWhiteSpace($inicio)) {
  Write-Host "No encuentro las carpetas de Windows (Escritorio, Inicio o datos). No saque nada."; return }
$claves = @('principal','mostrador','mostrador-web','caja','planilla','precios','clientes')
$nombres = @('App La Esquina','Mostrador La Esquina','Mostrador Web','Caja','Planilla de Trazabilidad','Precios Salon-Repo','Consulta Clientes','Precios Equipo Mitre')
$carpetaApp = Join-Path $loc 'LaEsquina'
$w = New-Object -ComObject WScript.Shell
Write-Host "============================================"
Write-Host "  Quitar TODO lo de La Esquina de esta PC"
Write-Host "============================================"
$abiertas = @(Get-CimInstance Win32_Process -Filter "Name='chrome.exe' OR Name='msedge.exe'" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -and ($_.CommandLine.Contains($loc + '\LaEsquina') -or $_.CommandLine.Contains($loc + '\ConsultaClientesQuiosco')) })
if ($abiertas.Count -gt 0) {
  Write-Host ""
  Write-Host "Hay una ventana de La Esquina abierta."
  Write-Host "Cerrala (Alt + F4 sobre esa ventana; no hace falta cerrar el resto de Chrome o Edge) y abri este archivo de nuevo."
  return }
function EsNuestro($ruta) {
  try { $t = [string]$w.CreateShortcut($ruta).TargetPath } catch { return $false }
  if ([string]::IsNullOrWhiteSpace($t)) { return $false }
  if ($t.StartsWith($carpetaApp + '\', [StringComparison]::OrdinalIgnoreCase)) { return $true }
  $n = [IO.Path]::GetFileName($t).ToLower()
  return ($n -eq 'abrir.bat' -or $n -eq 'abrir-app.bat') }
$accesos = @(); $ajenos = @(); $faltan = @()
foreach ($c in @($escritorio, $inicio)) { foreach ($n in $nombres) {
  $r = Join-Path $c ($n + '.lnk')
  if (Test-Path -LiteralPath $r) { if (EsNuestro $r) { $accesos += $r } else { $ajenos += $r } } } }
$carpetas = @(); $c1 = @($carpetaApp, (Join-Path $loc 'ConsultaClientesQuiosco'))
foreach ($k in $claves) { $c1 += (Join-Path $loc ('LaEsquina-' + $k)); $c1 += (Join-Path $loc ('LaEsquina-Chrome-' + $k)); $c1 += (Join-Path $loc ('LaEsquina-Edge-' + $k)) }
foreach ($d in $c1) { if (Test-Path -LiteralPath $d) { $carpetas += $d } else { $faltan += $d } }
Write-Host ""
if (($accesos.Count + $carpetas.Count) -eq 0) {
  Write-Host "No encontre nada de La Esquina en esta PC. No hay nada para sacar."
  foreach ($a in $ajenos) { Write-Host "Se dejo sin tocar (no es de La Esquina): $a" }
  return }
Write-Host "Voy a sacar esto:"
foreach ($a in $accesos) { Write-Host "  [acceso]  $a" }
foreach ($d in $carpetas) { Write-Host "  [carpeta] $d" }
Write-Host ""
Write-Host "No se toca el Chrome ni el Edge normales, ni tus favoritos ni tus claves."
$ok = Read-Host "Escribi S y Enter para sacarlo (cualquier otra cosa cancela)"
if ($null -eq $ok -or $ok.Trim().ToUpper() -ne 'S') { Write-Host "Cancelado. No saque nada."; return }
Write-Host "Sacando..."
$sacado = @(); $fallo = @()
foreach ($a in $accesos) { try { Remove-Item -LiteralPath $a -Force -ErrorAction Stop; $sacado += $a } catch { $fallo += ($a + '  (' + $_.Exception.Message + ')') } }
foreach ($d in $carpetas) {
  if ($d.Length -le ($loc.Length + 5) -or -not $d.StartsWith($loc + '\')) { $fallo += ($d + '  (ruta no valida, no se toca)'); continue }
  try { Remove-Item -LiteralPath $d -Recurse -Force -ErrorAction Stop; $sacado += $d } catch { $fallo += ($d + '  (' + $_.Exception.Message + ')') } }
Write-Host ""
Write-Host "SACADO ($($sacado.Count)):"
foreach ($x in $sacado) { Write-Host "  $x" }
if ($fallo.Count -gt 0) { Write-Host ""; Write-Host "NO PUDE SACAR ($($fallo.Count)):"; foreach ($x in $fallo) { Write-Host "  $x" }
  Write-Host "Si hay una ventana de La Esquina abierta, cerrala con Alt + F4 y proba de nuevo." }
Write-Host ""
Write-Host "No estaban (ya limpio): $($faltan.Count) carpetas de versiones anteriores o de links que no se instalaron."
foreach ($a in $ajenos) { Write-Host "Se dejo sin tocar (no es de La Esquina): $a" }

} catch {
  Write-Host ""
  Write-Host "ERROR: $($_.Exception.Message)" -ForegroundColor Red
  Write-Host "No se pudo terminar. Saca una foto de esta ventana y mandasela a Omar." -ForegroundColor Red
}
#PS#
