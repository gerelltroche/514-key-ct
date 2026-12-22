// Corrections to wall openings, read off the walkthrough stills. Only the v2 graphics use them: tools/v2/kit.py builds from them and the viewer draws plans and
// sections from them. data.js (facts lane) is not changed; once a correction is accepted there, delete it here. All sizes are scaled from photos, about +-0.5 ft.
(function () {
  const H = window.HOUSE, set = (n, o) => { const c = H.cuts.find(q => q.n === n); if (c) Object.assign(c, o); else console.warn('fixes.js: no opening called ' + n); };
  const drop = n => { const i = H.cuts.findIndex(q => q.n === n); if (i >= 0) H.cuts.splice(i, 1); else console.warn('fixes.js: no opening called ' + n); };
  set('Family room pocket sliders', { h1: 6.8 });                       // kitchen3.jpg, rear.jpg: a standard-height door
  set('Primary bedroom door', { a: 30.5, b: 33.3 });                    // primary2.jpg, kitchen3.jpg: about 3 ft of wall between door and fireplace
  drop('Second hall closet door');                                      // foyer.jpg: one closet door, then plain wall with an outlet
  drop('Bedroom 4 window');                                             // southside.jpg, bed4.jpg: blank south wall; the rear window is the only one
  set('Bedroom 3 window', { a: 28.5, b: 31.6, h0: 1.2, h1: 6.4 });      // bed3.jpg
  set('Bedroom 4 rear window (from the scan)', { h0: 1.2, h1: 6.4 });   // bed4.jpg, equipment.jpg
  set('Bedroom 2 window', { h0: 1.2, h1: 6.4 });                        // assumed the same as Bedrooms 3 and 4; the bed hides the sill in bed2.jpg
  set('Dining window with half-round top', { h0: 1.0 });                // dining.jpg
  set('Living room windows with arched top', { h0: 1.0 });              // living.jpg
  set('Glass block window over the tub', { h0: 2.06 });                 // tubbath.jpg: the first course stands on the tub's back ledge
  // The two shower windows share one name. shower.jpg, chimney.jpg: upright single-hung, taller than wide.
  const obs = H.cuts.filter(q => q.k === 'obs'); if (obs.length !== 2) console.warn('fixes.js: expected two shower windows');
  for (const c of obs) Object.assign(c, c.d === 'X' ? { a: 56.1, b: 58.5, h0: 3.2, h1: 6.2 } : { a: 47.7, b: 50.1, h0: 3.2, h1: 6.2 });
})();
