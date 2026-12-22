// Coats, names and collars: plain data, small enough to load with the page. A new coat is one line here.
/** base = coat, white = second colour of a two-colour coat (only with patch), point = ears and muzzle, skin = nose and eye rims. */
export const COATS = {
  mud: {
    gold_white: { n: 'Gold and white', base: '#9b8167', white: '#ddd3c4', point: '#5f4934', pk: .35, patch: 1 }, black_white: { n: 'Black and white', base: '#24211f', white: '#dcd6cc', point: '#1a1716', pk: .3, patch: 1 },
    brindle_white: { n: 'Brindle and white', base: '#9a7550', white: '#dbd2c4', point: '#2c2320', pk: .5, patch: 1, stripe: '#33291f' }, silver_white: { n: 'Silver and white', base: '#8f8b86', white: '#dedad3', point: '#4a4643', pk: .4, patch: 1 },
    gold: { n: 'Solid gold', base: '#ab957c', white: '#ab957c', point: '#5a3a22', pk: .4, patch: 0 }, liver: { n: 'Liver', base: '#644637', white: '#644637', point: '#4b2e20', pk: .35, patch: 0, skin: '#5a3a30' }, black: { n: 'Black', base: '#201d1c', white: '#201d1c', point: '#171514', pk: .3, patch: 0 },
  },
  risa: {
    black: { n: 'Black', base: '#1f1d1e', white: '#1f1d1e', point: '#161415', pk: .3, patch: 0 }, white: { n: 'White', base: '#ddd6ca', white: '#ddd6ca', point: '#d2c2a8', pk: .4, patch: 0 }, cream: { n: 'Cream', base: '#cdbca1', white: '#cdbca1', point: '#b59c7c', pk: .5, patch: 0 },
    apricot: { n: 'Apricot', base: '#b39d86', white: '#b39d86', point: '#947b64', pk: .5, patch: 0 }, red: { n: 'Red', base: '#804f39', white: '#804f39', point: '#653c2a', pk: .5, patch: 0 }, brown: { n: 'Brown', base: '#54382a', white: '#54382a', point: '#41291e', pk: .4, patch: 0, skin: '#4a3028' },
    silver: { n: 'Silver', base: '#8c8b8e', white: '#8c8b8e', point: '#6d6b6f', pk: .5, patch: 0 }, parti: { n: 'Black and white parti', base: '#232022', white: '#dcd7ce', point: '#1a1819', pk: .3, patch: 1 },
  },
};
export const DEFCOAT = { mud: 'gold_white', risa: 'apricot' }, COLLAR = { mud: '#2f6f73', risa: '#a33b32' }, NAME = { mud: 'Mud Puddle', risa: 'Risa' };
