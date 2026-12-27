// Guarda las fotos de la app La Esquina en TU Google Drive (privadas, una carpeta por día).
// Pasos: ver apps_script/LEEME.md. Cambiá CLAVE por una frase larga tuya y copiala igual en Secrets (fotos_drive_clave).
const CLAVE = 'CAMBIAR-POR-UNA-FRASE-LARGA-TUYA';
const CARPETA = 'Fotos app La Esquina';
const ID_PLANILLA = 'PEGAR-EL-ID-DE-LA-PLANILLA';   // el largo que está en el link de la planilla, entre /d/ y /edit
const DIAS_RECIBOS = 60;    // tope: un recibo de sueldo sin resolver se borra solo a los 2 meses de subido
const MAX_COPIAS = 14;       // copias diarias de la planilla que se guardan (las más viejas van a la papelera)
// Lista de pestañas PERMITIDAS: solo estas van en la copia. Una pestaña nueva NO se copia hasta que la sumes acá.
const PERMITIDAS = ['Hoja 1', 'Notas', 'Carteles impresos', 'Pedidos Germán', 'Revisados 2026-12', 'Avatares', 'Uso de Precios',
                    'Precios borradores', 'Carteles vencidos', 'Cambios de precio', 'Experiencia clientes'];
// Pestañas ya revisadas que NO se copian a propósito (datos de afiliados, fotos, entradas y salidas): no avisan como "nuevas".
const EXCLUIDAS = ['Búsquedas', 'Informe padron_isspse', 'Fotos reportes', 'Góndola pendientes', 'Marcajes'];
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
function anotar_(linea) {  // una línea en limpieza.txt (dentro de la carpeta de la app)
  const raiz = raiz_();
  const reg = raiz.getFilesByName('limpieza.txt');
  if (reg.hasNext()) { const a = reg.next(); a.setContent(a.getBlob().getDataAsString() + linea + '\n'); }
  else raiz.createFile('limpieza.txt', linea + '\n');
}
function salida_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
function dentro_(archivo, raiz) {  // solo toca archivos que están en nuestra carpeta (hasta 3 niveles: uso/día/foto)
  let actual = archivo;
  for (let i = 0; i < 3; i++) {
    const p = actual.getParents();
    if (!p.hasNext()) return false;
    actual = p.next();
    if (actual.getId() === raiz.getId()) return true;
  }
  return false;
}
function doPost(e) {
  try {
    const d = JSON.parse(e.postData.contents);
    if (d.clave !== CLAVE) return salida_({ok: false, error: 'clave'});
    const raiz = raiz_();
    if (d.accion === 'guardar') {
      const hoy = Utilities.formatDate(new Date(), 'America/Argentina/Cordoba', 'yyyy-MM-dd');
      const blob = Utilities.newBlob(Utilities.base64Decode(d.datos), d.mime || 'image/jpeg', d.nombre || 'foto.jpg');
      // Con "uso" (ej. Góndolas, Precios) va a raiz/uso/día; sin "uso" (reportes a Germán) va a raiz/día como siempre.
      let base = raiz;
      if (d.uso) base = dia_(raiz, 'Uso - ' + String(d.uso).slice(0, 40));
      const f = dia_(base, hoy).createFile(blob);  // queda privado: nunca se comparte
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
    if (d.accion === 'borrar') {
      // Borrado DEFINITIVO (recibos de sueldo) si está activado el servicio "Drive API" en el script; si no, a la papelera.
      if (d.definitivo && typeof Drive !== 'undefined') { Drive.Files.remove(d.id); return salida_({ok: true, definitivo: true}); }
      f.setTrashed(true);
      return salida_({ok: true, definitivo: false});
    }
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
      const dia = dias.next();
      if (dia.getName().indexOf('Copias') === 0 || dia.getName().indexOf('Uso - ') === 0) continue;  // copias y fotos de uso: nunca
      const archivos = dia.getFiles();
      while (archivos.hasNext()) {
        const f = archivos.next();
        if (f.getDescription() === 'final' && f.getDateCreated().getTime() < limite) { f.setTrashed(true); borradas++; }
      }
    }
  }
  const linea = Utilities.formatDate(new Date(), 'America/Argentina/Cordoba', 'yyyy-MM-dd') +
    ' · libre ' + libreGB.toFixed(1) + ' GB · mandadas a la papelera: ' + borradas +
    (libreGB < POCO_LIBRE_GB && borradas === 0 ? ' · AVISO: poco espacio y nada para borrar, vaciá la papelera o liberá lugar' : '') + '\n';
  const reg = raiz.getFilesByName('limpieza.txt');
  if (reg.hasNext()) { const a = reg.next(); a.setContent(a.getBlob().getDataAsString() + linea); }
  else raiz.createFile('limpieza.txt', linea);
}

// Copia diaria de la planilla (activador: todos los días, entre las 2 y las 3 de la mañana).
// Se guarda en "Copias planilla" como "Copia AAAA-MM-DD", solo con las pestañas de PERMITIDAS. Quedan las últimas MAX_COPIAS.
// La limpieza mensual NUNCA toca esta carpeta. Pide un permiso extra: "Ver y editar tus hojas de cálculo".
function copiaDiaria() {
  try { recibosViejos_(); } catch (e) { anotar_('recibos: error ' + e); }  // tope de recibos: corre solo todos los días
  const raiz = raiz_();
  const it = raiz.getFoldersByName('Copias planilla');
  const carpeta = it.hasNext() ? it.next() : raiz.createFolder('Copias planilla');
  const hoy = Utilities.formatDate(new Date(), 'America/Argentina/Cordoba', 'yyyy-MM-dd');
  const nombre = 'Copia ' + hoy;
  if (carpeta.getFilesByName(nombre).hasNext()) return;  // ya hay una de hoy
  const copia = DriveApp.getFileById(ID_PLANILLA).makeCopy(nombre, carpeta);
  const libro = SpreadsheetApp.openById(copia.getId());
  const nuevas = [];
  libro.getSheets().forEach(function (h) {
    const t = h.getName();
    if (PERMITIDAS.indexOf(t) >= 0 || t.indexOf('Revisados ') === 0) return;  // Revisados AAAA-MM: una pestaña por mes
    if (EXCLUIDAS.indexOf(t) < 0) nuevas.push(t);
    if (libro.getSheets().length > 1) libro.deleteSheet(h);
  });
  anotar_('copia ' + hoy + ': ' + libro.getSheets().length + ' pestañas copiadas' +
          (nuevas.length ? ' · AVISO pestañas NUEVAS sin copiar (clasificalas en PERMITIDAS o EXCLUIDAS): ' + nuevas.join(', ') : ''));
  const todas = [];
  const fs = carpeta.getFiles();
  while (fs.hasNext()) { const f = fs.next(); if (f.getName().indexOf('Copia ') === 0) todas.push(f); }
  todas.sort(function (a, b) { return b.getName() < a.getName() ? -1 : 1; });  // la más nueva primero
  todas.slice(MAX_COPIAS).forEach(function (f) { f.setTrashed(true); });
}

// Tope de los recibos de sueldo: los de más de DIAS_RECIBOS días se borran (definitivo si está el servicio Drive API).
function recibosViejos_() {
  const it = raiz_().getFoldersByName('Uso - Recibos');
  if (!it.hasNext()) return;
  const limite = Date.now() - DIAS_RECIBOS * 86400000;
  let borrados = 0;
  const dias = it.next().getFolders();
  while (dias.hasNext()) {
    const archivos = dias.next().getFiles();
    while (archivos.hasNext()) {
      const f = archivos.next();
      if (f.getDateCreated().getTime() >= limite) continue;
      if (typeof Drive !== 'undefined') Drive.Files.remove(f.getId()); else f.setTrashed(true);
      borrados++;
    }
  }
  if (borrados) anotar_('recibos de más de ' + DIAS_RECIBOS + ' días borrados: ' + borrados);
}
