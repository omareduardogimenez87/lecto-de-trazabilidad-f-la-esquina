# Instaladores de La Esquina (Windows 10/11)
Todo viene en este zip. Abrís la carpeta del navegador que usa esa PC y elegís qué instalar:
- `Chrome\` instaladores que abren con Google Chrome.
- `Edge\` instaladores que abren con Microsoft Edge.

Instaladores (el navegador va al final del nombre, ej. `Instalar-Mostrador-Chrome.bat`):
App-Principal (la app completa de Omar y Germán ROC; pide su contraseña al entrar, no se guarda en el archivo), Mostrador, Mostrador-Web, Caja, Trazabilidad (planilla), Precios-Salon-Repo, Clientes (pantalla completa para clientes; salir con Alt+F4) y Precios-Salon-Repo-y-Clientes (los dos juntos).

Cada instalador es **autónomo** (lleva ícono, lanzador y página de inicio): se puede copiar uno solo a un pendrive o a otra PC. Copia lo necesario a `%LOCALAPPDATA%\LaEsquina` (anda aunque borres esta carpeta), deja un ícono de color en el Escritorio y se abre solo al prender la PC.
- Se pueden instalar varios en la misma PC sin pisarse. Cada `Desinstalar-*.bat` saca solo el suyo.
- Si instalás el mismo link con el otro navegador, **reemplaza** al anterior (mismo ícono, no se abre dos veces).
- Cada link abre con un perfil propio, aparte del navegador de uso diario: anda aunque ya esté abierto. No cambia el navegador predeterminado de Windows.
- Si falta el navegador elegido, muestra un aviso en pantalla.
- Clientes muestra "Sin conexión. Reintentando…" si no hay internet.
