# Fotos de reportes en tu Google Drive

Pasos (una sola vez, ~10 minutos, desde la compu con tu cuenta de Google):
1. Entrá a https://script.google.com → **Nuevo proyecto**.
2. Borrá lo que trae y pegá todo `fotos_reportes.gs`. Cambiá `CAMBIAR-POR-UNA-FRASE-LARGA-TUYA` por una frase larga inventada por vos (no la compartas).
3. **Implementar → Nueva implementación → ⚙ Aplicación web**. Ejecutar como: **Yo**. Quién tiene acceso: **Cualquier usuario**. Implementar y aceptar los permisos de Drive (si dice "no verificada": Avanzado → Ir al proyecto).
4. Copiá la **URL de la aplicación web**.
5. En Streamlit Cloud → Administrar aplicación → Secrets, agregá arriba de todo: `fotos_drive_url = "la URL"` y `fotos_drive_clave = "tu frase"`.
6. Limpieza mensual: en Apps Script → ⏰ Activadores → Añadir → función `limpiezaMensual`, basado en tiempo, **mensual**, día 1.

Las fotos quedan privadas (nunca con link). Si cambiás el script después, hay que volver a Implementar → Administrar implementaciones → editar → Nueva versión.
Limpieza: el día 1, si quedan menos de 2 GB libres, manda a la papelera solo fotos de reportes finalizados de más de 30 días y lo anota en `limpieza.txt` dentro de la carpeta.
