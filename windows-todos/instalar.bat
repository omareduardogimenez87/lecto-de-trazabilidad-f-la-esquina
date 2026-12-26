@echo off
chcp 65001 >nul
echo ============================================
echo   Instalar accesos de La Esquina en esta PC
echo ============================================
echo Para cada uno, contesta S (si) o N (no).
echo.
call :uno mostrador "Mostrador La Esquina"
call :uno mostrador-web "Mostrador Web"
call :uno caja "Caja"
call :uno precios "Precios Salon-Repo"
call :uno planilla "Planilla de Trazabilidad"
call :uno clientes "Consulta Clientes"
echo.
echo Listo. Para sacar todo: desinstalar.bat
pause
exit /b

:uno
set "PONER="
set /p PONER=Poner "%~2" en el Escritorio? (S/N): 
if /i not "%PONER%"=="S" exit /b
set "SOLA="
set /p SOLA=   Que se abra sola al prender la PC? (S/N): 
set "SOLO=0"
if /i "%SOLA%"=="S" set "SOLO=1"
powershell -NoProfile -Command "$w=New-Object -ComObject WScript.Shell; $l=@([Environment]::GetFolderPath('Desktop')); if('%SOLO%' -eq '1'){$l+=[Environment]::GetFolderPath('Startup')}; foreach($c in $l){ $s=$w.CreateShortcut($c+'\%~2.lnk'); $s.TargetPath='%~dp0abrir.bat'; $s.Arguments='%~1'; $s.WorkingDirectory='%~dp0'; $s.IconLocation='%~dp0iconos\%~1.ico'; $s.WindowStyle=7; $s.Save() }"
echo    Hecho.
exit /b
