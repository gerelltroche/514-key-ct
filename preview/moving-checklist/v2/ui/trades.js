// Who does what. n = what to call them, ask = good questions for that trade, permit = this work usually needs a county permit.
export const TRADES = {
  roof: { n: 'Roofer', permit: true, ask: ['Repair or replace, and why?', 'What happens if you find rotten wood, and what does it cost per sheet?'] },
  plumb: { n: 'Plumber', permit: true, ask: ['Will you open a wall, and who closes it?'] },
  elec: { n: 'Electrician', permit: true, ask: ['Is anything else in the panel or circuit unsafe?'] },
  hvac: { n: 'A/C contractor', permit: true, ask: ['Did you size it for this house, or match the old one?', 'What do the parts and labor warranties need from me?'] },
  pool: { n: 'Pool company', ask: ['Do I have to drain the pool?'] },
  gas: { n: 'Licensed gas contractor', permit: true, ask: ['Will you leave me the test result in writing?'] },
  chimney: { n: 'Chimney sweep', ask: ['Do I get photos and a written report?'] },
  window: { n: 'Window company', permit: true, ask: ['Who repairs the stucco and paint around the openings?'] },
  tree: { n: 'Tree service', ask: ['Do you haul it away and grind the stump?', 'Can you show insurance that covers tree work?'] },
  garage: { n: 'Garage door company', ask: ['Is the new part rated for wind here?'] },
  gutter: { n: 'Gutter company', ask: ['Where will the water go at the bottom?'] },
  handy: { n: 'Handyman', ask: ['Is there a minimum charge, and can we fill the visit?'] },
  gc: { n: 'General contractor', permit: true, ask: ['Who is on site each day?', 'What is the payment schedule?'] },
  carpenter: { n: 'Carpenter', ask: ['What caused it, and does that get fixed too?'] },
  concrete: { n: 'Concrete contractor', ask: ['What stops it from cracking again?'] },
  paint: { n: 'Painter', ask: ['How many coats, and is crack repair included?', 'Which paint, exactly?'] },
  mold: { n: 'Mold assessor', ask: ['Do you only test, or also clean up? In Florida those should be two different companies on one job.', 'What moisture source did you find?'] },
  irrigation: { n: 'Irrigation company', ask: ['Can you mark where the lines run?'] },
  yard: { n: 'Landscaper', ask: ['Will water still drain away from the house?'] },
  screen: { n: 'Screen company', ask: ['Do you replace the rusted fasteners too?'] },
  engineer: { n: 'Structural engineer', ask: ['Do I get a signed letter with what to repair?'] },
  self: { n: 'You can do this', ask: [] }
};
export const tradeName = t => (TRADES[t] || {}).n || 'Contractor';
export function questionsFor(trade, extra = []) {
  const T = TRADES[trade] || {}; if (trade === 'self') return [...extra];
  return [...extra, ...(T.ask || []), ...(T.permit ? ['Does it need a permit, and will you pull it?'] : []), 'What is not included in the price?', 'What is your license number, and are you insured?', 'How long is your work under warranty?'];
}
