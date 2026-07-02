// Shared Google Maps rating extractor — runs in the PAGE context.
// Used by both puppeteer (page.evaluate) and the Claude-in-Chrome extension.
// MUST be fully self-contained: page.evaluate only serializes the function body,
// so every helper + the maps live INSIDE extractMaps.
//
// opts = { titleHint, poiType, address, lat, lng }
// returns { rating, n_reviews, matched_name, matched_type, matched_addr,
//           dist_m, mode, accepted_by, n_candidates }
//
// Acceptance philosophy (validated live on a 30-POI stratified sample, 2026-06-27):
//   CORRECT-or-NaN. We only accept a rating when the candidate is plausibly the
//   SAME entity as the POI. The hard lesson from the sample: proximity ALONE is a
//   trap — a bus stop named "Tôn Thất Tùng" sits 90 m from a BBQ restaurant and a
//   generic "Trường Mầm Non" sits 330 m from a different kindergarten. So:
//     - `near` (<=150 m) only counts when paired with a type OR a *specific* name.
//     - generic category words ("trường mầm non", "chợ", "công viên") never count
//       as a name match (every same-category place shares them).
//     - transit-point types must match a real transit category (a bus stop cannot
//       inherit the apartment's rating).
//     - permanently/temporarily-closed places are excluded.

function extractMaps(opts) {
  opts = opts || {};
  const titleHint = opts.titleHint || '';
  const poiType = (opts.poiType || '').toUpperCase();
  const poiAddr = opts.address || '';
  const poiLat = (opts.lat === 0 || opts.lat) ? Number(opts.lat) : null;
  const poiLng = (opts.lng === 0 || opts.lng) ? Number(opts.lng) : null;
  const hasPoi = poiLat != null && poiLng != null && !isNaN(poiLat) && !isNaN(poiLng);
  const NEAR_M = 150;    // "close proximity" acceptance radius
  const FAR_M = 600;     // beyond this, proximity gives no credit
  const HARD_FAR = 3000; // known coords past this -> wrong location (other-city branch) -> veto
  const TYPE_CAP = 800;  // a far candidate may still be accepted on type+specific-name within this

  // ---- poiType -> acceptable Google category substrings (lowercased) ----
  const CATEGORY_MAP = {
    NGAN_HANG: ['bank', 'atm', 'financial'],
    CUA_HANG_TIEN_LOI: ['convenience store', 'grocery store', 'grocery'],
    TRUONG_MAM_NON: ['kindergarten', 'preschool', 'pre-school', 'nursery', 'day care', 'child care'],
    TRUONG_TH: ['primary school', 'elementary school', 'school'],
    CONG_SO: ['government office', 'government', 'administrative', 'district office', 'city hall', 'public sector', 'public safety'],
    CONG_AN: ['police', 'public safety'],
    CONG_VIEN: ['park', 'garden'],
    TRAM_XE_DAP: ['bicycle rental', 'bike rental', 'bicycle sharing', 'bike sharing', 'bicycle'],
    DAI_HOC: ['university', 'college'],
    TRUONG_THCS: ['middle school', 'junior high', 'secondary school', 'school'],
    CHO: ['market', 'marketplace'],
    TRUNG_TAM_THUONG_MAI: ['shopping mall', 'shopping center', 'shopping centre', 'mall'],
    BENH_VIEN: ['hospital', 'medical center', 'cancer treatment', 'maternity'],
    TRUONG_THPT: ['high school', 'secondary school', 'school'],
    SIEU_THI: ['supermarket', 'hypermarket', 'grocery store'],
    CAO_DANG: ['college', 'institute', 'polytechnic', 'university', 'vocational'],
    BAO_TANG: ['museum', 'tourist attraction'],
    PHONG_KHAM: ['clinic', 'medical clinic', 'doctor', 'medical center', 'health'],
    TRAM_XANG: ['gas station', 'petrol', 'filling station', 'fuel'],
    TRUNG_TAM_Y_TE: ['medical center', 'health center', 'clinic', 'community health'],
    KHU_DU_LICH: ['tourist attraction', 'resort', 'amusement park', 'theme park', 'tourist'],
    TRAM_METRO: ['metro station', 'subway station', 'train station', 'transit station', 'station', 'metropolitan train', 'train company'],
    // transit-point types (normally excluded from the scrape, but parsed strictly if present)
    TRAM_XE_BUYT: ['bus stop', 'bus station', 'bus rapid transit', 'bus interchange', 'transit stop'],
    TRAM_XE_BUYT_THUY: ['ferry', 'water bus', 'ferry terminal', 'boat'],
  };
  const allowedCats = CATEGORY_MAP[poiType] || [];
  // "infrastructure"/point types: a POI like a bus stop is a roadside point, NOT a
  // rated venue. It must match a real transit category, else we'd attach the rating
  // of whatever shop/apartment it is named after / sits beside.
  const INFRA = { TRAM_XE_BUYT: 1, TRAM_XE_DAP: 1, TRAM_XE_BUYT_THUY: 1 };
  const isInfra = !!INFRA[poiType];

  // ---- helpers ----
  const norm = (s) => (s || '').toString().toLowerCase()
    .normalize('NFD').replace(/[̀-ͯ]/g, '')
    .replace(/đ/g, 'd').replace(/[^a-z0-9\s]/g, ' ').replace(/\s+/g, ' ').trim();
  const pf = (s) => parseFloat(String(s).replace(',', '.'));
  const pi = (s) => parseInt(String(s).replace(/[^\d]/g, ''), 10);

  // STOP = pure boilerplate/admin words. NOTE: we deliberately KEEP the syllables
  // ho/chi/minh/thanh/pho here OUT of STOP — they are part of "Hồ Chí Minh"/"Thành
  // Phố" admin text but ALSO of real street names ("Nguyễn Chí Thanh", "Lê Thanh
  // Nghị"); stripping them blanked legitimate address matches. The >=2-token rule
  // below absorbs the rare admin collision.
  const STOP = new Set(['duong', 'p', 'phuong', 'q', 'quan', 'tp', 'hcm', 'so', 'the',
    'and', 'cong', 'ty', 'tnhh', 'vietnam', 'viet', 'nam', 'street', 'st', 'khu', 'kp', 'ap']);

  // GENERIC = category/type nouns. These describe WHAT a place is, so they are shared
  // by every same-category place and must NOT count as a name match. (Vietnamese +
  // common English equivalents seen in Google's listings.)
  const GENERIC = new Set([
    'truong', 'mam', 'non', 'tieu', 'hoc', 'trung', 'co', 'pho', 'thong', 'gd', 'gdtx',
    'cho', 'vien', 'benh', 'phong', 'kham', 'ngan', 'hang', 'sieu', 'thi', 'tram',
    'xe', 'buyt', 'dap', 'xang', 'cua', 'tien', 'loi', 'dai', 'cao', 'dang', 'tam',
    'thuong', 'mai', 'bao', 'tang', 'du', 'lich', 'ga', 'metro', 'benh vien',
    'school', 'market', 'hospital', 'clinic', 'bank', 'museum', 'university', 'park',
    'college', 'kindergarten', 'preschool', 'supermarket', 'station', 'mall', 'plaza',
    'store', 'center', 'centre', 'shop',
  ]);

  const tokAll = (s) => norm(s).split(' ').filter((w) => w.length > 1 && !STOP.has(w) && !/^\d+$/.test(w));
  const tokSpecific = (s) => tokAll(s).filter((w) => !GENERIC.has(w));

  const titleSpecific = new Set(tokSpecific(titleHint)); // distinctive name tokens only
  const hasSpecificName = titleSpecific.size > 0;
  const addrTokens = new Set(tokAll(poiAddr));

  const haversine = (a, b, c, d) => {
    const R = 6371000, rad = (x) => x * Math.PI / 180;
    const dLat = rad(c - a), dLng = rad(d - b);
    const s = Math.sin(dLat / 2) ** 2 + Math.cos(rad(a)) * Math.cos(rad(c)) * Math.sin(dLng / 2) ** 2;
    return 2 * R * Math.asin(Math.sqrt(s));
  };
  const coordsFromHref = (href) => {
    const m = (href || '').match(/!3d(-?\d+(?:\.\d+)?)!4d(-?\d+(?:\.\d+)?)/)
      || (href || '').match(/@(-?\d+\.\d+),(-?\d+\.\d+)/);
    return m ? { lat: +m[1], lng: +m[2] } : null;
  };
  const CLOSED_RE = /(permanently closed|temporarily closed|đã đóng cửa|tạm thời đóng cửa|tạm đóng cửa)/i;

  // ---- collect candidates ----
  const cands = [];
  const h1 = document.querySelector('h1');
  const h1txt = h1 ? h1.textContent.trim() : '';
  const isResults = /^results$/i.test(h1txt);
  const hasFeed = !!document.querySelector('[role="feed"]');
  const mode = (hasFeed || isResults || !h1txt) ? 'feed' : 'panel';

  const parseCatAddr = (lines) => {
    // lines: array of "·"-joined W4Efsd strings. Pick the cleanest "category · … ·
    // address" line — NOT a rating line ("4.7(1,515)"), price ("₫200–700K"), or hours.
    const withDot = lines.filter((t) => t.includes('·'));
    const clean = withDot.filter((t) =>
      !/\b(open|closed|opens|closes|24 hours|hour)\b/i.test(t) &&
      !/^[0-5][.,]\d\s*\(/.test(t) &&          // "4.7(1,515) · …"
      !/^[₫$]|\b\d+[–-]\d+\s*[kK]\b/.test(t));  // price line
    const pick = (clean.sort((a, b) => a.length - b.length)[0])
      || (withDot.sort((a, b) => a.length - b.length)[0]) || '';
    const parts = pick.split('·').map((s) => s.trim()).filter(Boolean);
    if (!parts.length) return { category: '', address: '' };
    let address = parts.length > 1 ? parts[parts.length - 1] : '';
    if (!/[a-zA-ZÀ-ỹ]/.test(address)) address = ''; // phone/price, not an address
    return { category: parts[0], address };
  };

  if (mode === 'panel') {
    const cat = (document.querySelector('button.DkEaL') || {}).textContent || '';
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
      name: h1txt, category: cat.replace(/·\s*$/, '').trim(), address: '',
      rating, n, lat: coords ? coords.lat : null, lng: coords ? coords.lng : null,
      closed: CLOSED_RE.test(cat) || CLOSED_RE.test(blockText),
    });
  } else {
    const cards = [...document.querySelectorAll('div.Nv2PK')];
    for (const card of cards) {
      const link = card.querySelector('a[href*="/maps/place/"]');
      const name = ((card.querySelector('.qBF1Pd') || {}).textContent
        || (link && link.getAttribute('aria-label')) || '').trim();
      const rating = pf((card.querySelector('.MW4etd') || {}).textContent);
      const nm = ((card.querySelector('.UY7F9') || {}).textContent || '').match(/\(([\d.,]+)\)/);
      const n = nm ? pi(nm[1]) : null;
      const w = [...card.querySelectorAll('.W4Efsd')].map((e) => e.textContent.trim());
      const { category, address } = parseCatAddr(w);
      const coords = link ? coordsFromHref(link.getAttribute('href')) : null;
      if (!name && isNaN(rating)) continue;
      cands.push({ name, category, address, rating, n,
        lat: coords ? coords.lat : null, lng: coords ? coords.lng : null,
        closed: CLOSED_RE.test(card.textContent || '') });
    }
  }

  // ---- score candidates ----
  const score = (c) => {
    const ct = norm(c.category);
    c.typeMatch = allowedCats.some((a) => ct.includes(a));
    // address match: >=2 overlapping tokens (a real street name). Single-token
    // overlap is unreliable in Vietnamese (shared syllables like "dinh"/"van").
    const cAddrTokens = tokAll(c.address);
    c.addrMatch = cAddrTokens.filter((t) => addrTokens.has(t)).length >= 2;
    // name match on SPECIFIC tokens only — generic category words don't count.
    const cNameSpecific = new Set(tokSpecific(c.name));
    c.specNameScore = [...cNameSpecific].filter((t) => titleSpecific.has(t)).length;
    c.dist = (hasPoi && c.lat != null) ? haversine(poiLat, poiLng, c.lat, c.lng) : Infinity;
    c.near = c.dist <= NEAR_M;
    // composite weight (for ranking among the accepted set)
    let s = 0;
    if (c.typeMatch) s += 3;
    if (c.addrMatch) s += 3;
    if (c.near) s += 3; else if (c.dist <= FAR_M) s += 1;
    s += Math.min(2, c.specNameScore);
    if (c.n) s += Math.min(1, Math.log10(c.n + 1) / 4);
    c.weight = s;
    return c;
  };
  cands.forEach(score);

  const out = { rating: null, n_reviews: null, matched_name: '', matched_type: '',
    matched_addr: '', dist_m: null, mode, accepted_by: '', n_candidates: cands.length };

  // valid = usable rating + review count + open
  const valid = cands.filter((c) =>
    !c.closed && !isNaN(c.rating) && c.rating >= 0 && c.rating <= 5 && c.n);
  if (!valid.length) return out;

  // ---- ACCEPT rule ----
  const eligible = valid.filter((c) => {
    if (hasPoi && isFinite(c.dist) && c.dist > HARD_FAR) return false;     // wrong-city veto
    // transit points: must BE a transit place (else it's the venue it sits beside)
    if (isInfra) return c.typeMatch && (c.near || c.addrMatch);
    if (c.addrMatch) return true;                                          // street address agrees
    if (c.near) return c.typeMatch || c.specNameScore >= 1;                // near AND same kind/name
    // far but confidently the same place: right category + distinctive name
    if (c.typeMatch && c.specNameScore >= 1 && isFinite(c.dist) && c.dist <= TYPE_CAP) return true;
    // PANEL: Google resolved our exact query (Title + ward + district) to ONE place.
    // Trust its category OR a distinctive-name agreement. (Rescues miscategorised
    // places, e.g. a supermarket Google tags "Insurance company".)
    if (mode === 'panel') return c.typeMatch || c.specNameScore >= 1;
    // no coords known at all: only a distinctive multi-token name + right type
    if (!hasPoi && c.typeMatch && c.specNameScore >= 2) return true;
    return false;
  });
  if (!eligible.length) return out;

  eligible.sort((a, b) => (b.weight - a.weight) || ((b.n || 0) - (a.n || 0)) || (a.dist - b.dist));
  const chosen = eligible[0];
  out.rating = chosen.rating;
  out.n_reviews = chosen.n;
  out.matched_name = (chosen.name || '').slice(0, 120);
  out.matched_type = (chosen.category || '').slice(0, 60);
  out.matched_addr = (chosen.address || '').slice(0, 120);
  out.dist_m = isFinite(chosen.dist) ? Math.round(chosen.dist) : null;
  out.accepted_by = [chosen.typeMatch && 'type', chosen.addrMatch && 'addr',
    chosen.near && 'near',
    (!chosen.typeMatch && !chosen.addrMatch && !chosen.near && chosen.specNameScore >= 1) && 'name']
    .filter(Boolean).join('+');
  return out;
}

if (typeof module !== 'undefined') module.exports = extractMaps;
