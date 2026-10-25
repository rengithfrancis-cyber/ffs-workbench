"""Read-only pending-manifest checks; the pre-freeze layout is a disposable fixture."""
import importlib.util,json,os,shutil,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SOURCE=Path(os.environ.get('FFS_REVIEW_SOURCE',ROOT/'snapshot'))
OUTPUT=Path(os.environ.get('FFS_REVIEW_OUTPUT',ROOT))
sys.path[:0]=[str(SOURCE),str(SOURCE/'scripts'),str(SOURCE/'tests')]
os.environ.pop('FFS_PENDING_MANIFEST',None)
import build_validation_records as records
import test_validation_records as test_module
name='review-repair-09945.json'
out={'strict_final_matches':records.build()==(SOURCE/'docs/ANNEX9A_VALIDATION_RECORDS.md').read_text()}
# The actual test rejects use of the opt-in against an already frozen manifest.
os.environ['FFS_PENDING_MANIFEST']=name
t=test_module.ValidationRecordsTests('test_records_are_current_and_cover_every_package')
r=unittest.TestResult();t.run(r)
out['existing_manifest_rejected']=len(r.failures)==1 and 'run without FFS_PENDING_MANIFEST' in r.failures[0][1]
out['existing_manifest_test_errors']=r.errors
with tempfile.TemporaryDirectory(prefix='pending-manifest-review-') as tmp:
 dest=Path(tmp)
 for rel in ['backend/ffs/data/coverage_2021.json','docs/ENGINEERING_DECISIONS_REGISTER.md','docs/ANNEX9A_VALIDATION_RECORDS.md']:
  p=dest/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(SOURCE/rel,p)
 (dest/'docs/evidence').mkdir()
 for p in (SOURCE/'docs/evidence').glob('*.json'):
  if p.name!=name:(dest/'docs/evidence'/p.name).write_text('{}\n')
 records.ROOT=dest;test_module.ROOT=dest
 t=test_module.ValidationRecordsTests('test_records_are_current_and_cover_every_package');r=unittest.TestResult();t.run(r)
 out['pending_layout_passes']=r.wasSuccessful()
 out['wrong_pending_name_matches']=records.build(['wrong-manifest.json'])==(dest/'docs/ANNEX9A_VALIDATION_RECORDS.md').read_text()
 out['no_pending_layout_matches']=records.build()==(dest/'docs/ANNEX9A_VALIDATION_RECORDS.md').read_text()
os.environ.pop('FFS_PENDING_MANIFEST',None)
assert out['strict_final_matches'] and out['existing_manifest_rejected'] and out['pending_layout_passes']
assert not out['wrong_pending_name_matches'] and not out['no_pending_layout_matches']
(OUTPUT/'pending-manifest-confirm.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
