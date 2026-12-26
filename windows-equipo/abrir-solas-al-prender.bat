@echo off
rem OPCIONAL: elegi cual se abre sola al prender la PC.
echo 1 = Mostrador   2 = Precios Equipo Mitre
set /p E=Elegi 1 o 2: 
set "I=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "W=precios"
if "%E%"=="1" set "W=mostrador"
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%I%\La Esquina %W%.lnk'); $s.TargetPath='%~dp0abrir-app.bat'; $s.Arguments='%W%'; $s.WorkingDirectory='%~dp0'; $s.WindowStyle=7; $s.Save()"
echo Listo: "%W%" se abre sola al prender la PC. Para sacarla, borrala de la carpeta: %I%
pause
