// Backup file: everything this browser holds, in one JSON file. Opening one joins it with what is already here (store.merge).
import { store, merge, clean, blank, migrate, isoDay } from './store.js';
import * as F from './files.js';
import { isPack } from './pack.js';
export async function makeBackup({ pack = true } = {}) {
  const parts = [], head = { app: '514-key-ct', kind: 'backup', v: 2, saved: new Date().toISOString(), at: Date.now(), dev: store.local.dev, data: store.d, pack: pack ? store.pack : null };
  parts.push(JSON.stringify(head).slice(0, -1) + ',"files":{'); let first = true, missing = 0;
  for (const k of F.filesIn(store.d)) { const r = await F.getFile(k); if (!r) { missing++; continue; } parts.push((first ? '' : ',') + JSON.stringify(k) + ':' + JSON.stringify({ n: r.n, type: r.blob.type, b: await F.toBase64(r.blob) })); first = false; }
  parts.push('}}'); return { blob: new Blob(parts, { type: 'application/json' }), name: `key-ct-backup-${isoDay()}.json`, missing };
}
export const markBackup = () => store.setLocal({ backup: Date.now(), edits: 0 });
export const needsBackup = () => (store.local.edits || 0) > 12 && Date.now() - (store.local.backup || (store.local.first || Date.now()) - 18 * 864e5) > 21 * 864e5;
// What a chosen file is: { kind:'pack', raw } | { kind:'backup', raw } or throws with a sentence to show.
export async function openFile(file) {
  if (file.size > 400e6) throw new Error('That file is too big to be one of ours.'); let o; try { o = JSON.parse(await file.text()); } catch (e) { throw new Error('That file could not be read. Pick the .json file itself, not a picture or a zip.'); }
  if (isPack(o)) return { kind: 'pack', raw: o }; if (!o || typeof o !== 'object' || o.app !== '514-key-ct') throw new Error('That file is not from this app.');
  if (o.kind === 'layout') throw new Error('That is a furniture layout. Open it under Furnish, Layouts.');
  if (o.kind !== 'backup') { const { app, saved, ...d } = o; return { kind: 'backup', raw: { app, saved, data: migrate(d), dev: null, files: {} }, old: true }; } // an export from before owner mode
  return { kind: 'backup', raw: o };
}
export function preview(raw) { const incoming = { ...raw.data, dev: raw.dev, at: raw.at, saved: raw.saved }; const m = merge(store.d, incoming, store.local.dev); return { ...m, files: Object.keys(raw.files || {}).length, saved: raw.saved, pack: raw.pack && isPack(raw.pack) ? raw.pack : null }; }
// Returns how many could not be kept. One bad file does not stop the rest.
export async function restoreFiles(raw) { let lost = 0; for (const k in raw.files || {}) try { await F.restore(k, raw.files[k]); } catch (e) { lost++; } return lost; }
export const joinBackup = async raw => { const p = preview(raw); store.replace(p.d); return { ...p, lost: await restoreFiles(raw) }; };
export const replaceWith = async raw => { store.replace(Object.assign(blank(), clean(raw.data))); return { lost: await restoreFiles(raw) }; };
export async function persist() { try { if (navigator.storage && navigator.storage.persist) { const p = await navigator.storage.persisted() || await navigator.storage.persist(); store.setLocal({ kept: p }); return p; } } catch (e) { /* not offered here */ } return null; }
export const installed = () => matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
export const isIOS = () => /iPhone|iPad|iPod/.test(navigator.userAgent) || navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1;
