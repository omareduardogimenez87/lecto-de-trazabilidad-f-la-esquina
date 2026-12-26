import base64,os
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'
F=R+'_fuente/'
b64=lambda b:base64.b64encode(b).decode()
rd=lambda p:open(p,'rb').read()
html=b64(rd(F+'pantalla-inicio.html'))
BASE='https://trazabilidad-mitre.streamlit.app/~/+/'
items={'principal':('App La Esquina',''),'mostrador':('Mostrador La Esquina','?mostrador'),'mostrador-web':('Mostrador Web','?mostrador-web'),'caja':('Caja','?caja'),'planilla':('Planilla de Trazabilidad','?planilla-trazabilidad'),'precios':('Precios Salon-Repo','?consulta-precios'),'clientes':('Consulta Clientes','?consulta-clientes')}
sets={'App-Principal':['principal'],'Mostrador':['mostrador'],'Mostrador-Web':['mostrador-web'],'Caja':['caja'],'Trazabilidad':['planilla'],'Precios-Salon-Repo':['precios'],'Clientes':['clientes'],'Precios-Salon-Repo-y-Clientes':['precios','clientes']}
def abrir(k,nav):
    url=BASE+items[k][1]
    if nav=='Chrome':
        busca='''set "NAV="
if exist "%ProgramFiles%\\Google\\Chrome\\Application\\chrome.exe" set "NAV=%ProgramFiles%\\Google\\Chrome\\Application\\chrome.exe"
if not defined NAV if exist "%ProgramFiles(x86)%\\Google\\Chrome\\Application\\chrome.exe" set "NAV=%ProgramFiles(x86)%\\Google\\Chrome\\Application\\chrome.exe"
if not defined NAV if exist "%LOCALAPPDATA%\\Google\\Chrome\\Application\\chrome.exe" set "NAV=%LOCALAPPDATA%\\Google\\Chrome\\Application\\chrome.exe"
set "TIPO="
'''
    else:
        busca='''set "NAV="
if exist "%ProgramFiles(x86)%\\Microsoft\\Edge\\Application\\msedge.exe" set "NAV=%ProgramFiles(x86)%\\Microsoft\\Edge\\Application\\msedge.exe"
if exist "%ProgramFiles%\\Microsoft\\Edge\\Application\\msedge.exe" set "NAV=%ProgramFiles%\\Microsoft\\Edge\\Application\\msedge.exe"
set "TIPO=--edge-kiosk-type=fullscreen"
'''
    t='@echo off\nrem La Esquina - %s con %s\n'%(items[k][0],nav)+busca
    t+='if not defined NAV (echo No encontre %s en esta PC. Avisale a Omar. & pause & exit /b)\n'%nav
    t+='set "PERFIL=%LOCALAPPDATA%\\LaEsquina-'+nav+'-'+k+'"\n'
    t+='set "COMUN=--user-data-dir="%PERFIL%" --no-first-run --disable-features=Translate"\n'
    if k=='clientes':
        t+='set "CARPETA=%~dp0"\nset "PAGINA=file:///%CARPETA:\\=/%pantalla-inicio.html"\nrem Pantalla completa. Para salir: Alt + F4\nstart "" "%NAV%" --kiosk "%PAGINA%" %TIPO% %COMUN% --overscroll-history-navigation=0 --disable-pinch\n'
    else:
        t+='start "" "%%NAV%%" --app="%s" %%COMUN%%\n'%url
    return t.replace('\n','\r\n').encode()
HEAD='''@echo off
powershell -NoProfile -ExecutionPolicy Bypass -Command "$t=[IO.File]::ReadAllText('%~f0'); iex (($t -split ('#'+'PS'+'#'))[1])"
echo.
pause
exit /b
'''
def inst(keys,nav):
    ps='#PS#\n$d=Join-Path $env:LOCALAPPDATA "LaEsquina"\nNew-Item -ItemType Directory -Force "$d\\iconos" | Out-Null\n'
    ps+='function W($n,$b){[IO.File]::WriteAllBytes("$d\\$n",[Convert]::FromBase64String($b))}\n'
    ps+='W "pantalla-inicio.html" "%s"\n$w=New-Object -ComObject WScript.Shell\n'%html
    for k in keys:
        n=items[k][0]; L='abrir-%s-%s.bat'%(nav,k)
        ps+='W "%s" "%s"\nW "iconos\\%s.ico" "%s"\n'%(L,b64(abrir(k,nav)),k,b64(rd(F+'iconos/%s.ico'%k)))
        ps+='foreach($c in @([Environment]::GetFolderPath("Desktop"),[Environment]::GetFolderPath("Startup"))){$s=$w.CreateShortcut("$c\\%s.lnk");$s.TargetPath="$d\\%s";$s.WorkingDirectory=$d;$s.IconLocation="$d\\iconos\\%s.ico";$s.WindowStyle=7;$s.Save()}\n'%(n,L,k)
        ps+='Write-Host "Instalado: %s con %s (icono en el Escritorio y se abre solo al prender la PC)"\n'%(n,nav)
    return HEAD+ps+'#PS#\n'
def desinst(keys):
    ps='#PS#\n'
    for k in keys:
        n=items[k][0]
        ps+='Remove-Item ([Environment]::GetFolderPath("Desktop")+"\\%s.lnk"),([Environment]::GetFolderPath("Startup")+"\\%s.lnk") -ErrorAction SilentlyContinue\nWrite-Host "Sacado: %s"\n'%(n,n,n)
    return HEAD+ps+'#PS#\n'
for nav in ('Chrome','Edge'):
    os.makedirs(R+nav,exist_ok=True)
    for n,k in sets.items():
        open(R+nav+'/Instalar-%s-%s.bat'%(n,nav),'w',newline='').write(inst(k,nav).replace('\n','\r\n'))
        open(R+nav+'/Desinstalar-%s-%s.bat'%(n,nav),'w',newline='').write(desinst(k).replace('\n','\r\n'))
