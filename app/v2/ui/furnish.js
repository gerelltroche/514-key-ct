// Furnish: the shop, moving furniture, ready-made looks, layouts and the dogs. One place in the tab bar; each page is a file of its own.
//   furnish-logic.js   sizes, search, checks, looks, shopping list, links. No screen; tested in node
//   furnish-core.js    catalog, swatches, saving, bringing a piece into the house      furnish-shop.js     Shop and the exact-size form
//   furnish-arrange.js furniture mode: strip, card, list of problems                   furnish-looks.js    Looks, Layouts, shopping list, sharing
//   dogs.js            Mud Puddle and Risa
// A new page is one entry in `subs` below. Names of actions start with "furnish." or "dogs.".
import { registerPlace, register, loadCSS } from './registry.js';
import { store } from './store.js';
import { F, load, onItems, saveNow, show } from './furnish-core.js';
import shopParts, { shop } from './furnish-shop.js';
import arrangeParts, { page as arrangePage, arrange, start, chrome, listen } from './furnish-arrange.js';
import looksParts, { page as looksPage, layouts, fromLink } from './furnish-looks.js';
import dogParts, { page as dogPage, listen as dogs } from './dogs.js';

loadCSS('ui/furnish.css');
registerPlace({
  id: 'furnish', n: 'Furnish', icon: 'sofa', order: 40,
  subs: [{ id: 'shop', n: 'Shop', render: shop }, { id: 'arrange', n: 'Arrange', render: arrangePage }, { id: 'looks', n: 'Looks', render: looksPage }, { id: 'layouts', n: 'Layouts', render: layouts }, { id: 'dogs', n: 'Dogs', render: dogPage }],
  // Fetch the moving tools now, so the first tap after "Move furniture" already lands on furniture.
  onEnter(app) { F.app = app; load(app); chrome(); if (app.E && app.E.items && app.E.items.world) import('../engine/arrange.js').catch(() => {}); },
  onLeave(app) { arrange(app, false); if (app.E && !F.preview) saveNow(app, false); },
  onEngine(app, E) {
    F.app = app; start(app); listen(app, E); if (!E.items) return; E.on('items', e => onItems(app, e)); dogs(app, E);
    const cur = store.layouts.current(), link = /^#fl=/.test(location.hash); if (cur && cur.items.length) load(app); (link ? fromLink(app).then(() => F.preview || F.ready || show(app, cur ? cur.items : [])) : cur && cur.items.length ? show(app, cur.items) : Promise.resolve(F.ready = true)).then(chrome);
    addEventListener('hashchange', () => fromLink(app));
  }
});
for (const p of [shopParts, arrangeParts, looksParts, dogParts]) register(p);
register({ actions: { 'furnish.go'(id, app) { app.go('furnish', 'shop'); app.open('fitem', id); } } });
