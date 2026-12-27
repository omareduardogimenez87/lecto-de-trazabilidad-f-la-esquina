// Guarda las fotos de la app La Esquina en TU Google Drive (privadas, una carpeta por día).
// Pasos: ver apps_script/LEEME.md. Cambiá CLAVE por una frase larga tuya y copiala igual en Secrets (fotos_drive_clave).
const CLAVE = 'CAMBIAR-POR-UNA-FRASE-LARGA-TUYA';
const CARPETA = 'Fotos app La Esquina';
const POCO_LIBRE_GB = 2;     // se limpia solo si queda menos que esto libre en tu Drive
const DIAS_MINIMOS = 30;     // solo fotos de reportes finalizados con más de estos días

function raiz_() {
  const it = DriveApp.getFoldersByName(CARPETA);
  return it.hasNext() ? it.next() : DriveApp.createFolder(CARPETA);
}
function dia_(raiz, hoy) {
  const it = raiz.getFoldersByName(hoy);
  return it.hasNext() ? it.next() : raiz.createFolder(hoy);
}
function salida_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
function dentro_(archivo, raiz) {  // solo toca archivos que están en nuestra carpeta
  const p = archivo.getParents();
  if (!p.hasNext()) return false;
  const pp = p.next().getParents();
  return pp.hasNext() && pp.next().getId() === raiz.getId();
}
function doPost(e) {
  try {
    const d = JSON.parse(e.postData.contents);
    if (d.clave !== CLAVE) return salida_({ok: false, error: 'clave'});
    const raiz = raiz_();
    if (d.accion === 'guardar') {
      const hoy = Utilities.formatDate(new Date(), 'America/Argentina/Santiago_del_Estero', 'yyyy-MM-dd');
      const blob = Utilities.newBlob(Utilities.base64Decode(d.datos), d.mime || 'image/jpeg', d.nombre || 'foto.jpg');
      const f = dia_(raiz, hoy).createFile(blob);  // queda privado: nunca se comparte
      return salida_({ok: true, id: f.getId()});
    }
    if (d.accion === 'listar') {  // últimos archivos de "Uso - <uso>", del más nuevo al más viejo
      const it = raiz.getFoldersByName('Uso - ' + String(d.uso).slice(0, 40));
      if (!it.hasNext()) return salida_({ok: true, archivos: []});
      const dias = [];
      const ds = it.next().getFolders();
      while (ds.hasNext()) dias.push(ds.next());
      dias.sort(function (a, b) { return a.getName() < b.getName() ? 1 : -1; });
      const salida = [], tope = Math.min(d.max || 60, 200);
      for (let i = 0; i < dias.length && salida.length < tope; i++) {
        const fs = dias[i].getFiles();
        while (fs.hasNext() && salida.length < tope) {
          const x = fs.next();
          salida.push({id: x.getId(), nombre: x.getName(), dia: dias[i].getName(), mime: x.getMimeType(), bytes: x.getSize()});
        }
      }
      return salida_({ok: true, archivos: salida});
    }
    const f = DriveApp.getFileById(d.id);
    if (!dentro_(f, raiz)) return salida_({ok: false, error: 'no es de la app'});
    if (d.accion === 'leer') return salida_({ok: true, nombre: f.getName(), mime: f.getMimeType(),
                                              datos: Utilities.base64Encode(f.getBlob().getBytes())});
    if (d.accion === 'finalizada') { f.setDescription('final'); return salida_({ok: true}); }
    if (d.accion === 'borrar') { f.setTrashed(true); return salida_({ok: true}); }
    return salida_({ok: false, error: 'accion'});
  } catch (err) {
    return salida_({ok: false, error: String(err)});
  }
}

// Limpieza mensual: poné un activador "cada mes, día 1" para esta función (ver LEEME.md).
// Si queda poco espacio libre, manda a la PAPELERA las fotos de reportes finalizados de más de 30 días.
// Solo toca la carpeta de la app. La papelera sigue ocupando lugar hasta que se vacía (Google la vacía a los 30 días).
function limpiezaMensual() {
  const libreGB = (DriveApp.getStorageLimit() - DriveApp.getStorageUsed()) / 1073741824;
  const raiz = raiz_();
  let borradas = 0;
  if (libreGB < POCO_LIBRE_GB) {
    const limite = Date.now() - DIAS_MINIMOS * 86400000;
    const dias = raiz.getFolders();
    while (dias.hasNext()) {
      const archivos = dias.next().getFiles();
      while (archivos.hasNext()) {
        const f = archivos.next();
        if (f.getDescription() === 'final' && f.getDateCreated().getTime() < limite) { f.setTrashed(true); borradas++; }
      }
    }
  }
  const linea = Utilities.formatDate(new Date(), 'America/Argentina/Santiago_del_Estero', 'yyyy-MM-dd') +
    ' · libre ' + libreGB.toFixed(1) + ' GB · mandadas a la papelera: ' + borradas +
    (libreGB < POCO_LIBRE_GB && borradas === 0 ? ' · AVISO: poco espacio y nada para borrar, vaciá la papelera o liberá lugar' : '') + '\n';
  const reg = raiz.getFilesByName('limpieza.txt');
  if (reg.hasNext()) { const a = reg.next(); a.setContent(a.getBlob().getDataAsString() + linea); }
  else raiz.createFile('limpieza.txt', linea);
}
