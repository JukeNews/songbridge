#!/usr/bin/env python3
"""Produce a minimal, tested Windows x64 CLI candidate from the observed CI image."""
import hashlib,json,os,re,subprocess,sys,zipfile,tempfile
from pathlib import Path
H='ce63ae3f7ee692234b739c759c231fc89fd57190c48204655e338f6a89fbe3ee'
C='e2a1d678905cff4d0b4b49f8431a51142958643cea372db82a0faef96617b911'
ARCH='096ab95093b94792736121437f43f5eed7a240d14030196c126db79dd1f6aa0b'
S={'lib.blood':'c6f4f8285066ae3958848813decea3a2a635be2af938d6f25317434a38122835','main.blood':'2ab42206d15f0854a633f0f64abbc0c5289c1c030f180d446d985950ff67a91b','package.blood':'3dede13a0e47cd8ec668fa34e1c93d7e306365e410c9de1990f5d250a99b5f45'}
N={'LICENSE':'b1fe69afe2f6fe0884efc8936dab69bbdf3a319b3828a965ee1304fbd6a60021','THIRD-PARTY-NOTICES.md':'64e61d840d0c7d7ed629eccf392f2845a9e1ab32f03d3ea94bc3eb0575fc179d','UNICODE-LICENSE.txt':'e7a93b009565cfce55919a381437ac4db883e9da2126fa28b91d12732bc53d96'}
PREFIX='songbridge_core-windows-x64'
TITLE='SongBridge Blood 0.0.28 offline CLI · experimental Windows x64 candidate'
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(o):return (json.dumps(o,sort_keys=True,ensure_ascii=True,indent=2)+'\n').encode()
def pin(path,expected):
    need(path.is_file() and not path.is_symlink(),'missing or linked expected file')
    data=path.read_bytes();need(sha(data)==expected,'pinned byte identity differs');return data
def proof(r):
    need(r.get('qualification')=='experimental-songbridge-windows-x64-file-and-live-pipe-CLI' and not r.get('current_stage') and isinstance(r.get('actual_windows_smoke_verified'),bool) and r['actual_windows_smoke_verified'] and r.get('live_pipe_pre_eof_verified') is True,'not a complete actual Windows proof')
    need(r.get('official_archive_sha256')==ARCH and r.get('staged_compiler_sha256')==C,'compiler pin differs')
    im=r['extracted_image'];need(type(im['machine']) is int and im['machine']==0x8664 and im['dll'] is False and im['sha256']==H and r['private_package']['extracted_exe_sha256']==H,'wrong exact packaged image or architecture')
    need(r['portable22']['portable_case_count']==22 and r['peer34']['peer_case_count']==34 and r['peer34']['directory_case_exact'] is True,'file-backed proof incomplete')
    stages=['check','frozen-check','vm','native-dev','native-release','release-build'];need([a['stage'] for a in r['compiler_cases']]==stages,'unexpected compiler stage order')
    need(all(a['pass'] is True and type(a['rc']) is int and a['rc']==0 and a['compiler_sha256']==C and a['process_executed'] is True and a['actual_image_matches'] is True for a in r['compiler_cases']),'compiler stage incomplete')
    lv=r['live_pipe'];u=r['user_entry'];need(lv['executable_sha256']==H and lv['pre_eof_over_cap_verified'] is True and u['packaged_exe_sha256']==H and u['unicode_directory_and_input_observed'] is True,'actual user-entry/live proof absent')
    need([(a['input_bytes'],a['child_exit'],a['exited_with_writer_open'],a['stdout_sha256'],a['stderr_sha256']) for a in lv['cases']]==[(16777216,0,False,'3ba66a4d0368b6922bb3dddfa6a70ef8b52e6286808f5234e5fc7b5659447702','1a96f50bbd51b90f0ae4619b8854801e6d4a0ed4439698a8c1c98016f1c767f2'),(16777217,1,True,'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855','4ac3313b8995bc5c082c0e0f68084f2d9ffdf5c1e7752b15447ff7e18eef4dfb')],'raw live pipe oracle mismatch')
    need(set(u['shells'])=={'powershell.exe','pwsh.exe'} and all(all(a[x] is True for x in ['existing_preserved','invalid_creates_nothing','valid_exact']) for a in u['shells'].values()),'shell proof incomplete')
    return {'architecture':'Windows x64 native','compiler':'Blood 0.0.28 (#905363dd, store vintage #b6a0044a)','compiler_archive_sha256':ARCH,'compiler_exe_sha256':C,'binary_sha256':H,'source_sha256':S,'compiler_stages':stages,'portable_cli_cases':22,'peer_exact_tuples':34,'directory_case_exact':True,'live_pipe':lv,'user_entry':u,'scope':'Optional offline JSON-to-CSV CLI only; no browser/Spotify authentication, app, installer, ARM64 or security/release claim.'}
def main():
    need(os.name=='nt','actual Windows required')
    p=Path(os.environ['SONGBRIDGE_PROOF_ROOT'])/'songbridge-component'
    root=Path(os.environ['GITHUB_WORKSPACE'])/'upgrade'
    out=Path(os.environ['RUNNER_TEMP'])/'songbridge-release-candidate';out.mkdir()
    ref=os.environ.get('GITHUB_SHA','');run=os.environ.get('GITHUB_RUN_ID','')
    need(re.fullmatch('[0-9a-f]{40}',ref) and re.fullmatch('[0-9]+',run),'unbound CI coordinates')
    need(subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD']).strip().decode()==ref,'checkout HEAD differs')
    for n,h in S.items():pin(root/'blood/songbridge_core'/n,h)
    rd=json.loads((p/'receipt.json').read_bytes())
    r=proof(rd);r.update(commit=ref,run='https://github.com/JukeNews/songbridge/actions/runs/'+run)
    prod=pin(p/'private-package/extracted/songbridge-core.exe',H)
    files={PREFIX+'.exe':prod,'LICENSE':pin(root/'LICENSE','36d211c1b71c7cfd2835a4a5d9963f2d2cb72bafc827461a4a75e05f90f2e46e')}
    for n,h in N.items():files['blood-notices/'+n]=pin(p/'runtime'/n,h)
    files['README.txt']=(TITLE+'''
     
Optional offline CLI, not the SongBridge website, Spotify transfer tool, updater or installer.
Requires native Windows x64. Experimental pre-alpha compiler. No native ARM64 claim.
Extract into a new folder, then open PowerShell there:

  .\\songbridge_core-windows-x64.exe tracks.json

Input is a UTF-8 JSON array, e.g. [{"title":"Example","artist":"Sample"}].
Either pass a path to a regular file or supply stdin. CSV is on stdout; summary/error is on stderr.
Limits: 16 MiB and 50,000 rows, inclusive. Errors return nonzero and produce no partial CSV.
Avoid redirecting to an existing file; Windows PowerShell 5.1 also converts native output encoding.
To preserve exact CSV bytes without overwriting, with Python 3 installed:
  python -c "import pathlib,subprocess; data=subprocess.run([r'.\\songbridge_core-windows-x64.exe','tracks.json'],stdout=subprocess.PIPE,check=True).stdout; pathlib.Path('tracks.csv').open('xb').write(data)"

Check SHA256SUMS.txt. Code is experimental and supplied with the original repository LICENSE.
Upstream runtime/compiler notices are retained separately. No compiler binary is included.
Source: https://github.com/JukeNews/songbridge/tree/'''+ref+'/blood/songbridge_core\nCI: '+r['run']+'\n').encode()
    # Form package only from exact, already-qualified image and exact license notices.
    files['VERIFICATION.json']=dump(r)
    files['SHA256SUMS.txt']=''.join(sha(b)+'  '+n+'\n' for n,b in sorted(files.items())).encode()
    archive=out/'SongBridge-Blood-0.0.28-Windows-x64-RC.zip'
    with zipfile.ZipFile(archive,'x') as z:
        for n,b in sorted(files.items()):
            i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
    # Extract final distributable bytes, independent of the first private staging zip,
    # then directly execute the exact released-name binary with a nonASCII input path.
    with tempfile.TemporaryDirectory(dir=out) as d,zipfile.ZipFile(archive) as z:
        need(z.testzip() is None and len(z.namelist())==len(files) and set(z.namelist())==set(files),'unexpected final archive member')
        work=Path(d)/'candidate - Ñ 車';work.mkdir()
        for n,want in files.items():
            got=z.read(n);need(got==want,'extraction mismatch')
            p2=work/n;p2.parent.mkdir(parents=True,exist_ok=True)
            with p2.open('xb') as f:f.write(got)
        exe=work/(PREFIX+'.exe');pin(exe,H)
        fixture=work/'fixture - Á.json';fixture.write_bytes(b'[]')
        allow={'SYSTEMROOT','WINDIR','SYSTEMDRIVE','PATH','PATHEXT','COMSPEC','PROGRAMFILES','PROGRAMFILES(X86)','PROGRAMW6432'}
        env={k:v for k,v in os.environ.items() if k.upper() in allow};env.update(TEMP=str(work),TMP=str(work),HOME=str(work),USERPROFILE=str(work))
        proc=subprocess.run([str(exe),str(fixture)],cwd=work,env=env,capture_output=True,timeout=45)
        need(proc.returncode==0 and sha(proc.stdout)=='3ba66a4d0368b6922bb3dddfa6a70ef8b52e6286808f5234e5fc7b5659447702' and sha(proc.stderr)=='1a96f50bbd51b90f0ae4619b8854801e6d4a0ed4439698a8c1c98016f1c767f2','final ZIP executable smoke failed')
        pin(exe,H)
    receipt={'archive':archive.name,'sha256':sha(archive.read_bytes()),'bytes':archive.stat().st_size,'binary_sha256':H,'commit':ref,'ci_run':run,'final_extracted_execution_verified':True,'member_sha256':{n:sha(b) for n,b in files.items()}}
    (out/'PACKAGED-RECEIPT.json').write_bytes(dump(receipt))
    print('SONGBRIDGE_RELEASE_CANDIDATE '+json.dumps(receipt,sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
