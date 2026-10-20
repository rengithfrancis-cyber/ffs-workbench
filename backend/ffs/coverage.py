"""Read-only coverage inventory. It does not grant engineering applicability."""
from copy import deepcopy
from functools import lru_cache
import hashlib
import json
from pathlib import Path

INVENTORY_SHA256 = '87641c6a6e7adce09cad2106ffed9f0137ec8fa8c780ed19561ec7cd1c8fa30e'


@lru_cache(maxsize=1)
def _inventory():
    raw = Path(__file__).with_name('data').joinpath('coverage_2021.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != INVENTORY_SHA256:
        raise ValueError('Coverage inventory integrity check failed.')
    return json.loads(raw)


def coverage_summary():
    data = _inventory()
    return deepcopy({'id': data['id'], 'version': data['version'], 'sha256': INVENTORY_SHA256,
                     'total': len(data['entries']), 'summary': data['summary'],
                     'qualification_status': data['qualification_status'],
                     'inventory_status': data['inventory_status'],
                     'solutions': [r for r in data['entries'] if r['kind']=='solution']})


def coverage_page(area=None, kind=None, offset=0, limit=50):
    data = _inventory()
    rows = [r for r in data['entries'] if (area is None or r['area']==area) and (kind is None or r['kind']==kind)]
    return deepcopy({'id': data['id'], 'version': data['version'], 'sha256': INVENTORY_SHA256,
                     'source': data['source'], 'scope': data['scope'], 'inventory_status': data['inventory_status'],
                     'qualification_status': data['qualification_status'], 'total': len(rows),
                     'offset': offset, 'limit': limit, 'entries': rows[offset:offset+limit]})


def coverage_export():
    return deepcopy(_inventory())
