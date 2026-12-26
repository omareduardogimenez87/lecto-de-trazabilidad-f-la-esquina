@echo off
rem Crea 2 iconos en el Escritorio y hace que ambos se abran solos al prender la PC.
powershell -NoProfile -Command "$w=New-Object -ComObject WScript.Shell; $d=[Environment]::GetFolderPath('Desktop'); $i=[Environment]::GetFolderPath('Startup'); foreach($p in @(@('Mostrador La Esquina','mostrador'),@('Precios Equipo Mitre','precios'))){ foreach($c in @($d,$i)){ $s=$w.CreateShortcut($c+'\'+$p[0]+'.lnk'); $s.TargetPath='%~dp0abrir-app.bat'; $s.Arguments=$p[1]; $s.WorkingDirectory='%~dp0'; $s.WindowStyle=7; $s.Save() } }"
echo.
echo Listo. 2 iconos en el Escritorio y los dos se abren solos al prender la PC.
pause
