/* Stromfluss: der Reaktor in der Mitte */
const ruhig = matchMedia('(prefers-reduced-motion: reduce)').matches;
const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)), css = (c, a = 1) => `rgba(${c.map(Math.round)},${a})`;
const misch = (a, b, k) => a.map((v, i) => v + (b[i] - v) * k);
function leinwand(c) { const d = Math.min(devicePixelRatio || 1, 2), b = c.clientWidth, h = c.clientHeight;
  if (c.width !== Math.round(b * d) || c.height !== Math.round(h * d)) { c.width = Math.round(b * d); c.height = Math.round(h * d); }
  const g = c.getContext('2d'); g.setTransform(d, 0, 0, d, 0, 0); return [g, b, h]; }
const schein = {};
function funke(g, x, y, r, c, a) { const k = c.map(v => Math.round(v / 12) * 12).join(); let s = schein[k];
  if (!s) { s = schein[k] = document.createElement('canvas'); s.width = s.height = 64; const q = s.getContext('2d'), v = q.createRadialGradient(32, 32, 0, 32, 32, 32);
    v.addColorStop(0, 'rgba(255,255,255,1)'); v.addColorStop(.18, css(c, .9)); v.addColorStop(.5, css(c, .22)); v.addColorStop(1, css(c, 0)); q.fillStyle = v; q.fillRect(0, 0, 64, 64); }
  g.globalAlpha = Math.max(0, Math.min(1, a)); g.drawImage(s, x - r, y - r, r * 2, r * 2); g.globalAlpha = 1; }
const label = (id, x, y, titel, wert, unter, k = '') => { const e = document.getElementById(id); if (!e) return; e.style.left = x + 'px'; e.style.top = y + 'px'; e.className = 'lab ' + k;
  const n = `<b>${wert}</b><span>${titel}</span><small>${unter}</small>`; if (e._n !== n) e.innerHTML = e._n = n; };

const Z = { netz: 1, akku: 0, lade: 0, last: 1, farbe: rgb('#38d6ff'), stoss: 9, alt: '' };
const KUGEL = Array.from({ length: 760 }, (_, i) => { const y = 1 - (i + .5) / 380, r = Math.sqrt(1 - y * y), p = i * 2.39996; return [Math.cos(p) * r, y, Math.sin(p) * r]; });
const TEIL = Array.from({ length: 90 }, (_, i) => ({ s: rausch(i, 11), v: .22 + .3 * rausch(i, 12), o: rausch(i, 13) * 2 - 1, g: 2.5 + 5 * rausch(i, 14) }));
const STERNE = Array.from({ length: 170 }, (_, i) => [rausch(i, 21), rausch(i, 22), rausch(i, 23)]);
function bez(p, k) { const m = 1 - k; return [0, 1].map(i => m * m * m * p[0][i] + 3 * m * m * k * p[1][i] + 3 * m * k * k * p[2][i] + k * k * k * p[3][i]); }
function strang(g, p, c, staerke, t, breit, rueck, ende = 1) {
  if (staerke < .02) return;
  for (let f = 0; f < 9; f++) { g.beginPath(); const o = (f - 4) / 4;
    for (let i = 0; i <= 36; i++) { const k = i / 36 * ende, q = bez(p, k), n = bez(p, Math.min(1, k + .01)), dx = n[0] - q[0], dy = n[1] - q[1], l = Math.hypot(dx, dy) || 1;
      const a = Math.sin(k * Math.PI) * breit * o + Math.sin(k * 11 + f * 1.7 - t * 3 * (rueck ? -1 : 1)) * breit * .22 * Math.sin(k * Math.PI);
      g[i ? 'lineTo' : 'moveTo'](q[0] - dy / l * a, q[1] + dx / l * a); }
    g.strokeStyle = css(c, (f === 4 ? .75 : .2) * staerke); g.lineWidth = f === 4 ? 2.2 : 1; g.stroke(); }
  for (const e of TEIL) { let k = (e.s + t * e.v) % 1; if (rueck) k = 1 - k; if (k > ende) continue;
    const q = bez(p, k), n = bez(p, Math.min(1, k + .01)), dx = n[0] - q[0], dy = n[1] - q[1], l = Math.hypot(dx, dy) || 1, a = Math.sin(k * Math.PI) * breit * e.o;
    funke(g, q[0] - dy / l * a, q[1] + dx / l * a, e.g * 1.6, c, staerke * Math.min(1, k * 9, (1 - k) * 9)); }
}
function knoten(g, x, y, r, c, t, an) { g.fillStyle = 'rgba(6,10,20,.88)'; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill();
  g.strokeStyle = css(c, an ? .95 : .4); g.lineWidth = 2; g.stroke(); g.strokeStyle = css(c, an ? .45 : .15); g.lineWidth = 3;
  for (let i = 0; i < 3; i++) { g.beginPath(); g.arc(x, y, r + 8, t * .6 + i * 2.09, t * .6 + i * 2.09 + 1.1); g.stroke(); } if (an) funke(g, x, y, r * 2.1, c, .2); }
function reaktor(c, t, dt) {
  const [g, b, h] = leinwand(c); if (!b) return; const hoch = b < 620, aus = akkuBetrieb(), fern = S.modus === 'fern', leer = S.soc !== null && S.soc <= 20 && aus;
  if (Z.alt !== S.modus) { if (Z.alt) Z.stoss = 0; Z.alt = S.modus; } Z.stoss += dt;
  const zu = (k, z) => Z[k] += (z - Z[k]) * Math.min(1, dt * 3); zu('netz', aus || fern ? 0 : 1); zu('last', fern ? 0 : 1); zu('akku', aus ? 1 : 0); zu('lade', laedt() ? 1 : 0);
  const cN = rgb('#38d6ff'), cA = rgb(leer ? '#ff4d5e' : '#ffa02e'), cL = rgb('#8dff6a'), cG = rgb('#5f7088'); Z.farbe = misch(Z.farbe, fern ? cG : aus ? cA : cN, Math.min(1, dt * 3));
  g.clearRect(0, 0, b, h); STERNE.forEach(([x, y, z]) => { g.fillStyle = css([170, 200, 240], .1 + .35 * z * (.6 + .4 * Math.sin(t + z * 40))); g.fillRect(x * b, y * h, 1 + z, 1 + z); });
  const R = Math.min(b * (hoch ? .2 : .135), h * .2), m = [b / 2, h * (hoch ? .47 : .43)], r = hoch ? 34 : 44;
  const N = hoch ? [b * .19, h * .15] : [b * .12, h * .43], A = hoch ? [b * .81, h * .15] : [b / 2, h * .87];
  const G = hoch ? [.17, .5, .83].map(x => [b * x, h * .84]) : [.17, .43, .69].map(y => [b * .88, h * y]);
  const wegN = hoch ? [N, [N[0], h * .34], [m[0] - R, h * .3], m] : [N, [b * .27, h * .3], [b * .34, h * .56], m];
  const wegA = hoch ? [A, [A[0], h * .34], [m[0] + R, h * .3], m] : [A, [b / 2 + 14, h * .78], [b / 2 - 14, h * .7], m];
  g.globalCompositeOperation = 'lighter';
  strang(g, wegN, cN, Z.netz, t, hoch ? 14 : 24);
  if (aus) { strang(g, wegN, cG, .25, 0, 6, false, .42); const q = bez(wegN, .42); for (let i = 0; i < 7; i++) { const w = rausch(i, Math.floor(t * 9)) * 6.3, l = 26 * rausch(i, Math.floor(t * 9) + 7); funke(g, q[0] + Math.cos(w) * l, q[1] + Math.sin(w) * l, 7, rgb('#ff4d5e'), .8); } funke(g, q[0], q[1], 26, rgb('#ff4d5e'), .5 + .3 * Math.sin(t * 9)); }
  strang(g, wegA, cA, Z.akku, t, hoch ? 14 : 20); strang(g, wegA, cL, Z.lade * .8, t, hoch ? 10 : 14, true);
  G.forEach((q, i) => strang(g, hoch ? [m, [m[0], h * .62], [q[0], h * .62], q] : [m, [b * .64, m[1]], [b * .7, q[1]], q], Z.farbe, .85 * Z.last, t + i * .37, hoch ? 7 : 12));
  /* Kern */
  const puls = 1 + .025 * Math.sin(t * (aus ? 5 : 2)); funke(g, m[0], m[1], R * 2.5, Z.farbe, .5); funke(g, m[0], m[1], R * 1.15 * puls, Z.farbe, .55);
  const ca = Math.cos(t * .35), sa = Math.sin(t * .35);
  KUGEL.forEach(([x, y, z]) => { const w = 1 + .1 * Math.sin(x * 5 + t * 1.6) * Math.cos(y * 6 - t * 1.2) + (aus ? .06 * Math.sin(z * 14 + t * 8) : 0), X = (x * ca + z * sa) * w, Zz = (z * ca - x * sa) * w, Y = y * w * .97 + Zz * .2, p = (Zz + 1.3) / 2.3;
    g.fillStyle = css(misch(Z.farbe, [255, 255, 255], .45 * p), .14 + .72 * p * p); const s = 1 + 1.7 * p; g.fillRect(m[0] + X * R * puls, m[1] + Y * R * puls, s, s); });
  [[1.32, .34, .5], [1.45, .28, -.6], [1.6, .4, .05]].forEach(([q, f, w], i) => { g.save(); g.translate(...m); g.rotate(w + .12 * Math.sin(t * .4 + i)); g.strokeStyle = css(Z.farbe, .28); g.lineWidth = 1; g.beginPath(); g.ellipse(0, 0, R * q, R * q * f, 0, 0, 7); g.stroke();
    const p = t * (1.1 + i * .35) * (i % 2 ? -1 : 1); g.strokeStyle = css(Z.farbe, .95); g.lineWidth = 2.5; g.beginPath(); g.ellipse(0, 0, R * q, R * q * f, 0, p, p + .9); g.stroke(); funke(g, Math.cos(p + .9) * R * q, Math.sin(p + .9) * R * q * f, 11, Z.farbe, 1); g.restore(); });
  if (Z.stoss < 1.6) { g.strokeStyle = css(Z.farbe, 1 - Z.stoss / 1.6); g.lineWidth = 5; g.beginPath(); g.arc(...m, R + Z.stoss * b * .5, 0, 7); g.stroke(); }
  g.globalCompositeOperation = 'source-over';
  knoten(g, ...N, r, fern ? cG : aus ? rgb('#ff4d5e') : cN, t, !aus && !fern); knoten(g, ...A, r, aus ? cA : laedt() ? cL : cG, t, aus || laedt());
  g.lineWidth = 5; g.lineCap = 'round'; g.strokeStyle = css(fern ? cG : aus ? cA : cL, .95); g.beginPath(); g.arc(...A, r - 6, -Math.PI / 2, -Math.PI / 2 + (S.soc || 0) / 100 * 6.283); g.stroke(); g.lineCap = 'butt';
  G.forEach(q => knoten(g, ...q, hoch ? 27 : 32, Z.farbe, t, !fern));
  label('l-netz', N[0], N[1], 'Stromnetz', fern ? '?' : aus ? '0 V' : de(S.u) + ' V', fern ? 'unbekannt' : aus ? 'ausgefallen' : de(S.f, 2) + ' Hz', hoch ? 'rund oben' : 'rund');
  label('l-akku', A[0], A[1], 'Akku', fern ? '?' : de(S.soc) + ' %', fern ? 'unbekannt' : aus ? 'versorgt alles' : laedt() ? 'lädt' : 'voll, bereit', hoch ? 'rund oben' : 'rund seit');
  label('l-kern', m[0], m[1], '', fern ? '?' : watt(), fern ? 'keine Verbindung' : aus ? 'aus dem Akku' : 'aus dem Netz', 'kern');
  ['Pi', 'Router', 'Switch'].forEach((n, i) => label('l-g' + i, ...G[i], ['Raspberry Pi', 'FRITZ!Box', 'Netzwerk'][i], n, fern ? 'unbekannt' : 'läuft', 'rund'));
}
