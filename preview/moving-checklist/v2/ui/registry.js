// The registry. Every tab, page, button and Home card in the app is registered here, so a new one is a new file and no edits elsewhere.
//
// ADD A TAB (what furnish.js does)
//   import { registerPlace } from './registry.js';
//   registerPlace({
//     id: 'furnish', n: 'Furnish', icon: 'sofa', order: 40,      // icon: a name in util.js, or raw <path> markup for a 24 by 24 box
//     subs: [{ id: 'shop', n: 'Shop', render: app => html }, ...], // tabs along the top of the panel; leave out and give render(app) for a single page
//     render(app) { return html },                                // used when there are no subs. Panels return an HTML string; escape text with esc()
//     actions: { 'furnish.add'(arg, app, el) {} },                // <button data-do="furnish.add:sofa-low-3">  (text after the first colon is arg)
//     inputs:  { 'furnish.q'(value, app, el) {} },                // <input data-in="furnish.q">  every keystroke; does not redraw by itself
//     changes: { 'furnish.room'(value, app, el) {} },             // <select data-in="furnish.room">  on change
//     forms:   { 'furnish.box'(formData, app, formEl) {} },       // <form data-form="furnish.box">
//     details: { item: (arg, app) => ({ title, html, foot }) },   // app.open('item', arg) pushes this page with a Back button. foot = buttons that stay in reach
//     pins: app => [{ id, at:[X,Y,h] | comp, label, title, tone }], onPin(id, app) {},   // pins while this place is showing. tone: 'now' 'soon' 'plan' 'watch' 'done'
//     badge: app => 0,                                            // small count on the tab
//     search: app => [{ kind:'Furniture', t, sub, act:'item:sofa', body }],   // act = any data-do string
//     onEnter(app) {}, onLeave(app) {}, onSub(app, subId) {},     // place comes on screen / leaves / its sub tab changed
//     onEngine(app, E) {}                                         // once, when the 3D engine is ready (never if it could not start)
//   });
//   Give data-key="something-stable" to buttons and inputs: it is how keyboard focus survives a redraw.
//   Names in actions, inputs, changes, forms and details are global. Prefix them with your place id; a clash is reported in the console.
//
// WHAT `app` GIVES YOU
//   app.store        saved data, see store.js. Layout helpers: store.layouts.{list,get,put,remove,current,setCurrent}, store.setDogs(patch), store.dogs
//   app.model        issues, jobs, quotes, parts worked out from the house data, the private file and the saved data. See model.js
//   app.st           what is on screen now (not saved): place, sub, mode, room, light ...  Keep your own under app.st.<yourPlaceId>
//   app.E            the engine, or null.  app.eng('name', ...args) calls it and never throws
//   app.render()     redraw the panel     app.open(view, arg)  app.back()  app.go(placeId, subId)
//   app.toast(text)  app.sheet.set('peek'|'half'|'full')  app.phone()  app.setMode('outside'|'doll'|'plan'|'walk')  app.setFurn(bool)
//   app.undoable(text, fn)   do it, with an Undo button for a few seconds
//   store.onSwap(f)  the whole saved document was replaced (backup opened, Undo, another tab): show the new one. f(the old one)
//   app.saved()      call after changing store.d by hand; store helpers already save
//   app.tapHouse({ prompt }) -> Promise<{at:[X,Y,h], room, comp} | null>   ask for one tap in the house
//
// OTHER THINGS TO REGISTER
//   registerPage({ id, n, hint, group, icon, order, render, ... })   a page inside House; takes the same actions, details, pins ... as a place
//   registerCard({ id, order, items: app => [...] })                 rows on Home. See places/home.js for the shape of an item
//   register({ actions, inputs, changes, forms, details, search })   just the parts, no page
// Files in OPTIONAL below are loaded if they exist. Everything else is imported in main.js.
export const OPTIONAL = ['./furnish.js'];
export const places = [], pages = [], cards = [], searchers = [], hooks = [];
export const tables = { actions: {}, inputs: {}, changes: {}, forms: {}, details: {} };
let onChange = () => {};
export const watchRegistry = f => { onChange = f; };
const byOrder = (a, b) => (a.order ?? 50) - (b.order ?? 50);

export function register(part) {
  for (const t in tables) for (const k in part[t] || {}) {
    if (tables[t][k]) console.warn(`registry: ${t} "${k}" is registered twice; the later one wins.`);
    tables[t][k] = part[t][k];
  }
  if (part.search) searchers.push(part.search);
  if (part.onEngine) hooks.push(part.onEngine);
  onChange();
  return part;
}
export function registerPlace(p) { put(places, p); return register(p); }
export function registerPage(p) { put(pages, p); return register(p); }
export function registerCard(c) { put(cards, c); onChange(); return c; }
function put(list, x) { const i = list.findIndex(q => q.id === x.id); i < 0 ? list.push(x) : list[i] = x; list.sort(byOrder); }
export const placeOf = id => places.find(p => p.id === id);
export const pageOf = id => pages.find(p => p.id === id);
export function loadCSS(url) { if (!document.querySelector(`link[href="${url}"]`)) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = url; document.head.append(l); } }
// A missing optional file is normal and silent; a broken one is reported.
export async function loadOptional() {
  for (const f of OPTIONAL) {
    try { const url = new URL(f, import.meta.url), head = await fetch(url, { method: 'HEAD' }).catch(() => null); if (head && !head.ok) continue; await import(url.href); }
    catch (e) { console.error('Could not load ' + f, e); }
  }
}
