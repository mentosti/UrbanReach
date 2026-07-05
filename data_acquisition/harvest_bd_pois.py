"""
Convert the Google-Maps harvest evidence (data/bd_harvest_evidence.jsonl, produced by
fetch_evidence.js on data/bd_harvest_input.csv) into taxonomy-verified POIs and merge
them with the OSM set -> data/dfAllPOIs_BD.csv/.pkl (source column: osm | gmaps).

    (WSL)  python data_acquisition/harvest_bd_pois.py
    then:  python data_acquisition/osm_boundary_fetcher.py --tag-only

"Verified" means: has coordinates + a stable Google place id + an OPEN listing whose
Google category maps into the project taxonomy (candidates whose category maps to a
DIFFERENT type are reassigned; unmappable categories — cafes, hotels, offices swept
up by the search — are dropped). Dedupe: by place id across queries, then against
OSM POIs by normalised name within ~60 m.
"""
import json
import os
import re
import unicodedata

import pandas as pd
from shapely.geometry import Point, shape
from shapely.prepared import prep

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(SCRIPT_DIR), 'data')
EVIDENCE = os.path.join(DATA_DIR, 'bd_harvest_evidence.jsonl')

# Google category keywords -> poiType (English; hl=en is forced by the fetcher).
# Order matters: first hit wins when the query's own type doesn't match.
CATEGORY_KEYWORDS = [
    ('CHO', ['market', 'marketplace']),
    ('SIEU_THI', ['supermarket', 'hypermarket']),
    ('CUA_HANG_TIEN_LOI', ['convenience store', 'grocery store', 'grocery']),
    ('TRUNG_TAM_THUONG_MAI', ['shopping mall', 'shopping center', 'shopping centre', 'department store', 'mall']),
    ('NGAN_HANG', ['bank', 'atm']),
    ('BENH_VIEN', ['hospital', 'medical center', 'maternity', 'cancer treatment']),
    ('TRUNG_TAM_Y_TE', ['community health', 'health center', 'public health']),
    ('PHONG_KHAM', ['clinic', 'doctor', 'dentist', 'medical']),
    ('TRUONG_MAM_NON', ['kindergarten', 'preschool', 'pre-school', 'nursery', 'day care', 'child care']),
    ('TRUONG_THPT', ['high school', 'senior high']),
    ('TRUONG_THCS', ['middle school', 'junior high']),
    ('TRUONG_TH', ['primary school', 'elementary school']),
    ('DAI_HOC', ['university']),
    ('CAO_DANG', ['college', 'institute', 'polytechnic', 'vocational']),
    ('TRUONG_TH', ['school']),                  # generic school -> re-levelled by name below
    ('CONG_AN', ['police', 'public safety']),
    ('CONG_SO', ['city hall', 'government', 'administrative', 'ward office', 'district office']),
    ('TRAM_XANG', ['gas station', 'petrol', 'filling station', 'fuel']),
    ('CONG_VIEN', ['park', 'garden']),
    ('BAO_TANG', ['museum']),
    ('KHU_DU_LICH', ['tourist attraction', 'amusement park', 'theme park', 'resort', 'zoo', 'tourist']),
]
TYPE_TO_CAT = {
    'CHO': '01_MUA_SAM', 'CUA_HANG_TIEN_LOI': '01_MUA_SAM', 'SIEU_THI': '01_MUA_SAM',
    'TRUNG_TAM_THUONG_MAI': '01_MUA_SAM', 'NGAN_HANG': '02_TAI_CHINH',
    'BENH_VIEN': '03_Y_TE', 'PHONG_KHAM': '03_Y_TE', 'TRUNG_TAM_Y_TE': '03_Y_TE',
    'TRUONG_MAM_NON': '04_GIAO_DUC', 'TRUONG_TH': '04_GIAO_DUC', 'TRUONG_THCS': '04_GIAO_DUC',
    'TRUONG_THPT': '04_GIAO_DUC', 'CAO_DANG': '04_GIAO_DUC', 'DAI_HOC': '04_GIAO_DUC',
    'TRUNG_TAM_GDTX': '04_GIAO_DUC',
    'CONG_AN': '05_HANH_CHINH', 'CONG_SO': '05_HANH_CHINH', 'TRAM_XANG': '06_GIAO_THONG',
    'CONG_VIEN': '07_GIAI_TRI', 'BAO_TANG': '07_GIAI_TRI', 'KHU_DU_LICH': '07_GIAI_TRI',
}
DROP_RE = re.compile(r'corporate office|head office|headquarters|office space|holding')


def _norm(s):
    s = unicodedata.normalize('NFD', str(s or '').lower())
    s = ''.join(ch for ch in s if unicodedata.category(ch) != 'Mn').replace('đ', 'd')
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9\s]', ' ', s)).strip()


RE_MAM_NON = re.compile(r'mam non|mau giao|kindergarten|preschool')
RE_THCS = re.compile(r'thcs|trung hoc co so|middle school')
RE_THPT = re.compile(r'thpt|trung hoc pho thong|high school')
RE_GDTX = re.compile(r'gdtx|giao duc thuong xuyen')
RE_TYT = re.compile(r'tram y te|trung tam y te')
SCHOOL_FAMILY = {'TRUONG_TH', 'TRUONG_THCS', 'TRUONG_THPT', 'TRUONG_MAM_NON', 'TRUNG_TAM_GDTX'}


def classify(cat_lc, name_norm, prior):
    if DROP_RE.search(cat_lc):
        return None
    # prior type keeps the candidate if its own keywords agree
    prior_kw = dict((t, k) for t, k in CATEGORY_KEYWORDS).get(prior, [])
    ptype = prior if any(k in cat_lc for k in prior_kw) else None
    if ptype is None:
        for t, kws in CATEGORY_KEYWORDS:
            if any(k in cat_lc for k in kws):
                ptype = t
                break
    if ptype is None:
        return None
    if ptype in SCHOOL_FAMILY:
        if RE_GDTX.search(name_norm):
            return 'TRUNG_TAM_GDTX'
        if RE_MAM_NON.search(name_norm):
            return 'TRUONG_MAM_NON'
        if RE_THPT.search(name_norm):
            return 'TRUONG_THPT'
        if RE_THCS.search(name_norm):
            return 'TRUONG_THCS'
    if ptype == 'PHONG_KHAM' and RE_TYT.search(name_norm):
        return 'TRUNG_TAM_Y_TE'
    return ptype


def main():
    with open(os.path.join(DATA_DIR, 'BD_boundary.geojson'), encoding='utf-8') as f:
        bd = prep(shape(json.load(f)['features'][0]['geometry']))
    inp = pd.read_csv(os.path.join(DATA_DIR, 'bd_harvest_input.csv'))
    prior_by_id = dict(zip(inp['id2'].astype(str), inp['poiType']))

    seen, rows = set(), []
    n_cand = n_nokey = n_dropcat = n_out = 0
    with open(EVIDENCE, encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            prior = prior_by_id.get(str(rec.get('id2')), '')
            for c in rec.get('cands', []):
                n_cand += 1
                m = re.search(r'!1s(0x[0-9a-f]+:0x[0-9a-f]+)', c.get('href') or '', re.I)
                if not m or c.get('lat') is None or c.get('closed'):
                    n_nokey += 1
                    continue
                key = m.group(1).lower()
                if key in seen:
                    continue
                # category/address parse: feed cards carry raw lines
                cat, addr = '', ''
                for ln in (c.get('lines') or []):
                    if '·' in ln and not re.match(r'^[0-5][.,]\d', ln):
                        parts = [p.strip() for p in ln.split('·') if p.strip()]
                        if parts:
                            cat = cat or parts[0]
                            if len(parts) > 1 and re.search(r'[a-zA-ZÀ-ỹ]', parts[-1]):
                                addr = addr or parts[-1]
                if not cat:
                    cat = c.get('category') or ''
                ptype = classify(cat.lower(), _norm(c.get('name')), prior)
                if ptype is None:
                    n_dropcat += 1
                    continue
                if not bd.contains(Point(c['lng'], c['lat'])):
                    n_out += 1
                    continue
                seen.add(key)
                rows.append({
                    'Title': c.get('name') or '', 'diachi': addr, 'phuongxa': '',
                    'thanhphoquanhuyen': '', 'lat': c['lat'], 'long': c['lng'],
                    'poiType': ptype, 'poiCat': TYPE_TO_CAT[ptype],
                    'osm_id': '', 'source': 'gmaps', 'place_key': key,
                })
    gm = pd.DataFrame(rows)
    print(f'candidates {n_cand:,} | no-key/closed {n_nokey:,} | off-taxonomy {n_dropcat:,} | '
          f'outside BD {n_out:,} | unique verified {len(gm):,}')

    # dedupe vs OSM by normalised name within ~60 m
    osm = pd.read_pickle(os.path.join(DATA_DIR, 'dfAllPOIs_BD.pkl'))
    osm = osm[osm.get('source', 'osm') == 'osm'].copy()   # idempotent re-runs
    def keyset(df):
        n = df['Title'].map(_norm)
        gy = (df['lat'] / 0.00054).round().astype(int)
        gx = (df['long'] / 0.00054).round().astype(int)
        ks = set()
        for name, y, x in zip(n, gy, gx):
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ks.add((name, y + dy, x + dx))
        return ks
    osm_keys = keyset(osm)
    gm['_n'] = gm['Title'].map(_norm)
    gm['_gy'] = (gm['lat'] / 0.00054).round().astype(int)
    gm['_gx'] = (gm['long'] / 0.00054).round().astype(int)
    dup = gm.apply(lambda r: (r['_n'], r['_gy'], r['_gx']) in osm_keys, axis=1)
    gm = gm[~dup].drop(columns=['_n', '_gy', '_gx', 'place_key'])
    print(f'dropped {int(dup.sum()):,} already in OSM -> {len(gm):,} new gmaps POIs')

    merged = pd.concat([osm.drop(columns=[c for c in ['place_key'] if c in osm]), gm],
                       ignore_index=True)
    merged['id2'] = merged.index + 100000
    merged.to_csv(os.path.join(DATA_DIR, 'dfAllPOIs_BD.csv'), index=False, encoding='utf-8-sig')
    merged.to_pickle(os.path.join(DATA_DIR, 'dfAllPOIs_BD.pkl'))
    print(f'merged total: {len(merged):,} (osm {len(osm):,} + gmaps {len(gm):,})  '
          f'(C1 target >= 5,000)')
    print('\nper poiType (merged):')
    print(merged['poiType'].value_counts().to_string())
    print('\nNext: python data_acquisition/osm_boundary_fetcher.py --tag-only')


if __name__ == '__main__':
    main()
