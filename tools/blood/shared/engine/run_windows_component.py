#!/usr/bin/env python3
"""R5 proposed second-stage Windows component known-answer; never publish.
Only trusted exact source, archive, compiler and synthetic fixture inputs.
Actual Windows execution remains pending.
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys
from pathlib import Path
import windows_component_gate as gate
from windows_component_hooks import load_verified_probe, require_x64_pe, require_windows_host, FOUNDATION_PE_SHA
from pack_source import PROFILES, source_bytes
HERE=Path(__file__).resolve().parent
X64,ARM64=gate.X64,gate.ARM64
HOSTS={'windows-2025':X64,'windows-11-arm':ARM64}
PROFILES_FIXTURE={'xeno-r1-023':'tagged-023-baseline','genome-oracle-024':'new-024-candidate'}
PINS_SHA='c22c80da6403973b8aa6efa365e68879ca2a69f0e58dbf3ef0f6f1bdbbe2e18a'
STAGE_SHA='c75ba1f6cd11c2289af0c4dcf1ba6ad1ebe89a56c54ee340159e3ee6c7c69533'
GENERIC_ORACLE='f79a30c211c71bdc07923e1d9babe6317f1b8ccd5d7057eba7458ab783b805e0'
STOCK='ead4b1bdb1d367bf2908cf0499cc8bb891f864d47e3f192941acc3baefe675ad'
FIXTURE_SOURCE_PINS={"main.blood":"31df6f196d6970a090e615985ad39e8c14d481df32aef06b387fc89d091929c6", "package.blood":"13046fdb93d1eeb4d29a362445b2c40aae987d219a5d427c0caad7f15fddf4e2"}
HEADER='e40c25b780efb1f359c25a736cb785ecc5464b79f488bf825623120302a3de0d'
SOURCE_PINS={'source_profiles.json':'0bd97c0b6c9a8c257ff907039a2ea5fa23527b3ce0b8638ac89678a5cd9f73b7',
 'windows_component_gate.py':'30ac7cd875f71f25acf3abab19710df4920975d9c47a381c7bf12fc9d8dbc3d9',
 'windows_component_hooks.py':'f77fd8a60ffec95d46b12069e6adf142b1f194fdff3ffc9bf5b91ee842475bad'}
NAMES=('clang-version','lld-version','blood-version','check','frozen-check','test-vm-dev','test-native-dev','test-native-release',
       'build-dev','execute-dev','build-release-opt0','execute-release-opt0','build-release','execute-release')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def file_sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def pinned(p,h):
    need(p.is_file() and not p.is_symlink() and file_sha(p)==h,'sealed source/image pin differs')
def normalize(b):
    need(b'\r' not in b.replace(b'\r\n',b''),'unexpected carriage return')
    return b.replace(b'\r\n',b'\n')
def require_architecture_integers(row):
    arch=row['architecture'];image=row['image']
    need(type(image['machine']) is int and all(type(arch[k]) is int for k in
         ('artifact_machine','host_machine','reported_process_machine')),'generic architecture must use exact integer fields')
def check_fixture(r,profile,host_label,lock):
    host=HOSTS[host_label]
    if profile=='songbridge-028':version='0.0.28'; fixture_profile='songbridge-028'
    else:version=PROFILES[profile]['compiler_pin']['version']; fixture_profile=PROFILES_FIXTURE[profile]
    q='experimental-windows-x64-fixture-'+('on-x64-host' if host==X64 else 'on-arm64-compatibility')
    need(r['profile']==fixture_profile and r['requested_runner']==host_label and r['pinned_version']==version
         and r['qualification']==q and r['native_arm64_qualified'] is False and r['oracle_sha256']==GENERIC_ORACLE,'generic fixture not qualified')
    need(r['source_sha256']==FIXTURE_SOURCE_PINS,'generic fixture source pins differ')
    rows=r['cases'];need(tuple(x['name'] for x in rows)==NAMES,'generic fixture stage census differs')
    expected_version=r'blood '+re.escape(version)+r'(?: \((?:#[0-9a-f]+, )?store vintage #[0-9a-f]+\))?'
    need(re.fullmatch(expected_version,rows[2]['reported_version']) is not None,'generic reported version differs')
    for i,x in enumerate(rows):
        require_architecture_integers(x)
        need(x['pass'] is True and type(x['rc']) is int and x['rc']==0 and x['actual_image_matches'] is True and x['process_executed'] is True
             and x['architecture']['host_machine']==host and x['architecture']['execution_verified'] is False
             and x['architecture']['native_arm64_qualified'] is False,'generic fixture has unsuccessful observed stage')
        if i>=2:
            want=x['image']['sha256'] if x['name'].startswith('execute-') else lock['exe']['bin/blood.exe']['sha256']
            gate.check_observed(x,want,host)
        if x['name'].startswith('execute-'):need(x['exact_oracle_match'] is True and x['normalized_stdout_sha256']==GENERIC_ORACLE,'generic oracle mismatch')
    s=r['stage']
    need(s['archive_sha256']==lock['archive_sha256'] and type(s['archive_bytes']) is int and s['archive_bytes']==lock['archive_bytes'] and s['notices']==lock['notices'],'generic archive pin differs')
    for n,p in lock['exe'].items():
        im=s['executables'][n];require_x64_pe(im,False)
        need(all(im[k]==p[k] for k in ('bytes','sha256','machine')),'generic staged executable differs')
def verify_fixture_files(r,proof,kit,probe,cc,lld,host):
    """Bind independently inspected on-disk files/logs to the prior receipt.
    Do not execute a generic binary supplied by an external caller.
    """
    for n,h in FIXTURE_SOURCE_PINS.items():
        pinned(kit/'source'/n,h);pinned(proof/'p'/n,h)
    tools={'clang-version':Path(cc),'lld-version':Path(lld)}
    for x in r['cases']:
        require_architecture_integers(x)
        n=x['name'];so=(proof/(n+'.stdout')).read_bytes();se=(proof/(n+'.stderr')).read_bytes()
        need(sha(so)==x['stdout_sha256'] and sha(se)==x['stderr_sha256'] and sha(normalize(so))==x['normalized_stdout_sha256'],'generic raw output receipt mismatch')
        if n=='blood-version':
            need(normalize(so).decode('ascii').strip()==x['reported_version'] and not normalize(se),'generic actual version log conflicts')
        elif n=='clang-version':
            need(re.search(rb'(?i)clang version (?:1[6-9]|[2-9][0-9])\.',normalize(so)+normalize(se)) is not None,'generic actual Clang version differs')
        elif n=='lld-version':
            need(re.search(rb'(?i)LLD (?:1[6-9]|[2-9][0-9])\.',normalize(so)+normalize(se)) is not None,'generic actual LLD version differs')
        elif n in ('check','frozen-check') or n.startswith(('test-','build-')):
            kind='test' if n.startswith('test-') else 'build' if n.startswith('build-') else 'check'
            need(compiler_output(so,se,kind,5),'generic actual compiler log did not establish exact successful stage')
        if n.startswith('execute-'):
            image_path=proof/('pair-'+n.removeprefix('execute-')+'.exe')
            need(not normalize(se) and sha(normalize(so))==GENERIC_ORACLE,'generic disk known-answer output mismatch')
        else:image_path=tools.get(n,proof/'r/bin/blood.exe')
        pinned(image_path,x['image']['sha256'])
        actual=probe.inspect(image_path);need(actual==x['image'],'generic actual PE receipt mismatch')
        arch=x['architecture'];expected=probe.classify(host,arch['reported_process_machine'],actual,expected_machine=actual['machine'])
        need(arch==expected,'generic actual architecture receipt inconsistent')
    return True
def snapshot(profile,checkout):
    return {n:source_bytes(checkout,n,v) for n,v in PROFILES[profile]['source_sha256'].items()}
def pkgfiles(profile,files):
    pref='blood/'+('byte_budget_core' if profile.startswith('genome') else 'rosetta_core')+'/'
    return {n[len(pref):]:raw for n,raw in files.items() if n.startswith(pref)}
def create_package(dir,members):
    dir.mkdir()
    for n,b in members.items():
        need(Path(n).name==n,'unsafe member');(dir/n).write_bytes(b)
def verify_package(dir,members):
    need(all((dir/n).read_bytes()==b for n,b in members.items()),'component source changed during build')
def compiler_output(out,err,kind,count):
    lines=normalize(out).splitlines()+normalize(err).splitlines()
    if kind=='test':
        n=str(count).encode();pattern=rb'ok listed=0 picked='+n+rb' executed='+n+rb' passed='+n+rb' failed=0 skipped=0 refused=0'
    elif kind=='check':pattern=rb'ok: check'
    elif kind=='build':pattern=rb'ok: built [^\r\n]+'
    else:raise ValueError('unknown compiler stage')
    return len(lines)==1 and re.fullmatch(pattern,lines[0]) is not None
def build_env(rt,pkg,cc):
    allowed={x.upper() for x in ('PATH','PATHEXT','SystemRoot','WINDIR','SystemDrive','ComSpec','ProgramFiles','ProgramFiles(x86)','ProgramW6432',
        'INCLUDE','LIB','LIBPATH','VSINSTALLDIR','VCINSTALLDIR','VCToolsInstallDir','WindowsSdkDir','WindowsSDKVersion','UniversalCRTSdkDir','UCRTVersion','VSCMD_ARG_TGT_ARCH')}
    env={k:v for k,v in os.environ.items() if k.upper() in allowed}
    pkg.mkdir();h=pkg/'h';c=pkg/'c';t=pkg/'t'
    for d in (h,c,t,h/'local',h/'roaming'):d.mkdir()
    env.update(USERPROFILE=str(h),HOME=str(h),LOCALAPPDATA=str(h/'local'),APPDATA=str(h/'roaming'),TEMP=str(t),TMP=str(t),
        BLOOD_CACHE_DIR=str(c),BLOOD_STD_STORE=str(rt/'share/blood/std-store'),BLOOD_CC=str(cc),BLOOD_NO_VERDICT_CACHE='1',BLOOD_CPU='x86-64')
    return env
def run(a,report,save):
    root=a.checkout.resolve(strict=True);out=a.out.resolve();kit=a.foundation_dir.resolve(strict=True);generic=a.generic_proof.resolve(strict=True)
    host=HOSTS[a.host];profile=a.profile;version=PROFILES[profile]['compiler_pin']['version']
    for n,h in SOURCE_PINS.items():pinned(HERE/n,h)
    pinned(kit/'pins-windows.json',PINS_SHA);lock=json.loads((kit/'pins-windows.json').read_bytes())['versions'][version]
    probe=load_verified_probe(kit/'pe_probe.py',FOUNDATION_PE_SHA);sys.modules['pe_probe']=probe
    observe=gate.verified_module(kit/'win_observe.py',gate.FOUNDATION_OBSERVER_SHA,'verified_observer').run_observed
    stage=gate.verified_module(kit/'stage_archive.py',STAGE_SHA,'verified_stage')
    current=probe.query_process();caller=probe.inspect(current['image_path']);require_x64_pe(caller,False)
    need(current['host_machine']==host,'actual host conflicts with requested route')
    report['controller']={'sha256':caller['sha256'],'architecture':probe.classify(host,current['reported_process_machine'],caller)}
    initial=(generic/'receipt.json').read_bytes();fixture=json.loads(initial);check_fixture(fixture,profile,a.host,lock)
    report['generic_receipt_sha256']=sha(initial)
    bsha=lock['exe']['bin/blood.exe']['sha256'];pinned(generic/'r/bin/blood.exe',bsha)
    rt=out/'runtime';report['restaged_exact_archive']=stage.stage(a.archive,rt,version)
    b=rt/'bin/blood.exe';pinned(b,bsha)
    need(os.environ.get('VSCMD_ARG_TGT_ARCH')=='x64','x64 SDK required')
    cc=os.environ.get('BLOOD_CC') or shutil.which('clang.exe');lld=shutil.which('lld-link.exe')
    need(cc and lld,'reviewed Clang/LLD unavailable')
    need(file_sha(cc)==fixture['cases'][0]['image']['sha256'] and file_sha(lld)==fixture['cases'][1]['image']['sha256'],'Clang/LLD differ from observed compiler fixture')
    need(verify_fixture_files(fixture,generic,kit,probe,cc,lld,host),'generic file binding failed')
    # Independent new pinned-release canary, rebuilt only from trusted source.
    # Do not run binaries presented in the prior receipt from caller-supplied disk.
    w=out/'witness';wf={n:(kit/'source'/n).read_bytes() for n in FIXTURE_SOURCE_PINS};create_package(w,wf)
    we=build_env(rt,out/'witness-profile',Path(cc).resolve());wb=w/'pair.exe'
    for name,args,kind in (('check',['check'],'check'),('frozen-check',['--frozen','check'],'check'),
         ('release-build',['--frozen','build','pair_gate.main','--target','x86_64-pc-windows-msvc','--release','-o',str(wb)],'build')):
        obs,so,se=observe(b,args,w,we,host,X64,timeout=180)
        need(gate.check_observed(obs,bsha,host)==0 and compiler_output(so,se,kind,5),'fresh generic witness compilation failed')
    verify_package(w,wf);wi=probe.inspect(wb);require_x64_pe(wi,False)
    obs,so,se=observe(wb,[],w,we,host,X64,timeout=180)
    need(gate.check_observed(obs,wi['sha256'],host)==0 and sha(normalize(so))==GENERIC_ORACLE and not normalize(se),'fresh actual generic witness failed')
    report['fresh_witness']={'source_sha256':FIXTURE_SOURCE_PINS,'image_sha256':wi['sha256'],'architecture':obs['architecture'],
       'actual_image_matches':True,'process_executed':True,'rc':0,'normalized_stdout_sha256':sha(normalize(so))}
    sources=snapshot(profile,root);report['source_sha256']={n:sha(raw) for n,raw in sources.items()}
    (out/'LICENSE').write_bytes(sources['LICENSE']);members=pkgfiles(profile,sources);report['compiler_cases']=[];save()
    def compile(label,files,is_dll,count):
        d=out/label;create_package(d,files);env=build_env(rt,out/(label+'-profile'),Path(cc).resolve())
        def invoke(name,args,kind):
            report['current_stage']=label+'/'+name;save()
            obs,stdout,stderr=observe(b,args,d,env,host,X64,timeout=180)
            rc=gate.check_observed(obs,bsha,host)
            ok=rc==0 and compiler_output(stdout,stderr,kind,count)
            row={'name':label+'/'+name,'rc':rc,'architecture':obs['architecture'],'actual_image_matches':True,'process_executed':True,
                 'compiler_sha256':bsha,'stdout_sha256':sha(stdout),'stderr_sha256':sha(stderr),'pass':ok}
            report['compiler_cases'].append(row)
            (out/(label+'-'+name+'.stdout')).write_bytes(stdout);(out/(label+'-'+name+'.stderr')).write_bytes(stderr)
            save();need(ok,'actual component compiler output failed')
        invoke('check',['check'],'check');invoke('frozen-check',['--frozen','check'],'check')
        for engine,mode in (('vm','--dev'),('native','--dev'),('native','--release')):
            invoke(engine+mode,['--frozen','test','--engine',engine,mode],'test')
        target=d/('byte_budget.dll' if is_dll else 'rosetta_core.exe')
        cmd=['--frozen','build']+(['byte_budget.decision'] if is_dll else [])+['--target','x86_64-pc-windows-msvc','--release']
        if is_dll:cmd+=['--emit','cdylib','--emit-header',str(d/'byte_budget.h')]
        invoke('release-build',cmd+['-o',str(target)],'build');verify_package(d,files)
        im=probe.inspect(target);require_x64_pe(im,is_dll);report.setdefault('built_images',{})[label]=im;save()
        return d,target,im['sha256'],env
    if profile.startswith('xeno'):
        git=shutil.which('git.exe');need(git,'exact pinned stock blob unavailable')
        git_env={k:v for k,v in os.environ.items() if k.upper() in {'SYSTEMROOT','WINDIR','COMSPEC','PATH','TEMP','TMP'}}
        git_env.update(GIT_TERMINAL_PROMPT='0',GIT_NO_LAZY_FETCH='1',GIT_NO_REPLACE_OBJECTS='1',
            GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_CONFIG_COUNT='1',
            GIT_CONFIG_KEY_0='protocol.allow',GIT_CONFIG_VALUE_0='never')
        old=subprocess.run([git,'--no-replace-objects','-C',str(root),'cat-file','blob','9a2b11df53264dd2c835dcf66f9fc7623134c1e7:blood/rosetta_core/main.blood'],
            env=git_env,capture_output=True,check=False,timeout=20)
        need(old.returncode==0 and sha(old.stdout)==STOCK,'exact tagged stock main blob unavailable')
        stock={**members,'main.blood':old.stdout}
        f,c,cs,env=compile('candidate',members,False,10);_,o,oh,_=compile('original',stock,False,8)
        report['component']=gate.xeno_gate(observe,c,cs,o,oh,f,env,host);pinned(c,cs);pinned(o,oh)
    else:
        f,lib,h,env=compile('candidate',members,True,3)
        need(sha(normalize((f/'byte_budget.h').read_bytes()))==HEADER,'sealed native ABI header differs')
        report['normalized_header_sha256']=HEADER
        argv=[str(HERE/'windows_component_gate.py'),'--foundation-dir',str(kit),'--pe-sha',FOUNDATION_PE_SHA,'--host','x64' if host==X64 else 'arm64',
            'genome','--dll',str(lib),'--dll-sha',h,'--parity-script',str(f/'native_parity.py'),'--expected-parity',str(HERE/'evidence/genome-024-parity.json'),
            '--expected-parity-sha',gate.GENOME_PARITY_RECEIPT_SHA]
        obs,stdout,stderr=observe(Path(current['image_path']),argv,f,env,host,X64,timeout=180)
        need(gate.check_observed(obs,caller['sha256'],host)==0 and not stderr,'actual parity subprocess failed')
        result=json.loads(stdout);arch=result['architecture']
        need(result['actual_numeric_calls']==130901 and result['abi_calls_verified'] is True and arch['caller_sha256']==caller['sha256'] and arch['artifact_sha256']==h,'ABI receipt binding failed')
        report['component']=result;report['actual_parity_process']={'architecture':obs['architecture'],'image_sha256':obs['image']['sha256'],
            'actual_image_matches':True,'process_executed':True,'rc':0,'stdout_sha256':sha(stdout)};pinned(lib,h)
    pinned(b,bsha);need(snapshot(profile,root)==sources,'checkout source changed')
    need(len(report['compiler_cases'])==(12 if profile.startswith('xeno') else 6) and all(x['pass'] is True for x in report['compiler_cases']),'wrong actual stage census')
    report.pop('current_stage',None);report['qualification']='experimental-component-known-answer-'+gate.route_for(host)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--profile',choices=PROFILES_FIXTURE,required=True);p.add_argument('--host',choices=HOSTS,required=True)
    for n in ('checkout','foundation-dir','generic-proof','archive','out'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();require_windows_host();root=a.checkout.resolve(strict=True);out=a.out.resolve()
    need(not out.exists() and not out.is_relative_to(root) and not out.is_relative_to(a.generic_proof.resolve(strict=True)),'fresh private output outside source and first proof required')
    out.mkdir(parents=True);report={'profile':a.profile,'requested_host':a.host,'scope':'experimental component only; not full app, native ARM64 or release','qualification':'HOLD','native_arm64_qualified':False}
    def save():(out/'receipt.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    save()
    try:run(a,report,save)
    except Exception as e:
        report['error_type']=type(e).__name__;save();print('HOLD: component proof failed ('+type(e).__name__+')',file=sys.stderr);return 2
    save();print(report['qualification']);return 0
if __name__=='__main__':raise SystemExit(main())
