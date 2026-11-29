"""Apply or remove the 007 workaround on the matching Nexus Standard build."""
from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys, tempfile
folder = Path(__file__).resolve().parent
base = Path.home()/'.local/share/xodus-nexus'
prefix = base/'compatdata/595acf9e7266090e'
dll = prefix/'pfx/drive_c/windows/system32/xgameruntime.dll'
stock = '0736131f2c2aeb33866f3f6d1193fc33acd30dd6b3d544dea9830e00e282b3c9'
fixed = '9485e76534614cd6a932e4c0772937f53f961d34bf3d92dc1888dac429c6dbb0'
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
if sys.argv[1:] not in ([], ['--restaurar']):
    sys.exit('Uso: python3 aplicar.py [--restaurar]')
undo = bool(sys.argv[1:])
family = base/'runtimes/variants/nexus'
build = json.loads((family/'current.json').read_text())['buildId']
runner = prefix/'xodus-proton-game'
if (build != 'd15a21a9192ef866c6b3aa6018a35f7d3c72ee4083eb1a8e06a4920d40e74b06'
        or str(family/'releases'/build) not in runner.read_text()
        or sha(family/'releases'/build/'files/lib/wine/x86_64-windows/xgameruntime.dll') != stock):
    sys.exit('Runtime diferente. Reavalie a correção para esta versão.')
if subprocess.run(['pgrep','-x','007FirstLight.e'],stdout=subprocess.DEVNULL).returncode != 1:
    sys.exit('Feche o 007 antes de continuar.')
if dll.is_symlink() or sha(dll) not in (stock,fixed):
    sys.exit('A DLL do perfil mudou. Reavalie antes de substituir.')
key = r'HKCU\Software\Wine\AppDefaults\007FirstLight.exe\DllOverrides'
def reg(*args):
    return subprocess.run([str(runner),'reg.exe',*args],capture_output=True,timeout=120)
def value():
    r=reg('query',key,'/v','xgameruntime')
    if r.returncode == 1: return None
    if r.returncode == 0 and b'REG_SZ' in r.stdout: return r.stdout.split(b'REG_SZ')[-1].strip()
    raise RuntimeError('Falha ao consultar o registro do Wine.')
def setvalue(v):
    if value()==v: return
    args=['delete',key,'/v','xgameruntime','/f'] if v is None else ['add',key,'/v','xgameruntime','/t','REG_SZ','/d',v.decode(),'/f']
    if reg(*args).returncode or value()!=v: raise RuntimeError('Falha ao atualizar o registro do Wine.')
def install(src):
    with tempfile.NamedTemporaryFile(dir=dll.parent,delete=False) as f: temp=Path(f.name)
    try:
        shutil.copy2(src,temp)
        os.replace(temp,dll)
    finally:
        temp.unlink(missing_ok=True)
original=folder/'xgameruntime-original.dll'
patched=folder/'xgameruntime.dll'
if sha(original)!=stock or sha(patched)!=fixed: sys.exit('Backup inválido.')
previous=value()
if previous not in (None,b'native'): sys.exit('Já existe uma seleção personalizada de DLL.')
oldfile=original if sha(dll)==stock else patched
try:
    install(original if undo else patched)
    setvalue(None if undo else b'native')
    if sha(dll)!=(stock if undo else fixed): raise RuntimeError('A verificação da DLL falhou.')
except Exception:
    install(oldfile)
    setvalue(previous)
    raise
print('Original restaurada.' if undo else 'Correção persistente aplicada e verificada.')
