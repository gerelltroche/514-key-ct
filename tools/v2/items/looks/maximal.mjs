import { E, N, W, S } from './kit.mjs';
// Layers: velvet, pattern, a wall of books, pictures in groups. Greens and plums hold it together; brass repeats in every room.
const M = 'brass';
export default { id: 'maximal', n: 'Maximalist', blurb: 'Rich color, pattern and velvet, and plenty of it.', why: 'More of everything, but in order: one patterned rug and two or three strong colors to a room, seats turned toward each other, and lamps at every height. Green, plum and brass run through the whole house.',
  rooms: {
    foyer(k) { k.box([32.4, 42, 5, 18.1]); k.note('A big sideboard with a lamp and flowers greets you, under a bold picture.'); const c = k.wall('console-arch', 'w', 38.95, { body: 'lac_forest', size: { w: 44 } }); k.on(c, 'lamp-table-pleated', -1.1, -.2, { glaze: 'glaze_plum' }); k.on(c, 'vase-trio', .9, 0, { one: 'glaze_emerald', two: 'glaze_mustard', three: 'glaze_plum' }); k.at('rug-round', 35.85, 9.2, 0, { rug: 'rug_braid_navy' }); },
    gallery(k) { k.note('The hall is hung like a picture gallery, with a long runner to lead you to the pool.'); k.at('rug-runner', 34.6, 23.4, 0, { size: { w: 36, d: 144 } }); const s = k.wall('sideboard-fan-66', 's', 15.5, { lacquer: 'lac_plum', metal: M }); k.on(s, 'lamp-table-ribbed', -2, 0, { glaze: 'glaze_emerald', shade: 'lamp_shade_color' }); k.on(s, 'candle-holders', 1.9, 0, { metal: M, wax: 'wax_ivory' }); k.on(s, 'book-stack', .8, 0, { one: 'bk_teal', top: 'bk_rust' }); k.hang('art-gallery', 's', 15.5, 5.45, { frame: 'brass' }); k.hang('art-bouquet', 'n', 23.4, 4.9, { frame: 'gilt' }); },
    living(k) {
      k.note('A library. Books cover the long wall, a velvet sofa has its back to the arched window, and two wing chairs sit across from it for talking or reading.');
      k.at('rug-bloom', 47.9, 6.1, N, { size: { w: 108, d: 144 } }); const s = k.at('sofa-buttoned', 47.6, 2.02, W, { fabric: 'vel_forest', wood: 'wood_dark' }); k.soft(s, 'pillow-mix', .6, .3, { one: 'cloth_plum', two: 'cloth_mustard', three: 'cloth_terracotta' });
      const t = k.at('coffee-hoop', 47.6, 6.1, E, { metal: M, top: 'marble_green' }); k.on(t, 'book-stack', -.7, .3, { one: 'bk_rust', top: 'bk_teal' }); k.on(t, 'candle-holders', .8, -.2, { metal: M, wax: 'wax_clay' });
      for (const x of [45.1, 50.1]) k.at('chair-wing', x, 11, E, { fabric: 'print_garden', trim: 'vel_saffron', wood: 'wood_dark' }); const d = k.at('side-donut', 47.6, 11, E, { lacquer: 'lac_mustard' }); k.on(d, 'lamp-table-ribbed', 0, 0, { glaze: 'glaze_ink', shade: 'lamp_shade_color' });
      for (const y of [2.43, 6.03, 9.63]) k.wall('book-library-40', 'n', y, { lacquer: 'lac_forest' }); const l = k.at('side-donut', 43.1, 2.6, E, { lacquer: 'lac_plum' }); k.on(l, 'lamp-table-pleated', 0, 0, { glaze: 'glaze_emerald' });
      k.hang('art-gallery', 'w', 47.6, 5.7, { frame: 'brass' }); k.at('plant-fig-tree', 40.9, 1.6, 0, { pot: 'glaze_plum' });
    },
    dining(k) {
      k.note('Six velvet chairs round a long table on a deep blue rug, with a bar cart in reach. Leave the leaf in for parties.');
      k.at('rug-wool', 26, 6.7, 0, { rug: 'rug_wool_ink', size: { w: 108, d: 126 } }); const t = k.at('table-dining-8', 26, 6.6, N, { wood: 'wood_dark', size: { w: 80, d: 38 } }); k.chairs(t, 'dining-velvet', [['f', -2.15], ['f', 0], ['f', 2.15], ['b', -2.15], ['b', 0], ['b', 2.15]], { fabric: 'vel_plum' }); k.on(t, 'vase-branches', 0, 0, { glaze: 'glaze_emerald' }); k.on(t, 'candle-holders', -1.8, 0, { metal: M, wax: 'wax_ivory' }); k.on(t, 'candle-holders', 1.8, 0, { metal: M, wax: 'wax_ivory' });
      const b = k.wall('bar-cart', 's', 10.6, { metal: M }); k.on(b, 'vase-trio', .5, 0, { one: 'glaze_plum', two: 'glaze_mustard', three: 'glaze_emerald' }); k.hang('mirror-wavy', 's', 10.6, 5, { frame: 'brass' }); k.hang('art-bold', 's', 5.6, 4.95, { frame: 'brass' }); k.at('plant-snake', 30.9, 2.2, 0, { pot: 'glaze_plum' }); k.at('plant-snake', 21, 2.2, 0, { pot: 'glaze_plum' });
    },
    kitchen(k) { k.note('A velvet bench against the wall and a marble bistro table, like a corner in a good restaurant.'); k.wall('bench-bed-end', 'e', 27.6, { fabric: 'vel_forest', metal: M }); const t = k.at('table-round-4', 27.6, 16.5, 0, { top: 'marble_green', lacquer: 'lac_black', size: { w: 40, d: 40 } }); k.round(t, 'dining-velvet', [90, 180], { fabric: 'vel_saffron' }); k.on(t, 'vase-trio', 0, 0, { one: 'glaze_plum', two: 'glaze_white', three: 'glaze_emerald' }); k.hang('art-botanical-pair', 'e', 28.6, 4.85, { frame: 'brass' }); k.built('plant-trailing-shelf', 30.9, 23.4, 3.12, S, { pot: 'glaze_emerald' }); },
    family(k) {
      k.note('A round of seats in front of the fire: a long sofa with its back to the kitchen, two low chairs across from it by the pool doors, and a velvet stool to pull up. The TV stands in the corner by the mantel.');
      k.at('rug-orbit', 26.6, 39.8, N, { size: { w: 108, d: 144 } }); const s = k.at('sofa-buttoned', 27.6, 35.7, W, { fabric: 'vel_ruby', wood: 'wood_dark' }); k.soft(s, 'pillow-mix', -.8, .3, { one: 'cloth_mustard', two: 'cloth_plum', three: 'cloth_tangerine' }); k.soft(s, 'throw-folded', 1.9, 0, { knit: 'knit_mustard', rot: 90 });
      const t = k.at('coffee-hoop', 27.6, 39.6, E, { metal: M, top: 'marble_green' }); k.on(t, 'tray-coffee-table', 0, 0, { wood: 'wood_dark', glaze: 'glaze_plum' }); for (const x of [25.8, 29]) k.at('chair-slipper', x, 43.3, x < 27 ? 10 : 350, { fabric: 'vel_peacock', trim: 'vel_saffron', wood: 'wood_dark' }); k.at('ottoman-round', 31.4, 40.6, E, { fabric: 'vel_saffron', wood: 'wood_dark' });
      const b = k.wall('sideboard-fan-66', 's', 38.6, { lacquer: 'lac_forest', metal: M }); k.on(b, 'lamp-table-pleated', -1.9, 0, { glaze: 'glaze_plum' }); k.on(b, 'lamp-table-pleated', 1.9, 0, { glaze: 'glaze_plum' }); k.on(b, 'vase-trio', 0, 0, { one: 'glaze_mustard', two: 'glaze_emerald', three: 'glaze_clay' }); k.hang('art-bold', 's', 38.6, 5.35, { frame: 'brass' });
      k.built('tv-55', 35.35, 44.42, 2.84, 306); k.at('plant-fig-tree', 21.7, 44.75, 0, { pot: 'glaze_plum' }); k.at('plant-snake', 21, 34.3, 0, { pot: 'glaze_emerald' }); for (const y of [38.4, 40.8]) k.built('candle-holders', 35.75, y, 4.75, S, { metal: M, wax: 'wax_ivory' });
      for (const x of [24.2, 26.6, 29]) k.at('stool-bar-swivel', x, 30.55, E, { fabric: 'vel_peacock', metal: M });
    },
    primary(k) {
      k.note('A tall scalloped bed facing the fire, a bench at its foot, and a reading corner in the bay with its own lamp.');
      k.at('rug-bloom', 46, 38.2, N, { size: { w: 132, d: 144 } }); k.wall('bed-king-scallop', 'n', 38.2, { fabric: 'velvet_emerald', bedding: 'bed_blush', sheets: 'bedding_white', accent: 'bed_clay' }); for (const y of [33.6, 42.8]) k.on(k.wall('night-drum', 'n', y, { lacquer: 'lac_plum', top: 'marble_green' }), 'lamp-table-pleated', 0, 0, { glaze: 'glaze_mustard' }); k.at('bench-bed-end', 43.5, 38.2, S, { fabric: 'vel_ruby', metal: M });
      const d = k.wall('dresser-tall-5', 'e', 46.4, { lacquer: 'lac_forest', top: 'marble_green' }); k.on(d, 'vase-trio', 0, 0, { one: 'glaze_plum', two: 'glaze_mustard', three: 'glaze_white' }); k.hang('mirror-arch', 'e', 43.2, 3.6, { frame: 'brass' });
      const c = k.at('chair-wing', 41.3, 47.7, 185, { fabric: 'print_garden', trim: 'vel_saffron', wood: 'wood_dark' }); void c; k.at('ottoman-round', 41.2, 50.55, E, { fabric: 'vel_blush', wood: 'wood_dark' }); k.at('lamp-floor-orbs', 43.9, 51.1, E, { metal: M }); k.at('dog-bed-round', 39.8, 44.4, N, { fabric: 'teddy_white' });
    },
    bed2(k) {
      k.note('Guest room like a small hotel: cane bed, patterned rug, two lamps and a chair for the suitcase.');
      k.at('rug-arches', 49.4, 18.4, 0, { size: { w: 108, d: 108 } }); k.wall('bed-queen-cane', 'w', 49.6, { wood: 'wood_dark', cane: 'cane_dark', bedding: 'bedding_white', sheets: 'bed_oat', accent: 'bed_ink' }); for (const x of [45.8, 53.4]) k.on(k.wall('night-drum', 'w', x, { lacquer: 'lac_tomato', top: 'marble_green' }), 'lamp-table-ribbed', 0, 0, { glaze: 'glaze_ink', shade: 'lamp_shade_color' });
      const d = k.wall('dresser-tall-5', 'e', 47.4, { lacquer: 'lac_navy', top: 'marble_green' }); k.on(d, 'plant-trailing-shelf', .5, 0, { pot: 'glaze_mustard' }); k.at('chair-slipper', 53.8, 15.1, 160, { fabric: 'print_garden', trim: 'vel_blush', wood: 'wood_dark' }); k.at('lamp-floor-orbs', 51.4, 14.2, E, { metal: M }); k.hang('art-botanical-pair', 'e', 52.4, 5.5, { frame: 'brass' });
    },
    bed3(k) {
      k.note('Office and library: the desk looks into the room, with books behind and a chair for a second person.');
      k.at('rug-orbit', 6.4, 26.6, 0, { size: { w: 96, d: 108 } }); const t = k.at('desk-writing-50', 6.4, 28.8, W, { wood: 'wood_dark', metal: M }); k.on(t, 'lamp-desk', 1.5, .1, { enamel: 'enamel_mustard', rot: 20 }); k.on(t, 'book-stack', -1.5, .2, { one: 'bk_rust', top: 'bk_teal' }); k.at('chair-office', 6.4, 30.7, E, { fabric: 'tweed_rust' });
      for (const y of [23.6, 27.2]) k.wall('book-library-40', 'n', y, { lacquer: 'lac_navy' }); k.at('chair-slipper', 3.5, 24.3, 150, { fabric: 'vel_ruby', trim: 'vel_blush', wood: 'wood_dark' }); k.hang('art-bold', 'w', 6.4, 4.9, { frame: 'brass' }); k.at('plant-snake', 1.1, 27.4, 0, { pot: 'glaze_plum' });
    },
    bed4(k) {
      k.note('Music and movie den. A sofa bed for guests, records on the long wall, the cello and guitar in the corner.');
      k.at('rug-orbit', 6.4, 40.9, 0, { size: { w: 108, d: 108 } }); const s = k.wall('sofa-sleeper', 's', 40.9, { fabric: 'tweed_teal', wood: 'wood_dark' }); k.soft(s, 'pillow-mix', .6, .25, { one: 'cloth_plum', two: 'cloth_mustard', three: 'cloth_indigo' }); const t = k.at('coffee-capsule', 5.9, 40.9, N, { lacquer: 'lac_tomato' }); k.on(t, 'book-stack', 0, 0, { one: 'bk_mustard', top: 'bk_rust' });
      const m = k.wall('media-pill-68', 'n', 41.5, { lacquer: 'lac_mustard', door: 'wood_walnut' }); k.on(m, 'tv-65', 0, .1); k.at('speaker-tower', 13, 45.2, S, { wood: 'wood_walnut' }); k.at('lamp-floor-orbs', 1, 36, E, { metal: M }); k.at('cello', 3.6, 44.8, 320); k.at('guitar-classical', 1.3, 45.1, 330, { top: 'wood_cherry' }); k.hang('art-gallery', 's', 40.9, 5, { frame: 'brass' });
    },
    lanai(k) {
      k.note('An outdoor living room at one end, a long table at the other, plants between.');
      k.at('patio-dining-set', 20.4, 51.9, N, { wood: 'wood_dark', metal: 'black_metal' }); k.at('patio-sofa', 34.6, 51, S, { fabric: 'outdoor_coral', wood: 'wood_dark' }); k.at('fire-table', 31.2, 51, S, { body: 'terrazzo' }); k.at('planter-trio', 34.8, 56.4, W, { pot: 'terrazzo' }); k.at('lounger-sling', 46.6, 57, W, { fabric: 'outdoor_coral', metal: 'enamel_teal' }); k.at('lounger-sling', 43.6, 57, W, { fabric: 'outdoor_coral', metal: 'enamel_teal' }); k.at('grill-gas', 15.4, 57.9, N, { lid: 'enamel_teal' });
    }
  } };

