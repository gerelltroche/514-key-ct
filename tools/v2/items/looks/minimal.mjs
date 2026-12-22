import { E, N, W, S } from './kit.mjs';
// Few pieces, each with air round it. Oak, oat and white, one dark line per room.
export default { id: 'minimal', n: 'Minimalist', blurb: 'Few pieces, plain shapes, pale and quiet colors.', why: 'Every room has one job and only the pieces that do it. Walls are mostly left alone, floors stay open, and the color comes from oak and daylight.',
  rooms: {
    foyer(k) { k.box([32.4, 42, 5, 18.1]); k.note('Nothing to walk around. One round rug under the chandelier.'); k.at('rug-round', 35.85, 9, 0, { rug: 'rug_braid_sand', size: { w: 60, d: 60 } }); },
    gallery(k) { k.note('A slim console and a round mirror for keys and a last look.'); const c = k.wall('console-arch', 's', 15.5, { body: 'wood_oak' }); k.on(c, 'vase-branches', 1.4, 0, { glaze: 'glaze_white' }); k.on(c, 'lamp-table-capsule', -1.5, 0, { enamel: 'enamel_white' }); k.hang('mirror-round', 's', 15.5, 5, { frame: 'wood_oak' }); k.hang('art-dog-line', 'n', 23.4, 4.85, { frame: 'wood_oak' }); },
    living(k) {
      k.note('The sofa sits on the long wall and looks out of the arched window. One chair, one table, two lamps because this room has no ceiling light.');
      k.at('rug-wool', 49.6, 7.4, 90, { rug: 'rug_wool_oat' }); const s = k.wall('sofa-low-3', 'w', 49.6, { fabric: 'boucle_ivory' }); k.soft(s, 'pillow-pair', -1.9, .3, { back: 'cloth_oat', front: 'cloth_charcoal' });
      const t = k.at('coffee-plinth', 49.6, 6.4, E, { top: 'plaster_white' }); k.on(t, 'tray-coffee-table', 0, 0, { wood: 'wood_oak', glaze: 'glaze_white' }); k.at('chair-sling', 53.7, 5.4, 300, { fabric: 'hide_cream', wood: 'wood_oak' });
      k.at('lamp-floor-tripod', 54.5, 11.1, E, { wood: 'wood_oak', shade: 'lamp_shade_linen' }); k.at('lamp-floor-reading', 44.8, 11.3, E, { metal: 'black_metal' }); k.hang('art-hills', 'w', 49.6, 4.9, { frame: 'black_metal' }); k.at('plant-fig-tree', 41.3, 2, 0, { pot: 'glaze_white' });
    },
    dining(k) {
      k.note('An oak table under the chandelier, four chairs, and a bench that slides away on the street side.');
      const t = k.at('table-dining-6', 26, 6.8, N, { wood: 'wood_oak' }); k.chairs(t, 'dining-slat', [['f', -1.4], ['f', 1.4], ['b', -1.4], ['b', 1.4]], { wood: 'wood_oak', fabric: 'fabric_cream' }); k.on(t, 'vase-branches', .4, 0, { glaze: 'glaze_white' });
      k.hang('art-stones', 's', 6.8, 4.85, { frame: 'wood_oak' });
    },
    kitchen(k) { k.note('A bench on the wall and a small round table under the lamp. Two chairs are enough on weekdays, and the path from the dining room to the stove stays wide.'); k.wall('bench-entry', 'e', 27, { wood: 'wood_oak', fabric: 'fabric_beige' }); const t = k.at('table-round-4', 27, 16.15, 0, { top: 'lac_white', lacquer: 'lac_white', size: { w: 40, d: 40 } }); k.round(t, 'dining-slat', [90, 180], { wood: 'wood_oak', fabric: 'fabric_gray' }); k.on(t, 'plant-succulents', 0, 0, { pot: 'glaze_white' }); },
    family(k) {
      k.note('The sectional faces the fireplace, with the TV on the built-in shelf beside it at seated eye height. The way from the front door to the pool stays completely open.');
      k.at('rug-wool', 26.6, 39.4, 0, { rug: 'rug_wool_stone', size: { w: 108, d: 132 } }); const s = k.wall('sectional-right', 's', 38.9, { fabric: 'fabric_gray', wood: 'wood_oak' }); k.soft(s, 'pillow-pair', -1.3, .2, { back: 'cloth_white', front: 'cloth_oat', surf: 1 }); k.soft(s, 'throw-folded', 0, -1.2, { knit: 'knit_cream' });
      const t = k.at('coffee-plinth', 26.3, 37.9, 0, { top: 'wood_oak' }); k.on(t, 'book-stack', 0, 0, { one: 'bk_cream', top: 'bk_ink' }); k.at('chair-barrel', 29.6, 42.6, 320, { fabric: 'boucle_ivory' });
      k.hang('art-gallery', 's', 38.9, 5.1, { frame: 'wood_oak' }); k.built('tv-55', 35.35, 44.42, 2.84, 306); k.at('plant-fig-tree', 21.7, 44.75, 0, { pot: 'glaze_white' });
      for (const x of [24.2, 26.5, 28.8]) k.at('stool-bar-wood', x, 30.5, E, { wood: 'wood_oak', fabric: 'hide_cream' });
    },
    primary(k) {
      k.note('The bed looks straight out to the pool, with the fire on one side. A low frame keeps the view clear from the door.');
      k.at('rug-wool', 45.2, 36, 0, { rug: 'rug_wool_oat', size: { w: 120, d: 96 } }); const b = k.wall('bed-queen-low', 'e', 45.2, { wood: 'wood_oak', bedding: 'bed_oat', sheets: 'bedding_white', accent: 'bed_oat' });
      const l = k.wall('night-nook', 'e', 41.4, { wood: 'wood_oak', drawer: 'lac_white' }), r = k.wall('night-nook', 'e', 49, { wood: 'wood_oak', drawer: 'lac_white' }); for (const n of [l, r]) k.on(n, 'lamp-table-capsule', 0, .1, { enamel: 'enamel_white' }); void b;
      const d = k.wall('dresser-cane-6', 'n', 38.4, { wood: 'wood_oak', cane: 'cane_white', metal: 'black_metal' }); k.on(d, 'vase-trio', -1.7, 0, { one: 'glaze_white', two: 'glaze_oat', three: 'glaze_white' }); k.hang('mirror-round', 'n', 38.4, 5, { frame: 'wood_oak' });
      k.at('chair-barrel', 41.4, 49.3, 200, { fabric: 'boucle_ivory' }); k.at('dog-bed-large', 47.4, 44.7, E, { fabric: 'teddy_oat' });
    },
    bed2(k) {
      k.note('Guest room and music corner. The twin bed is a daybed most of the year, and the instruments stay out where they get played. Lamps do all the lighting here.');
      const b = k.wall('bed-twin-slat', 'w', 53.2, { wood: 'wood_oak', bedding: 'bedding_white', sheets: 'bedding_white', accent: 'bed_oat' }); void b; k.at('rug-wool', 48.6, 18.6, 0, { rug: 'rug_wool_sage', size: { w: 72, d: 96 } }); const n = k.wall('night-nook', 'w', 50.3, { wood: 'wood_oak', drawer: 'lac_white' }); k.on(n, 'lamp-table-turned', 0, 0, { wood: 'wood_oak', shade: 'lamp_shade_linen' });
      k.at('chair-sling', 48.4, 19.3, 330, { fabric: 'hide_cream', wood: 'wood_oak' }); k.at('cello', 46, 15.2, 200); k.at('guitar-classical', 48.6, 14.6, W, { top: 'wood_spruce' }); k.at('lamp-floor-arc', 44.6, 21.9, 20, { metal: 'black_metal', stone: 'marble_white' }); k.hang('shelf-wall', 'e', 51.6, 4.9, { wood: 'wood_oak', metal: 'black_metal' }); k.hang('art-dog-line', 'w', 47.6, 4.85, { frame: 'wood_oak' });
    },
    bed3(k) {
      k.note('The office. The desk faces the door with the window to one side, so there is no glare on the screen.');
      k.at('rug-wool', 6.2, 26.6, 0, { rug: 'rug_wool_oat', size: { w: 96, d: 96 } }); const d = k.at('desk-stand-60', 4.2, 26.4, S, { top: 'wood_oak', metal: 'lac_white' }); k.on(d, 'lamp-desk', 2, .1, { enamel: 'enamel_white', rot: 20 }); k.at('chair-office', 2.2, 26.4, N, { fabric: 'tweed_smoke' }); k.on(d, 'book-stack', -1.9, .3, { one: 'bk_cream', top: 'bk_ink' });
      const b = k.wall('book-etagere-36', 'n', 26.2, { wood: 'wood_oak', metal: 'black_metal' }); k.on(b, 'book-stack', -.6, 0, { surf: 3, one: 'bk_cream', top: 'bk_ink' }); k.on(b, 'vase-trio', .6, 0, { surf: 2, one: 'glaze_white', two: 'glaze_oat', three: 'glaze_white' }); k.at('plant-snake', 1.2, 31.2, 0, { pot: 'glaze_white' }); k.hang('art-hills', 'w', 5.6, 4.85, { frame: 'wood_oak' });
    },
    bed4(k) {
      k.note('A calm spare bedroom: bed on the quiet wall, closet doors free to open.');
      k.at('rug-wool', 6.4, 40.8, 0, { rug: 'rug_wool_stone', size: { w: 96, d: 120 } }); k.wall('bed-queen-low', 's', 41.4, { wood: 'wood_oak', bedding: 'bed_sage', sheets: 'bedding_white', accent: 'bed_oat' }); for (const y of [37.6, 45.2]) k.on(k.wall('night-nook', 's', y, { wood: 'wood_oak', drawer: 'lac_white' }), 'lamp-table-turned', 0, 0, { wood: 'wood_oak', shade: 'lamp_shade_linen' });
      k.wall('dresser-cane-6', 'n', 42, { wood: 'wood_oak', cane: 'cane_white', metal: 'black_metal' }); k.hang('mirror-round', 'n', 42, 5, { frame: 'wood_oak' });
    },
    lanai(k) {
      k.note('A table for six by the kitchen side and two loungers in the sun. The view from the family room is left empty.');
      k.at('patio-dining-set', 20, 51.8, N, { wood: 'wood_teak', metal: 'black_metal' }); k.at('lounger-wood', 45.8, 57.2, W, { fabric: 'outdoor_canvas', wood: 'wood_teak' }); k.at('lounger-wood', 42.4, 57.2, W, { fabric: 'outdoor_canvas', wood: 'wood_teak' });
    }
  } };
