import { E, N, W, S } from './kit.mjs';
// Walnut on tapered legs, everything floating off the walls a little, one record player that gets used.
const w = 'wood_walnut';
export default { id: 'midcentury', n: 'Mid-century', blurb: 'Warm wood, tapered legs, clean lines from the 1950s and 60s.', why: 'Low walnut pieces with daylight under them, ochre and moss for color. The front room is for records, the family room is for the TV, and the furniture stands off the walls so you walk behind it.',
  rooms: {
    foyer(k) { k.box([32.4, 42, 5, 18.1]); k.note('A tall mirror and a leather pouf to sit on while you take off your shoes.'); k.hang('mirror-arch', 'w', 39.2, 3.6, { frame: w }); k.at('pouf-leather', 38, 16.9, 0, { fabric: 'hide_cognac' }); },
    gallery(k) { k.note('A walnut bench under a row of pictures, and a warm runner toward the pool.'); k.wall('bench-entry', 's', 15.5, { wood: w, fabric: 'hide_cognac' }); k.at('rug-runner', 34.6, 22.6, 0, { size: { w: 33, d: 120 } }); k.hang('art-gallery', 's', 15.5, 4.85, { frame: w }); k.hang('art-dog-line', 'n', 23.4, 4.85, { frame: w }); },
    living(k) {
      k.note('The listening room. The sofa stands in the open with its back to the hall and faces a long walnut cabinet with the turntable on it.');
      k.at('rug-arches', 49.2, 6.2, 0); const s = k.at('sofa-sleeper', 45.9, 6.2, N, { fabric: 'tweed_moss', wood: w }); k.soft(s, 'pillow-pair', 1.3, .2, { back: 'cloth_mustard', front: 'cloth_terracotta' }); const t = k.at('coffee-oval-shelf', 49.6, 6.2, N, { wood: w }); k.on(t, 'book-stack', -.8, 0, { one: 'bk_mustard', top: 'bk_cream' }); k.on(t, 'plant-succulents', .8, 0, { pot: 'glaze_clay' });
      const m = k.wall('media-tambour-72', 'n', 6.2, { wood: w }); k.on(m, 'turntable', 0, 0, { wood: w, label: 'enamel_tangerine' }); k.on(m, 'speaker-shelf', -2.4, 0, { wood: w }); k.on(m, 'speaker-shelf', 2.4, 0, { wood: w }); k.hang('art-stones', 'n', 6.2, 5.2, { frame: w });
      for (const [y, f] of [[10.7, 15]]) k.at('chair-wood-lounge', 50.4, y, f, { wood: w, fabric: 'tweed_rust' }); k.at('lamp-floor-arc', 44.4, 8.4, W, { metal: 'brass', stone: 'marble_white' }); const a = k.at('side-tripod', 53, 11.2, E, { wood: w }); k.on(a, 'lamp-table-turned', 0, 0, { wood: w, shade: 'lamp_shade_linen' }); k.at('plant-snake', 54.6, 1.2, 0, { pot: 'glaze_mustard' });
    },
    dining(k) {
      k.note('A walnut table on the long line of the room with room at both ends for two more, and a cart for drinks.');
      const t = k.at('table-dining-6', 26, 6.8, E, { wood: w }); k.chairs(t, 'dining-cane', [['f', -1.5], ['f', 1.5], ['b', -1.5], ['b', 1.5]], { wood: w, fabric: 'tweed_moss' }); k.on(t, 'vase-trio', 0, 0, { one: 'glaze_mustard', two: 'glaze_oat', three: 'glaze_clay' }); const b = k.wall('bar-cart', 's', 10.7, { metal: 'brass' }); k.on(b, 'candle-holders', .4, 0, { metal: 'brass', wax: 'wax_clay' }); k.hang('art-botanical-pair', 'w', 28.8, 4.85, { frame: w }); k.hang('art-hills', 's', 6, 4.85, { frame: w }); k.at('plant-snake', 21.1, 2.2, 0, { pot: 'glaze_clay' });
    },
    kitchen(k) { k.note('Coffee for two in the light of the dining room window.'); const t = k.at('table-round-4', 27.1, 16.5, 0, { top: w, lacquer: 'lac_white', size: { w: 40, d: 40 } }); k.round(t, 'dining-cane', [90, 180], { wood: w, fabric: 'tweed_ivory' }); k.on(t, 'plant-succulents', 0, 0, { pot: 'glaze_mustard' }); k.hang('clock-wall', 'e', 29.8, 5, { case: 'brass', face: 'enamel_mustard' }); },
    family(k) {
      k.note('TV on the long wall, out of the glare from the pool. The sofa floats with a walkway behind it past the fire, and two loungers close the circle.');
      k.at('rug-arches', 26.3, 39.8, 0, { size: { w: 108, d: 132 } }); const m = k.wall('media-tambour-72', 's', 39.8, { wood: w }); k.on(m, 'tv-65', 0, .1); k.at('speaker-tower', 21, 43.6, N, { wood: w, grille: 'grille_oat' }); k.at('speaker-tower', 21, 36, N, { wood: w, grille: 'grille_oat' });
      const s = k.at('sofa-sleeper', 30, 39.8, S, { fabric: 'tweed_teal', wood: w }); k.soft(s, 'pillow-pair', -1.4, .2, { back: 'cloth_mustard', front: 'cloth_olive' }); k.soft(s, 'throw-folded', 1.7, .1, { knit: 'knit_rust', rot: 90 }); const t = k.at('coffee-oval-shelf', 26.2, 39.8, S, { wood: w }); k.on(t, 'tray-coffee-table', 0, 0, { wood: w, glaze: 'glaze_mustard' });
      k.at('chair-wood-lounge', 25.8, 44.1, 345, { wood: w, fabric: 'tweed_moss' }); k.at('chair-sling', 26, 35.2, 190, { wood: w, fabric: 'hide_cognac' }); k.at('plant-snake', 21, 45.4, 0, { pot: 'glaze_clay' });
      for (const x of [24.2, 26.5, 28.8]) k.at('stool-bar-wood', x, 30.5, E, { wood: w, fabric: 'hide_cognac' });
    },
    primary(k) {
      k.note('A cane bed on the long wall with a low dresser across the room. The bay is a reading spot with a leather chair.');
      k.at('rug-shag', 46.4, 38.2, N, { rug: 'rug_shag_cream', size: { w: 108, d: 132 } }); k.wall('bed-queen-cane', 'n', 38.2, { wood: w, cane: 'cane_natural', bedding: 'bed_oat', sheets: 'bedding_white', accent: 'bed_ochre' }); for (const y of [34.2, 42.2]) k.on(k.wall('night-walnut-2', 'n', y, { wood: w }), 'lamp-table-turned', 0, 0, { wood: w, shade: 'lamp_shade_linen' });
      const d = k.wall('dresser-walnut-6', 'e', 45.9, { wood: w }); k.on(d, 'vase-branches', -1.8, 0, { glaze: 'glaze_clay' }); k.on(d, 'book-stack', 1.6, 0, { one: 'bk_mustard', top: 'bk_ink' }); k.hang('mirror-round', 'e', 45.9, 5, { frame: w });
      k.at('recliner', 41.6, 48.8, 200, { fabric: 'hide_tobacco' }); k.at('lamp-floor-reading', 43.8, 50.9, 200, { metal: 'brass' }); const q = k.at('side-tripod', 43.6, 47.2, E, { wood: w }); k.on(q, 'plant-succulents', 0, 0, { pot: 'glaze_clay' }); k.at('plant-split-leaf', 40.5, 44.3, 0, { pot: 'glaze_clay' });
    },
    bed2(k) {
      k.note('Music room that turns into a guest room: the sofa opens into a bed, and there is room to stand and play. Four lamps, because nothing hangs from this ceiling.');
      k.at('rug-arches', 49.6, 18.4, N, { size: { w: 84, d: 120 } }); const s = k.wall('sofa-sleeper', 'w', 49.8, { fabric: 'tweed_smoke', wood: w }); k.soft(s, 'pillow-pair', 1.3, .2, { back: 'cloth_terracotta', front: 'cloth_mustard' }); for (const x of [45.4, 54.2]) { const t = k.wall('side-tripod', 'w', x, { wood: w, gap: .4 }); k.on(t, 'lamp-table-turned', 0, 0, { wood: w, shade: 'lamp_shade_linen' }); } k.hang('art-gallery', 'w', 49.8, 4.9, { frame: w });
      k.at('cello', 46.2, 15.3, 190); k.at('guitar-classical', 48.6, 14.5, W, { top: 'wood_cherry' }); const b = k.wall('book-cube-58', 'e', 52.8, { wood: w, back: 'lac_mustard' }); k.on(b, 'turntable', -1, 0, { wood: w, label: 'enamel_teal' }); k.on(b, 'speaker-shelf', 1.5, 0, { wood: w }); k.at('lamp-floor-tripod', 54.5, 16, E, { wood: w }); k.at('lamp-floor-reading', 44.6, 14.4, 160, { metal: 'brass' });
    },
    bed3(k) {
      k.note('A spare bedroom for one or two, with drawers and a lamp by the bed.');
      k.at('rug-shag', 7, 25.6, N, { rug: 'rug_shag_camel', size: { w: 84, d: 108 } }); k.wall('bed-full-spindle', 'n', 25, { wood: w, bedding: 'bed_moss', sheets: 'bedding_white', accent: 'bed_clay' }); k.on(k.wall('night-walnut-2', 'n', 28.7, { wood: w }), 'lamp-table-turned', 0, 0, { wood: w, shade: 'lamp_shade_linen' }); const d = k.wall('dresser-walnut-6', 'w', 5.4, { wood: w }); k.on(d, 'book-stack', 1.6, 0, { one: 'bk_teal', top: 'bk_cream' }); k.hang('art-space', 'w', 5.4, 5.05, { frame: w }); k.at('plant-snake', 1, 26.8, 0, { pot: 'glaze_oat' });
    },
    bed4(k) {
      k.note('The office. A writing desk under the pool window, shelves on the blank wall and a chair to think in.');
      k.at('rug-arches', 6.8, 41, N, { size: { w: 96, d: 120 } }); const d = k.wall('desk-writing-50', 'w', 9.8, { wood: w, metal: 'brass', gap: .15 }); k.on(d, 'lamp-desk', -1.5, .3, { enamel: 'enamel_mustard', rot: 20 }); k.on(d, 'book-stack', 1.5, .3, { one: 'bk_rust', top: 'bk_mustard' }); k.at('chair-office', 9.8, 42.9, W, { fabric: 'tweed_moss' });
      [39.4, 42.5].forEach((y, i) => { const b = k.wall('book-etagere-36', 's', y, { wood: w, metal: 'brass' }); k.on(b, 'book-stack', i ? .7 : -.7, 0, { surf: 3, one: 'bk_mustard', top: 'bk_teal' }); if (i) k.on(b, 'vase-trio', -.6, 0, { surf: 2, one: 'glaze_mustard', two: 'glaze_oat', three: 'glaze_clay' }); else k.on(b, 'plant-trailing-shelf', .5, 0, { surf: 4, pot: 'glaze_clay' }); k.on(b, 'book-stack', i ? -.6 : .6, 0, { surf: 1, one: 'bk_rust', top: 'bk_cream' }); }); k.at('chair-wood-lounge', 3.6, 44.2, 330, { wood: w, fabric: 'tweed_ivory' }); k.at('lamp-floor-tripod', 1.4, 45.2, E, { wood: w, shade: 'lamp_shade_linen' }); k.hang('art-hills', 'n', 42, 4.85, { frame: w }); k.at('plant-snake', 1.1, 36.4, 0, { pot: 'glaze_mustard' });
    },
    lanai(k) {
      k.note('A sofa and fire table in the shade beside the bay, and the table for six at the kitchen end.');
      k.at('patio-dining-set', 20.4, 51.9, N, { wood: 'wood_teak', metal: 'enamel_sage' }); k.at('patio-sofa', 34.6, 51, S, { fabric: 'outdoor_sage', wood: 'wood_teak' }); k.at('fire-table', 31.2, 51, S, { body: 'concrete_char' }); k.at('lounger-wood', 46.8, 57.2, W, { fabric: 'outdoor_sage', wood: 'wood_teak' }); k.at('grill-gas', 15.4, 57.9, N, { lid: 'appliance_black' });
    }
  } };
void S;
