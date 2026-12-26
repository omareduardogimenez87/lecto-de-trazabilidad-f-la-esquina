import base64,os
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'
N=R+'_fuente/'
b64=lambda p:base64.b64encode(open(p,'rb').read()).decode()
abrir=b64(N+'abrir.bat'); html=b64(N+'pantalla-inicio.html')
items={'mostrador':'Mostrador La Esquina','mostrador-web':'Mostrador Web','caja':'Caja','planilla':'Planilla de Trazabilidad','precios':'Precios Salon-Repo','clientes':'Consulta Clientes'}
sets={'Mostrador':['mostrador'],'Mostrador-Web':['mostrador-web'],'Caja':['caja'],'Trazabilidad':['planilla'],'Precios-Salon-Repo':['precios'],'Clientes':['clientes'],'Precios-Salon-Repo-y-Clientes':['precios','clientes']}
HEAD='''@echo off
powershell -NoProfile -ExecutionPolicy Bypass -Command "$t=[IO.File]::ReadAllText('%~f0'); iex ($t.Split(('#'+'PS'+'#'))[1])"
echo.
pause
exit /b
'''
def inst(keys):
    ps='#PS#\n$d=Join-Path $env:LOCALAPPDATA "LaEsquina"\nNew-Item -ItemType Directory -Force "$d\\iconos" | Out-Null\n'
    ps+='function W($n,$b){[IO.File]::WriteAllBytes("$d\\$n",[Convert]::FromBase64String($b))}\n'
    ps+='W "abrir.bat" "%s"\nW "pantalla-inicio.html" "%s"\n'%(abrir,html)
    ps+='$w=New-Object -ComObject WScript.Shell\n'
    for k in keys:
        ps+='W "iconos\\%s.ico" "%s"\n'%(k,b64(N+'iconos/%s.ico'%k))
        ps+='foreach($c in @([Environment]::GetFolderPath("Desktop"),[Environment]::GetFolderPath("Startup"))){$s=$w.CreateShortcut("$c\\%s.lnk");$s.TargetPath="$d\\abrir.bat";$s.Arguments="%s";$s.WorkingDirectory=$d;$s.IconLocation="$d\\iconos\\%s.ico";$s.WindowStyle=7;$s.Save()}\n'%(items[k],k,k)
        ps+='Write-Host "Instalado: %s (icono en el Escritorio y se abre solo al prender la PC)"\n'%items[k]
    ps+='#PS#\n'
    return HEAD+ps
def desinst(keys):
    ps='#PS#\n'
    for k in keys:
        ps+='Remove-Item ([Environment]::GetFolderPath("Desktop")+"\\%s.lnk"),([Environment]::GetFolderPath("Startup")+"\\%s.lnk") -ErrorAction SilentlyContinue\nWrite-Host "Sacado: %s"\n'%(items[k],items[k],items[k])
    ps+='#PS#\n'
    return HEAD+ps
o=R
for n,k in sets.items():
    open(o+'Instalar-%s.bat'%n,'w',newline='').write(inst(k).replace('\n','\r\n'))
    open(o+'Desinstalar-%s.bat'%n,'w',newline='').write(desinst(k).replace('\n','\r\n'))
