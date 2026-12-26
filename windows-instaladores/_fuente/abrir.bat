@echo off
rem Uso: abrir.bat mostrador | mostrador-web | caja | precios | planilla | clientes
set "BASE=https://trazabilidad-mitre.streamlit.app/~/+/"
set "MODO=app"
if /i "%~1"=="mostrador" set "URL=%BASE%?mostrador"
if /i "%~1"=="mostrador-web" set "URL=%BASE%?mostrador-web"
if /i "%~1"=="caja" set "URL=%BASE%?caja"
if /i "%~1"=="precios" set "URL=%BASE%?consulta-precios"
if /i "%~1"=="planilla" set "URL=%BASE%?planilla-trazabilidad"
if /i "%~1"=="clientes" set "URL=%BASE%?consulta-clientes"
if /i "%~1"=="clientes" set "MODO=quiosco"
if not defined URL (echo Falta decir cual abrir & pause & exit /b)
set "PERFIL=%LOCALAPPDATA%\LaEsquina-%~1"
set "NAV="
set "EDGE="
if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" set "NAV=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if not defined NAV if exist "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" set "NAV=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
if not defined NAV if exist "%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe" set "NAV=%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"
if defined NAV goto hayNav
if exist "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" set "NAV=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
if exist "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" set "NAV=%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
if defined NAV set "EDGE=1"
:hayNav
if not defined NAV (echo No encontre Chrome ni Edge. Avisale a Omar. & pause & exit /b)
rem Perfil propio por link: abre aparte del Chrome de uso diario (no se mezcla ni ignora la pantalla completa)
set "COMUN=--user-data-dir="%PERFIL%" --no-first-run --disable-features=Translate"
if "%MODO%"=="quiosco" goto quiosco
start "" "%NAV%" --app="%URL%" %COMUN%
exit /b

:quiosco
rem Pantalla completa. Para salir: Alt + F4
set "CARPETA=%~dp0"
set "PAGINA=file:///%CARPETA:\=/%pantalla-inicio.html"
set "TIPO="
if defined EDGE set "TIPO=--edge-kiosk-type=fullscreen"
start "" "%NAV%" --kiosk "%PAGINA%" %TIPO% %COMUN% --overscroll-history-navigation=0 --disable-pinch
