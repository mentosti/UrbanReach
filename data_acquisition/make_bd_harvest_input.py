"""
Build the Google-Maps harvest input for Bình Dương: one search per
(new ward x category term). The proposal names Google Maps as an acquisition
source; OSM coverage in former BD is thin (2,148 POIs vs C1's 5,000).

    (WSL)  python data_acquisition/make_bd_harvest_input.py
    ->     data/bd_harvest_input.csv   (consumed by fetch_evidence.js --input ...)

fetch_evidence composes its query as "Title + phuongxa + thanhphoquanhuyen",
so rows are shaped as: Title="ngân hàng", phuongxa="Phường Dĩ An",
thanhphoquanhuyen="Bình Dương" -> query "ngân hàng Phường Dĩ An Bình Dương".
lat/long = ward centroid (unused during fetching; kept for reference).
"""
import json
import os

import pandas as pd
from shapely.geometry import shape

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(SCRIPT_DIR), 'data')
WARD_DIR = os.path.join(DATA_DIR, 'wardGeoJson_BD')

# search term per poiType (transit skipped — OSM covers stops; Google doesn't list them well)
TERMS = {
    'CHO': 'chợ',
    'CUA_HANG_TIEN_LOI': 'cửa hàng tiện lợi',
    'SIEU_THI': 'siêu thị',
    'TRUNG_TAM_THUONG_MAI': 'trung tâm thương mại',
    'NGAN_HANG': 'ngân hàng',
    'BENH_VIEN': 'bệnh viện',
    'PHONG_KHAM': 'phòng khám',
    'TRUNG_TAM_Y_TE': 'trạm y tế',
    'TRUONG_MAM_NON': 'trường mầm non',
    'TRUONG_TH': 'trường tiểu học',
    'TRUONG_THCS': 'trường THCS',
    'TRUONG_THPT': 'trường THPT',
    'CAO_DANG': 'trường cao đẳng',
    'DAI_HOC': 'trường đại học',
    'CONG_AN': 'công an',
    'CONG_SO': 'ủy ban nhân dân',
    'TRAM_XANG': 'cây xăng',
    'CONG_VIEN': 'công viên',
    'BAO_TANG': 'bảo tàng',
    'KHU_DU_LICH': 'khu du lịch',
}
TYPE_TO_CAT = {
    'CHO': '01_MUA_SAM', 'CUA_HANG_TIEN_LOI': '01_MUA_SAM', 'SIEU_THI': '01_MUA_SAM',
    'TRUNG_TAM_THUONG_MAI': '01_MUA_SAM', 'NGAN_HANG': '02_TAI_CHINH',
    'BENH_VIEN': '03_Y_TE', 'PHONG_KHAM': '03_Y_TE', 'TRUNG_TAM_Y_TE': '03_Y_TE',
    'TRUONG_MAM_NON': '04_GIAO_DUC', 'TRUONG_TH': '04_GIAO_DUC', 'TRUONG_THCS': '04_GIAO_DUC',
    'TRUONG_THPT': '04_GIAO_DUC', 'CAO_DANG': '04_GIAO_DUC', 'DAI_HOC': '04_GIAO_DUC',
    'CONG_AN': '05_HANH_CHINH', 'CONG_SO': '05_HANH_CHINH', 'TRAM_XANG': '06_GIAO_THONG',
    'CONG_VIEN': '07_GIAI_TRI', 'BAO_TANG': '07_GIAI_TRI', 'KHU_DU_LICH': '07_GIAI_TRI',
}


def main():
    rows = []
    i = 0
    for fn in sorted(os.listdir(WARD_DIR)):
        with open(os.path.join(WARD_DIR, fn), encoding='utf-8') as f:
            ft = json.load(f)['features'][0]
        name = ft['properties']['name']
        c = shape(ft['geometry']).representative_point()
        for ptype, term in TERMS.items():
            rows.append({
                'id2': f'H{100000 + i}', 'Title': term, 'address': '',
                'phuongxa': name, 'thanhphoquanhuyen': 'Bình Dương',
                'lat': round(c.y, 6), 'long': round(c.x, 6),
                'poiType': ptype, 'poiCat': TYPE_TO_CAT[ptype],
            })
            i += 1
    out = os.path.join(DATA_DIR, 'bd_harvest_input.csv')
    pd.DataFrame(rows).to_csv(out, index=False, encoding='utf-8-sig')
    print(f'{len(rows)} harvest queries ({len(rows) // len(TERMS)} wards x {len(TERMS)} terms) -> {out}')


if __name__ == '__main__':
    main()
