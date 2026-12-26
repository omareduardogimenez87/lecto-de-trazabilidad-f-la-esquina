@echo off
rem Crea dos iconos en el Escritorio: "Mostrador La Esquina" y "Precios Equipo Mitre".
powershell -NoProfile -Command "$w=New-Object -ComObject WScript.Shell; $d=[Environment]::GetFolderPath('Desktop'); foreach($p in @(@('Mostrador La Esquina','mostrador'),@('Precios Equipo Mitre','precios'))){ $s=$w.CreateShortcut($d+'\'+$p[0]+'.lnk'); $s.TargetPath='%~dp0abrir-app.bat'; $s.Arguments=$p[1]; $s.WorkingDirectory='%~dp0'; $s.WindowStyle=7; $s.Save() }"
echo.
echo Listo. Aparecieron 2 iconos en el Escritorio.
echo Se abren en su propia ventana: se pueden minimizar y cerrar normal.
pause
