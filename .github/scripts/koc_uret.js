// skills.html'den koçun veri dosyasını üretir ve öncekiyle farkını yazar.
// Kullanım: node koc_uret.js skills.html koc_cumle.txt cikti.json [onceki.json] [ozet.md]
const fs = require('fs');
const [, , html, cumle, cikti, onceki, ozetYolu] = process.argv;
const s = fs.readFileSync(html, 'utf8');
const json = id => JSON.parse(new RegExp('<script id="' + id + '" type="application/json">([\\s\\S]*?)</script>').exec(s)[1]);
// Sayfadaki "const AD={...}" nesnesi: ayraçlar dengelenene kadar okunur, kod çalıştırılmadan JSON olarak çözülür.
function nesne(ad) {
  const m = new RegExp('(?:const|let|var) ' + ad + ' *= *').exec(s);
  if (!m) throw new Error(ad + ' sayfada yok');
  let d = 0, q = false, j = m.index + m[0].length;
  const bas = j;
  for (; j < s.length; j++) {
    const c = s[j];
    if (q) { if (c === '\\') j++; else if (c === '"') q = false; continue; }
    if (c === '"') q = true; else if (c === '{' || c === '[') d++; else if ((c === '}' || c === ']') && !--d) break;
  }
  return JSON.parse(s.slice(bas, j + 1));
}
const V = json('veri').kahramanlar, AN = nesne('AN');
const kar = {};
for (const l of fs.readFileSync(cumle, 'utf8').trim().split('\n')) { const x = l.split('|'); kar[x[0]] = x.slice(1); }
const karsi = {};
for (const [n, v] of Object.entries(V)) {
  const k = v.karsi || {};
  karsi[n] = [k.ustun || [], k.zayif || []];
}
// Turnuva analizindeki "Rakipte <kahraman>" kuralları: ne daha çok alınmış, ne bırakılmış.
const kural = {};
for (const bolum of AN.bolum) for (const x of bolum.k || []) {
  const m = /^Rakipte (.+)$/.exec(x.t || '');
  if (!m || !V[m[1]]) continue;
  const al = [], birak = [];
  for (const y of x.s || []) {
    const ad = /^(.+?) (AL|BIRAK)\b/.exec(y.t || ''), o = /normalde %(\d+) → bu durumda %(\d+)/.exec(y.v || '');
    if (!ad || !o) continue;
    const satir = [ad[1], +o[1], +o[2]], L = ad[2] === 'AL' ? al : birak;
    if (!L.some(z => z[0] === satir[0])) L.push(satir);
  }
  if (al.length || birak.length) kural[m[1]] = { al, birak };
}
const eksik = Object.keys(V).filter(n => !kar[n]);
if (Object.keys(karsi).length < 125 || !Object.keys(kural).length) throw new Error('Veri eksik okundu: ' + Object.keys(karsi).length + ' kahraman, ' + Object.keys(kural).length + ' kural');
let once = null;
try { once = JSON.parse(fs.readFileSync(onceki, 'utf8')); } catch (e) {}
const govde = { kar, karsi, kural };
const ayni = once && JSON.stringify({ kar: once.kar, karsi: once.karsi, kural: once.kural }) === JSON.stringify(govde);
// İçerik değişmediyse sürüm de değişmez: her çalışmada boş yere yeni taslak oluşmasın.
let eskiTaslak = null;
try { eskiTaslak = JSON.parse(fs.readFileSync(cikti, 'utf8')); } catch (e) {}
const esit = x => x && JSON.stringify({ kar: x.kar, karsi: x.karsi, kural: x.kural }) === JSON.stringify(govde);
const surum = ayni ? once.surum : esit(eskiTaslak) ? eskiTaslak.surum : new Date().toISOString().slice(0, 16);
fs.writeFileSync(cikti, JSON.stringify({ surum, ...govde }));
const oz = ['# Koç verisi değişiklikleri (' + surum + ')', ''];
if (!once) oz.push('İlk sürüm: ' + Object.keys(kar).length + ' kahraman cümlesi, ' + Object.keys(kural).length + ' rakip kuralı.');
else if (ayni) oz.push('Değişiklik yok.');
else for (const [ad, baslik] of [['kural', 'Turnuva kuralı'], ['karsi', 'Counter listesi'], ['kar', 'Cümle']]) {
  for (const n of new Set([...Object.keys(once[ad] || {}), ...Object.keys(govde[ad])])) {
    const a = JSON.stringify((once[ad] || {})[n]), b = JSON.stringify(govde[ad][n]);
    if (a !== b) oz.push('- ' + baslik + ' · ' + n + ': ' + (a || 'yoktu') + ' → ' + (b || 'kaldırıldı'));
  }
}
if (eksik.length) oz.push('', 'Cümlesi yazılmamış kahraman: ' + eksik.join(', '));
if (ozetYolu) fs.writeFileSync(ozetYolu, oz.join('\n') + '\n');
console.log(oz.slice(0, 12).join('\n'));
