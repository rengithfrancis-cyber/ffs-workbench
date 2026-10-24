"""Read-only catalog/template inspection against the frozen snapshot; no app/DB import."""
import collections
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SNAPSHOT = HERE.parent / 'snapshot'
sys.path.insert(0, str(SNAPSHOT))
from backend.ffs.examples import EXAMPLES, FAMILIES
from backend.templates import build

samples = json.loads((SNAPSHOT/'backend/ffs/data/samples.json').read_text())['samples']
rejections = []
for ident, example in EXAMPLES.items():
    if example['surface'] == 'outside':
        try:
            build({'calculation': {'example_id': ident}})
        except ValueError as exc:
            rejections.append({'example': ident, 'error': str(exc)})

mapping = {
    'sample-9-5': ['sample-01', 'sample-02', 'sample-03'],
    'demethanizer-cd1-1': ['sample-20', 'sample-21', 'sample-22'],
    'demethanizer-ab1-1': ['sample-23'],
}
comparison = []
for eid, sample_ids in mapping.items():
    for sid in sample_ids:
        s = next(x for x in samples if x['id'] == sid)
        comparison.append({'example': eid, 'sample': sid, 'sample_name': s['name'], 'same_problem_or_variant': True,
                           'identical_payload': False,
                           'explanation': 'Sample uses a generic family and automatic lookup; benchmark reproduction retains original source coefficients/lookup. Variants may add life/LBB or change crack geometry.'})

old = samples[0]
changed = next(s for s in samples if s['id'] == 'sample-06')
unmatched = build({'name':'Changed route with old declaration', 'calculation':changed['request'],
                  'declaration':old['declaration'], 'route':'', 'keep_steps':['geometry','loads','material','residual']})
assert unmatched['route'] == ''
assert unmatched['calculation']['plate'] is not None
assert unmatched['declaration']['component'] == 'cylinder'

out = {
 'baseline': 'e374af9154a0f992927b7959a21456dc32836af6',
 'counts': {'published_examples':len(EXAMPLES), 'worked_samples':len(samples),
            'worked_sample_groups':len(set(x['project'] for x in samples)), 'generic_route_families':len(FAMILIES),
            'outside_example_template_rejections':len(rejections)},
 'private_templates_read':False,
 'examples':[{'id':e['id'],'name':e['name'],'project':e['project'],'surface':e['surface'],
              'method':e['method'],'source':e['source'],'recommended_placement':'Reference/verification, outside everyday assessment start'} for e in EXAMPLES.values()],
 'samples':[{'id':s['id'],'name':s['name'],'code':s.get('code'),'project':s['project'],'route':s['route'],
             'family':s['request']['example_id']} for s in samples],
 'overlapping_worked_cases':comparison,
 'outside_template_rejections':rejections,
 'mismatched_template_accepted':{'declaration_component':unmatched['declaration']['component'],
   'calculation_component':'plate','route':unmatched['route']},
 'visible_entry_points':[
   {'name':'Sidebar + New assessment','source':'web/app.js:4113','behavior':'Description/templates dialog'},
   {'name':'Home + New assessment and project-card New assessment','source':'web/app.js:1359-1363','behavior':'Same description/templates dialog'},
   {'name':'Home Your templates and start-from selector','source':'web/app.js:2042,2351-2356','behavior':'Reuse saved company/user template'},
   {'name':'Sidebar published-example navigation','source':'web/index.html:20; web/app.js:172-173','behavior':'Nine source reproductions, run immediately'},
   {'name':'Home Open an example','source':'web/app.js:1367','behavior':'Immediately opens/runs Example 9.5'},
   {'name':'Home Published examples card','source':'web/app.js:1357','behavior':'Same nine source reproductions'},
   {'name':'Home Learn with the sample projects','source':'web/app.js:2247-2258','behavior':'55 guided sample assessments in 11 groups'},
   {'name':'Finder result cards','source':'backend/finder.py:305-319; web/app.js:1911-1920','behavior':'Routes, tools, examples, samples; private templates excluded'},
   {'name':'Circumferential calculator example buttons','source':'web/app.js:616,648','behavior':'PTB examples 9.6/9.7 overlap sample-04/sample-05'},
   {'name':'Basis Save as template','source':'web/app.js:1611-1613,2318-2340','behavior':'Offered on drafts and saved runs with context, including unsupported copied outside reproductions; bare examples first require Copy into assessment'},
   {'name':'Create project while in workspace','source':'web/app.js:4123','behavior':'Legacy draft dialog copies currently loaded example inputs/coefficient set'}],
 'limits':['No private-template record enumeration, normal database access, application API calls or browser execution.',
           'Overlapping worked cases are not byte-identical reusable templates; removing their visible shortcuts must preserve historical IDs and immutable records.']}
(HERE/'inventory.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out['counts'],indent=2))
