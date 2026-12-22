// Bottom sheet with three resting heights on a phone; the same element is the side panel on a desktop.
import { $, phone, clamp } from './util.js';
export function makeSheet(dock, onChange) {
  const body = $('#sheet'), grip = $('#grip'); let snap = 'peek', drag = null;
  const full = () => innerHeight - $('#tabs').offsetHeight - grip.offsetHeight - 74;
  const H = s => s === 'peek' ? 0 : s === 'half' ? Math.round(Math.min(innerHeight * .47, full())) : full();
  function set(s) {
    snap = s; dock.dataset.snap = s; document.body.classList.toggle('tall', phone() && s === 'full');
    dock.style.setProperty('--sh', H(s) + 'px');
    document.documentElement.style.setProperty('--dockh', (phone() ? H(s) : 0) + 'px');
    body.inert = phone() ? s === 'peek' : dock.classList.contains('shut');
    grip.setAttribute('aria-expanded', s !== 'peek'); grip.setAttribute('aria-label', s === 'peek' ? 'Open panel' : s === 'half' ? 'Make panel taller' : 'Close panel');
    onChange(s, H(s));
  }
  function down(e) { if (!phone() || e.button) return; drag = { y: e.clientY, h: H(snap), t: performance.now(), v: 0, ly: e.clientY, moved: false }; grip.setPointerCapture(e.pointerId); }
  grip.addEventListener('pointerdown', down);
  grip.addEventListener('pointermove', e => {
    if (!drag) return; const now = performance.now(), dy = drag.y - e.clientY;
    if (Math.abs(dy) > 4) { drag.moved = true; dock.classList.add('dragging'); }
    drag.v = .6 * drag.v + .4 * ((drag.ly - e.clientY) / Math.max(1, now - drag.t)); drag.t = now; drag.ly = e.clientY;
    const v = clamp(drag.h + dy, 0, full()) + 'px'; dock.style.setProperty('--sh', v); document.documentElement.style.setProperty('--dockh', v);
  });
  const up = () => {
    if (!drag) return; const d = drag; drag = null; dock.classList.remove('dragging'); if (!d.moved) return;
    grip.dataset.moved = '1'; setTimeout(() => delete grip.dataset.moved, 60);
    const h = clamp(d.h + d.y - d.ly + d.v * 160, 0, full());
    set(['peek', 'half', 'full'].reduce((a, b) => Math.abs(H(b) - h) < Math.abs(H(a) - h) ? b : a));
  };
  grip.addEventListener('pointerup', up); grip.addEventListener('pointercancel', up);
  grip.addEventListener('click', () => { if (!grip.dataset.moved) set({ peek: 'half', half: 'full', full: 'peek' }[snap]); });
  addEventListener('resize', () => set(snap));
  return { set, get snap() { return snap; }, open(want) { if (want) set(want); else if (snap === 'peek') set('half'); } };
}
