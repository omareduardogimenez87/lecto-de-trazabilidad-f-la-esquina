@echo off
rem Hace que la consulta de clientes se abra sola cada vez que se prende la PC.
set "INICIO=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%INICIO%\Consulta Clientes.lnk'); $s.TargetPath='%~dp0abrir.bat'; $s.WorkingDirectory='%~dp0'; $s.WindowStyle=7; $s.Save()"
echo.
echo Listo. Desde ahora se abre sola al prender la PC.
echo Para probarla ahora: doble clic en abrir.bat. Para salir: Alt + F4.
pause
