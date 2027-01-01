// The moving checklist: what is on it, when each thing is due, and what this browser remembers about it. No page code here, so it runs in node for tests.
// The page is app/moving-checklist/ (address: /moving-checklist/). places/moving.js puts a link to it on Home and in House.
//
// THIS FILE IS PUBLIC. Only things any buyer of this house could use, plus facts already in the public ledger. No dates, names, prices or inspection results.
// Dates, ticks and items people add are saved on their own device, in store.d.found, so backups and the second phone already carry them:
//   mvd.close@ = '2026-02-03'          a date they typed (close, move, lease)
//   mv.<item id>@ = '1' | 'x'          done, or taken off the list
//   mvx.<id>@ = '{"t","g","d"}'        something they added: text, group id, date
//
// An item: [id, title, more, { at:[anchor, days], href, n }]   at = days from the date of closing, the move, or the end of the old lease. href = where to do it. n = link words.
// Ids are saved on people's phones. Never reuse or rename one.
import { addDays, daysTo } from './util.js';

const V2 = '../v2/', EMG = id => V2 + '#i=emg:' + id, PAGE = id => V2 + '#i=page:' + id;
export const ANCHORS = { close: 'Get the keys', move: 'Moving day', lease: 'Old lease ends' };
export const TODO = [
  ['keys', 'Before you get the keys', 'Calls and bookings that need a few days.', [
    ['movers', 'Reserve the truck', 'A 26 ft truck should hold about three bedrooms in one trip. Weekends and month ends go first. Ask what it costs to change the date, in case closing moves.', { at: ['move', -21] }],
    ['helpers', 'Line up people to help', 'Four to six is good. Give them a start time and an address.', { at: ['move', -14] }],
    ['heavy', 'Decide who lifts the heavy pieces', 'Refrigerator, washer, big sofas, anything over about 150 lb. You can hire two people for a couple of hours just to load or unload.', { at: ['move', -10] }],
    ['truckcover', 'Ask what covers the truck if it gets hit', 'Many car policies and credit cards leave out big rental trucks. Ask your insurance agent before you turn down the rental cover.', { at: ['move', -7] }],
    ['internet', 'Book the internet', 'Installers can be a week or more out. Ask the HOA first if any service comes with the dues.', { at: ['move', -14] }],
    ['power', 'Start the electric in your name', 'Duke Energy and OUC each serve part of 32828. Ask the seller which one has this house, then start service for the day you get the keys.', { at: ['close', -5] }],
    ['water', 'Start water and sewer', 'Likely Orange County Utilities, 407-836-5515. Confirm with the seller.', { at: ['close', -5], href: 'https://www.ocfl.net/WaterGarbageRecycling/WaterService.aspx', n: 'County water' }],
    ['propane', 'Sort out the propane tank', 'It feeds the pool heater. Ask who owns it. If it is leased, ask the gas company to move the account to you.', { at: ['close', -5] }],
    ['stays', 'Get a written list of what stays', 'Refrigerator, washer, dryer, blinds, pool gear. Then you know what to buy.', { at: ['close', -5] }],
    ['insure', 'Check that home insurance starts on closing day', 'If closing moves, the start date has to move too.', { at: ['close', -3] }],
    ['handover', 'Ask for everything that opens or runs the house', 'Keys, garage remotes, mailbox and gate keys, community pool cards, alarm code, manuals, and the roof, A/C and pool paperwork.', { at: ['close', -3] }],
    ['wire', 'Check wire instructions by phone', 'Call the title company on a number you looked up yourself. Never trust a number or a change that came by email.', { at: ['close', -2] }],
    ['walk', 'Do the final walkthrough', 'Run the A/C, every tap, the stove, the dishwasher and the garage door. Flush every toilet. Turn on the pool pump. Check that agreed repairs are done.', { at: ['close', -1] }],
    ['idcard', 'Bring photo ID to closing', 'Everyone who signs needs one that has not expired, with the same name as the papers.', { at: ['close', 0] }]]],
  ['empty', 'While the house is empty', 'The easiest week to do these. No furniture in the way.', [
    ['locks', 'Change the locks', 'More doors than you would think: the front doors, garage to laundry, Bath 4 to the pool, and the primary shower bath to the pool. Check the sliders latch.', { at: ['close', 0] }],
    ['opener', 'Clear the garage opener', 'Erase the old remotes, then pair yours. Do the keypad too, if there is one.', { at: ['close', 0] }],
    ['poolsafe', 'Make the pool safe before kids or dogs run loose', 'Four ways out lead to it: the family room sliders, two baths and the yard. Check that each one latches, and add alarms or a fence if you need them.', { at: ['close', 0] }],
    ['shutwater', 'Find the main water shutoff', 'Nobody has confirmed where it is. Look at the north side wall first, then the meter at the street. Make sure it turns.', { at: ['close', 0], href: EMG('E2'), n: 'Where to look' }],
    ['shutpower', 'Find the main breaker and read the labels', 'The panel is on the garage back wall. Fix any labels that are wrong.', { at: ['close', 0], href: EMG('E3'), n: 'Where it is' }],
    ['shutgas', 'Find the propane valve', 'On top of the tank, south side of the house.', { at: ['close', 0], href: EMG('E6'), n: 'Where it is' }],
    ['smoke', 'Test smoke and carbon monoxide alarms', 'Replace any over 10 years old. The date is on the back. Some ceilings are about 12 ft, so bring a tall ladder.', { at: ['close', 1] }],
    ['alarm', 'Deal with the old alarm system', 'There is an ADT keypad. Have the old codes wiped or have it disconnected.', { at: ['close', 2] }],
    ['photos', 'Photograph every room and every label', 'Walls, floors and ceilings while bare. Then the labels on the A/C, water heater, electrical panel and pool gear. Good for insurance.', { at: ['close', 1] }],
    ['filter', 'Read the A/C filter size and put in a new one', 'Nobody has written the size down yet. The air handler is in the garage.', { at: ['close', 1], href: PAGE('facts'), n: 'Save the size' }],
    ['clean', 'Clean it top to bottom', 'Cabinets, closets, refrigerator, baths and fans, before anything goes in them.', { at: ['move', -3] }],
    ['carpet', 'Clean or replace the carpet', 'All four bedrooms, the living room and the dining room have it. Give it a day or two to dry.', { at: ['move', -4] }],
    ['paint', 'Paint now if you are going to', 'Also anything else dusty or smelly.', { at: ['move', -5] }],
    ['cable', 'Run network cable and place the router', 'Much easier with bare walls.', { at: ['move', -4] }],
    ['blinds', 'Measure every window for blinds', 'Bedrooms and baths first. The front windows are arched.', { at: ['close', 1] }],
    ['tape', 'Tape measure the big pieces', 'Measure sofas, beds and the refrigerator, then the doors and turns they have to get through. Room sizes are in the house app, but use a tape for doors.', { at: ['close', 1], href: PAGE('rooms'), n: 'Room sizes' }],
    ['poolcare', 'Take over the pool', 'Pick a pool service, or buy a test kit and do it weekly. Water left alone turns green fast.', { at: ['close', 3] }]]],
  ['pack', 'Pack', 'Least used first.', [
    ['sort', 'Go through each room: keep, sell, give away, throw out', 'Less to move is the cheapest thing on this list.', { at: ['move', -21] }],
    ['supplies', 'Get boxes and supplies', 'See the Shopping tab.', { at: ['move', -18] }],
    ['plan', 'Decide which room each box goes to', 'Use the names in the house app and one tape color per room. Write the room on two sides, not the top.', { at: ['move', -18], href: PAGE('rooms'), n: 'Room names' }],
    ['packgarage', 'Pack the garage, closets, decor and off season clothes', '', { at: ['move', -14] }],
    ['packbooks', 'Pack books, toys, games and the spare room', 'Books go in small boxes.', { at: ['move', -10] }],
    ['dogs', 'Plan where the dogs will be on moving day', 'Away from open doors. Someone else\'s house beats a closed room.', { at: ['move', -7] }],
    ['kids', 'Plan who has the kids on moving day', '', { at: ['move', -7] }],
    ['dayoff', 'Take the day off work', 'And the day after, if you can.', { at: ['move', -14] }],
    ['hazard', 'Use up or drop off what cannot ride in the truck', 'Propane bottles, gas, paint, bleach and pool chemicals.', { at: ['move', -5] }],
    ['packkitchen', 'Pack the kitchen', 'Keep out one pan and a few plates. Stand plates on edge.', { at: ['move', -3] }],
    ['cords', 'Photograph the cords, then unplug', 'TV, computers and router. Bag each set of cords and label it.', { at: ['move', -2] }],
    ['hardware', 'Take apart beds and tables', 'Put the screws in a bag and tape it to the piece.', { at: ['move', -1] }],
    ['fridge', 'Empty the refrigerator', 'If yours is coming along, defrost it the day before.', { at: ['move', -1] }],
    ['first', 'Pack a first night box', 'One bag each: clothes, medicine, chargers. Plus toilet paper, towels, sheets, shower curtain, snacks and dog food.', { at: ['move', -1] }],
    ['papers', 'Put papers and valuables in your own car', 'IDs, closing papers, the lease, keys, medicine, jewelry, computers.', { at: ['move', -1] }]]],
  ['day', 'Moving day', '', [
    ['daytruck', 'Photograph the truck before you drive off', 'Every side, the inside, the fuel gauge and the mileage. Check that the dolly, straps and blankets are in it.', { at: ['move', 0] }],
    ['dayheight', 'Read the truck height before you drive', 'Big ones can be over 12 ft tall. Watch for low branches, gas station roofs and drive-throughs. Use a spotter to back up.', { at: ['move', 0] }],
    ['dayload', 'Load the heavy things first, against the cab', 'Refrigerator upright, mattresses and sofas on end, boxes stacked heavy to light. Strap it across every few feet.', { at: ['move', 0] }],
    ['dayparking', 'Keep the driveway clear for the truck', 'Check any HOA rules about trucks first.', { at: ['move', 0] }],
    ['dayfloors', 'Cover the floors and door frames', 'Cardboard on the tile, plastic film on the carpet.', { at: ['move', 0] }],
    ['daybeds', 'Make the beds first', 'Then everything else can wait until tomorrow.', { at: ['move', 0] }],
    ['daybath', 'Put soap, paper and towels in the baths', '', { at: ['move', 0] }],
    ['daycheck', 'Check the old place before the truck leaves', 'Attic, garage shelves, yard, dishwasher, behind doors.', { at: ['move', 0] }],
    ['dayhelpers', 'Feed the helpers', 'Plenty of water, and lunch.', { at: ['move', 0] }],
    ['dayreturn', 'Refuel, sweep out and return the truck', 'Match the fuel gauge in your photo. Look in the cab and the back for anything left behind.', { at: ['move', 0] }],
    ['daydoors', 'Close the pool doors and check the locks', 'Before the kids and dogs come in, and again before bed.', { at: ['move', 0] }]]],
  ['week', 'First week', '', [
    ['trash', 'Look up your trash days', 'Garbage and large items go one day, recycling and yard waste another. Put in the address to see which.', { at: ['move', 1], href: 'https://www.ocfl.net/CollectionSchedule', n: 'Find my days' }],
    ['carts', 'Check that the county carts are there', 'One for garbage, one for recycling. The county repairs or replaces them.', { at: ['move', 1], href: 'https://www.ocfl.net/WhatGoesWhere', n: 'Ask for a cart' }],
    ['hoa', 'Register with the HOA', 'Ask about pool and gate access, how to pay, and what needs approval. Outside paint, fences and trees often do. Ask if there is a second, larger association.', { at: ['move', 3] }],
    ['tour', 'Show everyone the shutoffs', 'Water, power and gas. Everyone who lives here should know all three.', { at: ['move', 2], href: PAGE('emergency'), n: 'All shutoffs' }],
    ['backup', 'Save a backup of the house app', 'Your notes live in this browser only.', { at: ['move', 7], href: V2, n: 'Open the house' }],
    ['boxes', 'Flatten boxes for recycling', 'Or give them to the next person moving.', { at: ['move', 7] }]]],
  ['address', 'Change your address', 'Mail first. The rest in any order.', [
    ['usps', 'Forward the mail', 'At usps.com only. It costs $1.25 to check who you are. Sites that charge more are not the post office. Mail is forwarded for 12 months.', { at: ['move', -14], href: 'https://www.usps.com/manage/forward.htm', n: 'USPS' }],
    ['bank', 'Banks and cards', '', { at: ['move', -3] }],
    ['work', 'Work and payroll', 'Every employer, and health insurance if it is separate.', { at: ['move', -3] }],
    ['car', 'Car insurance', 'The price can change with the address, so ask.', { at: ['move', -3] }],
    ['vet', 'Vet and microchips', 'Update the chip company too. The vet does not do it for you.', { at: ['move', -3] }],
    ['doctors', 'Doctors, pharmacy and school', '', { at: ['move', 7] }],
    ['deliver', 'Deliveries, subscriptions and toll pass', 'Change the default address in shopping apps before the next order.', { at: ['move', 0] }],
    ['license', 'Driver license', 'Florida gives you 30 days after you move.', { at: ['move', 30], href: 'https://flhsmv.gov/name-and-address-changes/', n: 'State site' }],
    ['tag', 'Car registration', 'Also 30 days. It is a separate record from the license, so do both.', { at: ['move', 30], href: 'https://flhsmv.gov/name-and-address-changes/', n: 'State site' }]]],
  ['leave', 'Leave the old place', 'If you rent. This is what protects your deposit.', [
    ['leavedate', 'Confirm the last day and key return in writing', 'With your new mailing address, so the deposit and any notice can reach you.', { at: ['lease', -14] }],
    ['leavefix', 'Fill nail holes and fix small damage', '', { at: ['lease', -7] }],
    ['leaveoff', 'Set stop dates for power, water and internet', 'The day after your last day there, so you can still clean with the lights on.', { at: ['lease', -7] }],
    ['leaveclean', 'Clean everything, inside the oven and refrigerator too', 'Keep the receipt if you hire it out.', { at: ['lease', -3] }],
    ['leavephotos', 'Film every room, empty', 'Walls, floors, inside appliances, yard, and the meters. Do it the day you hand over the keys.', { at: ['lease', 0] }],
    ['leavekeys', 'Return keys and remotes and get a receipt', 'A text that says "got the keys" is enough.', { at: ['lease', 0] }],
    ['leaverenters', 'Cancel renters insurance, but not before the last day', '', { at: ['lease', 1] }],
    ['leavedeposit', 'Watch for the deposit', 'In Florida a landlord who wants to keep any of it has 30 days to send you written notice. You then have 15 days to object, in writing.', { at: ['lease', 30], href: 'https://m.flsenate.gov/Statutes/83.49', n: 'The law' }]]],
  ['after', 'Once you are in', '', [
    ['homestead', 'File for homestead exemption', 'Lowers your property tax. You must own the house and live in it on January 1, then file by March 1 that year.', { at: ['homestead', 0], href: 'https://ocpafl.org/homestead', n: 'Property Appraiser' }],
    ['deedmail', 'Ignore letters that sell a copy of your deed', 'They look official. The county records the deed for you.', { at: ['close', 21] }],
    ['loan', 'Make the first mortgage payment', 'Check the date in your closing papers. If a letter says to pay someone new, call your lender first.', { at: ['close', 25] }],
    ['closingfile', 'Save the closing papers in two places', '', { at: ['close', 7] }],
    ['upkeep', 'Start the upkeep list', 'Filters, pool and A/C drain come around first.', { at: ['move', 14], href: V2 + '#t=upkeep:due', n: 'Upkeep' }]]]
];
// Numbers are for about a three bedroom house. They are an estimate to start from.
export const SHOP = [
  ['s-box', 'Boxes and packing', 'Enough to start for about three bedrooms. Buy more if you run out.', [
    ['b-small', '20 small boxes', 'Books, tools, cans, anything heavy'], ['b-med', '25 medium boxes', 'Kitchen, toys, electronics'], ['b-large', '10 large boxes', 'Bedding, pillows, stuffed animals'], ['b-dish', '5 dish boxes', 'Plates and glasses. Buy these new'], ['b-robe', '5 wardrobe boxes', 'Or trash bags over clothes still on hangers'], ['b-tv', 'A TV box for each TV', 'If you did not keep the original'],
    ['b-tape', '8 rolls of packing tape and 2 tape guns', ''], ['b-paper', '25 lb of packing paper', 'Towels and clothes work too'], ['b-wrap', 'Bubble wrap and 2 rolls of stretch wrap', ''], ['b-matt', 'A bag for each mattress', ''], ['b-mark', 'Markers and a tape color for each room', ''], ['b-zip', 'Zip bags', 'For screws and cords'], ['b-tote', '5 to 10 lidded bins', 'For the garage, where cardboard gets damp']]],
  ['s-rent', 'Rent or borrow', '', [
    ['r-dolly', 'Furniture dolly, hand truck and ratchet straps', 'Get an appliance dolly if the refrigerator or washer is coming'], ['r-blank', '24 moving blankets', ''], ['r-ladder', 'A tall ladder', 'Family room, kitchen and foyer ceilings are about 12 ft']]],
  ['s-first', 'For the first day', '', [
    ['f-locks', 'New locks or a rekey kit', 'Count the outside doors at the walkthrough'], ['f-curtain', 'Shower curtains, liners and rings', 'Bath 3 and Bath 4 have tubs. Look before you buy'], ['f-paper', 'Toilet paper, hand soap and a trash can for each bath', 'There are four'], ['f-plunger', 'A plunger', 'Before you need it'], ['f-clean', 'Cleaning kit, vacuum bags and trash bags', ''], ['f-bulbs', 'Light bulbs and 9 volt and AA batteries', ''], ['f-ext', 'Fire extinguishers', 'One for the kitchen, one for the garage'], ['f-tools', 'Tape measure, screwdrivers, utility knife, flashlight', 'Keep these out of the truck'], ['f-gloves', 'Work gloves with grip', 'A pair for each person'], ['f-aid', 'First aid kit', ''], ['f-food', 'Water, snacks, paper plates and coffee', 'Enough for the helpers']]],
  ['s-house', 'For this house', 'Wait until you know what stays and what fits.', [
    ['h-filter', 'A/C filters', 'Read the size off the old one first'], ['h-blinds', 'Blinds or curtains', 'Bedrooms first. Measure each window'], ['h-pool', 'Pool test kit, skimmer net and brush', 'Ask what is staying'], ['h-poolalarm', 'Door alarms or a pool fence', ''], ['h-alarms', 'Smoke and carbon monoxide alarms', 'If the old ones are past 10 years'], ['h-hose', 'Garden hose and nozzle', ''], ['h-mats', 'Door mats', 'Front, garage and pool doors'], ['h-laundry', 'Washer and dryer', 'Only if they do not stay. Look at the dryer plug before you buy'], ['h-fridge', 'Refrigerator', 'Only if it does not stay. Measure the space'], ['h-yard', 'Lawn mower and yard tools, or a lawn service', '']]]
];
const read = L => L.map(([id, n, s, items]) => ({ id, n, s, items: items.map(([i, t, more, o = {}]) => ({ id: i, t, s: more, g: id, ...o })) }));
export const TABS = { todo: read(TODO), shop: read(SHOP) };

// ---------- what this browser remembers
const KEY = /^(mv|mvx|mvd)\.([\w-]{1,40})@$/;
const ISO = /^(20|21)\d\d-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$/;
export const k = { tick: id => `mv.${id}@`, own: id => `mvx.${id}@`, date: id => `mvd.${id}@` };
export const datesOf = found => Object.fromEntries(Object.keys(ANCHORS).map(a => [a, ISO.test(found[k.date(a)] || '') ? found[k.date(a)] : '']));
export function ownItems(found) {
  const out = [], ids = new Set([...TABS.todo, ...TABS.shop].map(g => g.id));
  for (const key in found) { const m = KEY.exec(key); if (!m || m[1] !== 'mvx') continue; let o; try { o = JSON.parse(found[key]); } catch (e) { continue; }
    if (!o || typeof o.t !== 'string' || !o.t.trim()) continue; out.push({ id: m[2], t: o.t.slice(0, 200), s: '', g: ids.has(o.g) ? o.g : 'week', d: ISO.test(o.d || '') ? o.d : '', own: true }); }
  return out.sort((a, b) => a.id.localeCompare(b.id));
}
// You have to own and live in the house on January 1, then file by March 1 of that year.
export const homesteadBy = move => { if (!move) return ''; const y = +move.slice(0, 4) + (move.slice(5) === '01-01' ? 0 : 1); return y + '-03-01'; };
export function dueOf(item, dates) {
  if (item.d) return item.d; if (!item.at) return ''; const [a, n] = item.at;
  if (a === 'homestead') return homesteadBy(dates.move); return dates[a] ? addDays(dates[a], n) : '';
}
// Everything the page shows, worked out from the saved data.
export function view(found, today) {
  const dates = datesOf(found), own = ownItems(found), tabs = {};
  for (const t in TABS) tabs[t] = TABS[t].map(g => { const items = [...g.items, ...own.filter(o => o.g === g.id)].map(i => { const v = found[k.tick(i.id)], due = dueOf(i, dates); return { ...i, due, done: v === '1', off: v === 'x', late: !!due && v !== '1' && daysTo(due, today) < 0 }; });
    const on = items.filter(i => !i.off); return { ...g, items, left: on.filter(i => !i.done).length, total: on.length }; });
  const count = t => ({ n: tabs[t].reduce((a, g) => a + g.total, 0), left: tabs[t].reduce((a, g) => a + g.left, 0) });
  const open = tabs.todo.flatMap(g => g.items).filter(i => !i.done && !i.off && i.due).sort((a, b) => a.due.localeCompare(b.due));
  return { dates, tabs, todo: count('todo'), shop: count('shop'), next: open.filter(i => daysTo(i.due, today) <= 7), later: open.find(i => daysTo(i.due, today) > 7) || null };
}

// ---------- sending it to the other phone. The data rides after the # in a link, which browsers never send to the website.
// Merging is store.js merge(): the newest tick wins, whichever phone it came from.
const b64 = { to: b => { let s = ''; for (const x of b) s += String.fromCharCode(x); return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''); }, from: s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0)) };
const pipe = async (b, t) => new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(t)).arrayBuffer());
export async function pack(d) {
  const L = [...new Set([...Object.keys(d.found), ...Object.keys(d.ts).filter(x => x.startsWith('found:')).map(x => x.slice(6))])].filter(x => KEY.test(x)).map(x => [x.slice(0, -1), d.found[x] ?? 0, d.ts['found:' + x] || 1]);
  const b = new TextEncoder().encode(JSON.stringify(L)); return globalThis.CompressionStream ? 'z' + b64.to(await pipe(b, new CompressionStream('deflate-raw'))) : 'j' + b64.to(b);
}
// Gives { found, ts } ready for merge(), or null if the link is damaged or not ours.
export async function unpack(s, now = Date.now()) {
  try { if (s.length > 60000) return null; let b = b64.from(s.slice(1)); if (s[0] === 'z') b = await pipe(b, new DecompressionStream('deflate-raw')); else if (s[0] !== 'j') return null;
    const L = JSON.parse(new TextDecoder().decode(b)), out = { found: {}, ts: {} }; if (!Array.isArray(L)) return null;
    for (const r of L.slice(0, 1000)) { if (!Array.isArray(r) || typeof r[0] !== 'string') continue; const key = r[0] + '@', t = r[2]; if (!KEY.test(key) || !Number.isFinite(t) || t < 1) continue;
      if (typeof r[1] === 'string' && r[1] && r[1].length <= 500) out.found[key] = r[1]; else if (r[1] !== 0) continue; out.ts['found:' + key] = Math.min(t, now); }
    return Object.keys(out.ts).length ? out : null; } catch (e) { return null; }
}
