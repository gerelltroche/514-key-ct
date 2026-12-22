import { E, N, W, S } from './kit.mjs';
// Light wood, woven things, white covers that wash. Blue comes in small amounts: a stripe, a lamp, a vase.
const o = 'wood_oak', L = 'lamp_shade_linen';
export default { id: 'coastal', n: 'Coastal', blurb: 'Light woods, woven textures, white and sea colors.', why: 'Seats turn toward the pool and the windows instead of toward a wall. Covers are washable, rugs are jute, and there is always a chair you can sit in with wet hair.',
  rooms: {
    foyer(k) { k.box([32.4, 42, 5, 18.1]); k.note('A small console with a blue lamp, and a jute round under the chandelier.'); const c = k.wall('console-arch', 'w', 38.95, { body: 'lac_white', size: { w: 44 } }); k.on(c, 'lamp-table-ribbed', -1.1, -.13, { glaze: 'glaze_sea', shade: L }); k.on(c, 'vase-trio', .8, 0, { one: 'glaze_white', two: 'glaze_sea', three: 'glaze_oat' }); k.hang('mirror-round', 'w', 39.3, 5.2, { frame: o }); k.at('rug-round', 35.85, 9.2, 0, { rug: 'rug_braid_sand' }); },
    gallery(k) { k.note('A bench for bags and sandals with a basket beside it.'); k.wall('bench-entry', 's', 16.2, { wood: o, fabric: 'stripe_ticking' }); k.at('basket-throw', 33.3, 13.2, N, { weave: 'rush_natural', knit: 'knit_sea' }); k.hang('art-shore', 's', 16, 4.85, { frame: 'label_white' }); k.hang('art-botanical-pair', 'n', 23.4, 4.85, { frame: o }); },
    living(k) {
      k.note('A morning room with no sofa: four rattan chairs round one table, so everyone faces everyone. A palm fills the corner by the window.');
      k.at('rug-round', 50, 6.3, 0, { rug: 'rug_braid_sand', size: { w: 108, d: 108 } }); const t = k.at('coffee-plinth', 50, 6.3, E, { top: 'travertine' }); k.on(t, 'tray-coffee-table', 0, 0, { wood: 'wood_ash', glaze: 'glaze_sea' }); const C = k.round(t, 'chair-rattan', [45, 135, 225, 315], { wood: 'rattan_pole', fabric: 'fabric_cream', tuck: -1.1 }); void C;
      const c = k.wall('console-arch', 'n', 6.3, { body: 'lac_white' }); k.on(c, 'lamp-table-ribbed', -1.7, -.13, { glaze: 'glaze_white', shade: L }); k.on(c, 'lamp-table-ribbed', 1.7, -.13, { glaze: 'glaze_white', shade: L }); k.on(c, 'vase-trio', 0, 0, { one: 'glaze_sea', two: 'glaze_white', three: 'glaze_oat' }); k.hang('mirror-round', 'n', 6.3, 5.35, { frame: o });
      k.at('lamp-floor-tripod', 44.4, 11.3, E, { wood: 'wood_ash', shade: L }); k.hang('art-shore', 'w', 49.6, 4.85, { frame: 'label_white' }); k.at('plant-palm', 42.4, 3.1, 0, { pot: 'rush_natural' });
    },
    dining(k) {
      k.note('A long oak table that seats six every day and eight when family comes. Nothing else in the way.');
      k.at('rug-jute', 26, 6.6, 0, { rug: 'rug_jute_pale', size: { w: 102, d: 126 } }); const t = k.at('table-dining-8', 26, 6.6, N, { wood: o, size: { w: 80, d: 38 } }); k.chairs(t, 'dining-slat', [['f', -2.1], ['f', 0], ['f', 2.1], ['b', -2.1], ['b', 0], ['b', 2.1]], { wood: o, fabric: 'fabric_blue' }); k.on(t, 'vase-branches', 0, 0, { glaze: 'glaze_sea' }); k.on(t, 'candle-holders', -1.6, 0, { metal: 'black_metal', wax: 'wax_ivory' }); k.hang('art-shore', 's', 6.6, 4.85, { frame: o }); k.at('plant-fig-tree', 30.3, 2.8, 0, { pot: 'glaze_white' });
    },
    kitchen(k) { k.note('A cushioned bench on the wall, a round table and two chairs: the easiest breakfast spot to clean around.'); k.wall('bench-entry', 'e', 27, { wood: o, fabric: 'stripe_ticking' }); const t = k.at('table-round-4', 27, 16.15, 0, { top: o, lacquer: 'lac_white', size: { w: 40, d: 40 } }); k.round(t, 'dining-slat', [90, 180], { wood: o, fabric: 'fabric_cream' }); k.on(t, 'vase-trio', 0, 0, { one: 'glaze_sea', two: 'glaze_white', three: 'glaze_white' }); k.hang('art-botanical-pair', 'e', 27.4, 4.9, { frame: 'label_white' }); },
    family(k) {
      k.note('The big sectional has its back to the kitchen and looks out through the pool doors, with the fire on the right and the TV in the corner. Both ways through the room stay open.');
      k.at('rug-jute', 27, 39.7, N, { rug: 'rug_jute', size: { w: 108, d: 144 } }); const s = k.at('sectional-right', 27, 36.6, W, { fabric: 'fabric_cream', wood: o }); k.soft(s, 'pillow-pair', -1.4, .2, { back: 'cloth_sea', front: 'cloth_white', surf: 1 }); k.soft(s, 'throw-folded', 0, -1.1, { knit: 'knit_sea' });
      const t = k.at('coffee-plinth', 28.9, 39.7, E, { top: 'wood_oak' }); k.on(t, 'tray-coffee-table', 0, 0, { wood: 'wood_ash', glaze: 'glaze_white' }); k.at('chair-rattan', 25.2, 43.6, 10, { wood: 'rattan_pole', fabric: 'stripe_ticking' }); k.at('pouf-leather', 30.2, 42.8, 0, { fabric: 'hide_cream' });
      k.built('tv-55', 35.35, 44.42, 2.84, 306); k.at('plant-fig-tree', 21.7, 44.7, 0, { pot: 'rush_natural' }); k.at('basket-throw', 21.1, 37.2, N, { weave: 'rush_natural', knit: 'knit_cream' }); k.hang('art-shore', 's', 39.6, 4.85, { frame: 'label_white' }); for (const x of [23.9, 26.1, 28.3]) k.at('stool-bar-woven', x, 30.4, E, { fabric: 'st_weave', wood: o });
    },
    primary(k) {
      k.note('A light four-poster facing the fire, a bench at its foot, and two chairs in the bay for coffee over the pool.');
      k.at('rug-stripe', 46, 38.2, N, { size: { w: 126, d: 144 } }); k.wall('bed-king-canopy', 'n', 38.2, { wood: o, fabric: 'fabric_cream', bedding: 'bedding_white', sheets: 'bed_sky', accent: 'bed_oat' }); for (const y of [33.7, 42.7]) k.on(k.wall('night-nook', 'n', y, { wood: o, drawer: 'lac_powder' }), 'lamp-table-ribbed', 0, 0, { glaze: 'glaze_sea', shade: L }); k.at('bench-entry', 43.9, 38.2, S, { wood: o, fabric: 'fabric_beige' });
      const d = k.wall('dresser-cane-6', 'e', 45.8, { wood: o, cane: 'cane_natural', metal: 'nickel' }); k.on(d, 'vase-branches', -1.7, 0, { glaze: 'glaze_white' }); k.on(d, 'book-stack', 1.6, 0, { one: 'bk_teal', top: 'bk_cream' }); k.hang('mirror-arch', 'e', 42.1, 3.6, { frame: o });
      k.at('chair-rattan', 40.05, 49.2, 175, { wood: 'rattan_pole', fabric: 'fabric_blue' }); k.at('chair-rattan', 42.85, 49.2, 185, { wood: 'rattan_pole', fabric: 'fabric_blue' }); k.at('dog-bed-large', 39.9, 44.3, N, { fabric: 'teddy_oat' });
    },
    bed2(k) {
      k.note('Guest room. The cane bed faces the long wall, there are drawers for a week, and a guitar for the evenings. Three lamps, since the ceiling has none.');
      k.at('rug-wool', 50, 18.6, 0, { rug: 'rug_wool_oat', size: { w: 108, d: 96 } }); k.wall('bed-queen-cane', 'e', 50, { wood: o, cane: 'cane_white', bedding: 'bed_sky', sheets: 'bedding_white', accent: 'bed_ink' }); for (const x of [46.2, 53.8]) k.on(k.wall('night-nook', 'e', x, { wood: o, drawer: 'lac_white' }), 'lamp-table-ribbed', 0, 0, { glaze: 'glaze_white', shade: L });
      const d = k.wall('dresser-cane-6', 'w', 49.2, { wood: o, cane: 'cane_natural', metal: 'nickel' }); k.on(d, 'vase-trio', -1.8, 0, { one: 'glaze_sea', two: 'glaze_white', three: 'glaze_oat' }); k.hang('mirror-round', 'w', 49.2, 5, { frame: o }); k.at('guitar-classical', 53.2, 22.9, 330, { top: 'wood_spruce' }); k.at('lamp-floor-tripod', 45.2, 22.7, E, { wood: 'wood_ash', shade: L });
    },
    bed3(k) {
      k.note('A room for kids or cousins: two twin beds, a soft mat to play on, a basket for toys.');
      k.wall('bed-twin-slat', 'e', 10.9, { wood: 'lac_white', bedding: 'bed_sky', sheets: 'bedding_white', accent: 'bed_ink' }); k.wall('bed-twin-slat', 'w', 2.3, { wood: 'lac_white', bedding: 'bed_sky', sheets: 'bedding_white', accent: 'bed_ink' }); k.on(k.wall('night-nook', 'w', 5.2, { wood: o, drawer: 'lac_powder' }), 'lamp-table-turned', 0, 0, { wood: 'wood_ash', shade: L }); k.on(k.wall('night-nook', 'e', 8, { wood: o, drawer: 'lac_powder' }), 'lamp-table-turned', 0, 0, { wood: 'wood_ash', shade: L }); k.at('play-mat', 6.7, 28, 0, { fabric: 'cloth_sea' }); k.at('dog-toy-basket', 7.4, 31.5, E, { weave: 'rush_natural' }); k.hang('art-dog-line', 'w', 7.9, 4.85, { frame: o });
    },
    bed4(k) {
      k.note('The office, with the desk under the window that looks at the pool, and a chair for reading.');
      k.at('rug-jute', 7, 41, N, { rug: 'rug_jute_pale', size: { w: 96, d: 120 } }); const d = k.wall('desk-writing-50', 'w', 9.6, { wood: o, metal: 'nickel', gap: .15 }); k.on(d, 'lamp-desk', -1.5, .3, { enamel: 'enamel_teal', rot: 20 }); k.on(d, 'book-stack', 1.5, .3, { one: 'bk_teal', top: 'bk_cream' }); k.at('chair-office', 9.6, 42.9, W, { fabric: 'tweed_teal' });
      [39.3, 42.4].forEach((y, i) => { const b = k.wall('book-etagere-36', 's', y, { wood: o, metal: 'lac_white' }); k.on(b, 'book-stack', i ? .7 : -.7, 0, { surf: 3, one: 'bk_teal', top: 'bk_cream' }); if (i) k.on(b, 'vase-trio', -.6, 0, { surf: 2, one: 'glaze_sea', two: 'glaze_white', three: 'glaze_oat' }); else k.on(b, 'plant-trailing-shelf', .5, 0, { surf: 4, pot: 'glaze_white' }); k.on(b, 'book-stack', i ? -.6 : .6, 0, { surf: 1, one: 'bk_cream', top: 'bk_teal' }); }); k.at('chair-rattan', 3.6, 44.2, 330, { wood: 'rattan_pole', fabric: 'fabric_cream' }); k.at('lamp-floor-tripod', 1.2, 45.3, E, { wood: 'wood_ash', shade: L }); k.hang('art-shore', 'n', 41.8, 4.85, { frame: 'label_white' }); k.at('plant-snake', 1.1, 36.4, 0, { pot: 'glaze_sea' });
    },
    lanai(k) {
      k.note('The room you will use most: dinner for six at one end, a sofa in the shade, two loungers in the sun.');
      k.at('patio-dining-set', 20.4, 51.9, N, { wood: 'wood_teak', metal: 'enamel_white' }); k.at('patio-sofa', 34.6, 51, S, { fabric: 'outdoor_canvas', wood: 'wood_teak' }); k.at('chair-rattan', 30.6, 53.6, 60, { wood: 'rattan_pole', fabric: 'stripe_ticking' }); for (const x of [43.4, 46.8]) k.at('lounger-wood', x, 57.2, W, { fabric: 'outdoor_navy', wood: 'wood_teak' }); k.at('planter-trio', 34.8, 56.4, W, { pot: 'glaze_white' });
    }
  } };
