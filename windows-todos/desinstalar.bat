@echo off
powershell -NoProfile -Command "foreach($n in 'Mostrador La Esquina','Mostrador Web','Precios Equipo Mitre','Precios Salon-Repo','Caja','Planilla de Trazabilidad','Consulta Clientes'){ Remove-Item ([Environment]::GetFolderPath('Desktop')+'\'+$n+'.lnk'),([Environment]::GetFolderPath('Startup')+'\'+$n+'.lnk') -ErrorAction SilentlyContinue }"
echo Listo. Se sacaron todos los iconos y arranques automaticos.
pause
