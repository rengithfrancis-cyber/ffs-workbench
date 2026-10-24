"""Reproduce the six review findings without application/database imports.

Run in the original audit workspace, or set FFS_REVIEW_SNAPSHOT to a checkout/archive of fbc9008.
JSON requests are explicit isolated numerical fixtures, not user/project records.
"""
from pathlib import Path
import copy,json,math,os,sys
HERE=Path(__file__).resolve().parent
SNAPSHOT=Path(os.environ.get('FFS_REVIEW_SNAPSHOT',str(HERE/'snapshot')))
sys.path.insert(0,str(SNAPSHOT))
from backend.ffs.engine import calculate,ray_utilisation
from backend.ffs.models import CalculationRequest,WeightFunctionRequest
from backend.ffs.weight_function import weight_function
from backend.ffs.cylinder_tables import lookup_coefficients
from independent_moments import polynomial_k

def read(name):return json.loads((HERE/name).read_text())
def run(data):return calculate(CalculationRequest.model_validate(data))

s=read('search-confirm.json');r=run(s['request'])
assert r['fad']['status']=='within_envelope' and r['crack_front']['complete']
v=s['request']['inputs'];a,c,t=v['depth'],v['half_length'],v['thickness']
a0,a1,_=lookup_coefficients('inside',{'t_over_ri':t/v['inside_radius'],'a_over_c':a/c,'a_over_t':a/t})
independent_k=polynomial_k(.1,a,c,t,v['primary_stress'],a0,a1)
assert independent_k/v['toughness']>r['fad']['kr_limit']
assert math.isclose(independent_k,s['independent_0_1_degree']['kp'],rel_tol=1e-12)
m=read('manual-coefficients-confirm.json');a,b=run(m['automatic_request']),run(m['manual_request'])
assert a['fad']['status']=='outside_envelope' and b['fad']['status']=='within_envelope'
assert a['points']==b['points'] and 'crack_front' not in b
l=read('load-case-ranking-confirm.json');r=run(l['request'])
other=copy.deepcopy(l['request']);other.pop('load_cases');other['inputs'].update(pressure=200,residual_stress=18500)
o=run(other)
util=lambda x:ray_utilisation(x['lr'],x['crack_front']['governing']['kr'],x['fad']['lr_max'])
assert r['load_cases']['governing']['index']==0 and util(o)>util(r)
e=read('review-probe.json')['embedded_literal_policy'];r=run(e['request'])
assert r['component_geometry']=='embedded' and r['applicability']['level_2_eligibility']['state']=='eligible'
n=read('near-endpoint-geometry-sweep.json')[0];w=weight_function(WeightFunctionRequest.model_validate(n['request']))
cf=w['crack_front'];expected=10000*cf['g0']*math.sqrt(math.pi*n['request']['depth']/w['q'])
assert cf['status']=='evaluated' and cf['k_weight_function']/expected<.98
inventory=json.loads((SNAPSHOT/'backend/ffs/data/coverage_2021.json').read_text())
assert not any(x.get('implementation_status')=='partial' for x in inventory['entries'])
unsupported=[]
for ac in [1.5,.02]:
 data=copy.deepcopy(m['automatic_request']);data['inputs']['half_length']=data['inputs']['depth']/ac
 try:run(data)
 except ValueError as exc:unsupported.append({'a_over_c':ac,'refusal':str(exc)})
 else:raise AssertionError('Expected retained domain restriction')
print(json.dumps({'status':'all six review reproductions confirmed','meaning':'Passing asserts defective baseline behavior; these are not product acceptance tests.',
                  'manual_automatic_statuses':[a['fad']['status'],b['fad']['status']],
                  'near_endpoint_uniform_ratio':cf['k_weight_function']/expected,'unsupported_domains':unsupported},indent=2))
