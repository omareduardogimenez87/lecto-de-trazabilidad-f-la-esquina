@echo off
rem Uso: poner.bat clave "Nombre del acceso"   (Escritorio + abrir solo al prender)
powershell -NoProfile -Command "$w=New-Object -ComObject WScript.Shell; foreach($c in @([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Startup'))){ $s=$w.CreateShortcut($c+'\%~2.lnk'); $s.TargetPath='%~dp0abrir.bat'; $s.Arguments='%~1'; $s.WorkingDirectory='%~dp0'; $s.IconLocation='%~dp0iconos\%~1.ico'; $s.WindowStyle=7; $s.Save() }"
echo    Instalado: %~2 (icono en el Escritorio y se abre solo al prender la PC)
exit /b
