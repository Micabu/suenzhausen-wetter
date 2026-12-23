/* Tresor: holt den verschluesselten Umschlag von GitHub und oeffnet ihn mit dem Passwort im Browser */
const Tresor = (() => {
  const teile = location.pathname.split('/').filter(Boolean), pages = location.hostname.endsWith('.github.io');
  const repo = pages ? `${location.hostname.split('.')[0]}/${teile.length > 1 ? teile[0] : location.hostname}` : 'Micabu/suenzhausen-wetter';
  const bytes = t => Uint8Array.from(atob(t), c => c.charCodeAt(0));
  let schluessel = null, salz = null;

  async function hole() {
    const quellen = [
      [`https://api.github.com/repos/${repo}/contents/usv.json?ref=usv-daten`, { Accept: 'application/vnd.github.raw+json' }],
      [`https://raw.githubusercontent.com/${repo}/usv-daten/usv.json?t=${Date.now()}`, {}]];
    let nichtDa = 0;
    for (const [url, headers] of quellen) try {
      const a = await fetch(url, { headers, cache: 'no-store', signal: AbortSignal.timeout(12000) });
      if (a.ok) return await a.json();
      if (a.status === 404) nichtDa++;
    } catch { /* naechste Quelle */ }
    throw new Error(nichtDa ? 'leer' : 'netz');
  }
  const ableiten = async (passwort, u) => crypto.subtle.deriveKey({ name: 'PBKDF2', hash: 'SHA-256', salt: bytes(u.salz), iterations: u.runden },
    await crypto.subtle.importKey('raw', new TextEncoder().encode(passwort), 'PBKDF2', false, ['deriveKey']), { name: 'AES-GCM', length: 256 }, false, ['decrypt']);
  async function oeffne(u, s = schluessel) {
    try { return JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: bytes(u.iv) }, s, bytes(u.daten)))); }
    catch { throw new Error('passwort'); }
  }
  /* "Angemeldet bleiben": gespeichert wird nur ein nicht auslesbarer Schluessel, nie das Passwort */
  const ablage = (modus, tu) => new Promise((ok, fehler) => {
    const r = indexedDB.open('usv-tresor', 1); r.onupgradeneeded = () => r.result.createObjectStore('s'); r.onerror = () => fehler(r.error);
    r.onsuccess = () => { const t = r.result.transaction('s', modus), q = tu(t.objectStore('s')); t.oncomplete = () => { r.result.close(); ok(q.result); }; t.onerror = () => fehler(t.error); };
  });
  return {
    async anmelden(passwort, merken) {
      const u = await hole(), s = await ableiten(passwort, u), d = await oeffne(u, s);
      schluessel = s; salz = u.salz;
      if (merken) await ablage('readwrite', o => o.put({ schluessel, salz }, 'k')).catch(() => {});
      return d;
    },
    async erinnern() {
      const k = await ablage('readonly', o => o.get('k')).catch(() => null);
      if (k) ({ schluessel, salz } = k);
      return !!k;
    },
    async laden() { const u = await hole(); if (u.salz !== salz) throw new Error('passwort'); return oeffne(u); },
    async abmelden() { schluessel = salz = null; await ablage('readwrite', o => o.clear()).catch(() => {}); }
  };
})();
