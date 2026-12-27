import base64,io,os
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
powershell -NoProfile -ExecutionPolicy Bypass -Command "$t=[IO.File]::ReadAllText('%~f0'); iex (($t -split ('#'+'PS'+'#'))[1])"
echo.
pause
exit /b
'''
NOMBRES={'App-Principal':'App Principal','Mostrador':'Mostrador','Mostrador-Web':'Mostrador Web','Caja':'Caja','Trazabilidad':'Trazabilidad','Precios-Salon-Repo':'Precios Salon-Repo','Clientes':'Clientes','Precios-Salon-Repo-y-Clientes':'Precios Salon-Repo y Clientes'}
def inst(keys):
    ps='#PS#\n$d=Join-Path $env:LOCALAPPDATA "LaEsquina"\nNew-Item -ItemType Directory -Force "$d\\iconos" | Out-Null\n'
    ps+='function W($n,$b){[IO.File]::WriteAllBytes("$d\\$n",[Convert]::FromBase64String($b))}\n'
    ps+='Remove-Item "$d\\abrir-Chrome-*.bat","$d\\abrir-Edge-*.bat" -ErrorAction SilentlyContinue\n'  # versiones anteriores (una por navegador)
    ps+='W "pantalla-inicio.html" "%s"\n$w=New-Object -ComObject WScript.Shell\n'%html
    for k in keys:
        n=items[k][0]; L='abrir-%s.bat'%k
        ps+='W "%s" "%s"\nW "iconos\\%s.ico" "%s"\n'%(L,b64(abrir(k)),k,b64(rd(F+'iconos/%s.ico'%k)))
        ps+='foreach($c in @([Environment]::GetFolderPath("Desktop"),[Environment]::GetFolderPath("Startup"))){$s=$w.CreateShortcut("$c\\%s.lnk");$s.TargetPath="$d\\%s";$s.WorkingDirectory=$d;$s.IconLocation="$d\\iconos\\%s.ico";$s.WindowStyle=7;$s.Save()}\n'%(n,L,k)
        ps+='Write-Host "Instalado: %s (icono en el Escritorio y se abre solo al prender la PC)"\n'%n
    return HEAD+ps+'#PS#\n'
def desinst(keys):
    ps='#PS#\n'
    for k in keys:
        n=items[k][0]
        ps+='Remove-Item ([Environment]::GetFolderPath("Desktop")+"\\%s.lnk"),([Environment]::GetFolderPath("Startup")+"\\%s.lnk") -ErrorAction SilentlyContinue\nWrite-Host "Sacado: %s"\n'%(n,n,n)
    return HEAD+ps+'#PS#\n'
import glob
for f in glob.glob(R+'*.bat')+glob.glob(R+'Chrome/*')+glob.glob(R+'Edge/*'): os.remove(f)
for d in ('Chrome','Edge'):
    if os.path.isdir(R+d): os.rmdir(R+d)
for n,k in sets.items():
    open(R+'Instalar %s.bat'%NOMBRES[n],'w',newline='').write(inst(k).replace('\n','\r\n'))
    open(R+'Quitar %s.bat'%NOMBRES[n],'w',newline='').write(desinst(k).replace('\n','\r\n'))
