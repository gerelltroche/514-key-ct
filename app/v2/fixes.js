// Corrections to walls and openings, read off the walkthrough stills and other photos. Only the v2 graphics use them: tools/v2/kit.py builds from them and the viewer draws plans and
// sections from them. data.js (facts lane) is not changed; once a correction is accepted there, delete it here. All sizes are scaled from photos, about +-0.5 ft.
(function () {
  const H = window.HOUSE, set = (n, o) => { const c = H.cuts.find(q => q.n === n); if (c) Object.assign(c, o); else console.warn('fixes.js: no opening called ' + n); };
  const drop = n => { const i = H.cuts.findIndex(q => q.n === n); if (i >= 0) H.cuts.splice(i, 1); else console.warn('fixes.js: no opening called ' + n); };
  set('Family room pocket sliders', { h1: 6.8 });                       // kitchen3.jpg, rear.jpg: a standard-height door
  set('Primary bedroom door', { a: 30.5, b: 33.3 });                    // primary2.jpg, kitchen3.jpg: about 3 ft of wall between door and fireplace
  set('Bath 3 door', { a: 25.3, b: 27.5 });                             // half a foot toward the street and 26 in. wide, so it opens past the vanity
  drop('Second hall closet door');                                      // foyer.jpg: one closet door, then plain wall with an outlet
  drop('Bedroom 4 window');                                             // southside.jpg, bed4.jpg: blank south wall; the rear window is the only one
  set('Bedroom 3 window', { a: 28.5, b: 31.6, h0: 1.2, h1: 6.4 });      // bed3.jpg
  set('Bedroom 4 rear window (from the scan)', { h0: 1.2, h1: 6.4 });   // bed4.jpg, equipment.jpg
  set('Bedroom 2 window', { h0: 1.2, h1: 6.4 });                        // assumed the same as Bedrooms 3 and 4; the bed hides the sill in bed2.jpg
  // Front windows: gap = the wall between the lower lights and the half-round. Heights scaled from dining.jpg and photos of the front.
  set('Dining window with half-round top', { h0: 1.0, h1: 9.4, arch: 7.3, gap: .8 });
  set('Living room windows with arched top', { h0: 1.0, h1: 9.35, arch: 7.25, gap: .8 });
  // Front doors: a pair about 6 ft wide with a half-round as wide as both, from photos.
  set('Front doors with oval glass and half-round transom', { a: 32.45, b: 38.55, h1: 10.25, arch: 7.3 });
  set('Glass block window over the tub', { h0: 2.06 });                 // tubbath.jpg: the first course stands on the tub's back ledge
  // The two shower windows share one name. shower.jpg, chimney.jpg: upright single-hung, taller than wide.
  const obs = H.cuts.filter(q => q.k === 'obs'); if (obs.length !== 2) console.warn('fixes.js: expected two shower windows');
  for (const c of obs) Object.assign(c, c.d === 'X' ? { a: 56.1, b: 58.5, h0: 3.2, h1: 6.2 } : { a: 47.7, b: 50.1, h0: 3.2, h1: 6.2 });

  // ---- walls and rooms the scan left out or drew too tight ----
  // The front doors need about 6.3 ft between the walls beside them: both side walls of the entry move about half a foot into the rooms behind them.
  for (const p of H.envelope) if (p[1] <= 5.01 && p[0] > 30 && p[0] < 33) p[0] = 31.6; else if (p[1] <= 5.01 && p[0] > 38 && p[0] < 40) p[0] = 39.4;
  const room = (id, o) => { const r = H.rooms.find(q => q[0] === id); if (r) for (const k in o) r[k] = o[k]; else console.warn('fixes.js: no room called ' + id); };
  room('dining', { 7: 11.6 });                                          // ceiling rises from about 10 ft over the window (dining.jpg)
  room('bed2', { 7: 10, 8: 'Listing size 15.1 x 10.11 including the angled entry. The ceiling slopes; about 10 ft high on average (height is a guess).' });
  // Two small toilet rooms, one off each primary bath. That there are two is likely; their walls are placed to fit the scan and the fixtures.
  room('showerA', { 2: 53.5, 8: 'Vanity, and a walk-in shower with two obscure windows at the corner. The toilet is in its own small room beside it. Fixture positions are approximate.' }); room('tubbathA', { 2: 52.9 });
  H.rooms.push(
    ['wcshower', 'Primary toilet room, shower bath side', 50.1, 53.1, 47.35, 50.9, 'tile', 8, 'Toilet, paper niche, towel bar and the outside door to the lanai (layout approximate).'],
    ['wctub', 'Primary toilet room, tub bath side', 47.7, 52.5, 24.6, 27.5, 'tile', 8, 'Toilet and corner wire shelves (layout approximate). Not in the listing tour.']);
  H.cuts.push({ d: 'Y', c: 53.3, a: 47.37, b: 49.25, h0: 0, h1: 6.8, k: 'door', bare: 1, n: 'Opening to the toilet room, shower bath side' });   // no door leaf seen
  set('Toilet room door (room not scanned)', { c: 52.7, a: 24.9, b: 27.15, k: 'door', n: 'Toilet room door, tub bath side' });
  set('Exterior door, shower bath to lanai', { a: 47.45, b: 49.72 });
  const seg = (n, o) => { const g = H.segs.find(q => q.n === n); if (g) Object.assign(g, o); else console.warn('fixes.js: no wall called ' + n); };
  seg('Door to shower bath', { door: [.45, 3] });                       // 30 in., so it clears the toilet room when it swings
  seg('Linen closet door', { q: [52.9, 27.777], panel: [.2, 2.6] });
  for (const p of H.patches) {
    if (p.room === 'showerA') p.pts = [[50.3, 46.2], [52.7, 44], [53.5, 44], [53.5, 46.95], [50.3, 46.95]];
    if (p.room === 'tubbathA' && p.pts.length > 4) p.pts = [[50.9, 29.7], [52.9, 27.777], [53.6, 27.777], [53.6, 30.3], [52.9, 30.3], [52.9, 32.3], [51, 30.2]];
  }
  H.solids = [{ pts: [[47.7, 27.9], [52.77, 27.9], [50.9, 29.7], [47.7, 29.7]], h: 8, n: 'Linen closet off the tub bath (interior not scanned)' }];
})();
