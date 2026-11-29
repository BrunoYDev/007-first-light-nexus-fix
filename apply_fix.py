"""Safely apply or restore the pinned 007 First Light XGameRuntime workaround.

This utility affects only the selected game's Nexus Wine prefix.
Set NEXUS_GAME_ID for installations where the profile ID differs.
"""
from pathlib import Path
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

folder = Path(__file__).resolve().parent
base = Path.home() / '.local/share/xodus-nexus'

game_id = os.environ.get('NEXUS_GAME_ID', '595acf9e7266090e')
if not re.fullmatch(r'[0-9a-f]{16}', game_id):
    sys.exit('Invalid NEXUS_GAME_ID. Expected the 16-character lowercase hex Nexus profile ID.')

prefix = base / 'compatdata' / game_id
dll = prefix / 'pfx/drive_c/windows/system32/xgameruntime.dll'
stock = '0736131f2c2aeb33866f3f6d1193fc33acd30dd6b3d544dea9830e00e282b3c9'
fixed = '9485e76534614cd6a932e4c0772937f53f961d34bf3d92dc1888dac429c6dbb0'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

if sys.argv[1:] not in ([], ['--restore'], ['--restaurar']):
    sys.exit('Usage: python3 apply_fix.py [--restore] (optional: NEXUS_GAME_ID=<game-profile-id>)')

undo = bool(sys.argv[1:])
family = base / 'runtimes/variants/nexus'
current = family / 'current.json'
runner = prefix / 'xodus-proton-game'
if not current.is_file() or not runner.is_file() or not dll.is_file():
    sys.exit('Required Nexus Standard runtime or game prefix files are missing. Launch the game through Nexus at least once and verify the profile ID.')

build = json.loads(current.read_text())['buildId']
official = family / 'releases' / build / 'files/lib/wine/x86_64-windows/xgameruntime.dll'
if (build != 'd15a21a9192ef866c6b3aa6018a35f7d3c72ee4083eb1a8e06a4920d40e74b06'
        or str(family / 'releases' / build) not in runner.read_text()
        or not official.is_file()
        or sha(official) != stock):
    sys.exit('Unsupported runtime revision. Re-evaluate compatibility before applying this DLL.')

# The Linux process name is truncated to 15 characters.
if subprocess.run(['pgrep', '-x', '007FirstLight.e'], stdout=subprocess.DEVNULL).returncode != 1:
    sys.exit('Close 007 First Light before continuing.')

if dll.is_symlink() or sha(dll) not in (stock, fixed):
    sys.exit('The game-prefix DLL differs from the expected versions. Do not overwrite it.')

key = r'HKCU\Software\Wine\AppDefaults\007FirstLight.exe\DllOverrides'

def reg(*args):
    return subprocess.run([str(runner), 'reg.exe', *args], capture_output=True, timeout=120)

def value():
    result = reg('query', key, '/v', 'xgameruntime')
    if result.returncode == 1:
        return None
    if result.returncode == 0 and b'REG_SZ' in result.stdout:
        return result.stdout.split(b'REG_SZ')[-1].strip()
    raise RuntimeError('Could not read the game-specific Wine DLL override.')

def setvalue(new_value):
    if value() == new_value:
        return
    args = (['delete', key, '/v', 'xgameruntime', '/f'] if new_value is None
            else ['add', key, '/v', 'xgameruntime', '/t', 'REG_SZ', '/d', new_value.decode(), '/f'])
    if reg(*args).returncode or value() != new_value:
        raise RuntimeError('Could not update the game-specific Wine DLL override.')

def install(source):
    with tempfile.NamedTemporaryFile(dir=dll.parent, delete=False) as f:
        temporary = Path(f.name)
    try:
        shutil.copy2(source, temporary)
        os.replace(temporary, dll)
    finally:
        temporary.unlink(missing_ok=True)

original = folder / 'xgameruntime-original.dll'
patched = folder / 'xgameruntime.dll'
if not original.is_file():
    sys.exit('Missing xgameruntime-original.dll. Copy it from the matching official Nexus Standard runtime; see README.md.')
if not patched.is_file() or sha(original) != stock or sha(patched) != fixed:
    sys.exit('The original or patched DLL failed its expected SHA-256 check.')

previous = value()
if previous not in (None, b'native'):
    sys.exit('A different custom xgameruntime DLL override is already configured.')

oldfile = original if sha(dll) == stock else patched
try:
    install(original if undo else patched)
    setvalue(None if undo else b'native')
    if sha(dll) != (stock if undo else fixed):
        raise RuntimeError('Installed DLL hash verification failed.')
except Exception:
    install(oldfile)
    setvalue(previous)
    raise

print('Original XGameRuntime restored.' if undo else
      'Patched XGameRuntime installed and verified for this game prefix.')
