import { E, N, W, S } from './kit.mjs';
// The future as 1969 drew it: curves, chrome, tangerine and white, nothing with a square corner if a round one exists.
export default { id: 'retrofuture', n: 'Retro-future', blurb: 'Curves, chrome and bold color, as the 1960s and 70s saw the future.', why: 'Furniture stands in circles in the middle of rooms, and walls stay clear. Tangerine, butter yellow and white do the talking, with chrome lamps like small space stations.',
  rooms: {
    foyer(k) { k.box([32.4, 42, 5, 18.1]); k.note('A wavy mirror and one glowing lamp on a donut table. That is the whole welcome.'); k.hang('mirror-wavy', 'w', 39.4, 5, { frame: 'enamel_tangerine' }); const d = k.at('side-donut', 37.9, 17.2, E, { lacquer: 'lac_mustard' }); k.on(d, 'lamp-table-capsule', 0, 0, { enamel: 'enamel_cream' }); k.at('rug-round', 35.85, 9.2, 0, { rug: 'rug_braid_blush' }); },
    gallery(k) { k.note('Two space posters face each other down the hall.'); k.hang('art-space', 's', 14.2, 4.85, { frame: 'black_metal' }); k.hang('art-space', 's', 16.8, 4.85, { frame: 'black_metal' }); k.hang('clock-wall', 'n', 23.4, 5, { case: 'enamel_teal', face: 'enamel_white' }); },
    living(k) {
      k.note('A conversation circle. The crescent sofa and two pod chairs ring a low capsule table in the middle of the room, and you can walk all the way round.');
      k.at('rug-orbit', 48.8, 6.4, 0, { size: { w: 108, d: 120 } }); const s = k.at('sofa-crescent', 51.4, 6.4, S, { fabric: 'boucle_tangerine' }); void s; const t = k.at('coffee-capsule', 47.9, 6.4, N, { lacquer: 'lac_white' }); k.on(t, 'plant-succulents', .7, 0, { pot: 'glaze_mustard' }); k.on(t, 'book-stack', -.7, 0, { one: 'bk_ink', top: 'bk_mustard' });
      k.at('chair-pod', 44.8, 3.5, 120, { fabric: 'vel_saffron', metal: 'chrome' }); k.at('chair-pod', 44.8, 9.3, 60, { fabric: 'vel_saffron', metal: 'chrome' }); k.at('lamp-floor-orbs', 54.7, 1.4, E, { metal: 'chrome' }); k.at('lamp-floor-orbs', 54.7, 11.3, E, { metal: 'chrome' }); const d = k.at('side-donut', 42.9, 1.2, E, { lacquer: 'lac_tomato' }); k.on(d, 'lamp-table-capsule', 0, 0, { enamel: 'enamel_cream' });
      for (const x of [46.6, 49.2, 51.8]) k.hang('art-space', 'w', x, 4.85, { frame: 'label_white' }); k.at('plant-snake', 40.6, 1.4, 0, { pot: 'glaze_white' });
    },
    dining(k) {
      k.note('A round red table, four chrome chairs, and a low cube shelf with the record player for dinner music.');
      k.at('rug-orbit', 26, 6.8, 0, { size: { w: 96, d: 96 } }); const t = k.at('table-round-4', 26, 6.8, 0, { top: 'lac_white', lacquer: 'lac_tomato', size: { w: 54, d: 54 } }); k.round(t, 'dining-chrome', [45, 135, 225, 315], { fabric: 'hide_cream', metal: 'chrome' }); k.on(t, 'vase-trio', 0, 0, { one: 'glaze_mustard', two: 'glaze_white', three: 'glaze_clay' });
      const b = k.wall('book-cube-58', 's', 6.8, { wood: 'lac_white', back: 'lac_tomato' }); k.on(b, 'turntable', -1.2, 0, { wood: 'glaze_white', label: 'enamel_tangerine' }); k.on(b, 'speaker-shelf', .6, 0, { wood: 'glaze_white' }); k.on(b, 'speaker-shelf', 1.8, 0, { wood: 'glaze_white' }); k.hang('mirror-wavy', 's', 6.8, 5.4, { frame: 'enamel_teal' }); k.at('plant-snake', 30.8, 2.3, 0, { pot: 'glaze_mustard' });
    },
    kitchen(k) { k.note('A white bistro table with two orange seats, like a good diner.'); const t = k.at('table-round-4', 27, 16.3, 0, { top: 'lac_white', lacquer: 'lac_white', size: { w: 40, d: 40 } }); k.round(t, 'dining-chrome', [90, 180], { fabric: 'vel_orange', metal: 'chrome' }); k.on(t, 'plant-succulents', 0, 0, { pot: 'glaze_white' }); k.hang('clock-wall', 'e', 28, 5.1, { case: 'enamel_teal', face: 'enamel_mustard' }); },
    family(k) {
      k.note('The curved sofa sits at an angle so it takes in the TV, the fire and the pool at once. Pods swing round to join in.');
      k.at('rug-shag', 26.6, 39.6, 0, { rug: 'rug_shag_cream', size: { w: 120, d: 132 } }); const m = k.wall('media-pill-68', 's', 40.4, { lacquer: 'lac_white', door: 'lac_tomato' }); k.on(m, 'tv-65', 0, .1); k.at('sofa-crescent', 28.2, 37.5, 225, { fabric: 'boucle_sky' }); const t = k.at('coffee-capsule', 25.9, 39.9, 45, { lacquer: 'lac_tomato' }); k.on(t, 'book-stack', 0, 0, { one: 'bk_mustard', top: 'bk_cream' });
      k.at('chair-pod', 30.2, 42.9, 295, { fabric: 'vel_orange', metal: 'chrome' }); k.at('chair-pod', 24.9, 44.2, 335, { fabric: 'vel_orange', metal: 'chrome' }); k.at('lamp-floor-orbs', 20.9, 45.6, N, { metal: 'chrome' }); k.at('speaker-tower', 21, 44.3, N, { wood: 'glaze_white', grille: 'grille_black' }); k.at('speaker-tower', 21, 36.5, N, { wood: 'glaze_white', grille: 'grille_black' }); k.built('plant-succulents', 35.75, 39.4, 4.75, S, { pot: 'glaze_mustard' });
      for (const x of [24.2, 26.6, 29]) k.at('stool-bar-swivel', x, 30.55, E, { fabric: 'vel_orange', metal: 'chrome' });
    },
    primary(k) {
      k.note('The bed is one long curve with its own shelves and lights. Shag underfoot, and a pod in the bay set like a cockpit over the pool.');
      k.at('rug-shag', 45.6, 38.2, N, { rug: 'rug_shag_tangerine', size: { w: 132, d: 144 } }); const b = k.wall('bed-king-orbit', 'n', 38.7, { lacquer: 'lac_white', fabric: 'velvet_ochre', bedding: 'bed_oat', sheets: 'bedding_white', accent: 'bed_clay' }); for (const x of [-3.467, 3.467]) k.on(b, 'lamp-table-capsule', x, 2.16, { enamel: 'enamel_tangerine' });
      const d = k.wall('book-cube-58', 'e', 42.5, { wood: 'lac_white', back: 'lac_powder' }); k.on(d, 'vase-trio', -1.5, 0, { one: 'glaze_mustard', two: 'glaze_white', three: 'glaze_clay' }); k.on(d, 'book-stack', 1.4, 0, { one: 'bk_ink', top: 'bk_rust' }); k.hang('mirror-wavy', 'e', 42.5, 5, { frame: 'enamel_mustard' });
      k.at('chair-pod', 41, 49.2, 165, { fabric: 'vel_saffron', metal: 'chrome' }); const q = k.at('side-donut', 43.5, 50.6, E, { lacquer: 'lac_tomato' }); k.on(q, 'plant-succulents', 0, 0, { pot: 'glaze_white' }); k.at('dog-bed-round', 39.8, 44.3, N, { fabric: 'teddy_white' });
    },
    bed2(k) {
      k.note('Listening lounge and guest room. The sofa folds out, the speakers aim at it, and the shag soaks up the echo. Lit by orbs, because there is no ceiling light.');
      k.at('rug-shag', 49.6, 18.4, N, { rug: 'rug_shag_charcoal', size: { w: 96, d: 120 } }); k.wall('sofa-sleeper', 'w', 49.6, { fabric: 'fabric_charcoal', wood: 'wood_dark' }); const m = k.wall('media-pill-68', 'e', 50.2, { lacquer: 'lac_butter', door: 'lac_white' }); k.on(m, 'turntable', 0, 0, { wood: 'glaze_white', label: 'enamel_red' }); for (const x of [46.4, 54]) k.at('speaker-tower', x, 14.2, W, { wood: 'glaze_white', grille: 'grille_black' });
      k.at('lamp-floor-orbs', 45.2, 22.9, E, { metal: 'chrome' }); k.at('lamp-floor-orbs', 54.6, 22.9, E, { metal: 'chrome' }); k.at('guitar-classical', 54.4, 16.2, S, { top: 'wood_spruce' }); k.hang('art-space', 'w', 48.4, 5, { frame: 'black_metal' }); k.hang('art-space', 'w', 50.8, 5, { frame: 'black_metal' });
    },
    bed3(k) {
      k.note('Office with a playful side: a white desk that looks into the room, and a wall screen with a console for breaks.');
      k.at('rug-orbit', 6.3, 26.6, 0, { size: { w: 96, d: 96 } }); const t = k.at('desk-stand-60', 6.3, 29, W, { top: 'lac_white', metal: 'steel_brushed' }); k.on(t, 'lamp-desk', 2, 0, { enamel: 'enamel_tangerine', rot: 200 }); k.on(t, 'book-stack', -1.9, 0, { one: 'bk_mustard', top: 'bk_ink' }); k.at('chair-office', 6.3, 30.9, E, { fabric: 'tweed_teal' });
      const c = k.wall('book-cube-58', 'n', 25.4, { wood: 'lac_white', back: 'lac_mustard' }); k.on(c, 'game-console', 1.4, 0, { shell: 'enamel_tangerine' }); k.hang('tv-55-wall', 'n', 25.4, 4.5, {}); k.at('chair-pod', 2, 26.2, 100, { fabric: 'vel_peacock', metal: 'chrome' });
    },
    bed4(k) {
      k.note('A bright spare bedroom with drum nightstands and one big round rug.');
      k.at('rug-round', 6.6, 40.8, 0, { rug: 'rug_braid_blush', size: { w: 108, d: 108 } }); k.wall('bed-queen-low', 's', 40.8, { wood: 'lac_white', bedding: 'bed_oat', sheets: 'bedding_white', accent: 'bed_clay' }); for (const y of [36.8, 44.8]) k.on(k.wall('night-drum', 's', y, { lacquer: 'lac_tomato', top: 'quartz' }), 'lamp-table-capsule', 0, 0, { enamel: 'enamel_cream' }); k.wall('dresser-tall-5', 'n', 41, { lacquer: 'lac_powder', top: 'quartz' }); k.hang('mirror-wavy', 'n', 44.4, 5, { frame: 'enamel_teal' }); k.at('plant-snake', 12.7, 45.3, 0, { pot: 'glaze_mustard' });
    },
    lanai(k) {
      k.note('Three sling loungers in a row facing the water, a fire table in the shade, and an orange dining set.');
      k.at('patio-dining-set', 20.4, 51.9, N, { wood: 'wood_ash', metal: 'enamel_tangerine' }); for (const x of [42.5, 45.2, 47.9]) k.at('lounger-sling', x, 57.2, W, { fabric: 'outdoor_coral', metal: 'enamel_white' }); k.at('patio-sofa', 34.6, 51, S, { fabric: 'outdoor_canvas', wood: 'wood_ash' }); k.at('fire-table', 31.2, 51, S, { body: 'terrazzo' });
    }
  } };
