import base64,hashlib,io,os
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'
F=R+'_fuente/'
b64=lambda b:base64.b64encode(b).decode()
rd=lambda p:open(p,'rb').read()
from PIL import Image
_png=io.BytesIO(); Image.open(R+'../imagenes/iconos_links/consulta_clientes.png').convert('RGBA').resize((64,64),Image.LANCZOS).save(_png,'PNG')
_h=rd(F+'pantalla-inicio.html').decode().replace('<title>','<link rel="icon" href="data:image/png;base64,'+b64(_png.getvalue())+'"><title>',1)
html=b64(_h.encode())
BASE='https://trazabilidad-mitre.streamlit.app/~/+/'
items={'principal':('App La Esquina',''),'mostrador':('Mostrador La Esquina','?mostrador'),'mostrador-web':('Mostrador Web','?mostrador-web'),'caja':('Caja','?caja'),'planilla':('Planilla de Trazabilidad','?planilla-trazabilidad'),'precios':('Precios Salon-Repo','?consulta-precios'),'clientes':('Consulta Clientes','?consulta-clientes')}
sets={'App-Principal':['principal'],'Mostrador':['mostrador'],'Mostrador-Web':['mostrador-web'],'Caja':['caja'],'Trazabilidad':['planilla'],'Precios-Salon-Repo':['precios'],'Clientes':['clientes'],'Precios-Salon-Repo-y-Clientes':['precios','clientes']}
def abrir(k):
    """Lanzador de un link: usa Chrome y, si no está, Edge. Cada link tiene su propio perfil (proceso aparte), así `start /max`
    abre maximizada la ventana aunque ya haya otro Chrome abierto. Clientes: pantalla completa (Alt+F4 para salir)."""
    url=BASE+items[k][1]
    t='@echo off\nrem La Esquina - %s\n'%items[k][0]
    t+='set "NAV="\n'
    t+='if exist "%ProgramFiles%\\Google\\Chrome\\Application\\chrome.exe" set "NAV=%ProgramFiles%\\Google\\Chrome\\Application\\chrome.exe"\n'
    t+='if not defined NAV if exist "%ProgramFiles(x86)%\\Google\\Chrome\\Application\\chrome.exe" set "NAV=%ProgramFiles(x86)%\\Google\\Chrome\\Application\\chrome.exe"\n'
    t+='if not defined NAV if exist "%LOCALAPPDATA%\\Google\\Chrome\\Application\\chrome.exe" set "NAV=%LOCALAPPDATA%\\Google\\Chrome\\Application\\chrome.exe"\n'
    t+='if not defined NAV if exist "%ProgramFiles(x86)%\\Microsoft\\Edge\\Application\\msedge.exe" set "NAV=%ProgramFiles(x86)%\\Microsoft\\Edge\\Application\\msedge.exe"\n'
    t+='if not defined NAV if exist "%ProgramFiles%\\Microsoft\\Edge\\Application\\msedge.exe" set "NAV=%ProgramFiles%\\Microsoft\\Edge\\Application\\msedge.exe"\n'
    t+='if not defined NAV (echo No encontre Chrome ni Edge en esta PC. Avisale a Omar. & pause & exit /b)\n'
    t+='set "PERFIL=%LOCALAPPDATA%\\LaEsquina-'+k+'"\n'
    t+='set "COMUN=--user-data-dir="%PERFIL%" --no-first-run --disable-features=Translate --start-maximized"\n'
    if k=='clientes':
        t+='set "CARPETA=%~dp0"\nset "PAGINA=file:///%CARPETA:\\=/%pantalla-inicio.html"\nrem Pantalla completa tipo quiosco (el público no puede salir ni abrir otra página). Para salir: Alt + F4\nstart "" /max "%NAV%" --kiosk --app="%PAGINA%" %COMUN% --overscroll-history-navigation=0 --disable-pinch\n'
    else:
        t+='start "" /max "%NAV%" --app="'+url+'" %COMUN%\n'
    return t.replace('\n','\r\n').encode()
HEAD='''@echo off
title La Esquina - %~n0
echo ============================================
echo   La Esquina - %~n0
echo ============================================
echo.
echo  NO hagas clic dentro de esta ventana (si se frena, apreta Enter o Esc).
echo  Puede tardar hasta 1 minuto: a veces el antivirus revisa el archivo. Espera...
echo.
echo %~dp0 | findstr /i /c:"\\Temp\\" >nul && echo  Aviso: parece abierto desde adentro del .zip. Funciona igual, pero conviene descomprimir primero.
set "LE_BAT=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$t=[IO.File]::ReadAllText($env:LE_BAT); iex (($t -split ('#'+'PS'+'#'))[1])"
if errorlevel 1 echo  ERROR: Windows no pudo ejecutar el instalador. Saca una foto de esta ventana y mandasela a Omar.
echo.
echo  Podes cerrar esta ventana.
pause
exit /b
'''
# Arranque de PowerShell: apaga el "modo seleccion" de la ventana (un clic ya no la frena) y todo va dentro de un try
# con el error en rojo y claro. QuickEdit se apaga solo en esta ventana (no cambia ninguna configuracion de Windows).
PRE = r'''$ErrorActionPreference = 'Stop'
try { Add-Type -Namespace LE -Name C -MemberDefinition '[DllImport("kernel32.dll")] public static extern IntPtr GetStdHandle(int h); [DllImport("kernel32.dll")] public static extern bool GetConsoleMode(IntPtr h, out uint m); [DllImport("kernel32.dll")] public static extern bool SetConsoleMode(IntPtr h, uint m);'
  $h = [LE.C]::GetStdHandle(-10); $m = [uint32]0
  if ([LE.C]::GetConsoleMode($h, [ref]$m)) { [void][LE.C]::SetConsoleMode($h, [uint32](([int64]$m -bor 0x80) -band -65)) } } catch { }
try {
'''
POST = r'''
} catch {
  Write-Host ""
  Write-Host "ERROR: $($_.Exception.Message)" -ForegroundColor Red
  Write-Host "No se pudo terminar. Saca una foto de esta ventana y mandasela a Omar." -ForegroundColor Red
}
'''
NOMBRES={'App-Principal':'App Principal','Mostrador':'Mostrador','Mostrador-Web':'Mostrador Web','Caja':'Caja','Trazabilidad':'Trazabilidad','Precios-Salon-Repo':'Precios Salon-Repo','Clientes':'Clientes','Precios-Salon-Repo-y-Clientes':'Precios Salon-Repo y Clientes'}
def inst(keys):
    ps='#PS#\n'+PRE+'Write-Host "Paso 1 de 2: preparando la carpeta..."\n$d=Join-Path $env:LOCALAPPDATA "LaEsquina"\nNew-Item -ItemType Directory -Force "$d\\iconos" | Out-Null\n'
    ps+='function W($n,$b){[IO.File]::WriteAllBytes("$d\\$n",[Convert]::FromBase64String($b))}\n'
    ps+='Remove-Item "$d\\abrir-Chrome-*.bat","$d\\abrir-Edge-*.bat" -ErrorAction SilentlyContinue\n'  # versiones anteriores (una por navegador)
    ps+='Write-Host "Paso 2 de 2: copiando los archivos y creando los accesos..."\nW "pantalla-inicio.html" "%s"\n$w=New-Object -ComObject WScript.Shell\n'%html
    for k in keys:
        n=items[k][0]; L='abrir-%s.bat'%k
        # Edu, 30/12/2026: el .ico lleva en el nombre una marca de su contenido: si el dibujo cambia, Windows ve un archivo NUEVO y no
        # se queda con el ícono viejo guardado en su caché. Se borran los .ico viejos de ese link.
        _ico=rd(F+'iconos/%s.ico'%k); _ni='%s-%s.ico'%(k,hashlib.md5(_ico).hexdigest()[:6])
        ps+='Get-ChildItem "$d\\iconos" -Filter "*.ico" -ErrorAction SilentlyContinue | Where-Object { $_.Name -match \'^%s(-[0-9a-f]{6})?\\.ico$\' } | Remove-Item -ErrorAction SilentlyContinue\n'%k
        ps+='W "%s" "%s"\nW "iconos\\%s" "%s"\n'%(L,b64(abrir(k)),_ni,b64(_ico))
        ps+='foreach($c in @([Environment]::GetFolderPath("Desktop"),[Environment]::GetFolderPath("Startup"))){$s=$w.CreateShortcut("$c\\%s.lnk");$s.TargetPath="$d\\%s";$s.WorkingDirectory=$d;$s.IconLocation="$d\\iconos\\%s";$s.WindowStyle=7;$s.Save()}\n'%(n,L,_ni)
        ps+='Write-Host "Instalado: %s (icono en el Escritorio y se abre solo al prender la PC)"\n'%n
    ps+='try { & "$env:SystemRoot\\System32\\ie4uinit.exe" -show } catch {}\n'  # que el Escritorio refresque los iconos
    ps+='Write-Host ""\nWrite-Host "LISTO. Ya esta instalado." -ForegroundColor Green\n'
    return HEAD+ps+POST+'#PS#\n'
def desinst(keys):
    ps='#PS#\n'+PRE+'Write-Host "Quitando..."\n'
    for k in keys:
        n=items[k][0]
        ps+='Remove-Item ([Environment]::GetFolderPath("Desktop")+"\\%s.lnk"),([Environment]::GetFolderPath("Startup")+"\\%s.lnk") -ErrorAction SilentlyContinue\nWrite-Host "Sacado: %s"\n'%(n,n,n)
    ps+='Write-Host ""\nWrite-Host "LISTO." -ForegroundColor Green\n'
    return HEAD+ps+POST+'#PS#\n'
import glob
for f in glob.glob(R+'*.bat')+glob.glob(R+'Chrome/*')+glob.glob(R+'Edge/*'): os.remove(f)
for d in ('Chrome','Edge'):
    if os.path.isdir(R+d): os.rmdir(R+d)
for n,k in sets.items():
    open(R+'Instalar %s.bat'%NOMBRES[n],'w',newline='').write(inst(k).replace('\n','\r\n'))
    open(R+'Quitar %s.bat'%NOMBRES[n],'w',newline='').write(desinst(k).replace('\n','\r\n'))

QUITAR_TODO = """#PS#
"""+PRE+r"""$loc = $env:LOCALAPPDATA
$escritorio = [Environment]::GetFolderPath("Desktop")
$inicio = [Environment]::GetFolderPath("Startup")
if ([string]::IsNullOrWhiteSpace($loc) -or [string]::IsNullOrWhiteSpace($escritorio) -or [string]::IsNullOrWhiteSpace($inicio)) {
  Write-Host "No encuentro las carpetas de Windows (Escritorio, Inicio o datos). No saque nada."; return }
$claves = @('principal','mostrador','mostrador-web','caja','planilla','precios','clientes')
$nombres = @('App La Esquina','Mostrador La Esquina','Mostrador Web','Caja','Planilla de Trazabilidad','Precios Salon-Repo','Consulta Clientes','Precios Equipo Mitre')
$carpetaApp = Join-Path $loc 'LaEsquina'
$w = New-Object -ComObject WScript.Shell
Write-Host "============================================"
Write-Host "  Quitar TODO lo de La Esquina de esta PC"
Write-Host "============================================"
$abiertas = @(Get-CimInstance Win32_Process -Filter "Name='chrome.exe' OR Name='msedge.exe'" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -and ($_.CommandLine.Contains($loc + '\LaEsquina') -or $_.CommandLine.Contains($loc + '\ConsultaClientesQuiosco')) })
if ($abiertas.Count -gt 0) {
  Write-Host ""
  Write-Host "Hay una ventana de La Esquina abierta."
  Write-Host "Cerrala (Alt + F4 sobre esa ventana; no hace falta cerrar el resto de Chrome o Edge) y abri este archivo de nuevo."
  return }
function EsNuestro($ruta) {
  try { $t = [string]$w.CreateShortcut($ruta).TargetPath } catch { return $false }
  if ([string]::IsNullOrWhiteSpace($t)) { return $false }
  if ($t.StartsWith($carpetaApp + '\', [StringComparison]::OrdinalIgnoreCase)) { return $true }
  $n = [IO.Path]::GetFileName($t).ToLower()
  return ($n -eq 'abrir.bat' -or $n -eq 'abrir-app.bat') }
$accesos = @(); $ajenos = @(); $faltan = @()
foreach ($c in @($escritorio, $inicio)) { foreach ($n in $nombres) {
  $r = Join-Path $c ($n + '.lnk')
  if (Test-Path -LiteralPath $r) { if (EsNuestro $r) { $accesos += $r } else { $ajenos += $r } } } }
$carpetas = @(); $c1 = @($carpetaApp, (Join-Path $loc 'ConsultaClientesQuiosco'))
foreach ($k in $claves) { $c1 += (Join-Path $loc ('LaEsquina-' + $k)); $c1 += (Join-Path $loc ('LaEsquina-Chrome-' + $k)); $c1 += (Join-Path $loc ('LaEsquina-Edge-' + $k)) }
foreach ($d in $c1) { if (Test-Path -LiteralPath $d) { $carpetas += $d } else { $faltan += $d } }
Write-Host ""
if (($accesos.Count + $carpetas.Count) -eq 0) {
  Write-Host "No encontre nada de La Esquina en esta PC. No hay nada para sacar."
  foreach ($a in $ajenos) { Write-Host "Se dejo sin tocar (no es de La Esquina): $a" }
  return }
Write-Host "Voy a sacar esto:"
foreach ($a in $accesos) { Write-Host "  [acceso]  $a" }
foreach ($d in $carpetas) { Write-Host "  [carpeta] $d" }
Write-Host ""
Write-Host "No se toca el Chrome ni el Edge normales, ni tus favoritos ni tus claves."
$ok = Read-Host "Escribi S y Enter para sacarlo (cualquier otra cosa cancela)"
if ($null -eq $ok -or $ok.Trim().ToUpper() -ne 'S') { Write-Host "Cancelado. No saque nada."; return }
Write-Host "Sacando..."
$sacado = @(); $fallo = @()
foreach ($a in $accesos) { try { Remove-Item -LiteralPath $a -Force -ErrorAction Stop; $sacado += $a } catch { $fallo += ($a + '  (' + $_.Exception.Message + ')') } }
foreach ($d in $carpetas) {
  if ($d.Length -le ($loc.Length + 5) -or -not $d.StartsWith($loc + '\')) { $fallo += ($d + '  (ruta no valida, no se toca)'); continue }
  try { Remove-Item -LiteralPath $d -Recurse -Force -ErrorAction Stop; $sacado += $d } catch { $fallo += ($d + '  (' + $_.Exception.Message + ')') } }
Write-Host ""
Write-Host "SACADO ($($sacado.Count)):"
foreach ($x in $sacado) { Write-Host "  $x" }
if ($fallo.Count -gt 0) { Write-Host ""; Write-Host "NO PUDE SACAR ($($fallo.Count)):"; foreach ($x in $fallo) { Write-Host "  $x" }
  Write-Host "Si hay una ventana de La Esquina abierta, cerrala con Alt + F4 y proba de nuevo." }
Write-Host ""
Write-Host "No estaban (ya limpio): $($faltan.Count) carpetas de versiones anteriores o de links que no se instalaron."
foreach ($a in $ajenos) { Write-Host "Se dejo sin tocar (no es de La Esquina): $a" }
"""+POST+"#PS#\n"
open(R+'Quitar TODO.bat','w',newline='').write((HEAD+QUITAR_TODO).replace('\n','\r\n'))
