# Consulta Clientes sola en Windows (modo quiosco)

Abre sola, a pantalla completa, la Auto Consulta de Clientes cuando se prende la PC.

## Instalar (una vez)
1. Bajá la carpeta `windows-quiosco` a la PC (GitHub → Code → Download ZIP) y descomprimila en un lugar fijo, por ejemplo `C:\ConsultaClientes`. No la muevas después.
2. Doble clic en `abrir.bat` para probar. Salís con **Alt + F4**.
3. Doble clic en `instalar.bat`. Desde ahí se abre sola al iniciar sesión en Windows.
4. Para que arranque sola sin que nadie escriba la clave: activá el inicio de sesión automático de Windows (Win+R → `netplwiz` → destildar "Los usuarios deben escribir su nombre y contraseña").

## Sacar
Doble clic en `desinstalar.bat`.

## Qué pasa si...
- **No hay internet**: muestra "Sin conexión. Reintentando…" y entra sola cuando vuelve.
- **La app estaba dormida**: Streamlit puede mostrar el botón "Yes, get this app back up". Hay que tocarlo una vez.
- **Se corta internet con la página abierta**: Streamlit se reconecta solo; si queda trabada, Alt+F4 y abrir.bat.
- Usa Edge (viene con Windows) o, si no está, Chrome.
