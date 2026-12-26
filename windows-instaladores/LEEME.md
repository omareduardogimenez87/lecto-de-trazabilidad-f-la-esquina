# Instaladores independientes de La Esquina (Windows 10/11)
Todo viene en esta carpeta comprimida. Elegís qué instalar y en qué PC.
Cada `Instalar-*.bat` es **autónomo**: lleva adentro todo lo que necesita (ícono, lanzador y página de inicio). Se puede copiar uno solo a un pendrive o a otra PC.

- `Instalar-Mostrador.bat`
- `Instalar-Mostrador-Web.bat`
- `Instalar-Caja.bat`
- `Instalar-Trazabilidad.bat` (planilla de trazabilidad)
- `Instalar-Precios-Salon-Repo.bat`
- `Instalar-Clientes.bat` (pantalla completa para clientes; salir con Alt+F4)
- `Instalar-Precios-Salon-Repo-y-Clientes.bat` (los dos juntos)

Qué hace: copia lo necesario a `%LOCALAPPDATA%\LaEsquina` (la PC queda andando aunque borres esta carpeta), deja un ícono de color en el Escritorio y lo pone para que **se abra solo al prender la PC**.
Se pueden instalar varios en la misma PC sin pisarse. Cada `Desinstalar-*.bat` saca solo el suyo (los accesos).
Usa Chrome (Edge de respaldo si no hay Chrome). No cambia el navegador predeterminado de Windows. Cada link abre con un perfil propio, aparte del Chrome de uso diario, así que anda aunque Chrome ya esté abierto. Clientes muestra "Sin conexión. Reintentando…" si no hay internet.
Para el equipo técnico: `_fuente/generar.py` vuelve a generar los instaladores.
