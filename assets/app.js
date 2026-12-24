/* مَدار — static front-end. Content comes from data/site.js (built by build.py).
   English is the reading language; every card carries its Arabic behind a toggle. */
(function () {
  const D = window.SITE_DATA;
  const $ = (s) => document.querySelector(s);
  const LIMIT = Number(new URLSearchParams(location.search).get('n')) || Infinity;

  const MONTHS = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  const DAYS = ['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
  const TINTS = ['#F6E3CF','#EFE7C8','#DFEBDD','#F1DDE1','#E6E2F0','#F7E7D0','#E3EDE8','#F3E1D6'];

  // a drawn arrow, so it can never fall back to a missing glyph
  const ARROW = '<svg class="arw" viewBox="0 0 12 12" aria-hidden="true"><path d="M2.6 9.6 9.6 2.6M9.6 2.6H4.8M9.6 2.6v4.8" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/></svg>';

  /* ---------- text ---------- */
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;' }[c]));

  // wrap Latin/digit runs inside Arabic text so they keep their own direction
  const LAT = /[A-Za-z0-9][A-Za-z0-9@._+\-\/%:'’]*(?:[ ,][A-Za-z0-9][A-Za-z0-9@._+\-\/%:'’]*)*/g;
  function bidi(text) {
    const t = String(text == null ? '' : text);
    let out = '', last = 0, m;
    LAT.lastIndex = 0;
    while ((m = LAT.exec(t)) !== null) {
      let gap = t.slice(last, m.index);
      if (/[\u0621-\u064A]$/.test(gap)) gap += '\u2060'; // keep و attached to a Latin word
      out += esc(gap);
      let run = m[0];
      if (run.length <= 24 && run.split(' ').length <= 3) run = run.replace(/ /g, '\u00a0');
      out += '<span class="ltr" dir="ltr">' + esc(run) + '</span>';
      last = m.index + m[0].length;
    }
    return out + esc(t.slice(last));
  }

  const tint = (s) => { let h = 0; for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) % 9973; return TINTS[h % TINTS.length]; };
  const first = (s) => (s.replace(/^ال/, '').trim()[0] || '•').toUpperCase();
  const host = (u) => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch (e) { return ''; } };

  /* ---------- time ---------- */
  const fmtTime = (d) => {
    let h = d.getHours(); const m = String(d.getMinutes()).padStart(2, '0');
    const ap = h < 12 ? 'AM' : 'PM'; h = h % 12 || 12;
    return h + ':' + m + ' ' + ap;
  };
  function rel(iso) {
    if (!iso) return '';
    const d = new Date(iso); if (isNaN(d)) return '';
    const now = new Date();
    const a = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    const b = new Date(d.getFullYear(), d.getMonth(), d.getDate());
    const days = Math.round((a - b) / 86400000);
    if (days <= 0) return 'Today ' + fmtTime(d);
    if (days === 1) return 'Yesterday ' + fmtTime(d);
    if (days === 2) return '2 days ago';
    if (days < 7) return days + ' days ago';
    return d.getDate() + ' ' + MONTHS[d.getMonth()];
  }

  /* ---------- days ---------- */
  const cairoFmt = new Intl.DateTimeFormat('en-CA', { timeZone: 'Africa/Cairo', year: 'numeric', month: '2-digit', day: '2-digit' });
  const cairoDay = (d) => cairoFmt.format(d);
  const todayKey = cairoDay(new Date());
  const yestKey = cairoDay(new Date(Date.now() - 86400000));
  function dayLabel(key) {
    if (key === todayKey) return 'Today';
    if (key === yestKey) return 'Yesterday';
    const d = new Date(key + 'T12:00:00');
    if (isNaN(d)) return 'Earlier';
    return DAYS[d.getDay()].slice(0, 3) + ' ' + d.getDate() + ' ' + MONTHS[d.getMonth()];
  }

  /* ---------- quote of the day ---------- */
  function quoteHeader() {
    const qs = D.quotes || [];
    if (!qs.length) return '';
    const day = Math.floor(Date.now() / 86400000);
    const q = qs[((day % qs.length) + qs.length) % qs.length];
    const long = q.en.length > 150 ? ' long' : '';
    return `
      <p class="q-label">Quote of the day</p>
      <p class="q-text${long}" dir="ltr">“${esc(q.en)}”</p>
      <p class="q-by" dir="ltr"><b>${esc(q.author)}</b><span class="q-sep">·</span><span class="q-book">${esc(q.book)}</span><span class="q-where">${esc(q.year || '')}</span></p>`;
  }

  /* ---------- shared pieces ---------- */
  const arButton = (has) => has
    ? '<button class="ar-tog" aria-expanded="false"><span class="tick"></span>العربية</button>'
    : '';
  const arabicBody = (i, withTitle) => {
    if (!i.summary_ar) return '';
    const head = withTitle && i.title_ar ? `<p class="ar-t">${bidi(i.title_ar)}</p>` : '';
    return `<div class="ar-body" dir="rtl" hidden>${head}<p class="ar-s">${bidi(i.summary_ar)}</p></div>`;
  };
  const origLink = (i) => `<a class="orig" href="${esc(i.url)}" target="_blank" rel="noopener">Original ${ARROW}</a>`;
  const footRow = (i, withTitle) => `<div class="foot">${arButton(!!i.summary_ar)}${origLink(i)}</div>`
    + arabicBody(i, withTitle);

  const enHead = (i) => i.title ? `<h3 class="en-h" dir="ltr">${esc(i.title)}</h3>` : '';
  const enBody = (i) => i.summary_en ? `<p class="en-p" dir="ltr">${esc(i.summary_en)}</p>` : '';

  const personCard = (i, n) => {
    const body = i.native_ar
      ? `<h3 class="ar-h" dir="rtl">${bidi(i.title_ar)}</h3><p class="ar-p" dir="rtl">${bidi(i.summary_ar)}</p>`
      : enHead(i) + enBody(i);
    const foot = i.native_ar
      ? `<div class="foot"><span class="chip">Arabic original</span>${origLink(i)}</div>`
      : footRow(i, true);
    return `<article class="post p-person" style="animation-delay:${Math.min(n, 8) * 30}ms">
      <div class="who">
        <span class="ava" style="background:${tint(i.source)}">${esc(first(i.source))}</span>
        <span class="who-t"><b>${esc(i.source)}</b><span class="m">${rel(i.published)}</span></span>
      </div>${body}${foot}</article>`;
  };

  const newsCard = (i, n) => `
    <article class="post p-news" style="animation-delay:${Math.min(n, 8) * 30}ms">
      <p class="kick"><span class="src">${esc(i.source)}</span><span class="dot">·</span><span class="m">${fmtTime(new Date(i.published))}</span></p>
      ${enHead(i)}${enBody(i)}${footRow(i, true)}
    </article>`;



  const paperCard = (i, n) => `
    <article class="post row" style="animation-delay:${Math.min(n, 8) * 30}ms">
      <p class="kick"><span class="src">${esc(i.source)}</span><span class="dot">·</span><span class="m">${rel(i.published)}</span></p>
      ${enHead(i)}${enBody(i)}
      ${i.meta && i.meta.upvotes ? `<div class="chips"><span class="chip"><b dir="ltr">${i.meta.upvotes}</b> upvotes on Hugging Face</span></div>` : ''}
      ${footRow(i, true)}
    </article>`;

  const modelCard = (i, n) => {
    const m = i.meta || {};
    return `<article class="post row" style="animation-delay:${Math.min(n, 8) * 30}ms">
      <p class="kick"><span class="src">${esc(i.provider)}</span><span class="dot">·</span><span class="m">${rel(i.published)}</span></p>
      <p class="mname" dir="ltr">${esc(i.model)}</p>
      ${enBody(i)}
      <div class="chips">
        ${m.context ? `<span class="chip"><b dir="ltr">${esc(m.context)}</b> tokens</span>` : ''}
        ${m.in ? `<span class="chip">input <b dir="ltr">${esc(m.in)}</b> / 1M tokens</span>` : ''}
        ${m.out ? `<span class="chip">output <b dir="ltr">${esc(m.out)}</b> / 1M tokens</span>` : ''}
      </div>
      ${footRow(i, true)}
    </article>`;
  };

  /* ---------- reading companion ---------- */
  const rkey = (id) => 'madar.read.' + id;
  const rload = (id) => { try { return new Set(JSON.parse(localStorage.getItem(rkey(id)) || '[]')); } catch (e) { return new Set(); } };
  const rsave = (id, set) => { try { localStorage.setItem(rkey(id), JSON.stringify([...set])); } catch (e) {} };

  const readingHTML = () => {
    const books = D.reading || [];
    if (!books.length) return '';
    return books.map((b) => {
      const read = rload(b.id);
      const total = b.pages.length;
      const next = b.pages.find((p) => !read.has(p.n));
      const done = total - b.pages.filter((p) => !read.has(p.n)).length;
      const pct = Math.round((done / total) * 100);
      const head = `<div class="reader" data-book="${esc(b.id)}">
        <p class="kick"><span class="src">Reading companion</span><span class="dot">·</span>
          <span class="m">${esc(b.title)}</span></p>
        <div class="rprog"><span class="bar"><i style="width:${pct}%"></i></span>
          <span class="rtxt"><b>${done}</b> of ${total} pages · ${total - done} left</span></div>`;
      if (!next) {
        return head + `<p class="rhead">You finished this book.</p>
          <p class="rwhy"><span class="lbl">Done</span>Every page is ticked. The next book joins here when it is ready.</p>
          </div>`;
      }
      const ar = next.ar
        ? `<p class="rar" dir="rtl">${bidi(next.ar)}</p>`
        : `<p class="rnote">The Arabic for this page arrives with the next daily run.</p>`;
      const why = next.why
        ? `<p class="rwhy"><span class="lbl">Why this page</span>${bidi(next.why)}</p>` : '';
      return head + `
        <p class="rhead">${esc(next.head)}</p>
        <p class="ren" dir="ltr">${esc(next.en)}</p>
        ${ar}${why}
        <div class="foot">
          <button class="rdone" data-book="${esc(b.id)}" data-page="${next.n}"><span class="tick"></span>Mark as read</button>
          <a class="orig" href="${esc(next.url)}" target="_blank" rel="noopener">Read at the source ${ARROW}</a>
        </div>
        <p class="rsrc">${esc(b.authors)} · ${esc(b.licence)} · page ${next.n} of ${total}</p>
      </div>`;
    }).join('');
  };

  const bookCard = (i) => `
    <article class="post row book">
      <p class="kick"><span class="src">Free online</span></p>
      <p class="mname" dir="ltr">${esc(i.title)}</p>
      <p class="by" dir="ltr">${esc(i.author)}</p>
      ${i.note_en ? `<p class="en-p">${esc(i.note_en)}</p>` : ''}
      ${i.who_en ? `<p class="who-line"><span>Good if</span> ${esc(i.who_en)}</p>` : ''}
      <div class="foot">
        <button class="ar-tog" aria-expanded="false"><span class="tick"></span>العربية</button>
        <a class="orig" href="${esc(i.url)}" target="_blank" rel="noopener">Read ${ARROW}</a>
      </div>
      <div class="ar-body" dir="rtl" hidden>
        <p class="ar-s">${bidi(i.note_ar)}</p><p class="ar-s">${bidi(i.who_ar)}</p></div>
    </article>`;

  const quoteCard = (q, n) => `
    <article class="post qt" style="animation-delay:${Math.min(n, 8) * 30}ms">
      <blockquote class="qt-line" dir="ltr">“${esc(q.en)}”</blockquote>
      <p class="qt-by" dir="ltr"><b>${esc(q.author)}</b><span class="q-sep">·</span>${esc(q.book)}<span class="q-where">${esc(q.year || '')}</span></p>
      <div class="qt-ctx">
        <p><span class="lbl">The book</span>${esc(q.what_en || '')}</p>
        <p><span class="lbl">Why it matters</span>${esc(q.why_en || '')}</p>
      </div>
      <div class="foot">
        <button class="ar-tog" aria-expanded="false"><span class="tick"></span>العربية</button>
      </div>
      <div class="ar-body" dir="rtl" hidden>
        <p class="ar-s">${bidi(q.what_ar)}</p><p class="ar-s">${bidi(q.why_ar)}</p></div>
    </article>`;

  /* ---------- sections ---------- */
  const cut = (a) => a.slice(0, LIMIT === Infinity ? a.length : LIMIT);
  const label = (t) => `<div class="sub"><h3>${t}</h3><span class="rule"></span></div>`;
  const empty = (t) => `<div class="empty">${t}</div>`;

  let newsDay = new URLSearchParams(location.search).get('day') || null;

  const newsHTML = () => {
    const items = cut(D.news);
    if (!items.length) return empty('No news today.');
    const days = [], groups = {};
    items.forEach((i) => {
      const k = i.day || 'earlier';
      if (!groups[k]) { groups[k] = []; days.push(k); }
      groups[k].push(i);
    });
    if (!newsDay || !groups[newsDay]) newsDay = days[0];
    const strip = '<div class="days">' + days.map((k) => `
      <button class="dchip${k === newsDay ? ' on' : ''}" data-day="${esc(k)}" aria-selected="${k === newsDay}">
        <span>${esc(dayLabel(k))}</span><span class="c">${groups[k].length}</span>
      </button>`).join('') + '</div>';
    return strip + groups[newsDay].map(newsCard).join('');
  };

  const SECTIONS = [
    { id: 'people', label: 'People',
      html: () => cut(D.people).map(personCard).join('') || empty('Nothing new from anyone today.') },
    { id: 'news', label: 'News', html: newsHTML },
    { id: 'papers', label: 'Papers',
      html: () => cut(D.papers).map(paperCard).join('')
        + label('Models') + cut(D.models).map(modelCard).join('') },
    { id: 'books', label: 'Books',
      html: () => readingHTML() + label('The shelf') + D.books.map(bookCard).join('') },
    { id: 'quotes', label: 'Quotes',
      html: () => (D.quotes || []).map(quoteCard).join('') },
  ];

  /* ---------- render ---------- */
  const panel = $('#panel'), switchEl = $('#switch');
  let current = (location.hash || '').replace('#', '');
  if (!SECTIONS.some((s) => s.id === current)) current = 'people';

  function renderTabs() {
    switchEl.innerHTML = SECTIONS.map((s) => `
      <button role="tab" data-tab="${s.id}" aria-selected="${s.id === current}">${s.label}</button>`).join('');
  }
  function show(tab, scroll) {
    const sec = SECTIONS.find((s) => s.id === tab);
    if (!sec) return;
    current = tab;
    panel.innerHTML = sec.html();
    renderTabs();
    if (history.replaceState) history.replaceState(null, '', '#' + tab);
    if (scroll) {
      const top = switchEl.getBoundingClientRect().top + window.scrollY - 8;
      if (window.scrollY > top) window.scrollTo({ top, behavior: 'smooth' });
    }
  }
  panel.addEventListener('click', (e) => {
    const t = e.target.closest('.rdone');
    if (t) {
      const id = t.dataset.book, n = Number(t.dataset.page);
      const set = rload(id);
      set.add(n);
      rsave(id, set);
      const top = switchEl.getBoundingClientRect().top + window.scrollY;
      show('books', false);
      window.scrollTo({ top, behavior: 'smooth' });
      return;
    }
    const d = e.target.closest('.dchip');
    if (d) {
      newsDay = d.dataset.day;
      const top = switchEl.getBoundingClientRect().top + window.scrollY;
      show('news', false);
      if (window.scrollY > top) window.scrollTo({ top: top - 4, behavior: 'smooth' });
      return;
    }
    const b = e.target.closest('.ar-tog');
    if (!b) return;
    const body = b.closest('.post').querySelector('.ar-body');
    if (!body) return;
    const open = body.hasAttribute('hidden');
    body.toggleAttribute('hidden', !open);
    b.setAttribute('aria-expanded', String(open));
    b.classList.toggle('on', open);
  });

  switchEl.addEventListener('click', (e) => {
    const b = e.target.closest('button[data-tab]');
    if (b) show(b.dataset.tab, true);
  });
  window.addEventListener('hashchange', () => {
    const t = (location.hash || '').replace('#', '');
    if (t && t !== current) show(t, false);
  });

  /* ---------- page furniture ---------- */
  const NAME = (D.site && D.site.name) || 'مَدار';
  const TAG = (D.site && D.site.tagline) || '';
  const mark = $('#mark'); if (mark) mark.textContent = NAME;
  const tagEl = $('.tag'); if (tagEl && TAG) tagEl.textContent = TAG;
  document.title = NAME + (TAG ? ' — ' + TAG : '');

  const now = new Date();
  $('#date').textContent = DAYS[now.getDay()] + ', ' + now.getDate() + ' ' + MONTHS[now.getMonth()];
  $('#quote').innerHTML = quoteHeader();

  const sources = new Set();
  ['people', 'news', 'papers', 'models'].forEach((k) => D[k].forEach((i) => sources.add(i.source)));
  const built = new Date(D.built_at);
  $('#foot').innerHTML =
    `Collected on <b>${built.getDate()} ${MONTHS[built.getMonth()]}</b> at <b>${fmtTime(built)}</b> from <b>${sources.size} sources</b>. ` +
    `Every card links to its original. The Arabic edition is a translation by <b>${NAME}</b>; numbers and quotes are as published. ` +
    `Books are chosen by hand, and every quote is verbatim from its book. ` +
    `<a class="rss" href="feed.xml">RSS</a> - the same news, in a reader.`;

  const setH = () => document.documentElement.style.setProperty('--mh', $('.top').offsetHeight + 'px');
  setH(); window.addEventListener('resize', setH);

  show(current, false);

  // screenshot helper: ?read=N ticks the first N pages of every book
  const preset = new URLSearchParams(location.search).get('read');
  if (preset && D.reading && D.reading.length) {
    D.reading.forEach((b) => {
      const set = new Set();
      b.pages.slice(0, Number(preset)).forEach((p) => set.add(p.n));
      try { localStorage.setItem('madar.read.' + b.id, JSON.stringify([...set])); } catch (e) {}
    });
    show(current, false);
  }

  // screenshot helper: ?ar=1 opens the first card's Arabic
  if (new URLSearchParams(location.search).get('ar')) {
    const b = document.querySelector('.post .ar-tog');
    if (b) b.click();
  }
})();
