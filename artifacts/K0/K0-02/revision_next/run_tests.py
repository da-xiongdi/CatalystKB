import pathlib, tempfile, shutil, subprocess, os, sys
root=pathlib.Path(__file__).resolve().parent.parent
d=pathlib.Path(tempfile.mkdtemp(prefix='catalystkb-contract-'))
try:
 pkg=d/'src/catalystkb/contracts'; pkg.mkdir(parents=True); shutil.copy(root/'revision_next/contracts.py',pkg/'__init__.py')
 tests=d/'tests'; tests.mkdir(); shutil.copy(root/'revision_next/test_contracts.py',tests/'test_contracts.py'); shutil.copytree(root/'revision/tests/K0/fixtures',tests/'fixtures')
 env=os.environ.copy(); env['PYTHONPATH']=str(d/'src'); result=subprocess.run([sys.executable,'-m','pytest','-q','-p','no:cacheprovider',str(tests)],env=env); sys.exit(result.returncode)
finally: shutil.rmtree(d)
