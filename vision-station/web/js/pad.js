// Controller + keyboard navigation (Gamepad API). D-pad / stick moves between buttons, A = press, B = back,
// LB/RB = previous/next tab, Start = Finish tab. Arrow keys, Enter and Esc do the same on a keyboard.
export function initPad({ onBack, onTab, onStart, sound }) {
  const focusables = () => [...document.querySelectorAll('#stage .f')].filter(e => e.offsetParent && !e.disabled && !e.closest('[hidden]') && (!document.querySelector('#ov.show') || e.closest('#ov')));
  const cursor = document.querySelector('.cursor'); let usingPad = false;
  function show(el) { if (!usingPad || !el) { cursor.style.display = 'none'; return; } const st = document.getElementById('stage').getBoundingClientRect(), r = el.getBoundingClientRect(), k = st.width / 640;
    cursor.style.display = 'block'; cursor.style.left = ((r.left - st.left) / k - 30) + 'px'; cursor.style.top = ((r.top - st.top) / k + r.height / k / 2 - 17) + 'px'; }
  function move(dx, dy) {
    usingPad = true; const all = focusables(); if (!all.length) return; let cur = document.activeElement;
    if (!all.includes(cur)) { all[0].focus(); all[0].scrollIntoView({ block: 'nearest' }); show(all[0]); return; }
    const a = cur.getBoundingClientRect(), ax = a.left + a.width / 2, ay = a.top + a.height / 2; let best = null, bs = 1e9;
    for (const e of all) { if (e === cur) continue; const b = e.getBoundingClientRect(), bx = b.left + b.width / 2, by = b.top + b.height / 2, vx = bx - ax, vy = by - ay;
      const along = dx ? vx * dx : vy * dy, across = dx ? Math.abs(vy) : Math.abs(vx); if (along <= 4) continue; const sc = along + across * 2.2; if (sc < bs) { bs = sc; best = e; } }
    if (best) { best.focus({ preventScroll: true }); best.scrollIntoView({ block: 'nearest' }); show(best); sound('move'); }
  }
  const press = () => { const e = document.activeElement; if (e && e.classList.contains('f')) { if (e.tagName === 'INPUT' || e.tagName === 'TEXTAREA') e.focus(); else e.click(); } };
  addEventListener('keydown', e => {
    const typing = ['INPUT', 'TEXTAREA'].includes(document.activeElement?.tagName);
    const k = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (k && !(typing && (e.key === 'ArrowLeft' || e.key === 'ArrowRight'))) { e.preventDefault(); move(...k); }
    else if (e.key === 'Escape') { onBack(); } else if (e.key === 'Enter' && !typing && usingPad) { e.preventDefault(); press(); }
  });
  addEventListener('pointerdown', () => { usingPad = false; show(null); });
  const prev = {}; let rep = 0;
  function poll() {
    for (const gp of navigator.getGamepads ? navigator.getGamepads() : []) { if (!gp) continue;
      const b = i => gp.buttons[i] && gp.buttons[i].pressed, ax = gp.axes[0] || 0, ay = gp.axes[1] || 0;
      const dir = b(14) || ax < -0.6 ? [-1, 0] : b(15) || ax > 0.6 ? [1, 0] : b(12) || ay < -0.6 ? [0, -1] : b(13) || ay > 0.6 ? [0, 1] : null;
      const key = dir ? dir.join() : ''; if (key && (key !== prev.dir || ++rep > 14)) { move(...dir); rep = key !== prev.dir ? -10 : 0; } prev.dir = key;
      for (const [i, fn] of [[0, press], [1, onBack], [4, () => onTab(-1)], [5, () => onTab(1)], [9, onStart]]) { if (b(i) && !prev[i]) { usingPad = true; fn(); } prev[i] = b(i); }
    }
    requestAnimationFrame(poll);
  }
  addEventListener('gamepadconnected', () => { usingPad = true; }); requestAnimationFrame(poll);
  return { refresh: () => show(document.activeElement) };
}
