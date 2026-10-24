"""Check the new global-front search against a dense scan of real table/kernel functions. No DB import."""
from pathlib import Path
import math,json,sys,random
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'snapshot'))
import numpy as np
from backend.ffs.weight_function import crack_front_coefficients,g2_g4_at_phi
from backend.ffs.cylinder_tables import lookup_coefficients
from backend.ffs.engine import influence_coefficients
from backend.ffs.crack_front import evaluate_front

rng=np.random.default_rng(9936)
angles=np.concatenate(([.001],np.arange(.05,90,.05),[89.999]))
grid=np.arange(5.,90.,5.)
records=[]
for ac,at,tr in [(.4,.6,1/60),(.1,.8,.1),(1.,.8,.1),(.03125,.8,.2),(.8,.2,.01),(.3,.4,.05)]:
 a=at;c=a/ac;q=1+1.464*ac**1.65
 a0,a1,_=lookup_coefficients('inside',{'t_over_ri':tr,'a_over_c':ac,'a_over_t':at})
 def gs(deg):
  phi=math.radians(deg);b=deg/90
  g0=sum(v*b**i for i,v in enumerate(a0));g1=sum(v*b**i for i,v in enumerate(a1))
  return np.array([g0,g1,*g2_g4_at_phi(crack_front_coefficients(g0,g1,q,phi),q)])*np.array([at**i for i in range(5)])*math.sqrt(math.pi*a/q)
 dense=np.array([gs(d) for d in angles]);coarse=np.array([gs(d) for d in grid])
 endpoints=np.array([influence_coefficients(a0,a1,q,False),influence_coefficients(a0,a1,q,True)])*np.array([at**i for i in range(5)])*math.sqrt(math.pi*a/q)
 best_rec=None
 for batch in range(8):
  sig=rng.normal(size=(1000,5))*[1,4,8,12,16]
  # Common admissible polynomial inputs, including mixed-sign distributions; full-engine confirmation follows separately.
  full=dense@sig.T;co=coarse@sig.T;end=endpoints@sig.T
  for j in range(len(sig)):
   pm=sum(sig[j,n]/(n+1) for n in range(5))
   pb=6*sum(sig[j,n]*(.5/(n+1)-1/(n+2)) for n in range(5))
   if pm<0 or pb<0:continue  # the saved inside-polynomial route currently enforces these reference-stress limits
   bi=int(np.argmax(co[:,j]));di=int(np.argmax(full[:,j]));deg=float(angles[di]);v=float(full[di,j]);ep=float(max(end[:,j]))
   lo=grid[bi-1] if bi else .001;hi=grid[bi+1] if bi<16 else 89.999
   if v<=max(ep,0) or lo<=deg<=hi:continue
   chosen=float(np.max(full[(angles>=lo)&(angles<=hi),j]));claimed=max(chosen,ep,0)
   ratio=v/max(claimed,1e-9)
   if ratio<1.002:continue
   rec={'a_over_c':ac,'a_over_t':at,'t_over_ri':tr,'stress_unscaled':sig[j].tolist(),'dense_max':v,'dense_angle':deg,
        'highest_grid_angle':float(grid[bi]),'chosen_interval':[float(lo),float(hi)],'max_chosen_interval_and_endpoints':claimed,'ratio':ratio}
   if best_rec is None or ratio>best_rec['ratio']:best_rec=rec
  if best_rec and best_rec['ratio']>1.02:break
 if best_rec:records.append(best_rec)
 print(json.dumps({'geometry':[ac,at,tr],'found':best_rec}),flush=True)
 if best_rec and best_rec['ratio']>1.02:break
(HERE/'search-probe.json').write_text(json.dumps(records,indent=2)+'\n')
