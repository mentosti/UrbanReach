// Offline matching rules — decide which (if any) evidence candidate IS the POI.
// Pure function of (poi, cands): deterministic, no I/O, unit-testable. Runs in node
// (match_ratings.js, QA harness) — never in the page.
//
// Philosophy: CORRECT-or-NaN (validated live on the 30-POI sample, 2026-06-27, and
// hardened for chains 2026-07-02). A rating is accepted only when the candidate is
// plausibly the SAME entity:
//   - address agreement (>=2 street tokens), or
//   - proximity <=150 m PAIRED with type or a *distinctive* name, or
//   - type + distinctive name within 800 m, or
//   - panel mode (Google resolved the exact query to one place): type or distinctive name.
// Guards: generic category words never count as a name; transit types must match a
// transit category; closed places excluded; coords >3 km vetoed; corporate/office
// listings vetoed for retail types; when candidates of the right type exist, off-type
// candidates are dropped; SAME-BRAND candidates (chain branches) must be pinned by
// address or proximity — never chosen by review count.

const MATCHER_VERSION = 5;

// BRANCH types: many interchangeable same-brand outlets. When the POI's own outlet
// is missing from the results, "right type + brand name within 800m" silently grabs
// the nearest SIBLING branch (verified live: a Ministop 724m away, a Co.op Food
// 400m away). So these types accept only when location-pinned: address or <=150m.
const BRANCH_TYPES = { CUA_HANG_TIEN_LOI: 1, NGAN_HANG: 1, SIEU_THI: 1, TRAM_XANG: 1 };

// COMPLEX types: one entity with several Google sub-listings (theme park + its farm,
// hospital + its high-tech wing). Same-name candidates here are NOT rival branches —
// the ambiguity drop below must not fire (it NaN'd Suối Tiên: Farm vs Theme Park).
const COMPLEX_TYPES = { KHU_DU_LICH: 1, CONG_VIEN: 1, BAO_TANG: 1, DAI_HOC: 1,
  CAO_DANG: 1, BENH_VIEN: 1, TRUNG_TAM_THUONG_MAI: 1, TRAM_METRO: 1 };

const NEAR_M = 150;
const FAR_M = 600;
const HARD_FAR = 3000;
const TYPE_CAP = 800;
const DEDUPE_COLOC_M = 300;   // two POIs claiming one listing must be within this of each other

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
  TRAM_XE_BUYT: ['bus stop', 'bus station', 'bus rapid transit', 'bus interchange', 'transit stop'],
  TRAM_XE_BUYT_THUY: ['ferry', 'water bus', 'ferry terminal', 'boat'],
};
const INFRA = { TRAM_XE_BUYT: 1, TRAM_XE_DAP: 1, TRAM_XE_BUYT_THUY: 1 };

// Never the POI itself for venue types: brand/corporate/office listings. NOTE:
// deliberately NOT a bare "company" — Google categorises real venues as
// "Insurance company" / "Train company" etc. (a Co.opmart supermarket is tagged
// "Insurance company"); only corporate-office wording is disqualifying.
const CORPORATE_RE = /(corporate office|head office|headquarters|office space|holding)/;

// STOP = boilerplate/admin words. ho/chi/minh/thanh/pho deliberately NOT here —
// they are real street-name syllables ("Nguyễn Chí Thanh").
const STOP = new Set(['duong', 'p', 'phuong', 'q', 'quan', 'tp', 'hcm', 'so', 'the',
  'and', 'cong', 'ty', 'tnhh', 'vietnam', 'viet', 'nam', 'street', 'st', 'khu', 'kp', 'ap']);

// GENERIC = category nouns shared by every same-type place — never a "name".
const GENERIC = new Set([
  'truong', 'mam', 'non', 'tieu', 'hoc', 'trung', 'co', 'pho', 'thong', 'gd', 'gdtx',
  'cho', 'vien', 'benh', 'phong', 'kham', 'ngan', 'hang', 'sieu', 'thi', 'tram',
  'xe', 'buyt', 'dap', 'xang', 'cua', 'tien', 'loi', 'dai', 'cao', 'dang', 'tam',
  'thuong', 'mai', 'bao', 'tang', 'du', 'lich', 'ga', 'metro',
  'school', 'market', 'hospital', 'clinic', 'bank', 'museum', 'university', 'park',
  'college', 'kindergarten', 'preschool', 'supermarket', 'station', 'mall', 'plaza',
  'store', 'center', 'centre', 'shop', 'mart', 'minimart',
]);

const norm = (s) => (s || '').toString().toLowerCase()
  .normalize('NFD').replace(/[̀-ͯ]/g, '')
  .replace(/đ/g, 'd').replace(/[^a-z0-9\s]/g, ' ').replace(/\s+/g, ' ').trim();
const tokAll = (s) => norm(s).split(' ').filter((w) => w.length > 1 && !STOP.has(w) && !/^\d+$/.test(w));
const tokSpecific = (s) => tokAll(s).filter((w) => !GENERIC.has(w));

const haversine = (a, b, c, d) => {
  const R = 6371000, rad = (x) => x * Math.PI / 180;
  const dLat = rad(c - a), dLng = rad(d - b);
  const s = Math.sin(dLat / 2) ** 2 + Math.cos(rad(a)) * Math.cos(rad(c)) * Math.sin(dLng / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(s));
};

// Stable place key from a /maps/place/ href: the "!1s0x…:0x…" feature id.
const placeKey = (href) => {
  const m = (href || '').match(/!1s(0x[0-9a-f]+:0x[0-9a-f]+)/i);
  if (m) return m[1].toLowerCase();
  const c = (href || '').match(/!3d(-?\d+\.\d{4})\d*!4d(-?\d+\.\d{4})/);
  return c ? `${c[1]},${c[2]}` : '';
};

// Category + address from raw feed-card W4Efsd lines ("category · price · address"),
// skipping rating / price / hours lines.
const parseCatAddr = (lines) => {
  const withDot = (lines || []).filter((t) => t.includes('·'));
  const clean = withDot.filter((t) =>
    !/\b(open|closed|opens|closes|24 hours|hour)\b/i.test(t) &&
    !/^[0-5][.,]\d\s*\(/.test(t) &&
    !/^[₫$]|\b\d+[–-]\d+\s*[kK]\b/.test(t));
  const pick = (clean.sort((a, b) => a.length - b.length)[0])
    || (withDot.sort((a, b) => a.length - b.length)[0]) || '';
  const parts = pick.split('·').map((s) => s.trim()).filter(Boolean);
  if (!parts.length) return { category: '', address: '' };
  let address = parts.length > 1 ? parts[parts.length - 1] : '';
  if (!/[a-zA-ZÀ-ỹ]/.test(address)) address = '';
  return { category: parts[0], address };
};

/**
 * Decide the match for one POI.
 * @param poi   { Title, poiType, address, lat, long }
 * @param cands evidence candidates (see extract_evidence.js), possibly merged from
 *              several fetch records; each may carry `mode` ('panel'|'feed').
 * @returns { rating, n_reviews, matched_name, matched_type, matched_addr, dist_m,
 *            accepted_by, confidence ('A'|'B'|''), place_key, place_url, note }
 */
function decideMatch(poi, cands) {
  const poiType = (poi.poiType || '').toUpperCase();
  const allowedCats = CATEGORY_MAP[poiType] || [];
  const isInfra = !!INFRA[poiType];
  const isBranch = !!BRANCH_TYPES[poiType];
  const isComplex = !!COMPLEX_TYPES[poiType];
  const poiLat = Number(poi.lat), poiLng = Number(poi.long ?? poi.lng);
  const hasPoi = isFinite(poiLat) && isFinite(poiLng);
  const titleSpecific = new Set(tokSpecific(poi.Title));
  const addrTokens = new Set(tokAll(poi.address));
  const digits = (s) => norm(s).split(' ').filter((w) => /^\d+$/.test(w));
  const poiNums = new Set(digits(poi.address));

  const out = { rating: null, n_reviews: null, matched_name: '', matched_type: '',
    matched_addr: '', dist_m: null, accepted_by: '', confidence: '', place_key: '',
    place_url: '', note: '', n_candidates: (cands || []).length };

  const scored = (cands || []).map((raw) => {
    const c = { ...raw };
    if (!c.category && c.lines && c.lines.length) {
      const pa = parseCatAddr(c.lines);
      c.category = pa.category; c.address = c.address || pa.address;
    }
    const ct = norm(c.category);
    c.typeMatch = allowedCats.some((a) => ct.includes(a));
    c.corporate = CORPORATE_RE.test(ct);
    c.addrMatch = tokAll(c.address).filter((t) => addrTokens.has(t)).length >= 2;
    // house number agreement — the discriminator between two places on ONE street
    // ("502-504 Nguyễn Chí Thanh" vs "582 Nguyễn Chí Thanh" are different clinics)
    c.houseMatch = c.addrMatch && digits(c.address).some((d) => poiNums.has(d));
    c.nameSpec = new Set(tokSpecific(c.name));
    c.specNameScore = [...c.nameSpec].filter((t) => titleSpecific.has(t)).length;
    c.brandKey = [...c.nameSpec].filter((t) => titleSpecific.has(t)).sort().join(' ');
    c.dist = (hasPoi && c.lat != null) ? haversine(poiLat, poiLng, c.lat, c.lng) : Infinity;
    c.near = c.dist <= NEAR_M;
    return c;
  });

  const valid = scored.filter((c) =>
    !c.closed && c.rating != null && c.rating >= 0 && c.rating <= 5 && c.n);
  if (!valid.length) return out;

  let eligible = valid.filter((c) => {
    if (hasPoi && isFinite(c.dist) && c.dist > HARD_FAR) return false;   // other-city veto
    if (c.corporate && !isInfra) return false;                           // brand/HQ listing
    if (isInfra) return c.typeMatch && (c.near || c.addrMatch);          // transit must BE transit
    // branch chains: only a location pin proves it's THIS outlet (any mode, panel too)
    if (isBranch) return c.addrMatch || (c.near && (c.typeMatch || c.specNameScore >= 1));
    if (c.addrMatch) return true;
    if (c.near) return c.typeMatch || c.specNameScore >= 1;
    if (c.typeMatch && c.specNameScore >= 1 && isFinite(c.dist) && c.dist <= TYPE_CAP) return true;
    // Panel WITHOUT coords: the >3km wrong-branch veto can't fire, and bank/chain
    // branches share the full brand name — only an address agreement is safe.
    if (c.mode === 'panel' && hasPoi && c.lat == null) return c.addrMatch;
    if (c.mode === 'panel') return c.typeMatch || c.specNameScore >= 1;
    if (!hasPoi && c.typeMatch && c.specNameScore >= 2) return true;
    return false;
  });
  if (!eligible.length) return out;

  // Type-consistency: when right-type candidates exist, off-type ones are decoys.
  if (eligible.some((c) => c.typeMatch)) {
    eligible = eligible.filter((c) => c.typeMatch);
  }

  // Chain-branch rule: 2+ eligible candidates sharing the same brand tokens are
  // interchangeable to a name/type test — only address or proximity can pick the
  // branch. Without either, choosing (e.g. by review count) would return some OTHER
  // branch's rating -> NaN instead.
  // (skipped for COMPLEX types — their same-name candidates are sub-listings of one
  // entity, not rival branches; the strength sort picks the canonical listing)
  if (!isComplex) {
    const brands = {};
    for (const c of eligible) if (c.brandKey) (brands[c.brandKey] = brands[c.brandKey] || []).push(c);
    for (const key of Object.keys(brands)) {
      if (brands[key].length >= 2) {
        const pinned = brands[key].filter((c) => c.near || c.addrMatch);
        const drop = new Set(brands[key]);
        pinned.forEach((c) => drop.delete(c));
        eligible = eligible.filter((c) => !drop.has(c));
        if (!pinned.length) out.note = 'ambiguous-chain-branch';
      }
    }
  }
  if (!eligible.length) return out;

  // Rank by evidence strength, then distance. Review count only as the last tiebreak.
  const strength = (c) => (c.addrMatch ? 4 : 0) + (c.houseMatch ? 2 : 0) + (c.near ? 3 : 0)
    + (c.typeMatch ? 2 : 0) + Math.min(2, c.specNameScore) + (c.dist <= FAR_M ? 1 : 0);
  eligible.sort((a, b) => (strength(b) - strength(a))
    || ((a.dist === b.dist) ? 0 : (a.dist - b.dist))
    || ((b.n || 0) - (a.n || 0)));
  const c = eligible[0];

  // A = pinned to the exact spot (address, or proximity corroborated by type);
  // B = everything else that passed the gate (type+name<=800m, panel-trust) —
  // live-validated classes, but not location-pinned.
  out.confidence = (c.addrMatch || (c.near && c.typeMatch)) ? 'A' : 'B';

  out.rating = c.rating;
  out.n_reviews = c.n;
  out.matched_name = (c.name || '').slice(0, 120);
  out.matched_type = (c.category || '').slice(0, 60);
  out.matched_addr = (c.address || '').slice(0, 120);
  out.dist_m = isFinite(c.dist) ? Math.round(c.dist) : null;
  out.place_key = placeKey(c.href);
  out.place_url = (c.href || '').slice(0, 300);
  out.accepted_by = [c.typeMatch && 'type', c.addrMatch && 'addr', c.near && 'near',
    (!c.typeMatch && !c.addrMatch && !c.near && c.specNameScore >= 1) && 'name']
    .filter(Boolean).join('+');
  return out;
}

module.exports = { decideMatch, placeKey, haversine, MATCHER_VERSION, DEDUPE_COLOC_M };
