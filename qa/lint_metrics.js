// Page measurement for qa/lint_page.py. Evaluated in the page through CDP Runtime.evaluate (awaitPromise).
// Read-only: it scrolls to trigger lazy images, then measures. Returns one JSON object; lint_page.py applies the rules.
(async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const W = window.innerWidth, VH = window.innerHeight;
  // 1. Load everything: scroll the page in steps (lazy <img> and Squarespace's ImageLoader), then wait for images + fonts.
  const H0 = document.documentElement.scrollHeight;
  for (let y = 0; y < H0; y += Math.round(VH * 0.7)) { window.scrollTo(0, y); await sleep(140); }
  window.scrollTo(0, document.documentElement.scrollHeight); await sleep(300);
  window.scrollTo(0, 0);
  try { await document.fonts.ready; } catch (e) {}
  await Promise.all([...document.images].map((i) => (i.complete ? 0 : new Promise((r) => { i.onload = i.onerror = r; setTimeout(r, 8000); }))));
  await sleep(600);

  // Every element, shadow roots included (making-change renders its nav and footer in a shadow root).
  const all = [];
  const walk = (node) => {
    for (const el of node.querySelectorAll('*')) { all.push(el); if (el.shadowRoot) walk(el.shadowRoot); }
  };
  walk(document);
  const parentOf = (el) => el.parentElement || (el.getRootNode && el.getRootNode().host) || null;
  const closestAny = (el, sel) => { for (let e = el; e; e = parentOf(e)) { if (e.matches && e.matches(sel)) return e; } return null; };
  const px = (v) => parseFloat(v) || 0;
  const rectOf = (el) => { const r = el.getBoundingClientRect(); return { x: r.left, y: r.top + window.scrollY, w: r.width, h: r.height, r: r.right, b: r.bottom + window.scrollY }; };
  const shown = (el) => {
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) return false;
    for (let e = el; e; e = parentOf(e)) {
      const cs = getComputedStyle(e);
      if (cs.visibility === 'hidden' || cs.display === 'none' || parseFloat(cs.opacity) < 0.05) return false;
    }
    return true;
  };
  const desc = (el) => {
    const id = el.id ? '#' + el.id : '';
    const cls = (typeof el.className === 'string' ? el.className : '').trim().split(/\s+/).filter(Boolean).slice(0, 4).join('.');
    return el.tagName.toLowerCase() + id + (cls ? '.' + cls : '');
  };
  const root = document.getElementById('rise-page') || document.getElementById('rise-home');
  const system = root ? 'code' : (document.querySelector('[data-rise-microsite], .sqs-block-code [id^=mc-]') ? 'microsite' : 'native');

  // Top-level blocks: the code page's children before the footer, or the native page's sections.
  let blocks = [];
  if (root) blocks = [...root.children].filter((e) => !['STYLE', 'SCRIPT', 'FOOTER', 'svg'].includes(e.tagName) && e.tagName.toLowerCase() !== 'svg' && !e.classList.contains('rise-footer'));
  else blocks = [...document.querySelectorAll('#sections > section, #page .sections > section, main section.page-section')];
  blocks = blocks.filter(shown);
  const blockIndex = (el) => { for (let i = 0; i < blocks.length; i++) if (blocks[i].contains(el) || (el.getRootNode && blocks[i].contains(el.getRootNode().host))) return i; return -1; };
  const inChrome = (el) => !!closestAny(el, 'header, #header, #rise-header, .header, .header-menu');

  // 2. Images: <img> and CSS background images.
  const radiusOf = (img) => {
    // The photo's visible corner: its own radius, else the nearest clipping wrapper that hugs it (within 6px).
    const ir = img.getBoundingClientRect();
    let r = px(getComputedStyle(img).borderTopLeftRadius);
    if (r > 0) return { r, pill: r >= Math.min(ir.width, ir.height) / 2 - 1, on: desc(img) };
    for (let e = parentOf(img), n = 0; e && n < 4; e = parentOf(e), n++) {
      const cs = getComputedStyle(e), er = e.getBoundingClientRect();
      const hugs = Math.abs(er.width - ir.width) < 6 || Math.abs(er.height - ir.height) < 6;
      if (!hugs) break;
      const rr = px(cs.borderTopLeftRadius);
      if (rr > 0 && (cs.overflow !== 'visible' || cs.overflowX !== 'visible')) return { r: rr, pill: rr >= Math.min(er.width, er.height) / 2 - 1, on: desc(e) };
    }
    return { r: 0, pill: false, on: desc(img) };
  };
  const clipFrac = (el, rect) => {
    // Visible share of the element after every overflow:hidden/clip ancestor (scrollers are not crops).
    let x0 = rect.left, y0 = rect.top, x1 = rect.right, y1 = rect.bottom;
    for (let e = parentOf(el); e && e !== document.documentElement; e = parentOf(e)) {
      const cs = getComputedStyle(e);
      const clips = (v) => v === 'hidden' || v === 'clip';
      if (!clips(cs.overflowX) && !clips(cs.overflowY)) continue;
      if (cs.overflowX === 'auto' || cs.overflowX === 'scroll' || cs.overflowY === 'auto' || cs.overflowY === 'scroll') continue;
      const r = e.getBoundingClientRect();
      if (clips(cs.overflowX)) { x0 = Math.max(x0, r.left); x1 = Math.min(x1, r.right); }
      if (clips(cs.overflowY)) { y0 = Math.max(y0, r.top); y1 = Math.min(y1, r.bottom); }
    }
    const a = Math.max(0, x1 - x0) * Math.max(0, y1 - y0), A = rect.width * rect.height;
    return A > 0 ? a / A : 0;
  };
  const images = [];
  for (const img of all.filter((e) => e.tagName === 'IMG')) {
    if (!shown(img)) continue;
    const br = img.getBoundingClientRect();
    if (br.width < 48 || br.height < 48) continue;
    const cs = getComputedStyle(img);
    const nw = img.naturalWidth, nh = img.naturalHeight;
    let fitCrop = 0, distort = 0;
    const bw = br.width - px(cs.paddingLeft) - px(cs.paddingRight), bh = br.height - px(cs.paddingTop) - px(cs.paddingBottom);
    if (nw && nh && bw > 0 && bh > 0) {
      const rb = bw / bh, rn = nw / nh;
      const f = 1 - Math.min(rb / rn, rn / rb);
      if (cs.objectFit === 'cover') fitCrop = f;
      else if (cs.objectFit === 'none') fitCrop = 1 - Math.min(1, bw / nw) * Math.min(1, bh / nh);
      else if (cs.objectFit === 'fill') distort = f;
    }
    const cf = clipFrac(img, br);
    if (cf === 0) continue;  // fully clipped: an off-screen slide, not shown
    const crop = 1 - (1 - fitCrop) * cf;
    images.push({
      kind: 'img', src: img.currentSrc || img.src, alt: img.alt || '', nw, nh, w: Math.round(bw), h: Math.round(bh),
      y: Math.round(br.top + window.scrollY), fit: cs.objectFit, crop: +crop.toFixed(3), fitCrop: +fitCrop.toFixed(3), clip: +(1 - cf).toFixed(3),
      distort: +distort.toFixed(3), radius: radiusOf(img), block: blockIndex(img), chrome: inChrome(img), bleed: bw >= W * 0.95,
      closing: !!closestAny(img, '.rf-cta, .rf-photo'), closingSlot: (() => { const c = closestAny(img, '.rf-cta'); return c ? (c.getAttribute('data-slot') || 'legacy') : ''; })(), footer: !!closestAny(img, 'footer, .rise-footer, #footer-sections'), el: desc(img),
    });
  }
  // CSS background images (hero photo type, Squarespace section backgrounds).
  const bgs = [];
  for (const el of all) {
    const cs = getComputedStyle(el);
    if (!cs.backgroundImage || cs.backgroundImage.indexOf('url(') < 0) continue;
    if (!shown(el)) continue;
    const br = el.getBoundingClientRect();
    if (br.width < 120 || br.height < 120) continue;
    const m = cs.backgroundImage.match(/url\(["']?([^"')]+)["']?\)/);
    if (!m || m[1].startsWith('data:')) continue;
    bgs.push({ el, url: m[1], br, size: cs.backgroundSize });
  }
  for (const b of bgs) {
    const im = new Image(); im.src = b.url;
    await Promise.race([im.decode().catch(() => 0), sleep(6000)]);
    const nw = im.naturalWidth, nh = im.naturalHeight;
    let fitCrop = 0;
    if (nw && nh && b.size === 'cover') { const rb = b.br.width / b.br.height, rn = nw / nh; fitCrop = 1 - Math.min(rb / rn, rn / rb); }
    const cf = clipFrac(b.el, b.br);
    if (cf === 0) continue;
    images.push({
      kind: 'bg', src: b.url, alt: '', nw, nh, w: Math.round(b.br.width), h: Math.round(b.br.height), y: Math.round(b.br.top + window.scrollY),
      fit: 'bg:' + b.size, crop: +(1 - (1 - fitCrop) * cf).toFixed(3), fitCrop: +fitCrop.toFixed(3), clip: +(1 - cf).toFixed(3), distort: 0,
      radius: { r: px(getComputedStyle(b.el).borderTopLeftRadius), pill: false, on: desc(b.el) }, block: blockIndex(b.el), chrome: inChrome(b.el), bleed: b.br.width >= W * 0.95,
      closing: !!closestAny(b.el, '.rf-cta'), footer: !!closestAny(b.el, 'footer, .rise-footer, #footer-sections'), el: desc(b.el),
    });
  }

  // 3. Footers and the closing CTA.
  const riseFooters = all.filter((e) => e.classList && e.classList.contains('rise-footer') && shown(e));
  const shadowFooters = all.filter((e) => e.tagName === 'FOOTER' && e.getRootNode() !== document && shown(e) && !e.classList.contains('rise-footer'));
  const nativeFooter = [...document.querySelectorAll('#footer-sections, footer#footer, footer.Footer')].filter(shown)[0] || null;
  const cta = all.find((e) => e.classList && e.classList.contains('rf-cta') && closestAny(e, '.rise-footer')) || null;
  const closing = cta ? {
    title: (cta.querySelector('.rf-title') || {}).innerText || '',
    line: (cta.querySelector('.rf-lead') || {}).innerText || '',
    buttons: [...cta.querySelectorAll('a')].map((a) => a.innerText.trim()).filter(Boolean),
    photo: ((cta.querySelector('.rf-photo img') || {}).currentSrc) || ((cta.querySelector('.rf-photo img') || {}).src) || '',
  } : null;

  // 4. Blocks: effective vertical padding (own + single-child wrapper chain) and background.
  const bodyBg = getComputedStyle(root || document.body).backgroundColor;
  const blockInfo = blocks.map((b, i) => {
    let pt = 0, pb = 0, e = b, bg = getComputedStyle(b).backgroundColor, depth = 0;
    while (e && depth < 5) {
      const cs = getComputedStyle(e);
      pt += px(cs.paddingTop); pb += px(cs.paddingBottom);
      if (bg === 'rgba(0, 0, 0, 0)') bg = cs.backgroundColor;
      const kids = [...e.children].filter((k) => !['STYLE', 'SCRIPT'].includes(k.tagName) && shown(k));
      if (kids.length !== 1) break;
      e = kids[0]; depth++;
    }
    const hd = b.querySelector('h1, h2, h3');
    const r = rectOf(b);
    return { i, el: desc(b), heading: hd ? hd.innerText.trim().slice(0, 60) : '', y: Math.round(r.y), h: Math.round(r.h), pt: Math.round(pt), pb: Math.round(pb),
      bg, band: bg !== 'rgba(0, 0, 0, 0)' && bg !== bodyBg };
  });

  // 5. Type: H1, H2 and eyebrows in the page body (not the header or footer).
  const scope = root ? [...root.querySelectorAll('h1, h2, .eyebrow')] : all.filter((e) => e.matches && e.matches('h1, h2, .eyebrow'));
  const type = scope.filter((e) => shown(e) && !inChrome(e) && !closestAny(e, 'footer, .rise-footer, #footer-sections')).map((e) => {
    const cs = getComputedStyle(e);
    return { tag: e.classList.contains('eyebrow') ? 'eyebrow' : e.tagName.toLowerCase(), text: e.innerText.trim().replace(/\s+/g, ' ').slice(0, 60),
      size: +px(cs.fontSize).toFixed(1), track: +(px(cs.letterSpacing) / (px(cs.fontSize) || 1)).toFixed(3), weight: cs.fontWeight,
      block: blockIndex(e), y: Math.round(rectOf(e).y), h: Math.round(rectOf(e).h), x: Math.round(rectOf(e).x), el: desc(e) };
  });

  // 6. Other radii in the page body: cards and panels (pills and circles are buttons/chips and pass).
  const radii = [];
  for (const e of (root ? [root, ...root.querySelectorAll('*')] : blocks.flatMap((b) => [b, ...b.querySelectorAll('*')]))) {
    if (e.tagName === 'IMG' || closestAny(e, '.rise-footer')) continue;
    const cs = getComputedStyle(e);
    const r = px(cs.borderTopLeftRadius);
    if (r <= 0 || !shown(e)) continue;
    const br = e.getBoundingClientRect();
    if (br.width < 40 || br.height < 40) continue;
    const pill = r >= Math.min(br.width, br.height) / 2 - 1;
    const media = !!e.querySelector('img, iframe, video');
    radii.push({ r, pill, media, el: desc(e), block: blockIndex(e) });
  }

  // 7. Buttons (code pages): label + href, for CTA repetition.
  const buttons = (root ? [...root.querySelectorAll('a.btn')] : []).filter((a) => shown(a) && !closestAny(a, '.rise-footer'))
    .map((a) => ({ label: a.innerText.trim().replace(/\s+/g, ' '), href: a.getAttribute('href') || '', primary: a.classList.contains('btn-primary') }));
  const footerButtons = cta ? [...cta.querySelectorAll('a.btn')].map((a) => ({ label: a.innerText.trim(), href: a.getAttribute('href') || '', primary: a.classList.contains('btn-primary') })) : [];

  // 8. Visible text, as the visitor sees it (innerText applies text-transform), with the header and the page body apart.
  const shadowText = all.filter((e) => e.shadowRoot).map((e) => [...e.shadowRoot.children].filter((c) => !['STYLE', 'SCRIPT', 'LINK'].includes(c.tagName))
    .map((c) => c.innerText || '').join('\n')).join('\n');
  // Text in the first 1.5 viewports (page body only), for fact repetition above the fold.
  const fold = [];
  const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = tw.nextNode(); n; n = tw.nextNode()) {
    const el = n.parentElement;
    if (!el || !n.textContent.trim() || ['SCRIPT', 'STYLE', 'NOSCRIPT'].includes(el.tagName) || inChrome(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.top + window.scrollY < VH * 1.5 && r.width > 0 && shown(el)) fold.push(n.textContent.trim());
  }
  // Video embeds (their poster is an image the visitor sees): YouTube ids from iframes and Squarespace video blocks.
  const videos = [];
  const seenVid = new Set();
  for (const e of all.filter((x) => x.tagName === 'IFRAME' || (x.matches && x.matches('.sqs-video-wrapper, .video-block, [data-block-json*=youtu]')))) {
    if (!shown(e)) continue;
    const html = e.tagName === 'IFRAME' ? (e.src || e.getAttribute('data-src') || '') : (e.getAttribute('data-html') || e.getAttribute('data-block-json') || e.outerHTML.slice(0, 4000));
    const m = html.match(/(?:youtube(?:-nocookie)?\.com\/(?:embed\/|watch\?v=)|youtu\.be\/)([A-Za-z0-9_-]{11})/);
    if (!m) continue;
    const r = e.getBoundingClientRect();
    const key = m[1] + '@' + Math.round(r.top / 50);
    if (r.width < 120 || seenVid.has(key)) continue;
    seenVid.add(key);
    videos.push({ id: m[1], w: Math.round(r.width), h: Math.round(r.height), y: Math.round(r.top + window.scrollY), block: blockIndex(e), el: desc(e) });
  }
  // Button sizes everywhere in the page body (code-page .btn and Squarespace's native buttons).
  const btnSizes = all.filter((e) => e.matches && e.matches('a.btn, button.btn, .sqs-block-button-element, .eventlist-button, .sqs-button-element--primary, .sqs-button-element--secondary, .sqs-button-element--tertiary'))
    .filter((e) => shown(e) && !inChrome(e)).map((e) => ({ label: e.innerText.trim().replace(/\s+/g, ' ').slice(0, 40), h: Math.round(e.getBoundingClientRect().height), el: desc(e) }));
  const headerEl = document.querySelector('#header, header, #rise-header');
  const h1 = type.find((t) => t.tag === 'h1');

  // 9. Sideways scroll and the widest offenders.
  const sw = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth);
  const wide = sw > W ? all.filter((e) => { const r = e.getBoundingClientRect(); return r.right > W + 1 && shown(e); }).slice(0, 5).map(desc) : [];

  return {
    url: location.href, title: document.title, width: W, vh: VH, system, height: document.documentElement.scrollHeight,
    scrollWidth: sw, clientWidth: document.documentElement.clientWidth, wide,
    images, videos, blocks: blockInfo, type, radii, buttons, footerButtons, btnSizes, closing, fold: fold.join(' | ').slice(0, 6000),
    footers: { rise: riseFooters.length, shadow: shadowFooters.length, native: nativeFooter ? { el: desc(nativeFooter), h: Math.round(nativeFooter.getBoundingClientRect().height),
      text: nativeFooter.innerText.trim().replace(/\s+/g, ' ').slice(0, 80) } : null },
    h1: h1 ? h1.text : '',
    text: { header: headerEl ? headerEl.innerText : '', body: document.body.innerText + '\n' + shadowText },
  };
})()
