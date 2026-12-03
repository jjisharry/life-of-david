from pathlib import Path
import json
import importlib.util
import tempfile

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("reader", root / 'src' / 'nlt_server.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
catalog = json.loads((root / 'src' / 'readings.json').read_text())
assert len(catalog) == 161
assert all(m.select_reading(catalog,f'/api/nlt/{key}/{i}') == value
           for key, slots in catalog.items() for i, value in enumerate(slots))
assert any(['passages','ZEC.12.7-ZEC.13.1'] in l for l in catalog.values())
assert any(['chapters','1CH.26'] in l for l in catalog.values())
for path in ('/api/nlt/162/0','/api/nlt/1/9','/api/nlt/1/0?x=1','/api/nlt/GEN.1/0'):
    assert m.select_reading(catalog,path) is None
payload={'data':{'id':'PSA.23','bibleId':m.BIBLE,'content':'Synthetic test text','copyright':'Synthetic notice'},'meta':{'fumsToken':'synthetic'}}
assert set(m.extract(payload,'PSA.23')) == {'content','copyright','fumsToken'}
for invalid in ('PSA.3','PSA.23.1'):
    try: m.extract(payload,invalid)
    except ValueError: pass
    else: raise AssertionError('wrong passage accepted')
with tempfile.TemporaryDirectory() as d:
    db=Path(d)/'quota.sqlite3'
    m.LIMIT=2
    assert m.allowance(db) and m.allowance(db) and not m.allowance(db)
print('PASS: compiled readings, strict lookup and response checks, and persisted quota.')
