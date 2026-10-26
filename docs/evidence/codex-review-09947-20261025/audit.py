import json,hashlib,sys,typing,types
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from backend.ffs.models import CalculationRequest
from backend.ffs import partial
from pydantic import BaseModel,TypeAdapter
seen=set();rows=[]
def walk(a,meta=(),label='calculation'):
 kind,args,_=partial._parts(a)
 if kind=='model':
  if args in seen:return
  seen.add(args)
  for n,f in args.model_fields.items():walk(f.annotation,f.metadata,label+'.'+n)
 elif kind=='union':
  for x in args:walk(x,(),label)
 elif kind=='list':
  typ=typing.Annotated[a,*meta] if meta else a
  schema=TypeAdapter(typ).json_schema()
  if 'anyOf' in schema:schema=next(x for x in schema['anyOf'] if x.get('type')=='array')
  expect=(schema.get('minItems',0),schema.get('maxItems'))
  got=partial._bounds(a,meta)
  assert got==expect,(label,got,expect)
  if expect!=(0,None):rows.append({'field':label,'bounds':got})
  for x in args:
   if x is not Ellipsis:walk(x,(),label+'[]')
 elif kind=='dict' and args:walk(args[1],(),label+'{}')
walk(CalculationRequest)
m=json.loads(Path('docs/evidence/review-repair-09947.json').read_text());bad=[p for p,h in m['source_hashes'].items() if hashlib.sha256(Path(p).read_bytes()).hexdigest()!=h]
root=Path('/Users/Jackie/Documents/ASME software/.work/pe-eval/deploy-09947')
kits={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in root.glob('*.tar.gz')}
result={'model_bounds':rows,'bound_count':len(rows),'manifest_count':len(m['source_hashes']),'mismatches':bad,'kit_hashes':kits}
Path('../evidence/audit.json').write_text(json.dumps(result,indent=2));print('bound_count',len(rows),'manifest',len(m['source_hashes']),'mismatches',bad,'kits',kits)
