@echo off
rem Uso: abrir-app.bat mostrador   |   abrir-app.bat precios
set "BASE=https://trazabilidad-mitre.streamlit.app/~/+/"
if /i "%~1"=="mostrador" set "URL=%BASE%?mostrador"
if /i "%~1"=="precios" set "URL=%BASE%?consulta-precios"
if not defined URL (echo Falta decir cual: mostrador o precios & pause & exit /b)
set "PERFIL=%LOCALAPPDATA%\LaEsquina-%~1"
set "NAV="
if exist "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" set "NAV=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
if exist "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" set "NAV=%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
if not defined NAV if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" set "NAV=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if not defined NAV if exist "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" set "NAV=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
if not defined NAV if exist "%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe" set "NAV=%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"
if not defined NAV (echo No encontre Edge ni Chrome. Avisale a Omar. & pause & exit /b)
start "" "%NAV%" --app="%URL%" --user-data-dir="%PERFIL%" --no-first-run --disable-features=Translate
