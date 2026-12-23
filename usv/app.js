/* Ablauf: Anmeldung, regelmaessiges Laden, Zeichnen */
{ const $ = i => document.getElementById(i), alle = q => document.querySelectorAll(q);
  const TEXT = { passwort: 'Das Passwort stimmt nicht.', netz: 'GitHub ist gerade nicht erreichbar. Bitte gleich noch einmal versuchen.', leer: 'Der Pi hat noch keine USV-Daten hochgeladen.' };
  let kurven = [], letzt = 0, naechst = 0, laeuft = false, uhrwerk = 0, spielEnde = 0;

  const stand = () => { const [a, b] = lage(), r = rechne(); $('titel').textContent = a; $('text').textContent = b;
    $('alter').textContent = SPIEL ? 'Nachgespielt im Zeitraffer, das sind keine echten Werte' : D ? `Stand ${uhr(new Date(D.t * 1000))} Uhr` : '';
    document.body.classList.toggle('spiel', !!SPIEL); document.body.classList.toggle('fern', S.modus === 'fern'); $('echt').hidden = !SPIEL;
    alle('[data-k]').forEach(e => { const k = KACHELN[e.dataset.k]; e.innerHTML = `<h3>${k[0]}</h3>${k[1](r)}`; }); bewegeKacheln(letzt); };
  const bild = ms => { if (!laeuft) return; const t = ms / 1000, dt = Math.min(.1, t - letzt); letzt = t;
    if (SPIEL) { spielTakt(dt); if (t > naechst) { naechst = t + .5; stand(); } if (Date.now() > spielEnde) spielSetzen(null); }
    reaktor($('kern'), t, dt); bewegeKacheln(t);
    if (ruhig) setTimeout(() => bild(ms + 1000), 1000); else requestAnimationFrame(bild); };
  const spielSetzen = m => { spiele(m); spielEnde = Date.now() + 90000; stand(); };

  const zeige = d => { uebernehme(d); $('tor').hidden = true; $('seite').hidden = false;
    if (!laeuft) { laeuft = true; kurven = [...alle('[data-v]')].map(e => verlauf(e, VERLAUF[e.dataset.v])); requestAnimationFrame(bild); uhrwerk = setInterval(auffrischen, 90000); }
    kurven.forEach(f => f()); stand(); };
  const sperre = text => { clearInterval(uhrwerk); laeuft = false; $('seite').hidden = true; $('tor').hidden = false; $('meldung').textContent = text || ''; $('passwort').focus(); };
  async function auffrischen() {
    if (document.hidden) return;
    try { zeige(await Tresor.laden()); }
    catch (e) { if (e.message === 'passwort') { await Tresor.abmelden(); sperre('Das Passwort wurde geändert. Bitte neu anmelden.'); } else if (D && !SPIEL) { echteWerte(); stand(); } }
  }
  $('tor').onsubmit = async e => { e.preventDefault(); $('meldung').textContent = 'Wird geöffnet …'; $('los').disabled = true;
    try { const d = await Tresor.anmelden($('passwort').value, $('merken').checked); $('passwort').value = ''; $('meldung').textContent = ''; zeige(d); }
    catch (f) { $('meldung').textContent = TEXT[f.message] || 'Das hat nicht geklappt. Bitte die Seite neu laden.'; }
    $('los').disabled = false; };
  $('abmelden').onclick = async () => { await Tresor.abmelden(); location.reload(); };
  alle('[data-m]').forEach(e => e.onclick = () => { spielSetzen(e.dataset.m); scrollTo({ top: 0, behavior: ruhig ? 'auto' : 'smooth' }); }); $('echt').onclick = () => spielSetzen(null);
  document.addEventListener('visibilitychange', () => { if (laeuft && !document.hidden) auffrischen(); });

  (async () => { if (await Tresor.erinnern()) try { return zeige(await Tresor.laden()); } catch (e) { return sperre(TEXT[e.message]); } sperre(); })(); }
