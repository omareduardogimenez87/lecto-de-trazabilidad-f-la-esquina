@echo off
echo Instalando: Precios Salon-Repo + Consulta Clientes
call "%~dp0_nucleo\poner.bat" precios "Precios Salon-Repo"
call "%~dp0_nucleo\poner.bat" clientes "Consulta Clientes"
echo.
echo Listo. No muevas esta carpeta. Para sacarlo: el Desinstalar correspondiente.
pause
