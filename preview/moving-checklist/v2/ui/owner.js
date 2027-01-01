// The house data was written for someone deciding whether to buy. This file says the same facts to the people who live here.
// Words only: the facts, sources and ids stay in data.js and data2.js.
//
// Each public finding: t title, sev 1..4, do = first step, why, trade, later = a cost key shown as "if it needs replacing" (not counted in totals),
// say = how to describe it to a contractor in a text, ask = extra questions, diy = you can do the first step yourself.
export const FINDINGS = {
  F1: { sev: 2, t: 'Find out how old the A/C is', trade: 'hvac', diy: true, safety: false, later: 'cond',
    do: 'Take a photo of the data plate on the outdoor unit and on the air handler. Then open each part here and enter the year.',
    why: 'You were told it is about 2 years old, but the last county A/C permit is from September 2009. If it is the 2009 system it is past its usual 10 to 15 years here, and a summer breakdown is the expensive way to find out.',
    say: 'have the A/C looked over and find out how old it really is', ask: ['How old is it, from the serial number?', 'Would you repair it or start planning for a new one?'] },
  F2: { sev: 4, t: 'Three old county permits were never closed', trade: 'self', diy: true,
    do: 'Email the county permit office at PermittingServices@ocfl.net, list the three permit numbers and ask them to close each one because of its age.',
    why: 'They belong to the house, not to the person who opened them. The county may close a permit more than 6 years old without an inspection if it sees no safety hazard. Closing them now keeps them out of the way of your next permit.' },
  F3: { sev: 2, safety: true, t: 'Have the fireplace and chimney checked before the first fire', trade: 'chimney', later: 'firebox',
    do: 'Do not light a fire yet. Book a Level 2 chimney inspection, the kind done with a camera, and photograph the rating plate inside the firebox.',
    why: 'The fireplace is original to 1995. Factory-built units like this are often worn out at 20 to 30 years, and the metal cover on top of the chimney is the usual place for a leak.',
    say: 'have the fireplace and chimney inspected with a camera before we use it. It is a factory built wood burning unit from 1995', ask: ['Is that a Level 2 inspection with a camera?', 'Can you tell me the make and model from the plate?', 'What does the metal cover on top look like?'] },
  F4: { sev: 2, t: 'Read the brand and size of the electrical panel', trade: 'elec', diy: true, later: 'panel',
    do: 'Open the panel door and photograph the label inside. Leave the metal cover screwed on. Write the brand and amps under Facts.',
    why: 'Insurers ask for the brand, and some refuse a few brands from the 1990s. You will also need the amps before adding a car charger or a new A/C.',
    say: 'have the main electrical panel checked, it looks original from 1995', ask: ['Is this a brand insurers have trouble with?', 'Is there room for more circuits?'] },
  F5: { sev: 3, t: 'Make sure no old gray pipe is still in use', trade: 'plumb',
    do: 'Next time a plumber is here, have them confirm the cut pipes at the old garage manifold are dead, and look in the attic and at the line from the meter for gray pipe.',
    why: 'The house was re-piped in 2019 with a permit, which is good. The old manifold is a type often used with polybutylene, a gray pipe that fails and that some insurers will not cover.',
    say: 'confirm there is no old gray polybutylene pipe still in use. The house was re-piped in 2019', ask: ['Are the cut pipes at the old manifold dead?', 'What is the line from the meter made of?'] },
  F6: { sev: 2, safety: true, t: 'Have the gas line and pool heater checked', trade: 'gas',
    do: 'Have a licensed gas contractor test the line for leaks and look at how the heater is connected. Find out if the propane tank is yours or leased.',
    why: 'The county has no permit on file for the gas pool heater, the propane line or the water heater. That may only be missing paperwork, but gas work that nobody inspected is worth one visit.',
    say: 'have the propane line to the pool heater leak tested and the hookup checked', ask: ['Can you leak test the whole line?', 'Is the tank owned or leased, and who fills it?', 'Does the hookup need a permit?'] },
  F7: { sev: 2, t: 'Check around the skylights for leaks', trade: 'roof', later: 'skylight',
    do: 'After the next heavy rain, look at the family room ceiling around the three skylights and near the chimney. Photograph any stain, so you can tell if it grows.',
    why: 'A past storm leak was reported. The roof was replaced in 2018, but the skylights look original to 1995, and old skylights are a common place for water to get in.',
    say: 'have the roof checked around the skylights and the chimney', ask: ['Are the skylights sound or due for replacement?', 'How is the flashing around the chimney?', 'Can you send photos of what you see?'] },
  F8: { sev: 3, t: 'Plan to replace the ducts with the next A/C', trade: 'hvac',
    do: 'When you get prices for a new A/C, ask for the ducts as a separate line.',
    why: 'The ducts are original from 1994. Attic ducts of this age often leak or sag, which costs comfort and power.', say: 'get a price for new ducts', ask: ['How much are the ducts losing now?', 'Can you price the ducts as a separate line?'] },
  F9: { sev: 3, t: 'Get a wind mitigation inspection for the insurance discount', trade: 'self', later: 'shingle',
    do: 'Book a wind mitigation inspection and send the form to your insurance agent. Keep the 2018 roof permit with it.',
    why: 'The form is good for 5 years and can lower the wind part of the premium. The roof is from October 2018. Around 2033, when it turns 15, an insurer may ask for proof that it has years left.', say: 'book a wind mitigation inspection' },
  F10: { sev: 3, t: 'Plan for storm protection on the windows', trade: 'window',
    do: 'Find out from your insurance agent what shutters or impact windows would save, then compare prices for both.',
    why: 'The windows and sliders look original, single-pane aluminum with no storm protection. That is a comfort, storm and insurance question.', say: 'get a price for shutters and, separately, for impact windows and sliders', ask: ['What is the price for shutters only?', 'Are these rated for our wind zone, and is the permit included?'] },
  F11: { sev: 3, t: 'Find out the state of the pool surface and screen', trade: 'pool', later: 'pool',
    do: 'On the first pool service visit, have them judge the surface, the tile, the screen and the pump, and write down how many years each has left.',
    why: 'The pool dates from 1996. A pool surface lasts about 10 to 20 years and a screen frame about 25 to 40, and nobody has said when either was last redone.', say: 'have the pool, screen and equipment looked over', ask: ['How many years are left in the surface?', 'Are any screen fasteners rusting?', 'Is the pump single or variable speed?'] },
  F12: { sev: 4, t: 'Read the date on the water heater', trade: 'self', diy: true, later: 'wh',
    do: 'Photograph the rating label and enter the year on the part here.', why: 'Tank water heaters last about 6 to 12 years here. It looks recent, but knowing the year tells you when to replace it before it leaks.' },
  F13: { sev: 4, t: 'Older garage opener, appliances and carpet', trade: 'self', later: 'appl', do: 'Nothing now. Set a little aside each month.', why: 'None is urgent. They are the likely small replacements in the next few years.' },
  F14: { sev: 4, t: 'Watch the stucco and the chimney for cracks', trade: 'paint', later: 'xpaint', do: 'Walk around the house once a year. Seal cracks, and repaint every 5 to 10 years.', why: 'Hairline cracks on block are normal. The framed parts, the chimney and the gable ends, are where trapped water does damage.', say: 'have the outside stucco checked, sealed and painted' },
  F15: { sev: 2, t: 'File for the homestead exemption', trade: 'self', diy: true, yearly: '03-01',
    do: 'File online with the county property appraiser by March 1. You need to do it once.', why: 'It lowers the taxable value and then limits how fast it can rise each year. The current bill, $8,757 for 2026, has no exemption on it.' }
};
// Parts: notes and date sources that spoke to a buyer.
export const PARTS = {
  shingle: { note: 'The permit lists a 3/12 pitch; the model draws the roof steeper, as it looks in the video. Insurers often ask for proof of remaining life once a shingle roof passes 15 years (2033). A past storm leak was reported.' },
  chase: { note: 'The metal cover on top is the usual leak point on this kind of chimney. A Level 2 chimney inspection looks at it.' },
  pool: { note: 'The shell is 30 years old. The surface is on a 10 to 20 year cycle. Write down the date when you learn it, or when you have it redone.' },
  propane: { note: 'Check the tank for a supplier label: it says who owns it. The line route to the heater is estimated.' },
  manifold: { note: 'The lines are reported cut, and it was never reconnected after the 2019 re-pipe. Manifolds of this type were commonly installed with gray polybutylene tubing in the mid-1990s, so the cut stubs behind it may be polybutylene. Have a plumber confirm they are dead, not capped under pressure.' },
  ah: { yb: 'Conflict: said to be about 2 years old, but the last county A/C permit is from 2009' }, cond: { yb: 'Conflict: said to be about 2 years old, but the last county A/C permit is from 2009' },
  laundry: { yb: 'Unknown' }, lights: { yb: 'Not dated; seen in the video' }, trim: { yb: 'Not dated; seen in the video' }
};
// History keeps what happened to the house. Asking prices and for-sale notes are dropped; two entries are reworded.
export const EVENTS = [[/^(Price cut|Relisted|First rental ad|Last rental ad)/, null], [/^Listed for sale/, 'Kitchen and baths updated with quartz (year assumed).'], [/^A\/C said to be replaced/, 'A/C said to have been replaced around now. No county permit exists for it.']];
