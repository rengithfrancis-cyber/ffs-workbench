"""Display language for engineering-firm users (0.96.0, EDR-H33): the rules in ffs/data/display_rules.json, applied to text shown in the
app and printed in reports. Records keep their original text; only the presentation changes (register IDs and page numbers of one
particular PDF copy are dropped, the source-status caveats are stated once on the Verification page)."""
import json
import re
from functools import lru_cache
from pathlib import Path

RULES_FILE = Path(__file__).parent/'ffs'/'data'/'display_rules.json'


@lru_cache(maxsize=1)
def rules():
    data = json.loads(RULES_FILE.read_text())
    return [(re.compile(p), r.replace('$1', r'\1')) for p, r in data['rules']]


def clean(text):
    for pattern, replacement in rules():
        text = pattern.sub(replacement, text)
    return text


def rule_list():
    return json.loads(RULES_FILE.read_text())['rules']
