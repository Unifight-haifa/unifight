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
