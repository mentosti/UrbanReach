"""Quick import and syntax test for all app modules."""
import sys
import os
import ast

os.chdir(os.path.dirname(os.path.abspath(__file__)))

errors = []
ok = []

files = [
    'utils/constants_app.py',
    'utils/metrics.py',
    'utils/data_loader.py',
    'utils/map_builder.py',
    'streamlit_app.py',
    'pages/01_Map_Explorer.py',
    'pages/02_Ward_Analysis.py',
    'pages/03_Report.py',
    'generate_app_data.py',
]

for filepath in files:
    if not os.path.exists(filepath):
        errors.append(f'MISSING: {filepath}')
        continue
    try:
        with open(filepath, encoding='utf-8') as fh:
            src = fh.read()
        ast.parse(src)
        ok.append(f'OK: {filepath}')
    except SyntaxError as e:
        errors.append(f'SyntaxError in {filepath}: {e}')

for msg in ok:
    print(msg)
for msg in errors:
    print(msg)

if not errors:
    print('\nAll syntax checks passed.')
else:
    print(f'\n{len(errors)} error(s) found.')
    sys.exit(1)
