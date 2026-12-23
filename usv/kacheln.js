/* Anzeigen: jede Messgroesse hat ihr eigenes grafisches Element */
const P = (x, y, r, g) => [x + r * Math.cos((g - 90) * Math.PI / 180), y + r * Math.sin((g - 90) * Math.PI / 180)];
const bogen = (x, y, r, a, b) => { const p = P(x, y, r, a), q = P(x, y, r, b); return `M${p}A${r} ${r} 0 ${b - a > 180 ? 1 : 0} 1 ${q}`; };
const svg = (b, h, inn, t) => `<svg viewBox="0 0 ${b} ${h}" role="img" aria-label="${t}">${inn}</svg>`;
const txt = (x, y, t, k = '', a = 'middle') => `<text x="${x}" y="${y}" class="${k}" text-anchor="${a}">${t}</text>`;
const zeile = (...p) => `<dl>${p.map(([a, b]) => `<div><dt>${a}</dt><dd>${b}</dd></div>`).join('')}</dl>`;
const farbeAkku = () => S.modus === 'fern' ? 'var(--linie)' : S.soc !== null && S.soc <= 20 ? 'var(--alarm)' : akkuBetrieb() ? 'var(--akku)' : 'var(--gut)';

const KACHELN = {
  akku: ['Akku', r => svg(240, 170, `<defs><clipPath id="tank"><rect x="62" y="22" width="116" height="136" rx="16"/></clipPath></defs>
    <rect x="98" y="8" width="44" height="12" rx="4" class="f-linie"/><rect x="62" y="22" width="116" height="136" rx="16" class="f-tief"/>
    <g clip-path="url(#tank)"><path id="w1" style="fill:${farbeAkku()};opacity:.45"/><path id="w2" style="fill:${farbeAkku()}"/></g>
    <rect x="62" y="22" width="116" height="136" rx="16" class="s-linie"/>
    ${[25, 50, 75].map(p => `<path d="M186 ${158 - 1.36 * p}h8" class="s-linie"/>` + txt(200, 162 - 1.36 * p, p, 'k', 'start')).join('')}
    <text x="120" y="102" text-anchor="middle" class="gross tankz">${mit(S.soc, 0, '%')}</text>`, 'Akku-Füllstand')
    + zeile(['Energie im Akku', mit(r.wh, 0, 'Wh', 'ca. ')], akkuBetrieb() && da(S.socUsv) && !SPIEL ? ['Schätzung der USV', de(S.socUsv) + ' %'] : ['Zustand', S.modus === 'fern' ? 'unbekannt' : akkuBetrieb() ? 'entlädt' : laedt() ? 'lädt' : 'voll'])],
  rest: ['Restlaufzeit', r => { const h = Math.min((r.rest || 0) / 60, 6), g = h / 6 * 360;
    return svg(240, 170, `<circle cx="120" cy="85" r="66" class="s-tief" stroke-width="14"/>
    <path d="${bogen(120, 85, 66, 0, Math.min(g, 359.9))}" style="stroke:${farbeAkku()}" stroke-width="14" fill="none" stroke-linecap="round"/>
    ${[0, 1, 2, 3, 4, 5].map(i => { const p = P(120, 85, 50, i * 60); return txt(p[0], p[1] + 4, i || 6, 'k'); }).join('')}
    ${txt(120, 86, da(r.rest) ? `${Math.floor(r.rest / 60)}:${String(Math.floor(r.rest % 60)).padStart(2, '0')}` : '–', 'mittel')}${txt(120, 103, 'Stunden', 'k')}`, 'Restlaufzeit')
    + zeile(['Reicht bis', r.bis ? `${uhr(r.bis)} Uhr` : '–'], ['Akkustrom dabei', mit(r.akkuA, 1, 'A', 'ca. ')]); }],
  last: ['Verbrauch', r => { let s = ''; for (let i = 0; i < 30; i++) { const a = -120 + i * 8, an = i / 30 * 600 < S.w;
      s += `<path d="${bogen(120, 96, 74, a, a + 6)}" stroke-width="16" fill="none" style="stroke:${an ? i > 24 ? 'var(--alarm)' : i > 17 ? 'var(--akku)' : 'var(--last)' : 'var(--tief)'}"/>`; }
    const n = P(120, 96, 58, -120 + Math.min(S.w || 0, 600) / 600 * 240);
    return svg(240, 170, s + `<path d="M120 96L${n}" class="s-ink" stroke-width="3" stroke-linecap="round"/><circle cx="120" cy="96" r="5" class="f-ink"/>
    ${txt(120, 137, watt(), 'gross')}${txt(46, 160, '0', 'k')}${txt(194, 160, '600 W', 'k')}`, 'Verbrauch')
    + zeile(['Auslastung', mit(r.last, 1, '%')], ['Noch frei', mit(r.reserve, 0, 'W')]); }],
  volt: ['Netzspannung', r => { const x = v => 14 + (Math.max(200, Math.min(260, v)) - 200) / 60 * 212;
    return svg(240, 170, `${txt(120, 52, S.u ? de(S.u, 1) + ' V' : akkuBetrieb() ? 'kein Strom' : '–', 'gross')}
    <rect x="14" y="84" width="212" height="16" rx="8" class="f-tief"/><rect x="${x(207)}" y="84" width="${x(253) - x(207)}" height="16" style="fill:var(--gut);opacity:.35"/>
    ${da(r.vMin) ? `<rect x="${x(r.vMin)}" y="84" width="${Math.max(3, x(r.vMax) - x(r.vMin))}" height="16" style="fill:var(--gut)"/>` : ''}
    ${S.u ? `<path d="M${x(S.u)} 80l-8 -12h16z" class="f-ink"/>` : ''}
    ${[207, 230, 253].map(v => `<path d="M${x(v)} 104v7" class="s-linie"/>` + txt(x(v), 126, v, 'k')).join('')}
    ${txt(120, 152, 'erlaubt sind 207 bis 253 V', 'k')}`, 'Netzspannung')
    + zeile(['Abweichung', da(r.abw) ? (r.abw > 0 ? '+' : '') + de(r.abw, 1) + ' %' : akkuBetrieb() ? 'Netz aus' : '–'], ['24 Stunden', `${de(r.vMin)} bis ${de(r.vMax)} V`]); }],
  freq: ['Frequenz', () => svg(240, 170, `<rect x="10" y="20" width="220" height="92" rx="10" class="f-tief"/><g id="zungen">${Array.from({ length: 13 }, (_, i) => {
      const f = 49.4 + i * .1, n = da(S.f) ? Math.exp(-(((f - S.f) / .09) ** 2)) : 0, h = 6 + 62 * n;
      return `<rect x="${22 + i * 15.6}" y="${66 - h / 2}" width="9" height="${h}" rx="3" style="fill:${n > .3 ? 'var(--netz)' : 'var(--linie)'}"/>`; }).join('')}</g>
    ${[49.5, 50, 50.5].map(v => txt(26.5 + (v - 49.4) / .1 * 15.6, 130, de(v, 1), 'k')).join('')}${txt(120, 163, mit(S.f, 2, 'Hz'), 'mittel')}`, 'Frequenz')
    + zeile(['Sollwert', '50,00 Hz'], ['Quelle', S.modus === 'fern' ? 'unbekannt' : akkuBetrieb() ? 'USV' : 'Stromnetz'])],
  aus: ['Ausgang zu den Geräten', () => svg(240, 170, `<rect x="10" y="14" width="220" height="112" rx="10" class="f-tief"/>
    <path d="M10 70h220M65 14v112M120 14v112M175 14v112" class="s-linie" opacity=".5"/><path id="scope" fill="none" stroke-width="3" style="stroke:${akkuBetrieb() ? 'var(--akku)' : 'var(--last)'}"/>
    ${txt(120, 160, mit(S.uAus, 1, 'V'), 'mittel')}`, 'Ausgangsspannung')
    + zeile(['Stromstärke', mit(da(S.a) ? S.a * 1000 : null, 0, 'mA')], ['Quelle', S.modus === 'fern' ? 'unbekannt' : akkuBetrieb() ? 'Akku' : 'Netz'])],
  zellen: ['Akkuspannung', r => { const p = da(r.zelle) ? Math.max(.05, Math.min(1, (r.zelle - 1.7) / .6)) : 0;
    return svg(240, 170, Array.from({ length: 12 }, (_, i) => { const x = 16 + (i % 6) * 35.6, y = 12 + Math.floor(i / 6) * 58;
      return `<rect x="${x}" y="${y}" width="29" height="50" rx="5" class="f-tief"/><rect x="${x}" y="${y + 50 - 50 * p}" width="29" height="${50 * p}" rx="5" style="fill:${farbeAkku()}"/>`; }).join('')
      + txt(120, 160, mit(S.batU, 1, 'V'), 'mittel'), 'Akkuspannung')
      + zeile(['Je Zelle, gerechnet', mit(r.zelle, 2, 'V')], ['Leer bei', mit(S.batLeer, 1, 'V')]); }],
  dreieck: ['Leistung genau', r => { if (!r.va) return '<p class="leer">Die Messsteckdose liefert gerade keine Werte.</p>'; const k = 150 / r.va, x = 38, y = 124, b = r.pf * r.va * k, h = r.blind * k;
    return svg(240, 170, `<path d="M${x} ${y}h${b}v${-h}z" style="fill:var(--last);opacity:.22"/><path d="M${x} ${y}h${b}" style="stroke:var(--last)" stroke-width="5"/>
    <path d="M${x + b} ${y}v${-h}" style="stroke:var(--mut)" stroke-width="3"/><path d="M${x} ${y}l${b} ${-h}" class="s-ink" stroke-width="3"/>
    ${txt(x + b / 2, y + 22, `Wirkleistung ${de(S.w)} W`, 'k')}${txt(x + b + 8, y - h / 2, de(r.blind), 'k', 'start')}${txt(x + b + 8, y - h / 2 + 15, 'var', 'k', 'start')}
    ${txt(x + b / 2 - 18, y - h / 2 - 14, de(r.va) + ' VA', 'k', 'end')}`, 'Leistungsdreieck')
    + zeile(['Leistungsfaktor', de(r.pf, 2)], ['Scheinleistung', de(r.va) + ' VA']); }],
  kosten: ['Stromkosten', r => `<div class="kosten">${[['Tag', r.kTag, 14], ['Monat', r.kMon, 46], ['Jahr', r.kJahr, 100]].map(([a, b, p]) => `<div><b>${mit(b, 2, '€')}</b><i style="width:${p}%"></i><span>pro ${a}</span></div>`).join('')}</div>`
    + zeile(['Gerechnet mit', mit(r.preis * 100, 0, 'Cent/kWh')], ['Verbrauch im Jahr', mit(da(r.tag) ? r.tag * 365 : null, 0, 'kWh')], ['Hochgerechnet aus', D ? mit(D.watt.stunden, 0, 'Stunden') : '–'])],
  wenn: ['Was wäre, wenn mehr dranhängt?', r => `<div class="wenn">${[S.w, 50, 100, 200, 300].map((w, i) => { const m = w && r.wh !== null ? r.wh / w * 60 : null; return `<div><span>${i ? de(w) + ' W' : 'jetzt'}</span><i><u style="width:${Math.min(100, (m || 0) / 2.4)}%"></u></i><b>${dauer(m)}</b></div>`; }).join('')}</div>
    <p class="klein">Geschätzt mit ${FEST.akkuWh} Wh nutzbarer Energie. Bei hoher Last hält der Akku eher kürzer.</p>`],
  zaehler: ['Zähler', r => `<div class="rollen">${[['Betriebsstunden', S.std, 1, 7, 'h'], ['Auf Akku', S.akkuStd, 1, 5, 'h'], ['Stromausfälle', S.ausfaelle, 0, 3, ''], ['Energie gesamt', S.kwh, 2, 6, 'kWh']]
    .map(([a, z, n, l, e]) => `<div><span>${a}</span><b>${da(z) ? [...z.toFixed(n).padStart(l, '0')].map(c => c === '.' ? '<em>,</em>' : `<i>${c}</i>`).join('') : '–'}<small>${e}</small></b></div>`).join('')}</div>`
    + zeile(['Netz verfügbar', mit(r.verf, 2, '%')])],
  protokoll: ['Letzte 7 Tage', () => { const heute = new Date(); heute.setHours(0, 0, 0, 0); const beginn = D && D.beginn ? D.beginn * 1000 : Infinity, alle = D ? D.ausfaelle : [];
    const tage = Array.from({ length: 7 }, (_, i) => { const a = new Date(heute); a.setDate(a.getDate() - 6 + i); const e = new Date(a); e.setDate(e.getDate() + 1); const l = e - a;
      const hier = alle.map(x => [Math.max(x.von * 1000, a), Math.min(x.bis ? x.bis * 1000 : D.t * 1000, e)]).filter(([v, b]) => b > v || (v >= a && v < e && b >= v)), min = hier.reduce((s, [v, b]) => s + (b - v) / 6e4, 0), stumm = e <= beginn || !D || a > D.t * 1000;
      return `<div><span>${a.toLocaleDateString('de-DE', { weekday: 'short', day: 'numeric' })}</span><i${stumm ? ' class="stumm"' : ''}>${hier.map(([v, b]) => `<u style="left:${(v - a) / l * 100}%;width:max(6px,${(b - v) / l * 100}%)"></u>`).join('')}</i><b>${stumm ? 'keine Daten' : hier.length ? dauer(min) : 'ohne Ausfall'}</b></div>`; }).join('');
    const x = alle[alle.length - 1];
    return `<div class="tage">${tage}</div><p class="klein">${x ? `Letzter Ausfall: ${datum(new Date(x.von * 1000))}, ${uhr(new Date(x.von * 1000))} Uhr${x.bis ? `, ${dauer((x.bis - x.von) / 60)}` : ', dauert an'}${da(x.wh) ? `, ${de(x.wh, 1)} Wh aus dem Akku` : ''}` : 'Bisher kein Stromausfall aufgezeichnet.'}</p>`; }],
  geraet: ['Gerät', () => zeile(['Modell', 'PowerWalker VI 1000 LCD'], ['Leistung', '1000 VA / 600 W'], ['Statuscode', sicher(S.code)],
      ['Bedeutung', S.modus === 'fern' ? 'unbekannt' : akkuBetrieb() ? 'läuft auf Akku' : 'läuft am Netz'], ['Piepser', ({ enabled: 'an', disabled: 'aus', muted: 'stumm' })[S.piepser] || sicher(S.piepser)], ['Alarme', S.alarme ? sicher(S.alarme) : 'keine gemeldet'], ['Hängt dran', 'Pi, Router, Switch'])]
};
const VERLAUF = {
  vWatt: ['Verbrauch, 24 Stunden', () => H.watt, 'W', 'last', l => [0, Math.max(50, Math.ceil(Math.max(0, ...l) / 50) * 50)], r => zeile(['Durchschnitt', mit(r.mittel, 1, 'W')], ['Spitze', mit(r.spitze, 0, 'W')], ['Niedrigster Wert', mit(r.grund, 0, 'W')])],
  vVolt: ['Netzspannung, 24 Stunden', () => H.volt, 'V', 'netz', l => [Math.floor(Math.min(225, ...l) / 5) * 5, Math.ceil(Math.max(235, ...l) / 5) * 5], r => zeile(['Tiefster Wert', mit(r.vMin, 1, 'V')], ['Höchster Wert', mit(r.vMax, 1, 'V')], ['Schwankung', mit(da(r.vMin) ? r.vMax - r.vMin : null, 1, 'V')])]
};
function verlauf(el, [titel, daten, eh, farbe, grenzen, fuss]) {      // Werte sind 10-Minuten-Mittel, Luecken bleiben Luecken
  el.innerHTML = `<h3>${titel}</h3><div class="plot"><svg role="img" aria-label="${titel}"></svg><div class="tipp" hidden></div></div><div class="fuss"></div>`;
  const s = el.querySelector('svg'), t = el.querySelector('.tipp'), h = 170, zeit = i => new Date(H.ende - (H.watt.length - i - .5) * 6e5);
  const zeichne = () => { const b = s.clientWidth, d = daten(), n = d.length - 1; el.querySelector('.fuss').innerHTML = fuss(rechne()); if (!b || n < 1) return;
    const [lo, hi] = grenzen(d.filter(da)), x = i => 36 + i / n * (b - 40), y = v => 140 - (v - lo) / (hi - lo) * 126, stuecke = [];
    d.forEach((v, i) => { if (!da(v)) return; if (!i || !da(d[i - 1])) stuecke.push([]); stuecke[stuecke.length - 1].push([x(i), y(v)]); });
    s.setAttribute('viewBox', `0 0 ${b} ${h}`); const weg = p => p.map((q, i) => (i ? 'L' : 'M') + q.map(z => z.toFixed(1)).join(' ')).join('');
    s.innerHTML = [lo, (lo + hi) / 2, hi].map(v => `<path d="M36 ${y(v)}H${b - 4}" class="s-linie"/>` + txt(30, y(v) + 4, de(v), 'k', 'end')).join('')
      + (eh === 'V' ? H.aus.map((a, i) => a ? `<rect x="${x(i) - 2}" y="14" width="${(b - 40) / n + 3}" height="126" style="fill:var(--alarm);opacity:.55"/>` : '').join('') : '')
      + [0, .25, .5, .75, 1].map(q => txt(Math.min(x(q * n), b - 18), 162, uhr(new Date(H.ende - (1 - q) * 864e5)), 'k')).join('')
      + stuecke.map(p => p.length < 2 ? `<circle cx="${p[0][0]}" cy="${p[0][1]}" r="2" style="fill:var(--${farbe})"/>` : `<path d="${weg(p)}L${p[p.length - 1][0]} 140L${p[0][0]} 140Z" style="fill:var(--${farbe});opacity:.14"/><path d="${weg(p)}" fill="none" stroke-width="2" stroke-linejoin="round" style="stroke:var(--${farbe})"/>`).join('')
      + (stuecke.length ? '' : txt(b / 2, 80, 'noch keine Werte', 'k')) + '<g class="kreuz"></g>';
    s.onpointermove = e => { const i = Math.max(0, Math.min(n, Math.round((e.offsetX - 36) / (b - 40) * n))), v = d[i];
      s.querySelector('.kreuz').innerHTML = `<path d="M${x(i)} 14V140" class="s-linie"/>` + (da(v) ? `<circle cx="${x(i)}" cy="${y(v)}" r="5" style="fill:var(--${farbe});stroke:var(--karte)" stroke-width="2"/>` : '');
      t.hidden = false; t.textContent = `${uhr(zeit(i))}: ${da(v) ? `${de(v, 1)} ${eh}` : eh === 'V' && H.aus[i] ? 'Stromausfall' : 'keine Daten'}`; t.style.left = Math.min(Math.max(x(i), 60), b - 60) + 'px'; };
    s.onpointerleave = () => { t.hidden = true; s.querySelector('.kreuz').innerHTML = ''; }; };
  new ResizeObserver(zeichne).observe(s); return zeichne;
}
function bewegeKacheln(t) {
  const y = 158 - 1.36 * (S.soc || 0), w = (p, a) => { let d = 'M62 170'; for (let x = 62; x <= 178; x += 6) d += `L${x} ${y + a * Math.sin(x / 17 + p)}`; return d + 'L178 170Z'; };
  const a = document.getElementById('w1'), b = document.getElementById('w2'), c = document.getElementById('scope'), z = document.getElementById('zungen');
  if (a) { a.setAttribute('d', w(t * 1.7, S.soc > 97 ? 1 : 4)); b.setAttribute('d', w(-t * 2.1 + 2, S.soc > 97 ? 1 : 4)); }
  if (c) { let d = ''; for (let x = 10; x <= 230; x += 3) d += (d ? 'L' : 'M') + x + ' ' + (70 - (S.modus === 'fern' ? 0 : 42) * Math.sin(x / 17.5 - t * 3)); c.setAttribute('d', d); }
  if (z) z.style.transform = `translateY(${S.modus === 'fern' ? 0 : Math.sin(t * 60) * .8}px)`;
}
