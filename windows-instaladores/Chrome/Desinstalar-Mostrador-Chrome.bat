@echo off
powershell -NoProfile -ExecutionPolicy Bypass -Command "$t=[IO.File]::ReadAllText('%~f0'); iex (($t -split ('#'+'PS'+'#'))[1])"
echo.
pause
exit /b
#PS#
Remove-Item ([Environment]::GetFolderPath("Desktop")+"\Mostrador La Esquina.lnk"),([Environment]::GetFolderPath("Startup")+"\Mostrador La Esquina.lnk") -ErrorAction SilentlyContinue
Write-Host "Sacado: Mostrador La Esquina"
#PS#
