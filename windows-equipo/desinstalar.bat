@echo off
powershell -NoProfile -Command "foreach($n in 'Mostrador La Esquina','Precios Equipo Mitre'){ Remove-Item ([Environment]::GetFolderPath('Desktop')+'\'+$n+'.lnk'),([Environment]::GetFolderPath('Startup')+'\'+$n+'.lnk') -ErrorAction SilentlyContinue }"
echo Listo. Se sacaron los iconos y el inicio automatico.
pause
