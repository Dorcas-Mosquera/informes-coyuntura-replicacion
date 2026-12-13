// Genera el documento Word del informe de coyuntura de Casanare con la plantilla del portafolio.
// Lee los capítulos (capitulo1.js a capitulo5.js), las tablas (tablas_apa.json) y los datos de la
// portada (datos_portada.json). Si recibe paginas_tpl.json, escribe los números de página del índice.
// Uso, desde la carpeta documento:  node construir_documento.js informe.docx [paginas_tpl.json]
const fs = require('fs');
const path = require('path');
const d = require('docx');
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle, AlignmentType,
  TabStopType, HeadingLevel, Header, Footer, PageNumber, TableLayoutType, ImageRun } = d;

const C = { black: '000000', ink: '1A1A1A', g1: '404040', g2: '666666', g3: '8C8C8C', g4: 'BFBFBF', g5: 'E6E6E6', g6: 'F2F2F2', white: 'FFFFFF' };
const SERIF = 'Georgia', SANS = 'Arial';
const none = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
const noBorders = { top: none, bottom: none, left: none, right: none, insideHorizontal: none, insideVertical: none };
const nb = s => s.replace(/[   ]+%/g, '%');
const t = (text, o = {}) => new TextRun({ text: nb(text), font: o.font || SERIF, ...o });
const label = (text, o = {}) => t(text, { font: SANS, size: 15, bold: true, characterSpacing: 40, ...o });
const BODY_MARGIN = 1440, W = 12240 - 2 * BODY_MARGIN;
const rightTab = w => [{ type: TabStopType.RIGHT, position: w }];
const rule = (size = 4, color = C.black) => ({ style: BorderStyle.SINGLE, size, color });

const CONT = [].concat(require('./capitulo1.js'), require('./capitulo2.js'), require('./capitulo3.js'), require('./capitulo4.js'), require('./capitulo5.js'));
const TAB = JSON.parse(fs.readFileSync(path.join(__dirname, 'tablas_apa.json'), 'utf8'));
const META = JSON.parse(fs.readFileSync(path.join(__dirname, 'datos_portada.json'), 'utf8'));
// En el título se usa un guion que no se separa al final de la línea entre los dos años (2023-2026)
META.titulo = META.titulo.replace(/(\d{4})-(\d{4})/, '$1\u2011$2');

// numeracion de figuras y tablas y referencias cruzadas
let nf = 0, nt = 0; const FIGN = {}, TABN = {};
for (const b of CONT) { if (b.fig) { b.num = ++nf; FIGN[path.basename(b.fig, '.png')] = b.num; } if (b.tab) { b.num = ++nt; TABN[b.tab] = b.num; } }
for (const b of CONT) if (b.p) b.p = b.p.replace(/(Figura|Tabla) \{(\w+)\}/g, (m, w, k) => { const n = w === 'Figura' ? FIGN[k] : TABN[k]; if (!n) throw new Error('ref ' + k); return w + ' ' + n; });

const PAGES = process.argv[3] && fs.existsSync(process.argv[3]) ? JSON.parse(fs.readFileSync(process.argv[3], 'utf8')) : {};
const toc = [], lof = [], lot = [];
for (const b of CONT) {
  if (b.h1) toc.push({ lvl: 1, text: b.h1 }); else if (b.h2) toc.push({ lvl: 2, text: b.h2 }); else if (b.h3) toc.push({ lvl: 3, text: b.h3 });
  else if (b.fig) lof.push({ key: 'Figura ' + b.num, text: 'Figura ' + b.num + '. ' + b.t }); else if (b.tab) lot.push({ key: 'Tabla ' + b.num, text: 'Tabla ' + b.num + '. ' + b.t });
}
toc.push({ lvl: 1, text: 'Referencias' });
toc.forEach((e, i) => e.key = 'H' + i);
const pg = k => (PAGES[k] !== undefined ? String(PAGES[k]) : '00');
const idxLine = (text, page, lvl = 1, hang = false) => new Paragraph({ style: 'IndexEntry', tabStops: [{ type: TabStopType.RIGHT, position: W, leader: 'dot' }],
  indent: hang ? { left: 567, hanging: 567 } : { left: (lvl - 1) * 360 }, children: [t(text, { bold: lvl === 1 && !hang }), t('\t' + page)] });
const idxTitle = text => new Paragraph({ style: 'IndexTitle', pageBreakBefore: true, children: [t(text)] });
const indexPages = [
  idxTitle('Contenido'), ...toc.map(e => idxLine(e.text, pg(e.key), e.lvl)),
  idxTitle('Lista de tablas'), ...lot.map(e => idxLine(e.text, pg(e.key), 2, true)),
  idxTitle('Lista de figuras'), ...lof.map(e => idxLine(e.text, pg(e.key), 2, true)),
];
// ---------- primera pagina ----------
const masthead = new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: [W], layout: TableLayoutType.FIXED, borders: noBorders,
  rows: [new TableRow({ children: [new TableCell({ width: { size: W, type: WidthType.DXA }, borders: noBorders,
    shading: { type: ShadingType.CLEAR, fill: C.ink, color: 'auto' }, margins: { top: 140, bottom: 140, left: 180, right: 180 },
    children: [
      new Paragraph({ style: 'Plain', tabStops: rightTab(W - 360), children: [t(META.serie, { font: SANS, size: 26, bold: true, color: C.white }), t('\t' + META.tipo, { font: SANS, size: 19, bold: true, color: C.white })] }),
      new Paragraph({ style: 'Plain', tabStops: rightTab(W - 360), spacing: { before: 40 }, children: [t(META.linea, { font: SANS, size: 16, color: C.g4 }), t(META.doi ? '\tDOI: ' + META.doi : '', { font: SANS, size: 16, color: C.g4 })] }),
    ] })] })] });
const sup = x => t(x, { superScript: true });
const first = [
  masthead,
  new Paragraph({ style: 'Plain', border: { top: { style: BorderStyle.SINGLE, size: 12, color: C.g3, space: 1 } }, spacing: { before: 0, after: 0 }, children: [] }),
  new Paragraph({ style: 'ArticleTitle', children: [t(META.titulo)] }),
  new Paragraph({ style: 'Plain', spacing: { before: 0, after: 200 }, children: [t(META.subtitulo, { size: 26, italics: true, color: C.g1 })] }),
  new Paragraph({ style: 'Plain', spacing: { before: 0, after: 120 }, children: [t(META.autora, { size: 26 }), sup('1')] }),
  new Paragraph({ style: 'Affil', children: [sup('1'), t(' ' + META.afiliacion)] }),
  new Paragraph({ style: 'Affil', children: [t(META.contacto)] }),
  new Paragraph({ style: 'Plain', spacing: { before: 160, after: 200 }, children: [t('Estado: ', { font: SANS, size: 16, bold: true, color: C.g1 }), t(META.estado, { font: SANS, size: 16, color: C.g2 })] }),
];
const BOX = { shading: { type: ShadingType.CLEAR, fill: C.g6, color: 'auto' }, indent: { left: 260, right: 260 },
  border: { left: { style: BorderStyle.SINGLE, size: 24, color: C.black, space: 12 }, top: { style: BorderStyle.SINGLE, size: 4, color: C.g6, space: 6 }, bottom: { style: BorderStyle.SINGLE, size: 4, color: C.g6, space: 6 }, right: { style: BorderStyle.SINGLE, size: 4, color: C.g6, space: 12 } } };
const absP = (children, o = {}) => new Paragraph({ style: 'Abstract', ...BOX, children, ...o });
const absHead = (text, o = {}) => new Paragraph({ style: 'AbstractHead', ...BOX, children: [t(text)], ...o });
const absBox = [
  absHead('Resumen', { spacing: { before: 120, after: 60 } }), absP([t(META.resumen)]),
  absP([t('Palabras clave: ', { bold: true }), t(META.palabras)], { spacing: { after: 160 } }),
  absHead('Abstract', { spacing: { before: 0, after: 60 } }), absP([t(META.abstract)]),
  absP([t('Keywords: ', { bold: true }), t(META.keywords)], { spacing: { after: 0 } }),
];
const firstNote = new Paragraph({ style: 'Plain', spacing: { before: 120, after: 120 }, border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: C.g4, space: 6 } },
  children: [t('Citación sugerida: ' + META.cita, { size: 15, color: C.g2 })] });

// ---------- interior ----------
function bookTable(key) {
  const T = TAB[key]; if (!T) throw new Error('tabla ' + key);
  const nc = T.header.length;
  const firstW = nc <= 3 ? Math.round(W * 0.55) : nc <= 5 ? Math.round(W * 0.40) : nc <= 7 ? Math.round(W * 0.32) : Math.round(W * 0.26);
  const widths = [firstW].concat(Array(nc - 1).fill(Math.floor((W - firstW) / (nc - 1))));
  widths[nc - 1] += W - widths.reduce((a, b) => a + b, 0);
  const fsz = nc >= 7 ? 15 : 17;
  const bold0 = v => /^(Total|Subtotal|PIB departamental|Valor agregado bruto)/.test(v);
  const cell = (v, i, o = {}) => new TableCell({ width: { size: widths[i], type: WidthType.DXA },
    borders: { top: o.top || none, bottom: o.bottom || none, left: none, right: none }, margins: { top: 40, bottom: 40, left: 70, right: 70 },
    children: [new Paragraph({ style: 'TableText', alignment: i === 0 ? AlignmentType.LEFT : AlignmentType.RIGHT, children: [t(String(v), { font: SANS, size: fsz, bold: o.head || (i === 0 && bold0(String(v))) })] })] });
  const rows = [new TableRow({ tableHeader: true, children: T.header.map((h, i) => cell(h, i, { head: true, top: rule(12), bottom: rule(4) })) })];
  T.rows.forEach((r, j) => rows.push(new TableRow({ cantSplit: true, children: r.map((v, i) => cell(v, i, j === T.rows.length - 1 ? { bottom: rule(12) } : {})) })));
  return new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: widths, borders: noBorders, rows });
}
function png(p) { const b = fs.readFileSync(p); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20), data: b }; }
const body = [];
let afterHead = true, firstH = true;
for (const b of CONT) {
  if (b.h1) { body.push(new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: firstH, children: [t(b.h1)] })); firstH = false; afterHead = true; }
  else if (b.h2) { body.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [t(b.h2)] })); afterHead = true; }
  else if (b.h3) { body.push(new Paragraph({ heading: HeadingLevel.HEADING_3, children: [t(b.h3)] })); afterHead = true; }
  else if (b.p) { body.push(new Paragraph({ style: afterHead ? 'FirstParagraph' : 'Normal', children: [t(b.p)] })); afterHead = false; }
  else if (b.fig) {
    body.push(new Paragraph({ style: 'CaptionTitle', children: [t(`Figura ${b.num}. `, { bold: true }), t(b.t)] }));
    const s = png(b.fig); let w = Math.min(600, Math.round(600 * Math.min(1, (s.w / 300) / 6.5))), h = Math.round(w * s.h / s.w);
    if (h > 560) { w = Math.round(w * 560 / h); h = 560; }
    body.push(new Paragraph({ style: 'Plain', alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 40, after: 0 },
      children: [new ImageRun({ type: 'png', data: s.data, transformation: { width: w, height: h }, altText: { title: `Figura ${b.num}`, description: b.t, name: `figura${b.num}` } })] }));
    body.push(new Paragraph({ style: 'SourceNote', children: [t('Fuente: ' + b.n.replace(/^Elaboración/, 'elaboración'))] }));
    afterHead = true;
  } else if (b.tab) {
    body.push(new Paragraph({ style: 'CaptionTitle', children: [t(`Tabla ${b.num}. `, { bold: true }), t(b.t)] }));
    body.push(bookTable(b.tab));
    body.push(new Paragraph({ style: 'SourceNote', children: [t('Nota: ' + b.n)] }));
    afterHead = true;
  }
}
body.push(new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, children: [t('Referencias')] }));
for (const r of META.referencias) body.push(new Paragraph({ style: 'Reference', children: [t(r)] }));

const header = new Header({ children: [new Paragraph({ style: 'Plain', tabStops: rightTab(W), border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: C.black, space: 4 } },
  children: [label(META.corto, { size: 13, bold: false, color: C.g1 }), t('\t'), label(META.serie, { size: 13, bold: false, color: C.g1 })] })] });
const footer = new Footer({ children: [new Paragraph({ style: 'Plain', alignment: AlignmentType.RIGHT, children: [new TextRun({ children: [PageNumber.CURRENT], font: SANS, size: 16, bold: true })] })] });
const H = (id, name, lvl, run, extra = {}) => ({ id, name, basedOn: 'Normal', next: 'FirstParagraph', quickFormat: true, run,
  paragraph: { spacing: { before: lvl === 0 ? 400 : 280, after: 120, line: 300 }, indent: { firstLine: 0 }, alignment: AlignmentType.LEFT, keepNext: true, keepLines: true, outlineLevel: lvl, ...extra } });
const doc = new Document({
  creator: META.autora, title: META.titulo.replace('\u2011', '-') + ': ' + META.subtitulo.toLowerCase(), description: 'Informe de coyuntura económica',
  styles: { default: { document: { run: { font: SERIF, size: 22, color: C.ink } } },
    paragraphStyles: [
      { id: 'Normal', name: 'Normal', run: { font: SERIF, size: 22 }, paragraph: { spacing: { line: 336, after: 0 }, indent: { firstLine: 360 }, alignment: AlignmentType.JUSTIFIED } },
      { id: 'FirstParagraph', name: 'Primer parrafo', basedOn: 'Normal', next: 'Normal', quickFormat: true, paragraph: { indent: { firstLine: 0 } } },
      // subtitulos del mismo tamano del texto y en negrilla (regla de la autora)
      H('Heading1', 'Heading 1', 0, { font: SERIF, size: 22, bold: true, color: C.black }),
      H('Heading2', 'Heading 2', 1, { font: SERIF, size: 22, bold: true, color: C.black }),
      H('Heading3', 'Heading 3', 2, { font: SERIF, size: 22, bold: true, italics: true, color: C.black }),
      { id: 'Plain', name: 'Texto sin sangria', quickFormat: true, run: { font: SERIF, size: 22 }, paragraph: { indent: { firstLine: 0 }, alignment: AlignmentType.LEFT, spacing: { after: 0 } } },
      { id: 'ArticleTitle', name: 'Titulo del articulo', quickFormat: true, run: { font: SERIF, size: 40, bold: true, color: C.black }, paragraph: { spacing: { before: 360, after: 120, line: 480, lineRule: 'exact' } } },
      { id: 'Affil', name: 'Afiliacion', quickFormat: true, run: { font: SERIF, size: 17, color: C.g1 }, paragraph: { spacing: { after: 0, line: 260 } } },
      { id: 'AbstractHead', name: 'Resumen titulo', quickFormat: true, next: 'Abstract', run: { font: SANS, size: 22, bold: true, color: C.black }, paragraph: { spacing: { before: 0, after: 60 }, keepNext: true } },
      { id: 'Abstract', name: 'Resumen', quickFormat: true, run: { font: SERIF, size: 19 }, paragraph: { spacing: { after: 80, line: 276 }, alignment: AlignmentType.JUSTIFIED } },
      { id: 'CaptionTitle', name: 'Titulo de tabla o figura', quickFormat: true, run: { font: SANS, size: 18, color: C.black }, paragraph: { spacing: { before: 320, after: 120 }, keepNext: true, keepLines: true } },
      { id: 'TableText', name: 'Texto de tabla', quickFormat: true, run: { font: SANS, size: 17 }, paragraph: { spacing: { after: 0 } } },
      { id: 'SourceNote', name: 'Nota de fuente', quickFormat: true, run: { font: SANS, size: 15, color: C.g2 }, paragraph: { spacing: { before: 80, after: 240 } } },
      { id: 'IndexTitle', name: 'Titulo de indice', quickFormat: true, run: { font: SERIF, size: 22, bold: true, color: C.black }, paragraph: { spacing: { before: 0, after: 240 }, alignment: AlignmentType.LEFT, keepNext: true } },
      { id: 'IndexEntry', name: 'Entrada de indice', quickFormat: true, run: { font: SERIF, size: 20 }, paragraph: { spacing: { after: 40, line: 264 } } },
      { id: 'Reference', name: 'Referencia', quickFormat: true, run: { font: SERIF, size: 20 }, paragraph: { spacing: { after: 120, line: 280 }, indent: { left: 567, hanging: 567 } } },
    ] },
  sections: [{ properties: { titlePage: true, page: { size: { width: 12240, height: 15840 }, margin: { top: 1080, bottom: 1440, left: BODY_MARGIN, right: BODY_MARGIN, header: 720, footer: 720 } } },
    headers: { default: header, first: new Header({ children: [new Paragraph({ style: 'Plain', children: [] })] }) },
    footers: { default: footer, first: footer },
    children: [...first, ...absBox, firstNote, ...indexPages, ...body] }],
});
Packer.toBuffer(doc).then(b => { fs.writeFileSync(process.argv[2] || 'informe_tpl.docx', b); fs.writeFileSync(path.join(__dirname, 'indices_tpl.json'), JSON.stringify({ toc, lof, lot })); console.log('ok', nf, 'figuras', nt, 'tablas'); });
