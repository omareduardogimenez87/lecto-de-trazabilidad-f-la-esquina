@echo off
rem Abre la Auto Consulta de Clientes a pantalla completa (modo quiosco).
rem Para salir: Alt + F4
set "CARPETA=%~dp0"
set "PERFIL=%LOCALAPPDATA%\ConsultaClientesQuiosco"
set "PAGINA=file:///%CARPETA:\=/%pantalla-inicio.html"
set "EDGE="
if exist "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" set "EDGE=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
if exist "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" set "EDGE=%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
if defined EDGE (
  start "" "%EDGE%" --kiosk "%PAGINA%" --edge-kiosk-type=fullscreen --user-data-dir="%PERFIL%" --no-first-run --disable-features=Translate --overscroll-history-navigation=0 --disable-pinch --autoplay-policy=no-user-gesture-required
  exit /b
)
set "CHROME="
if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" set "CHROME=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if exist "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" set "CHROME=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
if exist "%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe" set "CHROME=%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"
if defined CHROME (
  start "" "%CHROME%" --kiosk "%PAGINA%" --user-data-dir="%PERFIL%" --no-first-run --disable-features=Translate --overscroll-history-navigation=0 --disable-pinch --autoplay-policy=no-user-gesture-required
  exit /b
)
echo No encontre Edge ni Chrome. Avisale a Omar.
pause
