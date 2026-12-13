// Revisión de las reglas de redacción en los capítulos de un informe
const dir = process.argv[2];
const c = [].concat(...[1,2,3,4,5].map(i => require(dir + '/capitulo' + i + '.js')));
const CON = ['mientras que','de modo que','es decir','dado que','puesto que','en la medida en que','por lo que','aunque','sin embargo','además','por ello','así como','por tanto'];
let bad = 0;
for (const e of c) {
  const t = e.p || e.t || e.h1 || e.h2 || '';
  if (/[–—“”‘’→←]/.test(t)) { console.log('CARACTER:', t.slice(0, 80)); bad++; }
  if (/\d %/.test(t)) { console.log('PORCENTAJE:', t.slice(0, 80)); bad++; }
  for (const k of CON) if (t.includes(', ' + k) || t.includes(k + ',')) { console.log('COMA', k, ':', t.slice(0, 80)); bad++; }
  if (e.p) {
    const f = e.p.split(/\.\s(?=[A-ZÁÉÍÓÚÑ])/)[0];
    const n = f.split(/\s+/).length;
    if (n < 30) { console.log('CORTA (' + n + '):', f.slice(0, 100)); bad++; }
    if (/\b(nosotros|hemos|nuestro|nuestra|presentamos)\b/i.test(e.p)) { console.log('1a PERSONA:', f.slice(0,80)); bad++; }
  }
}
console.log(dir, 'problemas:', bad);
