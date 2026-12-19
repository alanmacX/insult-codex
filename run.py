"""Independent bootstrap, no global pip installs."""
import os,sys,subprocess,venv
from pathlib import Path
base=Path(__file__).resolve().parent
env=base/'.venv'
exe=env/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
if not exe.exists():venv.create(env,with_pip=True)
req=base/'requirements.txt'
mark=env/'installed.txt'
if not mark.exists() or mark.read_bytes()!=req.read_bytes():
    subprocess.check_call([exe,'-m','pip','install','--disable-pip-version-check','-r',req])
    mark.write_bytes(req.read_bytes())
sys.exit(subprocess.call([exe,'-X','utf8',base/'collect.py',*sys.argv[1:]]))
