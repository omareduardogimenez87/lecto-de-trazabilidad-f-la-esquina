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
Write-Host "Quitando..."
Remove-Item ([Environment]::GetFolderPath("Desktop")+"\Precios Salon-Repo.lnk"),([Environment]::GetFolderPath("Startup")+"\Precios Salon-Repo.lnk") -ErrorAction SilentlyContinue
Write-Host "Sacado: Precios Salon-Repo"
Remove-Item ([Environment]::GetFolderPath("Desktop")+"\Consulta Clientes.lnk"),([Environment]::GetFolderPath("Startup")+"\Consulta Clientes.lnk") -ErrorAction SilentlyContinue
Write-Host "Sacado: Consulta Clientes"
Write-Host ""
Write-Host "LISTO." -ForegroundColor Green

} catch {
  Write-Host ""
  Write-Host "ERROR: $($_.Exception.Message)" -ForegroundColor Red
  Write-Host "No se pudo terminar. Saca una foto de esta ventana y mandasela a Omar." -ForegroundColor Red
}
#PS#
