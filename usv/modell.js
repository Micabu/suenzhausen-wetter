/* Datenmodell: echte Messwerte (S), Verlauf (H) und alle berechneten Werte */
const FEST = { akkuWh: 115, maxW: 600, zellen: 12, uNenn: 230, altMin: 10 };   // akkuWh: 2 x 12 V / 7 Ah = 168 Wh, davon rund 115 Wh an den Geraeten
const S = { modus: 'fern' }, H = { watt: [], volt: [], ende: 0 };
let D = null, SPIEL = null;                                                    // D = letzte echte Daten, SPIEL = nachgespielte Lage
const rausch = (n, s) => { const x = Math.sin(n * 127.1 + s * 311.7) * 43758.5453; return x - Math.floor(x); };
const da = x => typeof x === 'number' && Number.isFinite(x);
const de = (x, n = 0) => da(x) ? x.toLocaleString('de-DE', { minimumFractionDigits: n, maximumFractionDigits: n }) : '–';
const mit = (x, n, einheit, davor = '') => da(x) ? `${davor}${de(x, n)} ${einheit}` : '–';
const dauer = m => !da(m) ? 'unbekannt' : m >= 60 ? `${Math.floor(m / 60)}\u00a0h\u00a0${String(Math.floor(m % 60)).padStart(2, '0')}\u00a0min` : `${Math.max(1, Math.round(m))}\u00a0min`;
const uhr = d => d.toLocaleTimeString('de-DE', { hour: '2-digit', minute: '2-digit' });
const datum = d => d.toLocaleDateString('de-DE', { day: 'numeric', month: 'long' });
const sicher = t => String(t ?? '–').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const watt = () => mit(S.w, 0, 'W', S.wCa ? 'ca. ' : '');
const netzAus = () => (S.code || '').split(' ').includes('OB');   // letzte Meldung, auch wenn die Verbindung danach abriss
const akkuBetrieb = () => S.modus === 'ausfall', laedt = () => S.modus === 'laden';
const alterMin = () => D ? (Date.now() / 1000 - D.t) / 60 : Infinity;

function uebernehme(d) {
  D = d; H.watt = d.watt.punkte; H.volt = d.volt.punkte; H.ende = d.t * 1000;
  H.aus = d.volt.aus.map((a, i, l) => { const bis = d.t - (l.length - 1 - i) * 600; return a || d.ausfaelle.some(f => f.von < bis && (f.bis || d.t) > bis - 600) ? 1 : 0; });
  if (!SPIEL) echteWerte();
}
function echteWerte() {
  const w = D.werte, code = (w.status || '').split(' ');
  Object.assign(S, w, { code: w.status, socUsv: w.soc, wCa: false, batLeer: w.batLeer ?? 20.8 });
  if (!da(S.w) && S.last > 0) { S.w = S.last / 100 * FEST.maxW; S.wCa = true; }          // Steckdose weg: grob aus der USV-Last
  S.modus = !w.status || alterMin() > FEST.altMin ? 'fern' : code.includes('OB') ? 'ausfall' : da(S.soc) && S.soc < 100 ? 'laden' : 'netz';
  if (netzAus()) { S.u = 0; S.soc = akkuStand(w, code); }   // u: die USV meldet im Ausfall noch Restwerte
}
// Im Ausfall zaehlen die gemessenen Wattstunden: die USV schaetzt nur nach der Spannung und liegt unter Last zu tief.
// Meldet sie "fast leer", gilt vorsichtshalber der kleinere Wert.
function akkuStand(w, code) {
  if (!da(w.ausWh)) return w.soc;
  const ausWh = Math.max(0, Math.min(100, 100 - w.ausWh / FEST.akkuWh * 100));
  return da(w.soc) && (code.includes('LB') || w.soc <= 20) ? Math.min(w.soc, ausWh) : ausWh;
}
// Anteil der Zeit mit Netzstrom seit Beginn der Aufzeichnung; mitgeschickt werden hoechstens die letzten 200 Ausfaelle
function verfuegbar() {
  if (!D || !D.beginn) return null;
  const l = D.ausfaelle, start = l.length >= 200 ? l[0].von : D.beginn, dauer = D.t - start;
  return dauer > 0 ? Math.max(0, 100 - l.reduce((s, a) => s + (a.bis || D.t) - a.von, 0) / dauer * 100) : null;
}
function rechne() {
  const positiv = da(S.w) && S.w > 0, wh = da(S.soc) ? FEST.akkuWh * S.soc / 100 : null, rest = positiv && wh !== null ? wh / S.w * 60 : null;
  const roh = da(S.uAus) && da(S.a) ? S.uAus * S.a : null, va = roh !== null && positiv ? Math.max(roh, S.w) : null;
  const mittel = D ? D.watt.mittel : null, tag = da(mittel) ? mittel * 24 / 1000 : null, preis = D ? D.preis : 0, mal = f => da(tag) ? tag * f : null;
  return { wh, rest, bis: da(rest) ? new Date(Date.now() + rest * 6e4) : null, last: positiv ? S.w / FEST.maxW * 100 : null, reserve: positiv ? FEST.maxW - S.w : null,
    va, pf: va ? S.w / va : null, blind: va ? Math.sqrt(Math.max(va * va - S.w * S.w, 0)) : null, abw: S.u ? (S.u - FEST.uNenn) / FEST.uNenn * 100 : null,
    zelle: da(S.batU) ? S.batU / FEST.zellen : null, akkuA: positiv && S.batU ? S.w / S.batU : null, mittel, spitze: D && D.watt.max, grund: D && D.watt.min,
    kTag: mal(preis), kMon: mal(30.4 * preis), kJahr: mal(365 * preis), tag, preis, vMin: D && D.volt.min, vMax: D && D.volt.max,
    verf: verfuegbar() };
}
function lage() {
  const r = rechne(), reicht = da(r.rest) ? `etwa ${dauer(r.rest)}` : 'unbekannt lange';
  if (S.modus === 'fern') {
    if (!D) return ['Noch keine Daten', 'Die Werte werden geladen.'];
    const seit = new Date(D.t * 1000), zuletzt = (D.werte.status || '').includes('OB');
    if (alterMin() <= FEST.altMin) return ['USV antwortet nicht', 'Der Pi läuft und sendet, bekommt aber keine Werte von der USV. Bitte das USB-Kabel und die App „Network UPS Tools“ prüfen.'];
    return ['Keine Verbindung nach Hause', `Letzte Meldung am ${datum(seit)} um ${uhr(seit)} Uhr. ${zuletzt ? `Da lief die USV auf Akku mit ${de(D.werte.soc)} %. Wahrscheinlich ist der Akku inzwischen leer.` : 'Internet, Router oder Pi sind vermutlich gerade aus.'}`];
  }
  if (akkuBetrieb()) return (S.code || '').split(' ').includes('LB') || S.soc <= 20
    ? ['Akku fast leer', `Reicht noch ${reicht}. Danach gehen Pi, Router und Switch aus.`]
    : ['Stromausfall: Der Akku versorgt alles', `Pi, Router und Switch laufen weiter, noch ${reicht}${r.bis ? ` (bis ${uhr(r.bis)} Uhr)` : ''}.`];
  if (laedt()) return ['Strom ist da, der Akku lädt', `Er ist zu ${de(S.soc)} % voll. Bei einem Ausfall reicht er im Moment ${reicht}.`];
  return ['Alles in Ordnung', `Der Strom kommt aus dem Netz, der Akku ist voll. Bei einem Ausfall reicht er ${reicht}.`];
}
/* Nachspielen: veraendert nur die Anzeige, im Zeitraffer */
function spiele(modus) {
  SPIEL = modus; if (!modus) return D && echteWerte();
  Object.assign(S, { modus, code: modus === 'ausfall' ? 'OB' : 'OL', soc: modus === 'ausfall' ? 100 : 38, w: da(S.w) ? S.w : 32, uAus: 230, ausWh: 0 });
}
function spielTakt(dt) {
  if (!SPIEL) return;
  if (SPIEL === 'ausfall') { const wh = S.w * dt * 240 / 3600; S.u = 0; S.soc = Math.max(12, S.soc - wh / FEST.akkuWh * 100); S.ausWh = (100 - S.soc) / 100 * FEST.akkuWh; S.batU = 22.2 + 2.9 * S.soc / 100; }
  else { S.u = 232; S.soc = Math.min(100, S.soc + dt * 1.6); S.batU = 25 + 2.2 * S.soc / 100; S.modus = S.soc < 100 ? 'laden' : 'netz'; }
}
