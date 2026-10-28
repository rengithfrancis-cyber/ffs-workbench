import os,sys,subprocess,pathlib,tempfile
root=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(root/'pg-runtime'))
import pgserver
s=pgserver.get_server(pathlib.Path(tempfile.mkdtemp(prefix='ffs-codex-pg-',dir='/private/tmp')),cleanup_mode='delete')
env=os.environ.copy();env['PYTHONPATH']=str(root/'pg-runtime');env['FFS_TEST_DATABASE_URL']=s.get_uri();env['FFS_REQUIRE_PG_TOOLS']='1';env['PATH']=str(root/'pg-runtime/pgserver/pginstall/bin')+':'+env['PATH']
try:
 with (root/'evidence/python-postgres.log').open('w') as f:
  result=subprocess.run([sys.executable,'-B','scripts/run_tests_postgres.py'],cwd=root/'source',env=env,stdout=f,stderr=subprocess.STDOUT)
finally:s.cleanup()
sys.exit(result.returncode)
