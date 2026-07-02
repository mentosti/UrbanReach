// Evidence collector — runs in the PAGE context (google.com/maps search result).
// Pure OBSERVATION, no judgment: captures every candidate the page shows, with all
// fields the offline matcher (match_core.js) needs. Keeping acceptance logic OUT of
// the page is the point of the two-stage pipeline: matching rules can be tuned and
// re-run offline without ever re-scraping.
//
// MUST be fully self-contained (page.evaluate serializes only the function body).
//
// returns {
//   mode: 'panel' | 'feed' | 'none',
//   cands: [{ name, category, address, lines[], rating, n, lat, lng, closed, href }],
// }
// - `lines` = raw "·"-separated W4Efsd strings (feed) so the category/address parse
//   can be improved offline later; panel candidates carry category directly.
// - `href` = the /maps/place/ URL — contains the stable place id (!1s0x…:0x…) and
//   the place's own coords (!3d…!4d…).

function extractEvidence() {
  const pf = (s) => parseFloat(String(s).replace(',', '.'));
  const pi = (s) => parseInt(String(s).replace(/[^\d]/g, ''), 10);
  const CLOSED_RE = /(permanently closed|temporarily closed|đã đóng cửa|tạm thời đóng cửa|tạm đóng cửa)/i;
  const coordsFromHref = (href) => {
    const m = (href || '').match(/!3d(-?\d+(?:\.\d+)?)!4d(-?\d+(?:\.\d+)?)/)
      || (href || '').match(/@(-?\d+\.\d+),(-?\d+\.\d+)/);
    return m ? { lat: +m[1], lng: +m[2] } : null;
  };

  const h1 = document.querySelector('h1');
  const h1txt = h1 ? h1.textContent.trim() : '';
  const isResults = /^results$/i.test(h1txt);
  const hasFeed = !!document.querySelector('[role="feed"]');
  const cands = [];

  if (!hasFeed && !isResults && h1txt) {
    // PANEL: Google resolved the query to a single place; the page IS the place page.
    const cat = ((document.querySelector('button.DkEaL') || {}).textContent || '')
      .replace(/·\s*$/, '').trim();
    let rating = NaN, n = null;
    let c = h1 ? h1.parentElement : null;
    for (let i = 0; i < 4 && c; i++) c = c.parentElement;
    const blockText = c ? c.innerText : '';
    const lines = blockText.split('\n').map((x) => x.trim()).filter(Boolean);
    for (let i = 0; i < lines.length; i++) {
      const comb = lines[i].match(/^([0-5](?:[.,]\d)?)\s*\(([\d.,]+)\)/);
      if (comb) { rating = pf(comb[1]); n = pi(comb[2]); break; }
      if (/^[0-5](?:[.,]\d)?$/.test(lines[i])) {
        rating = pf(lines[i]);
        const nm = (lines[i + 1] || '').match(/\(([\d.,]+)\)/);
        if (nm) n = pi(nm[1]);
        break;
      }
    }
    const coords = coordsFromHref(location.href);
    cands.push({
      name: h1txt, category: cat, address: '', lines: [],
      rating: isNaN(rating) ? null : rating, n,
      lat: coords ? coords.lat : null, lng: coords ? coords.lng : null,
      closed: CLOSED_RE.test(cat) || CLOSED_RE.test(blockText),
      href: location.href,
    });
    return { mode: 'panel', cands };
  }

  // FEED: result cards. Capture ALL of them (decoys included — the matcher decides).
  for (const card of document.querySelectorAll('div.Nv2PK')) {
    const link = card.querySelector('a[href*="/maps/place/"]');
    const name = ((card.querySelector('.qBF1Pd') || {}).textContent
      || (link && link.getAttribute('aria-label')) || '').trim();
    const rating = pf((card.querySelector('.MW4etd') || {}).textContent);
    const nm = ((card.querySelector('.UY7F9') || {}).textContent || '').match(/\(([\d.,]+)\)/);
    const coords = link ? coordsFromHref(link.getAttribute('href')) : null;
    if (!name && isNaN(rating)) continue;
    cands.push({
      name, category: '', address: '',
      lines: [...card.querySelectorAll('.W4Efsd')].map((e) => e.textContent.trim()),
      rating: isNaN(rating) ? null : rating, n: nm ? pi(nm[1]) : null,
      lat: coords ? coords.lat : null, lng: coords ? coords.lng : null,
      closed: CLOSED_RE.test(card.textContent || ''),
      href: link ? link.getAttribute('href') : '',
    });
  }
  return { mode: cands.length ? 'feed' : 'none', cands };
}

if (typeof module !== 'undefined') module.exports = extractEvidence;
