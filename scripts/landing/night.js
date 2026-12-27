(() => {
  const H = document.documentElement, LANGS = ['he', 'ru', 'en'];
  // the real site has one URL per language; only the single-file preview switches in place
  if (!H.hasAttribute('data-site')) {
    const setLang = (l, save) => {
      H.lang = l;
      H.dir = l === 'he' ? 'rtl' : 'ltr';
      document.querySelectorAll('[data-set-lang]').forEach(b => b.setAttribute('aria-pressed', b.dataset.setLang === l));
      if (save) try { localStorage.setItem('unifight-lang', l); } catch (e) {}
    };
    let l = location.hash.slice(1);
    if (!LANGS.includes(l)) try { l = localStorage.getItem('unifight-lang'); } catch (e) {}
    setLang(LANGS.includes(l) ? l : 'he', LANGS.includes(location.hash.slice(1)));
    document.querySelectorAll('[data-set-lang]').forEach(b => b.addEventListener('click', () => setLang(b.dataset.setLang, true)));
    addEventListener('hashchange', () => { const h = location.hash.slice(1); if (LANGS.includes(h)) setLang(h, true); });
  }
})();

(() => {
  const sec = document.getElementById('schedule');
  if (!sec) return;
  document.documentElement.classList.add('js');
  const days = [...sec.querySelectorAll('.day')], tabs = [...sec.querySelectorAll('.tab')];
  const store = (k, v) => { try { v === undefined ? (v = localStorage.getItem(k)) : localStorage.setItem(k, v); } catch (e) {} return v; };
  let grade = +(store('uf-grade') ?? -1), coach = store('uf-coach') || '';
  const sel = sec.querySelector('[data-venue-sel]');
  // one hall is open from the start; '' is a visitor's own "all halls"
  const first = sec.querySelector('.vb:not([data-venue=""])').dataset.venue;
  let picked = store('uf-venue'), venue = picked ?? first;
  if (venue && ![...sel.options].some(o => o.value === venue)) venue = first;
  // Saturday has no classes, so the week view opens on Sunday
  const wd = new Date().getDay(), today = wd === 6 ? -1 : wd;
  let shown = Math.max(today, 0), follow = true;
  const press = (sel, on) => sec.querySelectorAll(sel).forEach(b => b.setAttribute('aria-pressed', on(b)));
  const apply = () => {
    let total = 0;
    days.forEach((d, i) => {
      let n = 0;
      d.querySelectorAll('.ses:not([hidden])').forEach(s => {
        const [a, b] = s.dataset.g ? s.dataset.g.split('-').map(Number) : [NaN, NaN];
        const ok = (grade < 0 || (a <= grade && grade <= b)) && (!venue || s.dataset.v === venue) && (!coach || s.dataset.c === coach);
        s.classList.toggle('off', !ok); n += ok;
      });
      d.classList.toggle('empty', !n); d.classList.toggle('shown', i === shown); total += n;
      tabs[i].classList.toggle('none', !n);
    });
    // each hall and coach counts what the other filters leave, so a dead combination can't be picked
    const halls = {}, coaches = {};
    let any = 0;
    sec.querySelectorAll('.day .ses:not([hidden])').forEach(s => {
      const [a, b] = s.dataset.g ? s.dataset.g.split('-').map(Number) : [NaN, NaN];
      if (!(grade < 0 || (a <= grade && grade <= b))) return;
      if (!coach || s.dataset.c === coach) { halls[s.dataset.v] = (halls[s.dataset.v] || 0) + 1; any++; }
      // a hall nobody picked gives way, so it must not rule out a coach
      if (!venue || picked == null || s.dataset.v === venue) coaches[s.dataset.c] = 1;
    });
    sec.querySelectorAll('.vb').forEach(b => {
      const k = b.dataset.venue, n = k ? halls[k] || 0 : any;
      b.querySelector('b').textContent = n;
      b.disabled = !!k && !n && k !== venue;
    });
    [...sel.options].forEach(o => o.disabled = !!o.value && !halls[o.value] && o.value !== venue);
    sec.querySelectorAll('[data-coach]').forEach(b => { const k = b.dataset.coach; b.disabled = !!k && !coaches[k] && k !== coach; });
    // a filter the default hall can't meet looks across all halls instead
    if (!total && venue && picked == null) { venue = ''; return apply(); }
    // a new filter moves off a day it left empty; a day the visitor tapped stays
    if (follow && total && days[shown].classList.contains('empty')) { shown = days.findIndex(d => !d.classList.contains('empty')); return apply(); }
    tabs.forEach((t, i) => t.setAttribute('aria-pressed', i === shown));
    press('[data-grade]', b => +b.dataset.grade === grade);
    press('[data-coach]', b => b.dataset.coach === coach);
    sel.value = venue;
    // one hall picked: its whole week, headed by its card
    sec.classList.toggle('by-venue', !!venue);
    press('.vb', b => b.dataset.venue === venue);
    sec.querySelectorAll('[data-vp]').forEach(p => p.hidden = p.dataset.vp !== venue);
    sec.querySelector('.sc-none').classList.toggle('on', !total);
    sec.querySelector('.sc-count b').textContent = total;
  };
  days[today]?.classList.add('is-today'); tabs[today]?.classList.add('is-today');
  sec.addEventListener('click', e => {
    const b = e.target.closest('button, .ses-wa');
    if (!b) return;
    follow = b.dataset.tab === undefined;
    if (b.dataset.reset !== undefined) { store('uf-grade', grade = -1); store('uf-coach', coach = ''); store('uf-venue', picked = venue = ''); }
    else if (b.dataset.grade !== undefined) store('uf-grade', grade = +b.dataset.grade);
    else if (b.dataset.coach !== undefined) store('uf-coach', coach = b.dataset.coach);
    else if (b.dataset.tab !== undefined) shown = +b.dataset.tab;
    else if (b.classList.contains('vb')) { store('uf-venue', picked = venue = b.dataset.venue); viewed(); }
    else if (b.classList.contains('ses-wa')) {
      // prefill the class details in the visitor's language
      const s = b.closest('.ses'), L = document.documentElement.lang;
      const txt = [...s.querySelectorAll(`.ses-time, :is(.ses-grade, .ses-venue, .ses-coach, .ses-kind) [data-l=${L}]`)].map(x => x.textContent.trim());
      const day = b.closest('.day').querySelector(`.day-h [data-l=${L}]`).textContent;
      const vg = b.closest('.vg')?.querySelector(`.vg-h > [data-l=${L}]`);
      if (vg) txt.push(vg.textContent);
      b.href = b.href.split('?')[0] + '?text=' + encodeURIComponent(sec.querySelector(`.wa-msg[data-l=${L}]`).textContent + day + ', ' + txt.join(', '));
      return;
    }
    apply();
  });
  // Consent.astro forwards 'ga' events to GA4, and only after the visitor accepts
  const viewed = () => document.dispatchEvent(new CustomEvent('ga', { detail: { name: 'schedule_view', params: { venue: venue || 'all' } } }));
  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { viewed(); io.disconnect(); } });
    io.observe(sec.querySelector('.week'));
  }
  sel.addEventListener('change', () => { follow = true; store('uf-venue', picked = venue = sel.value); apply(); viewed(); });
  apply();
})();

(() => {
  const v = document.querySelector('.film-v');
  if (!v) return;
  const btn = document.querySelector('.film-pause');
  // the loop is decoration: it waits for a visitor who wants motion and data, and for the box to be in view
  let paused = matchMedia('(prefers-reduced-motion: reduce)').matches || !!navigator.connection?.saveData, seen = false;
  const sync = () => {
    btn.setAttribute('aria-pressed', paused);
    if (!paused && seen && !document.hidden) v.play().catch(() => {}); else v.pause();
  };
  if ('IntersectionObserver' in window) new IntersectionObserver(([e]) => { seen = e.isIntersecting; sync(); }, { threshold: 0.5 }).observe(v);
  document.addEventListener('visibilitychange', sync);
  btn.addEventListener('click', () => { paused = !paused; sync(); });
  sync();
})();

(() => {
  const w = document.getElementById('team-rail');
  if (!w) return;
  document.documentElement.classList.add('js');
  const rail = w.querySelector('.rail');
  w.addEventListener('click', e => {
    const b = e.target.closest('button');
    if (!b) return;
    if (b.dataset.dir) {
      const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
      rail.scrollBy({ left: +b.dataset.dir * rail.clientWidth * 0.8, behavior: calm ? 'auto' : 'smooth' });
      return;
    }
    const g = b.dataset.grp;
    w.querySelectorAll('[data-grp]').forEach(c => c.tagName === 'BUTTON'
      ? c.setAttribute('aria-pressed', c.dataset.grp === g) : (c.hidden = !!g && c.dataset.grp !== g));
    rail.scrollTo({ left: 0 });
  });
})();

(() => {
  const btns = document.querySelectorAll('.still-btn');
  btns.forEach(b => b.addEventListener('click', () => {
    const on = document.documentElement.classList.toggle('still');
    btns.forEach(x => x.setAttribute('aria-pressed', on));
  }));
  const hero = document.getElementById('top');
  if (!hero || !matchMedia('(pointer: fine) and (prefers-reduced-motion: no-preference)').matches) return;
  hero.addEventListener('pointermove', e => {
    const r = hero.getBoundingClientRect();
    hero.style.setProperty('--mx', (e.clientX - r.left) / r.width - 0.5);
    hero.style.setProperty('--my', (e.clientY - r.top) / r.height - 0.5);
  });
})();

(() => {
  // coach bios are popovers: Back closes the open one, like the photo and video viewers
  document.querySelectorAll('.bio-pop').forEach(p => p.addEventListener('toggle', e => {
    if (e.newState === 'open') history.pushState({ overlay: p.id }, '');
    else if (history.state?.overlay === p.id) history.back();
  }));
  addEventListener('popstate', () => document.querySelector('.bio-pop:popover-open')?.hidePopover());
})();
