@echo off
powershell -NoProfile -ExecutionPolicy Bypass -Command "$t=[IO.File]::ReadAllText('%~f0'); iex (($t -split ('#'+'PS'+'#'))[1])"
echo.
pause
exit /b
#PS#
Remove-Item ([Environment]::GetFolderPath("Desktop")+"\Planilla de Trazabilidad.lnk"),([Environment]::GetFolderPath("Startup")+"\Planilla de Trazabilidad.lnk") -ErrorAction SilentlyContinue
Write-Host "Sacado: Planilla de Trazabilidad"
#PS#
