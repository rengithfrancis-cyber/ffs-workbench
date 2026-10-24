"""Full-engine confirmation of a missed near-surface maximum, with an independently written moment formula."""
import json,math,sys,copy
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE/'snapshot'))
from backend.ffs.engine import calculate,influence_coefficients
from backend.ffs.models import CalculationRequest
from backend.ffs.cylinder_tables import lookup_coefficients
from backend.ffs.examples import EXAMPLES
from backend.ffs.fad import fad_ordinate
from fractions import Fraction

v=copy.deepcopy(EXAMPLES['sample-9-5']['inputs'])
v.update(inside_radius=60.,thickness=1.,depth=.6,half_length=1.5,pressure=0.,residual_stress=0.,
         primary_stress=[5103.631295967767,-21891.832758980364,53680.73549541216,-28350.31716315756,-22657.98931060667],toughness=80000.)
d={'example_id':'new-stress','inputs':v,'coefficients':{'mode':'table_9b'},'fad':{'interaction_mode':'table_9_3'},
   'applicability':{'declarations':{'discontinuity_distance':30}}}
def calc():return calculate(CalculationRequest.model_validate(d))
r=calc();a,t,c=.6,1.,1.5;q=1+1.464*(a/c)**1.65
a0,a1,_=lookup_coefficients('inside',{'t_over_ri':1/60,'a_over_c':.4,'a_over_t':.6})
def independent(deg):
    # Independently transcribed adopted coefficients and exact integration of the two weight-function pieces.
    phi=math.radians(deg);b=deg/90.;z=math.sin(phi);delta=math.sqrt(1+z);eta=math.sqrt(1/z-1);rq=math.sqrt(q)
    g0=sum(x*b**i for i,x in enumerate(a0));g1=sum(x*b**i for i,x in enumerate(a1))
    m1=(-1050*math.pi*g1+105*math.pi*g0*(3+7*z)-4*rq*(35-70*z+35*z*z+189*delta*z**.5+61*delta*z**1.5))/(rq*(168+152*z)*math.sqrt(z)*delta)
    m2=(3-m1)/3
    m3=2*(-105*math.pi*g1+45*math.pi*g0*z+rq*(28+24*z-52*z*z+44*delta*z**1.5))/(rq*(-21+2*z+19*z*z)*eta)
    m4=(1+m3*eta)*z/(z-1)
    moments=[]
    for n in range(5):
        left=sum(math.comb(n,k)*(-1)**k*(1/(2*k+1)+m1/(2*k+3)+m2/(2*k+5)) for k in range(n+1))
        right=sum(math.comb(n,k)*(eta**(2*k+1)/(2*k+1)+m3*eta**(2*k+2)/(2*k+2)+m4*eta**(2*k+3)/(2*k+3)) for k in range(n+1))
        moments.append(2*math.sqrt(q*z)/math.pi*z**n*(delta*left+math.sqrt(1-z)*right))
    return sum(v['primary_stress'][n]*moments[n]*(a/t)**n for n in range(5))*math.sqrt(math.pi*a/q)
sample=[{'angle':deg,'kp_independent':independent(deg)} for deg in [.001,.01,.1,.5,1.,2.,5.,45.,80.,85.,89.]]
missed=independent(.1);selected=r['crack_front']['governing']['kr']*v['toughness']
# Set the input toughness so the reported maximum passes but the demonstrable 0.1° point fails. It is an artificial boundary fixture,
# not material qualification or a claim about a particular plant specimen.
v['toughness']=(selected+missed)/(2*fad_ordinate(r['lr']))
confirmed=calc();f=confirmed['fad'];g=confirmed['crack_front']['governing']
out={'fixture_type':'Synthetic valid request used to expose a numerical search error; no engineering/material acceptance implied.',
     'request':d,'search':confirmed['crack_front'],'lr':confirmed['lr'],'fad_status':f['status'],'fad_complete':f['complete'],'kr_limit':f['kr_limit'],
     'reported_governing':g,'independent_0_1_degree':{'kp':missed,'kr':missed/v['toughness'],'outside':missed/v['toughness']>f['kr_limit']},
     'independent_samples':sample,'level_outcome':confirmed['level_outcome']}
assert f['status']=='within_envelope' and out['independent_0_1_degree']['outside']
(HERE/'search-confirm.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:out[k] for k in ['lr','fad_status','fad_complete','kr_limit','reported_governing','independent_0_1_degree','independent_samples']},indent=2))
