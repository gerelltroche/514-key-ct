// Findings, costs, upkeep and emergency data for 514 Key Ct. Extends window.HOUSE.
(function () {
  const H = window.HOUSE;

  // Systems: how components roll up in the overview. Each lists component ids from H.C.
  H.systems = [
    { id: 'roof', n: 'Roof', c: ['shingle', 'skylight', 'truss', 'soffit'], layer: null, view: 'roof' },
    { id: 'hvac', n: 'Heating and cooling', c: ['cond', 'ah', 'duct'], layer: 'hvac', view: 'hvac' },
    { id: 'plumb', n: 'Plumbing', c: ['pex', 'manifold', 'dwv', 'wh'], layer: 'plumb', view: 'plumb' },
    { id: 'elec', n: 'Electrical', c: ['service', 'panel', 'wire', 'alarm'], layer: 'elec', view: 'elec' },
    { id: 'fire', n: 'Fireplace and chimney', c: ['firebox', 'flue', 'chase'], layer: 'fire', view: 'chimney' },
    { id: 'struct', n: 'Structure', c: ['slab', 'block', 'framing'], layer: 'struct', view: 'struct' },
    { id: 'ext', n: 'Exterior shell', c: ['stucco', 'xpaint', 'window', 'gblock', 'slider', 'entry', 'gdoor', 'opener', 'lanai'], layer: null, view: 'front' },
    { id: 'pool', n: 'Pool and spa', c: ['pool', 'deck', 'cage', 'pump', 'heater', 'propane', 'poolpipe'], layer: 'poolp', view: 'rear' },
    { id: 'int', n: 'Interior finishes', c: ['tile', 'carpet', 'ipaint', 'idoor', 'cab', 'counter', 'splash', 'ksink', 'appl', 'vanity', 'tub', 'shower', 'toilet', 'laundry', 'trim', 'lights'], layer: null, view: 'doll' },
    { id: 'site', n: 'Site', c: ['fence', 'drive'], layer: null, view: 'front' }
  ];

  // Replacement cost ranges in today's dollars. src: 'permit' (this house), 'national' (published national range), 'rough' (trade rule of thumb, not sourced).
  H.cost = {
    shingle: { lo: 18000, hi: 28000, src: 'permit', note: 'The 2018 re-roof was $16,380 by permit. Expect more today.' },
    cond: { lo: 5000, hi: 16000, src: 'national', note: 'Whole system, condenser and air handler together.' },
    duct: { lo: 4000, hi: 9000, src: 'rough' },
    wh: { lo: 1200, hi: 2500, src: 'rough' },
    panel: { lo: 800, hi: 4000, src: 'national' },
    firebox: { lo: 4000, hi: 9000, src: 'rough', note: 'Factory-built unit and its chimney are replaced together.' },
    chase: { lo: 500, hi: 2000, src: 'rough', note: 'Chase cover and cap.' },
    skylight: { lo: 1500, hi: 4500, src: 'rough', note: 'Three units, usually swapped with a re-roof.' },
    window: { lo: 12000, hi: 30000, src: 'rough', note: 'All windows and sliders; more with impact glass.' },
    gdoor: { lo: 1500, hi: 3500, src: 'rough' },
    opener: { lo: 350, hi: 650, src: 'rough' },
    xpaint: { lo: 4000, hi: 8000, src: 'rough' },
    carpet: { lo: 4000, hi: 8000, src: 'rough', note: 'About 1,200 sq ft of carpeted floor.' },
    appl: { lo: 3000, hi: 6000, src: 'rough', note: 'Refrigerator, range, microwave, dishwasher.' },
    pool: { lo: 6000, hi: 12000, src: 'rough', note: 'Resurfacing the interior finish, not the shell.' },
    cage: { lo: 2500, hi: 15000, src: 'rough', note: 'Low end is a full re-screen, high end a new frame.' },
    pump: { lo: 1200, hi: 2500, src: 'rough' },
    heater: { lo: 2500, hi: 5000, src: 'rough' }
  };

  // Findings. sev: now | plan | watch. act: what to do. who: who to call.
  // ins: true when it can affect getting or pricing insurance. view: camera preset; layers: systems to reveal.
  H.findings = [
    { id: 'F1', sev: 'now', sys: 'hvac', t: 'A/C age does not match the county record', c: ['cond', 'ah'],
      why: 'You were told the A/C is about 2 years old. The last county A/C permit is from September 2009 and nothing has been filed since. The county requires a mechanical permit for any A/C replacement, so either a newer system went in without one, or the 2009 system is still there at 17 years old, past its typical 10 to 15 years here.',
      ev: 'Verified: county permit H09003425 (5 ton, 15 SEER, expired with no inspection). Reported: about 2 years old, from the report you shared.',
      act: 'Read the data plates on the condenser and air handler during inspection. If it is the 2009 system, ask for a credit toward replacement.', who: 'Home inspector, then A/C contractor', cost: 'cond', ins: true, view: 'hvac', layers: ['hvac'] },
    { id: 'F2', sev: 'now', sys: 'site', t: 'Three county permits expired without a final inspection', c: ['cond', 'pool', 'fence'],
      why: 'Expired permits stay with the property, not the seller, and title insurance does not cover them. State law limits the downside for a buyer: the county may not fine an arms-length buyer or refuse them new permits only because a previous owner left a permit unclosed, and it may close a permit more than 6 years old without an inspection if it sees no safety hazard. The county\'s stated practice is that an expired permit is replaced with a new permit and the remaining inspections are done.',
      ev: 'Verified: A/C change-out 2009 (H09003425), pool electrical 1996 (E96003901), wood fence 1995 (B95000476). Verified: Florida Statutes s. 553.79(17) and (18) (2023 text); Orange County Fast Track FAQ on expired permits.',
      act: 'Ask your attorney to order a permit and municipal lien search and to have the seller close these before closing. All three are more than 6 years old, so the county has the power to close them without an inspection; the county\'s contact for expired permits is PermittingServices@ocfl.net.', who: 'Closing attorney', cost: null, ins: false, view: 'front', layers: [] },
    { id: 'F3', sev: 'now', sys: 'fire', t: 'Fireplace and chimney are original, 31 years old', c: ['firebox', 'flue', 'chase'],
      why: 'Factory-built fireplaces of this kind are commonly worn out at 20 to 30 years. The sheet-metal chase cover on the roof is the usual leak point, and this house has a reported past roof leak. The make and model are unknown.',
      ev: 'Verified: county lists the fireplace as 1995. Observed: framed stucco chase with a metal cap in your video. Estimated: flue size and route.',
      act: 'Order a Level 2 chimney inspection with a camera before the inspection period ends, and photograph the rating plate inside the firebox. Do not use it until then.', who: 'Certified chimney sweep', cost: 'firebox', ins: true, view: 'chimney', layers: ['fire'] },
    { id: 'F4', sev: 'now', sys: 'elec', t: 'Electrical panel brand and size are unknown', c: ['panel'],
      why: 'The panel looks original to 1994. Florida insurers ask about the panel on the 4-point inspection and reject some brands of that era.',
      ev: 'Observed: gray flush panel in the garage, label not readable in the video.',
      act: 'Have the inspector open the panel and record the brand, amperage and any signs of overheating.', who: 'Home inspector', cost: 'panel', ins: true, view: 'elec', layers: ['elec'] },
    { id: 'F5', sev: 'now', sys: 'plumb', t: 'Confirm no polybutylene pipe remains', c: ['pex', 'manifold'],
      why: 'The house was re-piped in PEX under permit in 2019, which is good news. The original garage manifold was not reused: it is cut off and abandoned in the wall. It is a type that was commonly installed with polybutylene, and some insurers will not cover a house that still has any in service.',
      ev: 'Verified: re-pipe permit P19013868, final passed Dec 17, 2019. Observed: white PEX at two sinks. Reported by you: the manifold lines are cut and it was never reconnected. Estimated: that the original tubing was polybutylene.',
      act: 'Ask the inspector to confirm the cut stubs at the old manifold are dead, and to check the attic and the line from the meter for gray pipe still in service.', who: 'Home inspector', cost: null, ins: true, view: 'plumb', layers: ['plumb'] },
    { id: 'F6', sev: 'now', sys: 'pool', t: 'Gas pool heater, propane line and water heater have no permit', c: ['heater', 'propane', 'wh'],
      why: 'All three look recent but the county has no permit for any of them. The county requires a plumbing permit to replace a water heater, and its gas permit application lists pool heaters. Unpermitted gas work is a safety question first and a paperwork question second.',
      ev: 'Observed in your video. Verified: no matching permit in the county\'s address search; the county\'s permit guide and gas permit application.',
      act: 'Ask the seller for install dates and invoices, and whether the propane tank is owned or leased. Have the gas line checked.', who: 'Seller, then licensed gas contractor', cost: null, ins: false, view: 'rear', layers: ['poolp'] },
    { id: 'F7', sev: 'now', sys: 'roof', t: 'Past hurricane roof leak, and 31-year-old skylights', c: ['shingle', 'skylight'],
      why: 'A past roof leak was reported. The roof itself was replaced in 2018, but the three skylights over the family room look original and old skylights are a common leak point.',
      ev: 'Reported: leak, from the report you shared. Verified: 2018 re-roof. Observed: skylights look original.',
      act: 'Ask for the leak repair invoice. Have the inspector check the ceiling around the skylights and the chimney with a moisture meter.', who: 'Home inspector', cost: 'skylight', ins: false, view: 'roof', layers: [] },
    { id: 'F8', sev: 'plan', sys: 'hvac', t: 'Ductwork is original from 1994', c: ['duct'],
      why: 'The 2009 A/C permit states no ductwork was replaced. Flexible attic ducts of this age often leak or sag, which costs cooling and comfort.',
      ev: 'Verified: permits H94007217 and H09003425. Estimated: duct routes.',
      act: 'Budget to replace the ducts with the next A/C system. Ask the inspector to look at them in the attic.', who: 'A/C contractor', cost: 'duct', ins: false, view: 'hvac', layers: ['hvac'] },
    { id: 'F9', sev: 'plan', sys: 'roof', t: 'Roof is 8 years old; insurers look harder at 15', c: ['shingle'],
      why: 'Shingle roofs here last about 15 to 20 years. From around 2033 an insurer may ask for proof of remaining life. The finalized 2018 permit is your proof of age.',
      ev: 'Verified: permit T18022791, final passed Oct 6, 2018.',
      act: 'Keep the permit on file. Get a wind mitigation inspection now for the insurance discount.', who: 'Wind mitigation inspector', cost: 'shingle', ins: true, view: 'roof', layers: [] },
    { id: 'F10', sev: 'plan', sys: 'ext', t: 'Windows and sliders are original single-pane aluminum', c: ['window', 'slider'],
      why: 'They are past typical life and have no storm protection, which raises the wind portion of the insurance premium.',
      ev: 'Observed in photos and video. Assumed original to 1995.',
      act: 'Ask the wind mitigation inspector what opening protection would save. Budget for shutters or impact windows.', who: 'Wind mitigation inspector', cost: 'window', ins: true, view: 'front', layers: [] },
    { id: 'F11', sev: 'plan', sys: 'pool', t: 'Pool is 30 years old; surface and screen age unknown', c: ['pool', 'cage', 'pump'],
      why: 'The shell dates from 1996. Interior finishes run on a 10 to 20 year cycle and screen frames about 25 to 40 years. Nobody has said when either was last redone.',
      ev: 'Verified: pool permit B96003833, final May 31, 1996. Observed: equipment in your video.',
      act: 'Add a pool inspection. Ask the seller when it was last resurfaced and re-screened.', who: 'Pool inspector', cost: 'pool', ins: false, view: 'rear', layers: ['poolp'] },
    { id: 'F12', sev: 'plan', sys: 'plumb', t: 'Water heater age unknown', c: ['wh'],
      why: 'Tank water heaters last about 6 to 12 years here. It looks recent, and the 4-point inspection will record its age.',
      ev: 'Observed: Rheem electric tank in the garage. No permit on file.',
      act: 'Read the date on the label.', who: 'Home inspector', cost: 'wh', ins: true, view: 'plumb', layers: ['plumb'] },
    { id: 'F13', sev: 'watch', sys: 'ext', t: 'Garage door opener, appliances and carpet are older', c: ['opener', 'appl', 'carpet'],
      why: 'None is urgent. They are the likely small replacements in your first few years.',
      ev: 'Observed in your video.', act: 'Budget for them; no action before closing.', who: null, cost: 'appl', ins: false, view: 'doll', layers: [] },
    { id: 'F14', sev: 'watch', sys: 'ext', t: 'Stucco and the framed chimney chase', c: ['stucco', 'chase'],
      why: 'Hairline stucco cracks on block are normal. The framed parts, the chimney chase and gable ends, are where trapped water does damage.',
      ev: 'Estimated from typical construction; nothing specific seen.', act: 'Seal cracks and repaint on a 5 to 10 year cycle.', who: 'Painter', cost: 'xpaint', ins: false, view: 'chimney', layers: [] },
    { id: 'F15', sev: 'watch', sys: 'site', t: 'Property tax will reset after the sale', c: [],
      why: 'The 2026 bill is $8,757 on a $504,220 assessment with no homestead exemption. Your assessment resets to market value the year after you buy; filing for homestead then caps future increases.',
      ev: 'Verified: Orange County tax bill.', act: 'File for homestead exemption by March 1 after closing.', who: 'Property appraiser', cost: null, ins: false, view: 'front', layers: [] }
  ];

  // Upkeep schedule for the owner. every = months between; season = best month (1-12) or null; src noted where a standard exists.
  H.tasks = [
    { id: 'T1', t: 'Change the A/C filter', every: 1, c: 'ah', why: 'Florida systems run most of the year; a clogged filter strains the unit.', where: 'Air handler in the garage' },
    { id: 'T2', t: 'Flush the A/C condensate drain', every: 3, c: 'ah', why: 'Algae clogs the drain line and trips the float switch or floods the platform.', where: 'White pipe at the air handler' },
    { id: 'T3', t: 'Test pool water and clean baskets', every: 0.25, c: 'pool', why: 'Weekly chemistry keeps the finish and equipment from wearing early.', where: 'Pool and equipment pad' },
    { id: 'T4', t: 'Clean the pool cartridge filter', every: 3, c: 'pump', why: 'A dirty cartridge raises pump pressure and shortens motor life.', where: 'Equipment pad, southwest corner' },
    { id: 'T5', t: 'Test GFCI outlets and smoke alarms', every: 6, c: 'wire', why: 'Safety devices fail silently. Smoke alarms are replaced at 10 years.', where: 'Baths, kitchen, garage, exterior' },
    { id: 'T6', t: 'Service the A/C', every: 12, season: 3, c: 'cond', why: 'A spring tune-up before the heavy cooling season catches low charge and worn parts.', where: 'Condenser and air handler' },
    { id: 'T7', t: 'Inspect the chimney', every: 12, season: 10, c: 'flue', why: 'The fire code standard calls for a chimney inspection every year, before the burning season.', where: 'Fireplace, attic and roof chase' },
    { id: 'T8', t: 'Check the roof, skylights and chase cover', every: 12, season: 5, c: 'shingle', why: 'Do it before hurricane season starts June 1, and again after any major storm.', where: 'Roof' },
    { id: 'T9', t: 'Clean gutters and downspouts', every: 6, season: 5, c: 'soffit', why: 'Overflow wets the stucco and the slab edge.', where: 'Eaves' },
    { id: 'T10', t: 'Termite inspection', every: 12, c: 'slab', why: 'Subterranean termites are active year round in Central Florida.', where: 'Perimeter and attic' },
    { id: 'T11', t: 'Flush the water heater', every: 12, c: 'wh', why: 'Sediment shortens tank life.', where: 'Garage, beside the laundry door' },
    { id: 'T12', t: 'Re-caulk windows, doors and stucco cracks', every: 24, season: 4, c: 'stucco', why: 'Exterior caulk lasts only a few years in this sun.', where: 'Exterior walls' },
    { id: 'T13', t: 'Check screen enclosure fasteners and panels', every: 12, season: 5, c: 'cage', why: 'Fasteners rust first; loose panels tear in storms.', where: 'Pool cage' },
    { id: 'T14', t: 'Pressure wash driveway, deck and walls', every: 12, c: 'drive', why: 'Mildew builds up quickly and makes the deck slippery.', where: 'Driveway, pool deck' },
    { id: 'T15', t: 'Repaint the exterior', every: 84, c: 'xpaint', why: 'Paint is the stucco\'s weather seal; plan on every 5 to 10 years.', where: 'Exterior walls' },
    { id: 'T16', t: 'Renew the wind mitigation inspection', every: 60, c: 'truss', why: 'The form is valid for 5 years and earns the insurance discount.', where: 'Attic and openings' }
  ];

  // Emergency card: where to go when something goes wrong. conf: seen | est | find (not located yet).
  H.emergency = [
    { id: 'E1', t: 'Shut off water to one fixture', how: 'Turn the small stop valve under the sink or behind the toilet. The old manifold in the garage is disconnected, so its valves do nothing.', where: 'At each fixture; the kitchen sink valves are inside the sink cabinet', conf: 'seen', at: [25.4, 27.4, 2], c: 'pex' },
    { id: 'E2', t: 'Shut off all water', how: 'Main shutoff has not been located. A riser with a hose bib on the north side wall is the likely spot; the meter box at the street always works.', where: 'Not confirmed: check the north side wall, or the meter at the street', conf: 'find', at: [59.6, 31, 1.5], c: 'pex' },
    { id: 'E3', t: 'Cut power', how: 'Main breaker is at the top of the panel. The label on the door maps the circuits.', where: 'Garage back wall, left of the air handler', conf: 'seen', at: [7.7, 17.1, 5], c: 'panel' },
    { id: 'E4', t: 'Stop a water heater leak', how: 'Close the cold valve above the tank and switch off its breaker.', where: 'Garage, beside the door to the laundry', conf: 'seen', at: [18.5, 19.6, 3], c: 'wh' },
    { id: 'E5', t: 'A/C is flooding or will not stop', how: 'Pull the disconnect at the outdoor unit, or switch off the air handler breaker.', where: 'Outdoor unit at the southwest corner; air handler in the garage', conf: 'seen', at: [3.5, 50.5, 2], c: 'cond' },
    { id: 'E6', t: 'Smell gas', how: 'Close the valve on top of the propane tank, leave the area and call the gas supplier.', where: 'Propane tank on the south side of the house', conf: 'seen', at: [-3.5, 40, 2], c: 'propane' },
    { id: 'E7', t: 'Pool pump or heater problem', how: 'Switch off at the timer or disconnect on the wall behind the equipment.', where: 'Equipment pad, southwest corner', conf: 'seen', at: [8, 49.6, 2], c: 'pump' },
    { id: 'E8', t: 'Chimney fire or smoke in the room', how: 'Close the glass doors on both sides, leave, and call 911.', where: 'Fireplace between the family room and primary bedroom', conf: 'seen', at: [37.35, 39.2, 2], c: 'firebox' }
  ];

  // Reference facts an owner looks up. v = value or null when not yet known.
  H.facts = [
    ['Parcel', '26-22-31-9050-00-070'], ['Legal description', 'Waterford Lakes Tract N-24, Lot 7, Plat Book 30 Page 89'], ['Living area', '2,455 sq ft (county)'], ['Lot', '8,693 sq ft'],
    ['Flood zone', 'X (from the listing)'], ['HOA', '$250 a quarter (listing)'], ['2026 property tax', '$8,757.16'], ['A/C size on record', '5 ton, 15 SEER (2009 permit)'],
    ['Roof', '46 squares GAF shingle, Oct 2018'], ['A/C filter size', null], ['Paint colors', null], ['Water heater size', null], ['Panel brand and amps', null], ['Fireplace make and model', null]
  ];
  // Stills from the buyer's own walkthrough videos, used as in-place references.
  const P = (f, cap, when) => ({ f: 'photos/' + f + '.jpg', cap: cap, when: when || 'Your video, Dec 17, 2026' }), N = 'Your video, Nov 30, 2026';
  const ph = {
    foyer: P('foyer', 'Gallery looking toward the front doors, kitchen bar on the right'), dining: P('dining', 'Dining room and its arched front window'), living: P('living', 'Living room'),
    kitchen2: P('kitchen2', 'Refrigerator and the nook'), kitchen3: P('kitchen3', 'From the kitchen toward the family room and fireplace'), family1: P('family1', 'Kitchen bar and family room'), family2: P('family2', 'Family room toward the pool sliders'),
    fireplace: P('fireplace', 'Fireplace and built-in shelves, family room side'), skylights: P('skylights', 'Family room skylights from below'), primary1: P('primary1', 'Primary bedroom, tray ceiling'), primary2: P('primary2', 'Fireplace from the primary bedroom'),
    wic: P('wic', 'Walk-in closet; note the panel high on the end wall'), shower: P('shower', 'Primary shower and its corner windows'), toilet: P('toilet', 'Primary toilet room'), tubbath: P('tubbath', 'Garden tub under the glass block window'), vanitypipes: P('vanitypipes', 'Supply lines under the primary vanity: white PEX with crimp rings'),
    bed2: P('bed2', 'Bedroom 2'), bath3: P('bath3', 'Bath 3 tub and shower'), hall: P('hall', 'Return-air grille in the south wing hall ceiling'), laundry: P('laundry', 'Laundry: utility sink and the door to the garage'),
    waterheater: P('waterheater', 'Water heater in the garage'), airhandler: P('airhandler', 'Air handler on its platform, electrical panel to the left'), panel: P('panel', 'Main electrical panel, door open'), garage: P('garage', 'Garage door with reinforcement struts'), manifold: P('manifold', 'Original manifold behind the louvered cover, now abandoned'),
    bed3: P('bed3', 'South wing bedroom with bifold closet doors'), bed4: P('bed4', 'South wing bedroom'), bath4: P('bath4', 'Pool bath and its exterior door'),
    front: P('front', 'Front entry and garage gable', N), southside: P('southside', 'South side: meter, hose reel and vinyl fence', N), northside: P('northside', 'North side: glass block window', N), chimney: P('chimney', 'Chimney chase and skylights from the back yard', N), rear: P('rear', 'Pool, spa and screen enclosure', N),
    equipment: P('equipment', 'Pool equipment and A/C condenser at the southwest corner', N), heater: P('heater', 'Goodman condenser and Hayward pool heater', N), propane: P('propane', 'Propane tank on the south side', N)
  };
  H.photosRoom = { foyer: [ph.foyer], foyer2: [ph.foyer], gallery: [ph.foyer, ph.family1], dining: [ph.dining], living: [ph.living], kitchen: [ph.kitchen3, ph.kitchen2, ph.family1], family: [ph.family2, ph.fireplace, ph.skylights], primary: [ph.primary1, ph.primary2], bay: [ph.primary1],
    wic: [ph.wic], showerA: [ph.shower, ph.toilet], showerB: [ph.shower], tubbathA: [ph.tubbath], tubbathB: [ph.tubbath, ph.vanitypipes], bed2: [ph.bed2], bath3: [ph.bath3], hall: [ph.hall], hall2: [ph.hall], laundry: [ph.laundry], garage: [ph.garage, ph.airhandler, ph.panel], garage2: [ph.waterheater, ph.manifold], bed3: [ph.bed3], bed4: [ph.bed4], bath4: [ph.bath4] };
  H.photosComp = { stucco: [ph.front, ph.southside, ph.northside], shingle: [ph.chimney, ph.front], chase: [ph.chimney], flue: [ph.chimney], skylight: [ph.skylights, ph.chimney], pool: [ph.rear], cage: [ph.rear], deck: [ph.rear], cond: [ph.heater, ph.equipment], heater: [ph.heater], pump: [ph.equipment], propane: [ph.propane],
    wh: [ph.waterheater], ah: [ph.airhandler], panel: [ph.panel, ph.airhandler], manifold: [ph.manifold], pex: [ph.vanitypipes, ph.manifold], firebox: [ph.fireplace, ph.primary2], gblock: [ph.northside, ph.tubbath], fence: [ph.southside], service: [ph.southside], gdoor: [ph.garage, ph.front], entry: [ph.front, ph.foyer],
    cab: [ph.kitchen3], counter: [ph.kitchen3, ph.family1], appl: [ph.kitchen2], tub: [ph.tubbath, ph.bath3], shower: [ph.shower], duct: [ph.hall], opener: [ph.garage], window: [ph.dining, ph.shower], slider: [ph.family2], laundry: [ph.laundry], lanai: [ph.rear] };
})();
