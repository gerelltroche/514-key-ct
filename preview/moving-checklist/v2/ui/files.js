// Photos and PDFs, kept in this browser's IndexedDB. Photos are shrunk to 1600 px first. Records hold only the key.
const NAME = 'kc514', T = 'files', MAX = 1600, LIMIT = 20e6; let dbp; const ram = new Map(), urls = new Map();
// iPhones drop the connection when the page sleeps. A lost one is opened again; a failed one is tried again next time.
const db = () => dbp ||= new Promise((ok, no) => { try { const r = indexedDB.open(NAME, 1); r.onupgradeneeded = () => r.result.createObjectStore(T); r.onsuccess = () => { const d = r.result; d.onclose = () => { dbp = null; }; d.onversionchange = () => { d.close(); dbp = null; }; ok(d); }; r.onerror = () => no(r.error); r.onblocked = () => no(new Error('blocked')); } catch (e) { no(e); } }).catch(e => { dbp = null; throw e; });
const run = (mode, f, again) => db().then(d => new Promise((ok, no) => { const t = d.transaction(T, mode), r = f(t.objectStore(T)); t.oncomplete = () => ok(r && r.result); t.onerror = t.onabort = () => no(t.error); })).catch(e => { if (again || !e || !/InvalidState|Unknown/.test(e.name)) throw e; dbp = null; return run(mode, f, true); });
const newKey = () => 'p' + Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
const KEEP = /^image\/(jpeg|png|webp|gif)$/;   // anything else (HEIC, and SVG, which can carry a script) is always redrawn as a JPEG
async function shrink(f) {
  let src, w, h; const url = URL.createObjectURL(f);
  try { src = new Image(); src.src = url; await src.decode(); w = src.naturalWidth; h = src.naturalHeight; const k = Math.min(1, MAX / Math.max(w, h)); const c = document.createElement('canvas'); c.width = Math.round(w * k); c.height = Math.round(h * k); c.getContext('2d').drawImage(src, 0, 0, c.width, c.height);
    const b = await new Promise(r => c.toBlob(r, 'image/jpeg', .82)); return b && (b.size < f.size || k < 1 || !KEEP.test(f.type)) ? b : f; } finally { URL.revokeObjectURL(url); }
}
// Throws with a sentence to show.
export async function addFile(f) {
  const img = /^image\//.test(f.type) || /\.(jpe?g|png|webp|heic|gif)$/i.test(f.name), pdf = f.type === 'application/pdf' || /\.pdf$/i.test(f.name); if (!img && !pdf) throw new Error('Only photos and PDFs can be attached.');
  let blob = f; if (img) try { blob = await shrink(f); } catch (e) { throw new Error('That photo could not be read. Try a JPEG or a screenshot of it.'); }
  if (blob.size > LIMIT) throw new Error('That file is over 20 MB. Try a smaller one.');
  return put(newKey(), { blob: pdf && blob.type !== 'application/pdf' ? new Blob([blob], { type: 'application/pdf' }) : blob.type ? blob : new Blob([blob], { type: 'image/jpeg' }), n: f.name || (pdf ? 'File.pdf' : 'Photo'), d: Date.now() });
}
async function put(k, r) { try { await run('readwrite', s => s.put(r, k)); } catch (e) { ram.set(k, r); if (e && e.name === 'QuotaExceededError') throw new Error('This phone is out of space for this page. Save a backup, then remove some photos.'); } return k; }
export const getFile = async k => ram.get(k) || await run('readonly', s => s.get(k)).catch(() => null) || null;
export async function dropFile(k) { ram.delete(k); if (urls.has(k)) { URL.revokeObjectURL(urls.get(k).url); urls.delete(k); } await run('readwrite', s => s.delete(k)).catch(() => {}); }
export async function fileURL(k) { if (urls.has(k)) return urls.get(k); const r = await getFile(k); if (!r) return null; const u = { url: URL.createObjectURL(r.blob), n: r.n, pdf: r.blob.type === 'application/pdf' }; urls.set(k, u); return u; }
export async function keys() { const s = new Set(ram.keys()); try { (await run('readonly', st => st.getAllKeys())).forEach(k => s.add(k)); } catch (e) { /* none */ } return [...s]; }
export const onlyRam = () => ram.size > 0;
/** Free the space of photos the owner removed more than a day ago (Undo is long gone). Only ones marked as removed and used nowhere, so damaged data can never empty the drawer. */
export async function sweep(d, now = Date.now()) { const used = new Set(filesIn(d)); for (const k in d.gone) if (k.startsWith('photo:') && now - d.gone[k] > 864e5 && !used.has(k.slice(6))) await dropFile(k.slice(6)); }
// ---------- for backups
export const toBase64 = blob => new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(String(r.result).split(',')[1] || ''); r.onerror = () => no(r.error); r.readAsDataURL(blob); });
export async function restore(k, o) { if (!/^[\w-]{1,80}$/.test(k) || !o || typeof o.b !== 'string' || !/^(image\/(jpeg|png|webp|gif|heic)|application\/pdf)$/.test(o.type)) return false; if (await getFile(k)) return false; const bin = atob(o.b), a = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) a[i] = bin.charCodeAt(i); await put(k, { blob: new Blob([a], { type: o.type }), n: String(o.n || '').slice(0, 200), d: Date.now() }); return true; }
export const filesIn = d => { const s = new Set(), add = L => (L || []).forEach(k => s.add(k)); for (const r of [...Object.values(d.issues), ...d.jobs]) { add(r.photos); (r.quotes || []).forEach(q => add(q.photos)); } for (const r of [...Object.values(d.parts), ...d.work, ...d.mine]) add(r.photos); return [...s]; };
