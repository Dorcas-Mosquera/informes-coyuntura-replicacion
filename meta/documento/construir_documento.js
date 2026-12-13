// Genera el documento Word del informe de coyuntura del Meta (formato APA).
// Lee los capítulos (capitulo1.js a capitulo5.js) y las tablas (../tablas_apa.json).
// Uso, desde la carpeta documento:  node construir_documento.js [paginas.json]
// La segunda vez se pasa paginas.json para escribir los números de página en los índices.
const fs = require('fs');
const d = require('docx');
const { imageSize } = (() => { try { return require('image-size'); } catch (e) { return {}; } })();
const C = [].concat(require('./capitulo1.js'), require('./capitulo2.js'), require('./capitulo3.js'), require('./capitulo4.js'), require('./capitulo5.js'));
const TAB = JSON.parse(fs.readFileSync(require('path').join(__dirname, '..', 'tablas_apa.json'), 'utf8'));
const PAGES = process.argv[2] && fs.existsSync(process.argv[2]) ? JSON.parse(fs.readFileSync(process.argv[2], 'utf8')) : {};
const FONT = 'Times New Roman', SZ = 24, LINE = 360, AUTO = d.LineRuleType.AUTO, W = 9360;
const nb = s => s.replace(/ %/g, ' %');
const run = (text, o = {}) => new d.TextRun({ text: nb(text), font: FONT, size: SZ, ...o });
const sp = (o = {}) => ({ line: LINE, lineRule: AUTO, before: 0, after: 0, ...o });
const para = (children, o = {}) => new d.Paragraph({ children, spacing: sp(o.spacing || {}), ...Object.fromEntries(Object.entries(o).filter(([k]) => k !== 'spacing')) });

function pngSize(p) { const b = fs.readFileSync(p); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) }; }

// ---- numeración y registro para índices
let nf = 0, nt = 0; const toc = [], lof = [], lot = [];
for (const b of C) {
  if (b.h1) toc.push({ lvl: 1, text: b.h1 }); else if (b.h2) toc.push({ lvl: 2, text: b.h2 }); else if (b.h3) toc.push({ lvl: 3, text: b.h3 });
  else if (b.fig) { nf++; b.num = nf; lof.push({ text: `Figura ${nf}. ${b.t}`, key: `Figura ${nf}` }); }
  else if (b.tab) { nt++; b.num = nt; lot.push({ text: `Tabla ${nt}. ${b.t}`, key: `Tabla ${nt}` }); }
}
const pg = k => (PAGES[k] !== undefined ? String(PAGES[k]) : '00');
function idxLine(text, page, indent = 0, hanging = false) {
  return new d.Paragraph({ tabStops: [{ type: d.TabStopType.RIGHT, position: W, leader: d.LeaderType.DOT }], indent: { left: indent, ...(hanging ? { hanging: 360 } : {}) },
    spacing: sp({ line: 276 }), children: [run(text), run('\t' + page)] });
}

const body = [];
// Portada
for (let i = 0; i < 5; i++) body.push(para([run('')]));
body.push(para([run('Coyuntura económica del Meta 2023-2026', { bold: true })], { alignment: d.AlignmentType.CENTER }));
body.push(para([run('Enfoque de género y conflicto armado', { bold: true })], { alignment: d.AlignmentType.CENTER }));
body.push(para([run('')]));
body.push(para([run('Dorcas Saray Caicedo Mosquera')], { alignment: d.AlignmentType.CENTER }));
body.push(para([run('Economista, Universidad de los Llanos')], { alignment: d.AlignmentType.CENTER }));
body.push(para([run('ORCID: https://orcid.org/0000-0001-7061-5973')], { alignment: d.AlignmentType.CENTER }));
body.push(para([run('')]));
body.push(para([run('Villavicencio, diciembre de 2026')], { alignment: d.AlignmentType.CENTER }));
body.push(para([new d.PageBreak()]));
// Contenido
body.push(para([run('Contenido', { bold: true })], { alignment: d.AlignmentType.CENTER }));
toc.forEach((e, i) => body.push(idxLine(e.text, pg('H' + i), (e.lvl - 1) * 360)));
body.push(idxLine('Referencias', pg('REF')));
body.push(para([new d.PageBreak()]));
body.push(para([run('Lista de tablas', { bold: true })], { alignment: d.AlignmentType.CENTER }));
lot.forEach(e => body.push(idxLine(e.text, pg(e.key), 360, true)));
body.push(para([new d.PageBreak()]));
body.push(para([run('Lista de figuras', { bold: true })], { alignment: d.AlignmentType.CENTER }));
lof.forEach(e => body.push(idxLine(e.text, pg(e.key), 360, true)));
body.push(para([new d.PageBreak()]));
body.push(para([run('Coyuntura económica del Meta 2023-2026: enfoque de género y conflicto armado', { bold: true })], { alignment: d.AlignmentType.CENTER }));

// Tabla APA
const thin = { style: d.BorderStyle.SINGLE, size: 6, color: '000000' }, none = { style: d.BorderStyle.NONE, size: 0, color: 'FFFFFF' };
function apaTable(key) {
  const T = TAB[key]; if (!T) throw new Error('tabla ' + key);
  const nc = T.header.length, small = nc >= 8 || T.rows.length > 20;
  const fsz = nc >= 9 ? 16 : (small ? 18 : 20);
  const first = nc <= 3 ? Math.round(W * 0.55) : (nc <= 5 ? Math.round(W * 0.42) : Math.round(W * (nc >= 9 ? 0.19 : (nc >= 8 ? 0.24 : 0.32))));
  let widths = [first].concat(Array(nc - 1).fill(Math.floor((W - first) / (nc - 1))));
  if (T.header[0] === 'Partida') { widths = [800, 3000].concat(Array(nc - 2).fill(Math.floor((W - 3800) / (nc - 2)))); }
  if (T.header[1] === 'Territorio' || T.header[1] === 'Nivel' || T.header[1] === 'Año') { const a = Math.round(W * (nc >= 8 ? 0.26 : 0.34)), b = 1100; widths = [a, b].concat(Array(nc - 2).fill(Math.floor((W - a - b) / (nc - 2)))); }
  widths[widths.length - 1] += W - widths.reduce((s, x) => s + x, 0);
  const cell = (txt, i, hdr, last) => new d.TableCell({ width: { size: widths[i], type: d.WidthType.DXA },
    borders: { top: hdr ? thin : none, bottom: (hdr || last) ? thin : none, left: none, right: none },
    margins: { top: 30, bottom: 30, left: 60, right: 60 },
    children: [new d.Paragraph({ alignment: i === 0 || (i === 1 && (T.header[0] === 'Partida' || T.header[0] === 'Sección CIIU' || T.header[1] === 'Territorio' || T.header[1] === 'Nivel')) ? d.AlignmentType.LEFT : d.AlignmentType.RIGHT,
      spacing: { line: 240, lineRule: AUTO, before: 0, after: 0 }, children: [new d.TextRun({ text: txt, font: FONT, size: fsz, bold: hdr || /^(Total|Subtotal|PIB departamental|Valor agregado)/.test(txt) && i === 0 })] })] });
  const rows = [new d.TableRow({ tableHeader: true, children: T.header.map((h, i) => cell(h, i, true, false)) })];
  T.rows.forEach((r, j) => rows.push(new d.TableRow({ cantSplit: true, children: r.map((v, i) => cell(String(v), i, false, j === T.rows.length - 1)) })));
  return new d.Table({ width: { size: W, type: d.WidthType.DXA }, columnWidths: widths, rows });
}

for (const b of C) {
  if (b.h1) body.push(new d.Paragraph({ heading: d.HeadingLevel.HEADING_1, alignment: d.AlignmentType.CENTER, children: [run(b.h1, { bold: true })] }));
  else if (b.h2) body.push(new d.Paragraph({ heading: d.HeadingLevel.HEADING_2, children: [run(b.h2, { bold: true })] }));
  else if (b.h3) body.push(new d.Paragraph({ heading: d.HeadingLevel.HEADING_3, children: [run(b.h3, { bold: true, italics: true })] }));
  else if (b.p) body.push(para([run(b.p)], { indent: { firstLine: 720 } }));
  else if (b.fig) {
    body.push(para([run(`Figura ${b.num}`, { bold: true })], { spacing: { before: 240 }, keepNext: true }));
    body.push(para([run(b.t, { italics: true })], { keepNext: true }));
    const s = pngSize(b.fig); const w = Math.min(456, Math.round(456 * Math.min(1, (s.w / 300) / 5.8))); const h = Math.round(w * s.h / s.w);
    const ww = h > 420 ? Math.round(w * 420 / h) : w, hh = Math.min(h, 420);
    body.push(new d.Paragraph({ keepNext: true, alignment: d.AlignmentType.CENTER, spacing: { before: 60, after: 60, line: 240, lineRule: AUTO },
      children: [new d.ImageRun({ type: 'png', data: fs.readFileSync(b.fig), transformation: { width: ww, height: hh }, altText: { title: `Figura ${b.num}`, description: b.t, name: `figura${b.num}` } })] }));
    body.push(para([run('Nota. ', { italics: true }), run(b.n)], { spacing: { after: 240 } }));
  } else if (b.tab) {
    body.push(para([run(`Tabla ${b.num}`, { bold: true })], { spacing: { before: 240 }, keepNext: true }));
    body.push(para([run(b.t, { italics: true })], { keepNext: true, spacing: { after: 60 } }));
    body.push(apaTable(b.tab));
    body.push(para([run('Nota. ', { italics: true }), run(b.n)], { spacing: { before: 60, after: 240 } }));
  }
}

const refs = [
  'Agencia Nacional de Hidrocarburos. (2026). Producción fiscalizada de petróleo por campo, 2019-2026 [Conjunto de datos]. ANH.',
  'Consejo Privado de Competitividad y Universidad del Rosario. (2026). Índice Departamental de Competitividad 2026. CPC.',
  'Departamento Administrativo Nacional de Estadística. (2024). Marco Geoestadístico Nacional: división político-administrativa municipal [Cartografía]. DANE.',
  'Departamento Administrativo Nacional de Estadística. (2026a). Cuentas nacionales departamentales: PIB por departamento y valor agregado por actividad económica, 2005-2025 preliminar [Anexos estadísticos]. DANE.',
  'Departamento Administrativo Nacional de Estadística. (2026b). Índice de precios al consumidor, noviembre de 2026 [Anexos estadísticos]. DANE.',
  'Departamento Administrativo Nacional de Estadística. (2026c). Gran Encuesta Integrada de Hogares: mercado laboral por departamentos, 2025 [Anexos estadísticos]. DANE.',
  'Departamento Administrativo Nacional de Estadística. (2026d). Pobreza monetaria departamental, 2025 [Anexos estadísticos]. DANE.',
  'Departamento Administrativo Nacional de Estadística. (2026f). Estadísticas vitales: nacimientos 2024 y 2025 preliminar [Cuadros de salida]. DANE.',
  'Departamento Nacional de Planeación. (2026a). Histórico de operaciones efectivas de caja con SGR para municipios, 2000-2025 [Conjunto de datos]. DNP.',
  'Departamento Nacional de Planeación. (2026b). TerriData: sistema de estadísticas territoriales [Base de datos]. DNP.',
  'Gobernación del Meta. (2023). Informe de coyuntura económica de los principales indicadores económicos del departamento del Meta 2021-2022. Departamento Administrativo de Planeación Departamental.',
  'Ministerio de Comercio, Industria y Turismo. (2026). Perfiles económicos departamentales: departamento de Meta, noviembre de 2026. Oficina de Estudios Económicos, MinCIT.',
  'Ministerio de Educación Nacional. (2025). Estadísticas en educación en preescolar, básica y media por departamento [Conjunto de datos]. Datos Abiertos Colombia.',
  'Policía Nacional de Colombia. (2026a). Reporte de delito de violencia intrafamiliar [Conjunto de datos]. Datos Abiertos Colombia.',
  'Policía Nacional de Colombia. (2026b). Reporte de delitos sexuales [Conjunto de datos]. Datos Abiertos Colombia.',
  'Unidad para la Atención y Reparación Integral a las Víctimas. (2026). Registro Único de Víctimas: víctimas por departamento y municipio, corte 31 de octubre de 2026 [Conjunto de datos]. Datos Abiertos Colombia.',
  'Uppsala Conflict Data Program. (2026). UCDP Georeferenced Event Dataset, versión 26.1 [Conjunto de datos]. Uppsala University.',
];
body.push(para([new d.PageBreak()]));
body.push(new d.Paragraph({ heading: d.HeadingLevel.HEADING_1, alignment: d.AlignmentType.CENTER, children: [run('Referencias', { bold: true })] }));
for (const r of refs) body.push(para([run(r)], { indent: { left: 720, hanging: 720 } }));

const hstyle = (id, name, lvl, extra = {}) => ({ id, name, basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: SZ, bold: true, color: '000000', ...extra },
  paragraph: { spacing: { before: lvl === 0 ? 360 : 240, after: 0, line: LINE, lineRule: AUTO }, keepNext: true, keepLines: true, outlineLevel: lvl } });
const doc = new d.Document({
  creator: 'Dorcas Saray Caicedo Mosquera', title: 'Coyuntura económica del Meta 2023-2026: enfoque de género y conflicto armado',
  styles: { default: { document: { run: { font: FONT, size: SZ }, paragraph: { spacing: { line: LINE, lineRule: AUTO } } } },
    paragraphStyles: [hstyle('Heading1', 'Heading 1', 0), hstyle('Heading2', 'Heading 2', 1), hstyle('Heading3', 'Heading 3', 2, { italics: true })] },
  sections: [{ properties: { titlePage: true, page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
    headers: { default: new d.Header({ children: [new d.Paragraph({ alignment: d.AlignmentType.RIGHT, children: [new d.TextRun({ children: [d.PageNumber.CURRENT], font: FONT, size: SZ })] })] }),
               first: new d.Header({ children: [new d.Paragraph({ alignment: d.AlignmentType.RIGHT, children: [new d.TextRun({ children: [d.PageNumber.CURRENT], font: FONT, size: SZ })] })] }) },
    footers: { default: new d.Footer({ children: [new d.Paragraph({ children: [] })] }),
               first: new d.Footer({ children: [
                 new d.Paragraph({ alignment: d.AlignmentType.LEFT, spacing: { before: 0, after: 80, line: 240 }, border: { top: { style: d.BorderStyle.SINGLE, size: 4, color: '7F7F7F', space: 6 } },
                   children: [new d.TextRun({ text: 'Semillero de Estructura Productiva (SIEP), Universidad de los Llanos', font: FONT, size: 18, color: '404040' })] }),
                 new d.Paragraph({ alignment: d.AlignmentType.LEFT, spacing: { before: 0, after: 20, line: 240 },
                   children: [new d.TextRun({ text: 'Cómo citar este documento', font: FONT, size: 18, bold: true, color: '404040' })] }),
                 new d.Paragraph({ alignment: d.AlignmentType.LEFT, spacing: { before: 0, after: 0, line: 240 }, children: [
                   new d.TextRun({ text: 'Caicedo Mosquera, D. S. (2026). ', font: FONT, size: 18, color: '404040' }),
                   new d.TextRun({ text: 'Coyuntura económica del Meta 2023-2026: enfoque de género y conflicto armado', font: FONT, size: 18, italics: true, color: '404040' }),
                   new d.TextRun({ text: ' (Versión 1.0). Zenodo. https://doi.org/10.5281/zenodo.25137478', font: FONT, size: 18, color: '404040' }) ] }) ] }) },
    children: body }],
});
d.Packer.toBuffer(doc).then(b => { fs.writeFileSync('informe.docx', b);
  fs.writeFileSync('indices.json', JSON.stringify({ toc: toc.map((e, i) => ({ key: 'H' + i, text: e.text })), lof, lot }));
  console.log('ok', nf, 'figuras', nt, 'tablas', toc.length, 'títulos'); });
