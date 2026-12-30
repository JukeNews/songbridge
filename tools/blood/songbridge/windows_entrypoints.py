"""Windows user-entry smoke; private, bounded fixtures only. No installer, no account."""
import hashlib,json,os,shutil,subprocess,sys
from pathlib import Path

# Byte-preserving, no-overwrite command also printed in the source-only instructions.
SAVE = "import pathlib,subprocess; data=subprocess.run([r'.\\songbridge_core-windows-x64.exe','tracks.json'],stdout=subprocess.PIPE,check=True).stdout; pathlib.Path('tracks.csv').open('xb').write(data)"
def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(data):return hashlib.sha256(data).hexdigest()
def run(exe, wanted, initial, env):
    need(os.name=='nt','native Windows is required')
    work=Path(initial)/'Taller con espacio, Ñ y 車'
    work.mkdir()
    local=work/'songbridge_core-windows-x64.exe'
    shutil.copyfile(exe,local)
    need(sha(local.read_bytes())==wanted,'wrong packaged user executable copy')
    e=dict(env);e.update(SONGBRIDGE_TEST_PY=sys.executable,SONGBRIDGE_TEST_SAVE=SAVE)
    src=json.dumps([{'title':'Árbol 車','artist':'Artist'}],ensure_ascii=False).encode()
    named=work/'Álbum de prueba 車.json';named.write_bytes(src)
    inp=work/'tracks.json';out=work/'tracks.csv'
    want='Title,Artist,Album,Duration,Spotify URL\nÁrbol 車,Artist,,0:00,'.encode()
    def argv(cmd):return subprocess.run(cmd,cwd=work,env=e,stdin=subprocess.DEVNULL,capture_output=True,timeout=45)
    raw=argv([str(local),str(named)])
    need(raw.returncode==0 and raw.stdout==want,'Unicode file argument or exact direct CSV failed')
    answer={}
    for name in ('powershell.exe','pwsh.exe'):
        shell=shutil.which(name,path=e.get('PATH',e.get('Path')))
        need(shell,'PowerShell engine not found')
        def ps(c):return argv([shell,'-NoLogo','-NoProfile','-NonInteractive','-Command',c])
        version=ps('[Console]::Write($PSVersionTable.PSVersion.ToString())')
        need(version.returncode==0 and len(version.stdout)<120,'PowerShell version check failed')
        version=version.stdout.decode('ascii').strip()
        # Native old/new redirection semantics are a measurement, NOT a portability assumption.
        redirect=ps("& '.\\songbridge_core-windows-x64.exe' '.\\Álbum de prueba 車.json' > '.\\redirect.csv'; exit $LASTEXITCODE")
        translated=work/'redirect.csv'
        need(redirect.returncode==0 and translated.is_file(),'native shell cannot address Unicode input')
        red=translated.read_bytes();translated.unlink()
        inp.write_bytes(src)
        safe='& $env:SONGBRIDGE_TEST_PY -c $env:SONGBRIDGE_TEST_SAVE; exit $LASTEXITCODE'
        need(ps(safe).returncode==0 and out.read_bytes()==want,'safe export bytes differ')
        sentinel=b'untouched sentinel';out.write_bytes(sentinel)
        need(ps(safe).returncode!=0 and out.read_bytes()==sentinel,'existing output was not protected')
        out.unlink();inp.write_bytes(b'not valid JSON')
        need(ps(safe).returncode!=0 and not out.exists(),'invalid input created output')
        answer[name]={'version':version,'valid_exact':True,'existing_preserved':True,'invalid_creates_nothing':True,'native_redirect_matches_raw_csv':red==want,'native_redirect_utf16le_bom':red.startswith(b'\xff\xfe')}
    need(sha(local.read_bytes())==wanted,'executable changed')
    return {'unicode_directory_and_input_observed':True,'packaged_exe_sha256':wanted,'shells':answer}
