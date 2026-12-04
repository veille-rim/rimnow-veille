// Générateur du rapport hebdomadaire arabe : lit donnees_semaine.json, émet le .docx
// Usage : node generer_rapport.js <donnees.json> <sortie.docx>
// VERSION FIGÉE 2.2 (04/12/2026, relecture du rapport n°1 : résumé exécutif comparatif, terminologie, feuille de route) : ne pas modifier pendant la production d'un rapport.
// Toute évolution = nouvelle version datée, décidée hors production, et mentionnée en annexe.
const GENERATEUR_VERSION = '2.2';
const fs = require('fs');
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, AlignmentType,
  BorderStyle, ShadingType, Header, Footer, PageNumber, HeadingLevel, LevelFormat, PageBreak,
  VerticalAlign, TableLayoutType,
} = require('docx');

const FONT = 'Louguiya', BODY = 32, TITLE = 58, H1 = 44, H2 = 38, SMALL = 26, TBL = 22;
const NAVY = '1F3A5F', GREY = 'F2F4F7', LINE = 'A9B4C2', WARN = 'FFF4D6', SOFT = 'EEF3F8';
const W = 9638;
const border = { style: BorderStyle.SINGLE, size: 4, color: LINE };
const borders = { top: border, bottom: border, left: border, right: border };

// Toute chaîne passe par clean() : aucun tiret long, point médian ni barre verticale ne peut
// apparaître dans le document, quelles que soient les données reçues.
const clean = t => String(t).replace(/[—–]/g, '-').replace(/[·•]/g, '،').replace(/[|¦]/g, '/');
// Convention arabe (décision du 04/12/2026) : le « + » / « − » se place à droite du nombre et le « % » à gauche,
// les parenthèses suivent le sens arabe (« +338 (+0,4%) » s'affiche « (%0,4+) 338+ »), le corps du nombre
// (« 91.302 », « 0,47 », « 2027-01-08 ») garde son ordre. Pour un rendu identique dans Word, LibreOffice et le PDF,
// on écrit directement l'ordre visuel dans un passage gauche-droite.
const NUMERIC = /^[\s+\-−±()\d.,:%/]+$/;
const LRE = '\u202A', PDF = '\u202C';   // marqueurs Unicode invisibles « début / fin de passage gauche-droite »
const ATOME = /([+\-−±]?)(\d(?:(?:[\d.,:\/\-]|[ \u00A0](?=\d{3}(?!\d)))*\d)?)(\s?%)?/g;
const visuel = m => m.replace(ATOME, (_, sg, c, pc) => (pc ? '%' : '') + c + sg);
const miroir = { '(': ')', ')': '(' };
function valeur(s) {   // valeur chiffrée seule : atomes dans l'ordre arabe, chacun mis en forme
  const at = s.trim().match(/[+\-−±]?\d(?:(?:[\d.,:\/\-]|[ \u00A0](?=\d{3}(?!\d)))*\d)?(?:\s?%)?|[()]|\s+/g) || [s];
  return at.reverse().map(x => miroir[x] || (/\d/.test(x) ? visuel(x) : x.replace(/\s+/g, '\u00A0'))).join('');
}
function run(t, o = {}) {
  let s = clean(t);
  const num = NUMERIC.test(s) && /\d/.test(s);
  if (o.raw) {
    // texte laissé tel quel (numérotation « 1. »)
  } else if (num) {
    s = LRE + valeur(s) + PDF;
  } else {
    // dans une phrase arabe, chaque nombre signé, pourcentage ou date est écrit dans son ordre visuel
    s = s.replace(/[+\-−±]?\d(?:(?:[\d.,:\/\-]|[ \u00A0](?=\d{3}(?!\d)))*\d)?(?:\s?%)?/g, m => LRE + visuel(m) + PDF);
  }
  return new TextRun({ text: s, font: FONT, size: o.size || BODY, bold: !!o.bold, color: o.color, rightToLeft: !num });
}
function P(children, o = {}) {
  const ch = Array.isArray(children) ? children : [run(children, o)];
  return new Paragraph({ bidirectional: true, alignment: o.align || AlignmentType.START,
    spacing: { before: o.before ?? 0, after: o.after ?? 110, line: o.line || 372 }, keepNext: !!o.keepNext, children: ch });
}
const H = (t, l) => new Paragraph({ heading: l === 1 ? HeadingLevel.HEADING_1 : HeadingLevel.HEADING_2, bidirectional: true,
  alignment: AlignmentType.START, children: [run(t, { size: l === 1 ? H1 : H2, bold: true, color: NAVY })] });
let pn = 0; const N = t => { pn++; return P([run(pn + '. ', { bold: true, color: NAVY, raw: true }), run(t)]); };
const SRC = t => P(t, { size: SMALL, color: '555555', after: 240, line: 320 });
const gap = () => P('', { after: 120, line: 240 });
const pageBreak = () => new Paragraph({ children: [new PageBreak()] });
function cell(t, w, o = {}) {
  return new TableCell({ width: { size: w, type: WidthType.DXA }, borders, verticalAlign: VerticalAlign.CENTER,
    shading: o.fill ? { fill: o.fill, type: ShadingType.CLEAR, color: 'auto' } : undefined,
    margins: { top: 60, bottom: 60, left: 100, right: 100 }, columnSpan: o.span,
    children: [new Paragraph({ bidirectional: true, alignment: o.center ? AlignmentType.CENTER : AlignmentType.START,
      spacing: { before: 0, after: 0, line: 300 }, children: [run(t, { size: o.size || TBL, bold: !!o.bold, color: o.color })] })] });
}
function table(widths, head, rows, o = {}) {
  const mk = (r, ih, ri) => new TableRow({ tableHeader: ih, cantSplit: true, children: r.map((t, i) => cell(t, widths[i], {
    bold: ih || (o.boldFirst && i === 0),
    fill: ih ? NAVY : (o.fillFirst && i === 0 ? GREY : (o.shadeRows && o.shadeRows.includes(ri) ? SOFT : undefined)),
    color: ih ? 'FFFFFF' : undefined, center: ih || (o.centerFrom !== undefined && i >= o.centerFrom), size: ih ? (o.headSize || o.size) : o.size })) });
  return new Table({ width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA }, columnWidths: widths,
    visuallyRightToLeft: true, layout: TableLayoutType.FIXED,
    rows: [...(head ? [mk(head, true, -1)] : []), ...rows.map((r, ri) => mk(r, false, ri))] });
}
function box(lines, fill) {
  return new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: [W], visuallyRightToLeft: true,
    rows: [new TableRow({ children: [new TableCell({ width: { size: W, type: WidthType.DXA }, borders,
      shading: { fill, type: ShadingType.CLEAR, color: 'auto' }, margins: { top: 120, bottom: 120, left: 160, right: 160 },
      children: lines.map((l, i) => new Paragraph({ bidirectional: true, spacing: { after: 60, line: 360 },
        children: [run(l, { size: 28, bold: i === 0 })] })) })] })] });
}

const D = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const c = [];
// Valeur absente = « ناقصة » (non collecté) ; jamais 0 par défaut.
const v = x => (x === null || x === undefined || x === '') ? 'ناقصة' : String(x);
const NA = 'غ.م';
const depts = (D.depts || []).slice().sort((a, b) => a.n - b.n);   // ordre protocolaire, toujours

// ---------------------------------------------------------------- Couverture
c.push(P('التقرير الأسبوعي لرصد الحضور الرقمي المؤسسي', { size: TITLE, bold: true, color: NAVY, align: AlignmentType.CENTER, after: 70, line: 700 }));
c.push(P('العدد ' + v(D.numero), { size: H1, bold: true, align: AlignmentType.CENTER, after: 20, line: 520 }));
c.push(P('الفترة من ' + v(D.du) + ' إلى ' + v(D.au), { size: H2, align: AlignmentType.CENTER, after: 160, line: 420 }));
c.push(P('إعداد: محمد المشري الرباني، المستشار الفني المكلف بالاتصال بديوان معالي وزير التحول الرقمي وعصرنة الإدارة', { size: SMALL, align: AlignmentType.CENTER, after: 200, line: 360 }));
c.push(box(['مسوّدة للمراجعة', 'هذه مسوّدة للمراجعة والمصادقة قبل الإرسال. تُدقَّق أرقامها وصياغتها قبل اعتمادها.'], WARN));
c.push(gap());
c.push(table([3000, 6638], null, [
  ['الفترة المرجعية', 'من ' + v(D.du) + ' إلى ' + v(D.au)],
  ['تاريخ حصر البيانات', v(D.حصر || D.au)],
  ['تاريخ الإرسال', 'يوم الجمعة، عبر البريد الإلكتروني وواتساب، ويوم الاثنين عبر السلم الإداري'],
  ['الجهة المرسل إليها', 'وزير التحول الرقمي وعصرنة الإدارة'],
], { boldFirst: true, fillFirst: true }));

// ---------------------------------------------------------------- Synthèse
c.push(pageBreak());
c.push(H('أولا: الملخص التنفيذي', 1));
// Faits chiffrés du résumé exécutif, rédigés ici à partir des calculs (aucun tableau : le résumé reste narratif).
const MANQUE = x => x === 'ناقصة' || x === 'غ.م' || x === undefined || x === null || x === '';
const ecart = e => e.dabs + (MANQUE(e.dpct) ? '' : '، بنسبة ' + e.dpct);
const prec = D.numero === '1' ? 'في حالة الانطلاق (العدد صفر)' : 'في الأسبوع السابق';
(D.evolution || []).forEach(e => {
  if (e.cle === 'final') {
    if (MANQUE(e.S)) c.push(N('لا يتوفر بعدُ قياس نهائي للتفاعلات، إذ يُقاس بعد ستة أيام على الأقل من النشر.'));
    else if (MANQUE(e.S1)) c.push(N('بلغ ' + e.libelle + ' ' + e.S + '، ولا يتوفر للأسبوع الذي قبله قياس يُقارن به.'));
    else c.push(N('بلغ ' + e.libelle + ' ' + e.S + '، مقابل ' + e.S1 + ' للأسبوع الذي قبله، أي بتغيّر قدره ' + ecart(e) + '.'));
  } else if (MANQUE(e.S)) {
    c.push(N('لم يكتمل قياس ' + e.libelle.replace(/^عدد /, 'عدد ') + ' هذا الأسبوع.'));
  } else if (MANQUE(e.S1)) {
    c.push(N('بلغ ' + e.libelle + ' ' + e.S + '، ولا يتوفر ' + prec + ' قياس يُقارن به.'));
  } else {
    c.push(N('بلغ ' + e.libelle + ' ' + e.S + '، مقابل ' + e.S1 + ' ' + prec + '، أي بتغيّر قدره ' + ecart(e) + '.'));
  }
});
(D.structure || []).forEach(e => {
  c.push(N(MANQUE(e.valeur) ? 'لم يُقَس هذا الأسبوع ' + e.libelle + '.' : 'بلغ ' + e.libelle + ' ' + e.valeur + '.'));
});
(D.synthese || []).forEach(s => c.push(N(s)));

// ---------------------------------------------------------------- Tableau comparatif
c.push(H('ثانيا: الجدول المقارن للقطاعات', 1));
const crows = depts.map(d => [String(d.n), d.nom, v(d.abonnes), v(d.abDeltaPct), v(d.nbPosts), v(d.sitePosts),
  v(d.interactions), v(d.taux), v(d.tauxPrecConsolide), v(d.couvertures)]);
c.push(table([520, 1938, 1000, 900, 750, 750, 900, 900, 1000, 980],
  ['م', 'القطاع', 'المتابعون على فيسبوك', 'التغير الأسبوعي للمتابعين', 'منشورات فيسبوك', 'منشورات الموقع',
    'إجمالي التفاعلات (مؤقت)', 'وسيط نسبة التفاعل (مؤقت)', 'وسيط نسبة التفاعل للأسبوع السابق (نهائي)', 'التغطيات على المواقع الإخبارية الموريتانية الخاصة'],
  crows, { centerFrom: 2, size: 18, headSize: 16 }));
c.push(SRC('المصدر: الصفحات الرسمية على فيسبوك، والمواقع الإلكترونية للقطاعات، والمواقع الإخبارية الموريتانية الخاصة. '
  + 'القيم «المؤقتة» مقيسة لحظة إغلاق الأسبوع (الجمعة 00:00)؛ والقيم «النهائية» مقيسة بعد ستة أيام على الأقل من النشر، وهي المعتمدة في المقارنة بين الأسابيع. '
  + 'في غياب أهداف اتصالية معلنة، يقارن هذا الجدول دون أن يرتّب.'));

// ---------------------------------------------------------------- Fiches
c.push(H('ثالثا: بطاقات القطاعات', 1));
depts.forEach((d, idx) => {
  if (idx > 0 && idx % 2 === 0) c.push(pageBreak());
  c.push(H('بطاقة ' + d.nom, 2));
  const rows = [
    ['أ. الجمهور', 'عدد المتابعين', v(d.abonnes), v(d.abDeltaAbs) + ' (' + v(d.abDeltaPct) + ')', v(d.abCumulPct)],
    ['ب. الإنتاج', 'عدد منشورات الأسبوع على فيسبوك', v(d.nbPosts), NA, NA],
    ['', 'عدد المنشورات الجديدة على الموقع', v(d.sitePosts), NA, NA],
    ['', 'منها منشورات باللغتين', v(d.siteBilingues), NA, NA],
    ['', 'عدد الأيام دون نشر (كل القنوات)', v(d.joursSans), NA, NA],
    ['ج. التفاعل (الأسبوع الحالي، مؤقت)', 'إجمالي ردود الفعل', v(d.reactions), NA, NA],
    ['', 'إجمالي التعليقات', v(d.comments), NA, NA],
    ['', 'إجمالي المشاركات', v(d.shares), NA, NA],
    ['', 'إجمالي التفاعلات', v(d.interactions), NA, NA],
    ['', 'وسيط نسبة التفاعل', v(d.taux), NA, NA],
    ['ج. مكرر: التفاعل (الأسبوع السابق، نهائي)', 'إجمالي التفاعلات', v(d.interactionsPrecConsolide), NA, NA],
    ['', 'وسيط نسبة التفاعل', v(d.tauxPrecConsolide), v(d.tauxConsolideDelta || NA), NA],
    ['د. التجاوب', 'أسئلة المواطنين في التعليقات والرد عليها', v(d.reactivite), NA, NA],
    ['ه. المواقع الإخبارية الموريتانية الخاصة', 'التغطيات على المواقع الإخبارية الموريتانية الخاصة', v(d.couvertures), NA, NA],
    ['و. الموقع الإلكتروني', 'نسبة إتاحة الموقع (كل الساعات / أوقات الذروة)', v(d.dispoGlobale) + ' / ' + v(d.dispoPointe), NA, NA],
  ];
  c.push(table([1900, 3138, 1500, 1700, 1400], ['المحور', 'المؤشر', 'القيمة', 'التغيّر الأسبوعي', 'التغير التراكمي منذ 27/11'],
    rows, { boldFirst: true, fillFirst: true, centerFrom: 2, size: 22, shadeRows: [11, 12] }));
  if (d.constat) c.push(P([run('في المجمل، ', { bold: true, color: NAVY }), run(d.constat)]));
});

// ---------------------------------------------------------------- Annexe 1 : disponibilité des sites
c.push(pageBreak());
c.push(H('الملحق الأول: إتاحة المواقع الإلكترونية للقطاعات', 1));
const DS = D.disponibilite || {};
c.push(P('تُقاس إتاحة كل موقع مرة كل ساعة طوال الأسبوع، ويُفرد قياس الساعة العاشرة صباحا والساعة الثامنة مساء بوصفهما وقتي ذروة. '
  + 'الموقع «متاح» إذا عرض صفحته الرئيسية في أقل من 25 ثانية؛ وتُعدّ صفحة الصيانة عدم إتاحة. '
  + 'وهذه ملاحظات عمومية يمكن لأي زائر التحقق منها، ولا تتضمن أي اختبار أمني.', { size: SMALL, after: 120, line: 340 }));
if (DS.resume) c.push(P(DS.resume, { size: SMALL, after: 120, line: 340 }));
const drows = (DS.lignes || []).slice().sort((a, b) => a.n - b.n).map(l => [String(l.n), v(l.nom), v(l.site), v(l.releves),
  v(l.globale), v(l.pointe), v(l.temps), v(l.certificat), v(l.anomalies)]);
if (drows.length) {
  c.push(table([520, 1700, 1450, 800, 800, 900, 800, 1300, 1368],
    ['م', 'القطاع', 'الموقع', 'عدد القياسات', 'الإتاحة الإجمالية', 'الإتاحة في أوقات الذروة', 'متوسط زمن الاستجابة', 'شهادة الأمان', 'ملاحظات'],
    drows, { centerFrom: 3, size: 17, headSize: 16 }));
} else {
  c.push(P('بيانات الإتاحة: ناقصة.', { size: SMALL }));
}
c.push(SRC('المصدر: قياسات ساعية لصفحات المواقع الرئيسية. «لا موقع»: القطاع لا يملك موقعا. «غير مقيس»: لم يُجرَ أي قياس في الفترة.'));

// ---------------------------------------------------------------- Annexe 2 : méthodologie et limites
c.push(pageBreak());
c.push(H('الملحق الثاني: المنهجية والحدود', 1));
const METHODE_FIXE = [
  'الأسبوع المرجعي من الجمعة 00:00 إلى الخميس 23:59 بتوقيت نواكشوط.',
  'المتابعون: العدد الدقيق المقيس لحظة إغلاق الأسبوع؛ وتُحسب التغيرات بالأرقام فقط دون أي وصف تقييمي.',
  'التفاعل: مجموع ردود الفعل والتعليقات والمشاركات. نسبة التفاعل لكل منشور = تفاعلاته مقسومة على عدد متابعي الصفحة عند الإغلاق؛ ويُعرض وسيط هذه النسب. القيمة «المؤقتة» مقيسة عند إغلاق الأسبوع، و«النهائية» بعد ستة أيام على الأقل من النشر، وهي المعتمدة في المقارنة بين الأسابيع.',
  'الإنتاج: يُعدّ المنشور الصادر باللغتين منشورا واحدا، ويُذكر ازدواج اللغة مؤشرا نوعيا. وتُحسب أيام عدم النشر على كل القنوات مجتمعة (فيسبوك والموقع).',
  'لا يُستخدم في هذا التقرير أي مقياس من قبيل «القيمة الإعلانية المعادلة»، انسجاما مع مبادئ برشلونة 4.0 الصادرة عن الرابطة الدولية لقياس الاتصال وتقييمه (AMEC).',
  'جُمعت البيانات من مصادر متاحة للعموم، ولا يُحفظ أي اسم أو تعليق لمواطن.',
  'التغطيات: الأخبار المنشورة على المواقع الإخبارية الموريتانية الخاصة عن نشاط القطاع خلال الأسبوع؛ ويُعدّ الخبر الواحد تغطية واحدة لكل موقع.',
  '«ناقصة»: معطى لم يُجمع هذا الأسبوع. «غ.م»: غير متاح أو قناة غير موجودة. «لا منشورات»: لم تُرصد أي منشورات، فلا تُحسب نسبة تفاعل.',
];
METHODE_FIXE.forEach(l => c.push(P(l, { after: 100, size: SMALL, line: 340 })));
if (D.couverture && D.couverture.length) {
  c.push(H('تغطية عمليات الرصد هذا الأسبوع', 2));
  D.couverture.forEach(l => c.push(P(l, { after: 80, size: SMALL, line: 340 })));
}
if (D.limites && D.limites.length) {
  c.push(H('حدود هذا العدد', 2));
  D.limites.forEach(l => c.push(P(l, { after: 80, size: SMALL, line: 340 })));
}
// ---------------------------------------------------------------- Feuille de route (fin de chaque rapport)
const NUM = parseInt(D.numero, 10);
const tqr = k => k === 1 ? 'التقرير القادم' : k === 2 ? 'بعد تقريرين' : (k <= 10 ? 'بعد ' + k + ' تقارير' : 'بعد ' + k + ' تقريرا');
const etat = de => isNaN(NUM) ? '-' : (NUM >= de ? 'سارية' : tqr(de - NUM));
c.push(pageBreak());
c.push(H('خارطة طريق توسيع الرصد (استرشادية)', 1));
c.push(P('يتوسع الرصد تدريجيا وفق الخارطة الاسترشادية المعلنة في العدد صفر (27 نوفمبر 2026). ويبيّن العمود الأخير موقع هذا العدد منها.', { after: 120 }));
c.push(table([1500, 5838, 2300], ['ابتداء من', 'القنوات المضافة إلى الرصد الأسبوعي', 'الوضع عند هذا العدد'], [
  ['التقرير 11', 'قنوات يوتيوب المؤسسية، والملفات المؤسسية القطاعية على موسوعة ويكيبيديا الحرة', etat(11)],
  ['التقرير 21', 'الحضور المؤسسي على تيك توك ولينكدين', etat(21)],
  ['التقرير 31', 'الحضور المؤسسي على موسوعة غروكيبيديا', etat(31)],
  ['التقرير 41', 'الحضور المؤسسي على الموسوعة الصينية بايدو بايكي (Baidu Baike)، نظرا للأهمية المتزايدة لجمهورية الصين الشعبية في العلاقات الدولية والاقتصادية والاستثمارية', etat(41)],
  ['التقرير 42', 'استقرار التقرير على صيغته النهائية', etat(42)],
], { centerFrom: 2, size: 20, headSize: 20, boldFirst: true }));

const doc = new Document({ creator: 'محمد المشري الرباني', title: 'التقرير الأسبوعي لرصد الحضور الرقمي المؤسسي',
  description: 'générateur ' + GENERATEUR_VERSION + ' ; calculs ' + (D.version_calculs || '-'),
  styles: { default: { document: { run: { font: FONT, size: BODY, rightToLeft: true } },
    heading1: { run: { font: FONT, size: H1, bold: true, color: NAVY }, paragraph: { spacing: { before: 280, after: 160, line: 520 }, keepNext: true } },
    heading2: { run: { font: FONT, size: H2, bold: true, color: NAVY }, paragraph: { spacing: { before: 220, after: 120, line: 460 }, keepNext: true } } } },
  numbering: { config: [{ reference: 'bul', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.START, style: { paragraph: { indent: { left: 500, hanging: 300 } } } }] }] },
  sections: [{ properties: { page: { margin: { top: 1300, bottom: 1200, left: 1134, right: 1134 } } },
    headers: { default: new Header({ children: [new Paragraph({ bidirectional: true, alignment: AlignmentType.START,
      border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: NAVY, space: 4 } },
      children: [run('التقرير الأسبوعي لرصد الحضور الرقمي المؤسسي، العدد ' + v(D.numero) + '، الفترة من ' + v(D.du) + ' إلى ' + v(D.au), { size: SMALL, color: NAVY })] })] }) },
    footers: { default: new Footer({ children: [new Paragraph({ bidirectional: true, alignment: AlignmentType.CENTER,
      children: [run('صفحة ', { size: SMALL, color: '555555' }), new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: SMALL, color: '555555' })] })] }) },
    children: c }] });
Packer.toBuffer(doc).then(b => { fs.writeFileSync(process.argv[3], b); console.log('OK', b.length); });
