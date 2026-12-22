// The text you send to ask for a quote. It should read like a person typed it on a phone: short, no lists, no dashes, no sales talk.
// The address is only there if you add it.
const lower = s => /^(A\/C|[A-Z]{2,}|[A-Z]\/)/.test(s) ? s : s.charAt(0).toLowerCase() + s.slice(1);
// A dash used as punctuation becomes a comma. Hyphens inside words (single-pane) stay.
export const plain = s => String(s || '').replace(/\s+[-\u2013\u2014]+\s+|\s*[\u2013\u2014]+\s*/g, ', ').replace(/\s+/g, ' ').replace(/ ,/g, ',').replace(/[;:]\s/g, ', ').trim();
const noDot = s => plain(s).replace(/[.!?]+$/, '');
const joined = L => L.length < 2 ? L.join('') : L.slice(0, -1).join(', ') + ' and ' + L[L.length - 1];
const AN = /^(electrician|a\/c|irrigation|engineer)/i;

export function askText(items, o = {}) {
  // A written scope says it best, but only for a few things; a long job gets the short names.
  const scoped = items.length <= 3 && items.every(i => i.scope), scopes = scoped ? items.map(i => noDot(i.scope) + '.').join(' ') : '';
  const hi = o.name ? `Hi ${String(o.name).trim().split(/\s+/)[0]}` : 'Hi there', where = o.address ? ` at ${plain(o.address)}` : o.area ? ` in ${plain(o.area)}` : '';
  const said = items.filter(i => i.say).map(i => noDot(i.say)), rest = items.filter(i => !i.say).map(i => lower(noDot(i.t))); let s = '';
  if (scoped) s = `I have ${items.length === 1 ? 'something' : items.length === 2 ? 'a couple of things' : 'a few things'} at my house${where} I need help with. ${scopes}`;
  else if (said.length && !rest.length) s = `I need to ${joined(said)}. The house is${where || ' in your area'}.`;
  else if (rest.length === 1 && !said.length) s = `I have something at my house${where} I need fixed, ${rest[0]}.`;
  else s = `I have ${items.length === 2 ? 'a couple of' : 'a few'} things at my house${where} I need fixed, ${joined(rest)}.` + (said.length ? ` I also need to ${joined(said)}.` : '');
  if (o.detail) s += ' ' + noDot(o.detail) + '.';
  const many = items.length > 1, ends = [many ? 'Could you come take a look and give me a price for all of it?' : 'Could you come take a look and give me a price?'];
  if (o.photos) ends.push('I can send photos if that helps.'); if (o.when) ends.push(`${cap(noDot(o.when))} works best for me.`); ends.push('Thanks');
  return `${hi}, ${s} ${ends.join(' ')}`.replace(/\s+/g, ' ').trim();
}
const cap = s => s.charAt(0).toUpperCase() + s.slice(1);
export function chaseText(name, items) { const w = items.length === 1 ? (items[0].say ? 'the work I asked about' : 'the ' + lower(noDot(items[0].t))) : 'the work at my house'; return `Hi${name ? ' ' + String(name).trim().split(/\s+/)[0] : ''}, just checking in on the quote for ${w}. Do you still have time for it? Thanks`; }
export function acceptText(name, items, price) { return `Hi${name ? ' ' + String(name).trim().split(/\s+/)[0] : ''}, let's go ahead with ${items.length > 1 ? 'the work you quoted' : 'it'}${price ? ' at ' + price : ''}. What day works for you? Thanks`; }
export const smsLink = (phone, body) => `sms:${String(phone).replace(/[^\d+*#]/g, '')}?&body=${encodeURIComponent(body)}`; // "?&" opens with the text filled in on both iPhone and Android
export const mailLink = (to, subject, body) => `mailto:${encodeURIComponent(to).replace(/%40/g, '@')}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
