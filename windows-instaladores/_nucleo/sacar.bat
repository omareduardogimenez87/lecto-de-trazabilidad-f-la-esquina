@echo off
rem Uso: sacar.bat "Nombre del acceso"
powershell -NoProfile -Command "Remove-Item ([Environment]::GetFolderPath('Desktop')+'\%~1.lnk'),([Environment]::GetFolderPath('Startup')+'\%~1.lnk') -ErrorAction SilentlyContinue"
echo    Sacado: %~1
exit /b
