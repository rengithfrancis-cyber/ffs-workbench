import sys,copy,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from backend import templates
from backend.ffs.models import CalculationRequest
from backend.ffs.journey import samples
from pydantic import ValidationError
out=Path('../evidence'); chosen={}; totals={'attempts':0,'accepted':0,'refused':0}; errors={}
def paths(n,p=()):
 if isinstance(n,dict): it=n.items()
 elif isinstance(n,list): it=enumerate(n)
 else:return
 for k,v in it:
  yield p+(k,)
  yield from paths(v,p+(k,))
seen=set()
for s in samples():
 if s['route'] in seen:continue
 seen.add(s['route'])
 for p in paths(s['request']):
  if p==('example_id',):continue
  for how in ('null','omit'):
   calc=copy.deepcopy(s['request']); n=calc
   for k in p[:-1]:n=n[k]
   k=p[-1]
   if (how=='omit' and isinstance(n,list)) or (how=='null' and n[k] is None):continue
   if how=='omit':del n[k]
   else:n[k]=None
   body={'name':s['id']+' '+how+' '+'.'.join(map(str,p)),'calculation':calc,'declaration':s['declaration'],'keep_steps':['geometry','loads','material','residual']}
   totals['attempts']+=1
   try:t=templates.build(body)
   except ValueError:totals['refused']+=1;continue
   totals['accepted']+=1
   try:CalculationRequest.model_validate(t['calculation'])
   except ValidationError as exc:
    for e in exc.errors():
     key=(s['route'],e['type'],tuple(e['loc']),e['msg'])
     errors[str(key)]=errors.get(str(key),0)+1
     if e['type']=='value_error':chosen.setdefault(key,{'body':body,'route':s['route'],'error':{k:e[k] for k in ('loc','type','msg')}})
 # one baseline each route too
 chosen[('baseline',s['route'])]={'body':{'name':s['id']+' baseline','calculation':s['request'],'declaration':s['declaration'],'keep_steps':['geometry','loads','material','residual']},'route':s['route']}
(out/'browser-cases.json').write_text(json.dumps(list(chosen.values()),indent=2))
manifest=json.loads(Path('docs/evidence/review-repair-09946.json').read_text()); hashes=manifest['source_hashes']; bad=[p for p,h in hashes.items() if not Path(p).exists() or hashlib.sha256(Path(p).read_bytes()).hexdigest()!=h]
(out/'sweep.json').write_text(json.dumps({'totals':totals,'routes':len(seen),'browser_cases':len(chosen),'errors':errors,'manifest_count':len(hashes),'manifest_mismatches':bad},indent=2))
print(totals,'routes',len(seen),'browser cases',len(chosen),'manifest mismatches',bad)
