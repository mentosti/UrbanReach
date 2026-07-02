"""
Test routing APIs before committing to a full travel-time run.
Tests: VietMap, OSRM public demo, straight-line estimation.

Sample route: Bến Thành Market → Chợ Rẫy Hospital (central HCMC, ~1.5 km)
"""

import time
import urllib.request
import json

# Sample points: Bến Thành Market → Chợ Rẫy Hospital
P1 = (10.7725, 106.6980)   # Bến Thành
P2 = (10.7553, 106.6685)   # Chợ Rẫy Hospital
STRAIGHT_M = 3260           # geodesic ~3.26 km

VIETMAP_KEY = 'bd62ba20429526834e9eb1741d207ca782c92ccbc06c7846'
HEADERS = {'User-Agent': 'UrbanReach-APITest/1.0'}


def _get(url, timeout=8):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def test_vietmap():
    url = (
        f'https://maps.vietmap.vn/api/route?api-version=1.1&apikey={VIETMAP_KEY}'
        f'&point={P1[0]},{P1[1]}&point={P2[0]},{P2[1]}&vehicle=foot'
    )
    t0 = time.perf_counter()
    data = _get(url)
    elapsed = (time.perf_counter() - t0) * 1000
    secs = data['paths'][0]['time'] / 1000
    dist = data['paths'][0]['distance']
    return secs, dist, elapsed


def test_osrm():
    # OSRM public demo — note: lon,lat order (opposite of VietMap)
    url = (
        f'http://router.project-osrm.org/route/v1/foot/'
        f'{P1[1]},{P1[0]};{P2[1]},{P2[0]}?overview=false'
    )
    t0 = time.perf_counter()
    data = _get(url)
    elapsed = (time.perf_counter() - t0) * 1000
    secs = data['routes'][0]['duration']
    dist = data['routes'][0]['distance']
    return secs, dist, elapsed


def test_estimation():
    # Straight-line distance × detour factor / walking speed
    WALK_MPS = 5000 / 3600   # 5 km/h in m/s
    DETOUR   = 1.35           # empirical urban detour factor
    t0 = time.perf_counter()
    secs = STRAIGHT_M * DETOUR / WALK_MPS
    elapsed = (time.perf_counter() - t0) * 1000
    return round(secs), STRAIGHT_M, elapsed


print('Testing routing APIs...')
print(f'Route: Bến Thành → Chợ Rẫy  (straight-line ~{STRAIGHT_M}m)\n')

results = {}

print('── VietMap (freemium, Vietnam-optimised) ─────────────────')
try:
    secs, dist, ms = test_vietmap()
    results['vietmap'] = {'secs': secs, 'dist': dist, 'ms': ms, 'ok': True}
    print(f'  ✓  {secs:.0f}s  ({secs/60:.1f} min)  |  dist {dist:.0f}m  |  latency {ms:.0f}ms')
except Exception as e:
    results['vietmap'] = {'ok': False, 'error': str(e)}
    print(f'  ✗  {e}')

print()
print('── OSRM public demo (OSM data, free, no key) ─────────────')
try:
    secs, dist, ms = test_osrm()
    results['osrm'] = {'secs': secs, 'dist': dist, 'ms': ms, 'ok': True}
    print(f'  ✓  {secs:.0f}s  ({secs/60:.1f} min)  |  dist {dist:.0f}m  |  latency {ms:.0f}ms')
except Exception as e:
    results['osrm'] = {'ok': False, 'error': str(e)}
    print(f'  ✗  {e}')

print()
print('── Straight-line estimation (offline, no API) ────────────')
secs, dist, ms = test_estimation()
results['estimate'] = {'secs': secs, 'dist': dist, 'ms': ms, 'ok': True}
print(f'  ✓  {secs:.0f}s  ({secs/60:.1f} min)  |  dist {dist:.0f}m  |  latency {ms:.3f}ms')

print()
print('── Recommendation ────────────────────────────────────────')
if results.get('vietmap', {}).get('ok'):
    vm_secs = results['vietmap']['secs']
    print(f'  VietMap is working. API gives {vm_secs:.0f}s walking time.')
    if results.get('osrm', {}).get('ok'):
        osrm_secs = results['osrm']['secs']
        diff_pct = abs(vm_secs - osrm_secs) / vm_secs * 100
        print(f'  OSRM gives {osrm_secs:.0f}s  ({diff_pct:.1f}% diff from VietMap).')
    print('  → Use VietMap as primary (Vietnam road network), OSRM as fallback.')
elif results.get('osrm', {}).get('ok'):
    print('  VietMap unavailable. OSRM is working.')
    print('  → Use OSRM (free, unlimited, OSM data covers Vietnam adequately).')
else:
    est_secs = results['estimate']['secs']
    print(f'  Both APIs unavailable. Straight-line estimate: {est_secs:.0f}s.')
    print('  → Use estimation (detour factor 1.35, 5 km/h walking speed).')

print()
print('── API call rate estimate for full HCMC dataset ──────────')
HEXAGONS = 16858
POIS_PER_HEX_AFTER_DEDUP = 15     # roughly 15 unique API calls per hex after nearby-POI estimation
TOTAL_CALLS = HEXAGONS * POIS_PER_HEX_AFTER_DEDUP
for api, delay_s in [('VietMap (1 req/s, safe)', 1.0),
                     ('VietMap (3 req/s, risky)', 0.33),
                     ('OSRM (2 req/s, polite)', 0.5),
                     ('Straight-line (no delay)', 0.0)]:
    hours = TOTAL_CALLS * delay_s / 3600
    print(f'  {api:<35}  ~{TOTAL_CALLS:,} calls  {hours:.1f}h')
