"""Manual, Windows-only experimental x64 Blood release preflight. No publish or install."""
import argparse,hashlib,json,os,re,shutil,sys
from pathlib import Path
from stage_archive import stage,PINS,sha_file
from pe_probe import X64,ARM64,inspect,classify,query_process
from win_observe import run_observed
from oracle import oracle
HERE=Path(__file__).resolve().parent
def h(data):return hashlib.sha256(data).hexdigest()
def natural_newlines(data):
 # The only normalization is conventional Windows CRLF to LF; bare CR is invalid.
 if b'\r' in data.replace(b'\r\n',b''):raise ValueError('invalid line endings')
 return data.replace(b'\r\n',b'\n')

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--profile',required=True,choices=PINS['profiles']);p.add_argument('--archive',type=Path,required=True)
 p.add_argument('--host',required=True,choices=PINS['allowed_hosts']);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();v=PINS['profiles'][a.profile];expected_host=PINS['allowed_hosts'][a.host];out=a.out.resolve()
 if os.name!='nt':p.error('Actual Windows execution requires Windows; static PE results do not substitute.')
 if out.exists():p.error('Output must be a fresh isolated directory.')
 out.mkdir(parents=True)
 report={'profile':a.profile,'requested_runner':a.host,'pinned_version':v,'scope':'Windows x64 compiler fixture only; project-specific ABI/package tests remain separate','native_arm64_qualified':False,'qualification':'HOLD','cases':[]}
 def save():(out/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')
 save()
 try:
  controlling=query_process()
  if controlling['host_machine']!=expected_host:raise ValueError('runner label disagrees with actual Windows host machine')
  python_image=inspect(controlling['image_path'])
  report['caller']={'image':python_image,'observed_host_machine':controlling['host_machine'],'reported_process_machine':controlling['reported_process_machine'],'classification':classify(expected_host,controlling['reported_process_machine'],python_image,expected_machine=python_image['machine'])}
  # Prevent the controller architecture from being misreported as an in-process project ABI.
  report['caller']['role']='out-of-process test controller, not a product DLL caller'
  rt=out/'r';report['stage']=stage(a.archive,rt,v);b=rt/'bin/blood.exe'
  pkg=out/'p';shutil.copytree(HERE/'source',pkg)
  report['source_sha256']={f.name:sha_file(f) for f in pkg.glob('*.blood')}
  home=out/'h';cache=out/'c';tmp=out/'t'
  for f in [home,cache,tmp,home/'local',home/'roaming']:f.mkdir(parents=True,exist_ok=True)
  # Keep the SDK environment from a reviewed Developer Command Prompt, not tokens or account settings.
  allowed={'PATH','PATHEXT','SystemRoot','WINDIR','SystemDrive','ComSpec','ProgramFiles','ProgramFiles(x86)','ProgramW6432','INCLUDE','LIB','LIBPATH','VSINSTALLDIR','VCINSTALLDIR','VCToolsInstallDir','WindowsSdkDir','WindowsSDKVersion','UniversalCRTSdkDir','UCRTVersion','VSCMD_ARG_TGT_ARCH'}
  env={k:x for k,x in os.environ.items() if k.upper() in {y.upper() for y in allowed}}
  cc=os.environ.get('BLOOD_CC') or shutil.which('clang.exe')
  lld=shutil.which('lld-link.exe')
  if not cc or not lld:raise ValueError('Clang/LLD not available; no native test claim')
  def sdk_version(name):
   value=os.environ.get(name,'').rstrip('\\')
   return value if re.fullmatch(r'[0-9]+(?:\.[0-9]+){1,4}',value) else None
  target=os.environ.get('VSCMD_ARG_TGT_ARCH')
  report['discovered_sdk']={'WindowsSDKVersion':sdk_version('WindowsSDKVersion'),'UCRTVersion':sdk_version('UCRTVersion'),'target':target if target in ('x64','arm64','x86') else None,'note':'from Developer Cmd setup, not proof of exact linker invocation or CRT bytes'}
  env.update(USERPROFILE=str(home),HOME=str(home),LOCALAPPDATA=str(home/'local'),APPDATA=str(home/'roaming'),TEMP=str(tmp),TMP=str(tmp),
             BLOOD_CACHE_DIR=str(cache),BLOOD_STD_STORE=str(rt/'share/blood/std-store'),BLOOD_CC=str(Path(cc).resolve()),BLOOD_NO_VERDICT_CACHE='1',BLOOD_CPU='x86-64')
  expect=oracle();report['oracle_sha256']=h(expect);save()
  def run(name,exe,args,match=None,exact=None,machine=X64):
   report['current_stage']=name;save()
   obs,stdout,stderr=run_observed(exe,args,pkg,env,expected_host,expected_machine=machine)
   (out/(name+'.stdout')).write_bytes(stdout);(out/(name+'.stderr')).write_bytes(stderr)
   row={'name':name,**obs,'stdout_sha256':h(stdout),'stderr_sha256':h(stderr),'pass':False}
   try:normalized=natural_newlines(stdout);normalized_err=natural_newlines(stderr)
   except ValueError:normalized=b'';normalized_err=b'invalid line endings'
   okay=obs['rc']==0 and (match is None or re.search(match,normalized+normalized_err)!=None) and (exact is None or (normalized==exact and not normalized_err))
   row['pass']=bool(okay);row['normalized_stdout_sha256']=h(normalized)
   if name=='blood-version' and okay:row['reported_version']=normalized.strip().decode('ascii')
   if exact is not None:row['exact_oracle_match']=normalized==exact and not normalized_err
   report['cases'].append(row);save();return bool(okay)
  cc_img=inspect(cc)
  if not run('clang-version',cc,['--version'],match=rb'(?i)clang version (?:1[6-9]|[2-9][0-9])\.',machine=cc_img['machine']):raise ValueError('Clang 16+ version check failed')
  lld_img=inspect(lld)
  if not run('lld-version',lld,['--version'],match=rb'(?i)LLD (?:1[6-9]|[2-9][0-9])\.',machine=lld_img['machine']):raise ValueError('LLD 16+ version check failed')
  if not run('blood-version',b,['--version'],match=rb'^blood '+re.escape(v.encode())+rb'(?: \((?:#[0-9a-f]+, )?store vintage #[0-9a-f]+\))?\n$'):raise ValueError('pinned Windows version check failed')
  for name,args in [('check',['check']),('frozen-check',['--frozen','check'])]:
   if not run(name,b,args,match=rb'ok: check'):raise ValueError('source admission failed')
  for eng,mode in [('vm','--dev'),('native','--dev'),('native','--release')]:
   run('test-'+eng+'-'+mode[2:],b,['--frozen','test','--engine',eng,mode],match=rb'picked=5 executed=5 passed=5 failed=0 skipped=0 refused=0')
  for name,mode in [('dev',['--dev']),('release-opt0',['--release','--opt','0']),('release',['--release'])]:
   binary=out/('pair-'+name+'.exe')
   if run('build-'+name,b,['--frozen','build','pair_gate.main','--target','x86_64-pc-windows-msvc',*mode,'-o',str(binary)]):
    run('execute-'+name,binary,[],exact=expect)
  if any(sha_file(pkg/n)!=s for n,s in report['source_sha256'].items()):raise ValueError('source changed')
  if len(report['cases'])==14 and all(x['pass'] for x in report['cases']):
   report['qualification']='experimental-windows-x64-fixture-on-x64-host' if expected_host==X64 else 'experimental-windows-x64-fixture-on-arm64-compatibility'
  save()
 except Exception as exc:
  report['error_type']=type(exc).__name__;report['windows_error_code']=getattr(exc,'winerror',None);save()
  print('HOLD: Windows gate error; inspect private local receipt/logs.',type(exc).__name__,file=sys.stderr);return 2
 print(report['qualification'],flush=True)
 return 0 if report['qualification'].startswith('experimental-windows-x64-') else 1
if __name__=='__main__':sys.exit(main())
