@echo off
powershell -NoProfile -ExecutionPolicy Bypass -Command "$t=[IO.File]::ReadAllText('%~f0'); iex (($t -split ('#'+'PS'+'#'))[1])"
echo.
pause
exit /b
#PS#
Remove-Item ([Environment]::GetFolderPath("Desktop")+"\Consulta Clientes.lnk"),([Environment]::GetFolderPath("Startup")+"\Consulta Clientes.lnk") -ErrorAction SilentlyContinue
Write-Host "Sacado: Consulta Clientes"
#PS#
