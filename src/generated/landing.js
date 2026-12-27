(() => {
  const H = document.documentElement, LANGS = ['he', 'ru', 'en'];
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

// lead form, shared by the landing and the contact page
(() => {
  const f = document.getElementById('lead-f');
  if (!f) return;
  const L = document.documentElement.lang, el = f.elements, done = document.getElementById('lead-done');
  const tel = () => el.phone.value.replace(/[\s().-]/g, '');
  // Israeli mobile, landline or 07x number, written 0…, 972… or +972…
  // empty is left to `required`, which is off while the form only opens WhatsApp
  const check = () => el.phone.setCustomValidity(!tel() || /^(?:\+?9720?|0)(?:[57]\d{8}|[2-489]\d{7})$/.test(tel()) ? '' : f.dataset.badPhone);
  el.phone.addEventListener('input', check);
  // our own messages, in the page language; without JS the browser's stay
  f.noValidate = true;
  const why = i => i.type === 'checkbox' ? f.dataset.errConsent : i.type === 'radio' ? f.dataset.errChoose
    : i.validity.customError ? i.validationMessage : i.name === 'age' && !i.validity.valueMissing ? f.dataset.errAge : f.dataset.errEmpty;
  const mark = i => {
    const id = `err-${i.name}`;
    document.getElementById(id)?.remove();
    const group = [...f.querySelectorAll(`[name="${i.name}"]`)];
    group.forEach(x => { x.removeAttribute('aria-invalid'); x.removeAttribute('aria-describedby'); });
    if (i.validity.valid) return;
    const p = Object.assign(document.createElement('p'), { id, className: 'lf-err', textContent: why(i) });
    // hidden from the label's name, still read through aria-describedby
    p.setAttribute('aria-hidden', 'true');
    if (i.type === 'checkbox') i.closest('label').after(p); else (i.closest('fieldset') || i.closest('label')).append(p);
    group.forEach(x => { x.setAttribute('aria-invalid', 'true'); x.setAttribute('aria-describedby', id); });
  };
  f.addEventListener('input', e => { if (e.target.hasAttribute('aria-invalid')) { check(); mark(e.target); } });
  // a venue page links here with its hall; an unknown id would leave the select blank
  const hall = new URLSearchParams(location.search).get('hall');
  if ([...el.hall.options].some(o => o.value === hall)) el.hall.value = hall;
  // a venue card or a schedule venue opens the form with its hall chosen
  document.addEventListener('click', e => {
    const a = e.target.closest('a[data-hall]');
    if (a) el.hall.value = a.dataset.hall;
  });
  // a line whose optional value is empty is left out
  // the fields keep what was typed
  done.querySelector('.lf-again').addEventListener('click', () => { done.hidden = true; f.hidden = false; el.name.focus(); });
  const fill = (tpl, v) => tpl.split('\n').filter(l => !(l.includes('{phone}') && !v.phone)).join('\n').replace(/\{(\w+)\}/g, (_, k) => v[k]).trim();
  const wa = text => f.dataset.wa + '?text=' + encodeURIComponent(text);
  f.addEventListener('submit', e => {
    e.preventDefault();
    check();
    [...el].filter(i => i.willValidate).forEach(mark);
    const bad = f.querySelector('[aria-invalid]');
    if (bad) return bad.focus();
    const opt = el.hall.selectedOptions[0], who = f.querySelector('[name=who]:checked').parentNode;
    const v = { name: el.name.value.trim(), phone: el.phone.value.trim(), age: el.age.value, hall: opt.label,
      who: who.querySelector(`[data-l=${L}]`).textContent, message: el.message.value.trim() };
    const show = viaWa => {
      done.querySelector('.lf-ok-msg').hidden = viaWa;
      done.querySelector('.lf-wa-msg').hidden = !viaWa;
      // if the POST failed the details still reach the club through this button
      done.querySelector('[data-after-wa]').href = wa(viaWa ? fill(f.dataset.tpl, v) : fill(f.dataset.after, v));
      const g = done.querySelector('[data-after-group]');
      if (opt.dataset.group) { g.href = opt.dataset.group; g.hidden = false; }
      f.hidden = true; done.hidden = false; done.focus();
    };
    // honeypot filled: a bot, so it gets the thank-you and nothing is sent
    if (el.website.value) return show(false);
    document.dispatchEvent(new CustomEvent('ga', { detail: { name: 'lead_submit', params: { venue: el.hall.value || 'none', method: f.dataset.endpoint ? 'form' : 'whatsapp' } } }));
    if (!f.dataset.endpoint) { open(wa(fill(f.dataset.tpl, v)), '_blank', 'noopener'); return show(true); }
    const body = new URLSearchParams(new FormData(f));
    body.set('phone', tel()); body.set('lang', L); body.set('hall_name', v.hall);
    // Apps Script sends no CORS headers, so the response is opaque; reaching it is the success signal
    fetch(f.dataset.endpoint, { method: 'POST', mode: 'no-cors', body }).then(() => show(false), () => show(true));
  });
})();
