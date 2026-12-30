#!/usr/bin/env python3
"""Review-only SongBridge .28 Windows x64 component smoke.
No browser/runtime switch, external accounts, or publication. Exercises both previously verified file-backed behavior and a genuine live
writer against the same freshly packaged Windows executable.
"""
from __future__ import annotations
import argparse,hashlib,json,os,re,shutil,sys,types,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
SONG_HOOK_SHA='6d8bec8de9938c0345c0ceabf7ed243833c84b546128c6aec477c9fddf775bf5'
song_path=HERE/'song_windows_gate.py'
if not song_path.is_file() or song_path.is_symlink():raise ValueError('missing or linked SongBridge hook')
_song_raw=song_path.read_bytes()
if hashlib.sha256(_song_raw).hexdigest()!=SONG_HOOK_SHA:raise ValueError('project hook pin differs')
song=types.ModuleType('sealed_song_windows_gate');song.__file__=str(song_path);exec(compile(_song_raw,str(song_path),'exec'),song.__dict__)
X64=song.X64
ENGINE_PINS={
 'run_windows_component.py':'2179d97031365f11237e749baf5d08ec9bc92e9f1b54ab6c10e5be7b62f51d85',
 'windows_component_gate.py':'30ac7cd875f71f25acf3abab19710df4920975d9c47a381c7bf12fc9d8dbc3d9',
 'windows_component_hooks.py':'f77fd8a60ffec95d46b12069e6adf142b1f194fdff3ffc9bf5b91ee842475bad',
 'pack_source.py':'e6f3c17dfd8d899b8ae87784994bb8a56481e91931d238a3a263628f1548854a',
 'source_profiles.json':'0bd97c0b6c9a8c257ff907039a2ea5fa23527b3ce0b8638ac89678a5cd9f73b7'}
FOUNDATION_PINS={
 'pe_probe.py':'d7be789fff9b3d47cc5b3a2ec03e93c7d070e69f0137e1fa888ee918247dd953',
 'stage_archive.py':'c75ba1f6cd11c2289af0c4dcf1ba6ad1ebe89a56c54ee340159e3ee6c7c69533',
 'win_observe.py':'6fae5cfa6be645d4a861e4e8e0f5facfab04aa3e162d0222633b0d3d3ce28bbc',
 'pins-windows.json':'c22c80da6403973b8aa6efa365e68879ca2a69f0e58dbf3ef0f6f1bdbbe2e18a',
 'windows_gate.py':'b37590d0563714ea515fad3a7afd0d536c5955e5c53495d6a89dc787becbec76',
 'oracle.py':'83ac24ca5707c01b046f84c32e767373f2335b7502d0935263a324185456e89e',
 'source/main.blood':'31df6f196d6970a090e615985ad39e8c14d481df32aef06b387fc89d091929c6',
 'source/package.blood':'13046fdb93d1eeb4d29a362445b2c40aae987d219a5d427c0caad7f15fddf4e2',
 'example/run-hosted.ps1':'b23f4221d0e6ace6aec7a05fb110216f4cdb9ab8b44845afdd5ee61c8612607c'}
SONG_OBSERVER_SHA='834c4fd10f7c8b217b785358c14bb3133f358e45d3a685187d6792e364a8b738'
need=song.need;sha=song.sha;digest=song.digest
def pinned(root,pins):
 return {n:song.read_pinned(root,n,h) for n,h in pins.items()}
def verified_module(name,raw,path):
 mod=types.ModuleType(name);mod.__file__=str(path);exec(compile(raw,str(path),'exec'),mod.__dict__);return mod
def load_engine(root):
 raw=pinned(root,ENGINE_PINS)
 # Verify import transitives and avoid ambient module reuse.
 names=('windows_component_hooks','windows_component_gate','pack_source','run_windows_component')
 need(not any(n in sys.modules for n in names),'ambient engine module already loaded')
 # Compile precisely the already-verified source bytes. No ambient .pyc or
 # import-path substitution can replace common helpers.
 for n in names:
  p=root/(n+'.py');m=verified_module(n,raw[n+'.py'],p);sys.modules[n]=m
 return sys.modules['run_windows_component']
def package_extract(source_exe,license_bytes,source_hashes,dest):
 """Exact private package created in this run and separately extracted.
 No external package/executable admitted. Never distribute this ZIP or binary.
 """
 need(not dest.exists(),'package work already exists');dest.mkdir()
 need(source_exe.is_file() and not source_exe.is_symlink() and source_exe.stat().st_size<=64*1024*1024,'invalid compiler-built executable')
 exe=source_exe.read_bytes();h=sha(exe)
 members={'songbridge-core.exe':exe,'LICENSE':license_bytes,'SOURCE-MANIFEST.json':(json.dumps({'source_sha256':source_hashes,'exe_sha256':h,'scope':'private experimental Windows smoke only'},sort_keys=True,indent=2)+'\n').encode()}
 archive=dest/'private-candidate.zip'
 with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(members.items()):
   info=zipfile.ZipInfo(n,(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,b)
 out=dest/'extracted';out.mkdir()
 with zipfile.ZipFile(archive) as z:
  need(z.testzip() is None and len(z.infolist())==len(members) and set(z.namelist())==set(members),'private package member/CRC mismatch')
  for n,b in members.items():
   data=z.read(n);need(data==b,'private package byte mismatch')
   with (out/n).open('xb') as f:f.write(data)
 need(digest(out/'songbridge-core.exe')==h,'extracted executable hash differs')
 return {'package_sha256':digest(archive),'extracted_exe_sha256':h,'member_sha256':{n:sha(b) for n,b in members.items()},'binary_redistributed':False},out/'songbridge-core.exe'
def run(a,report,save):
 root=a.checkout.resolve(strict=True);kit=a.foundation_dir.resolve(strict=True);engine=a.engine_dir.resolve(strict=True);proof=a.generic_proof.resolve(strict=True);out=a.out.resolve()
 need(digest(HERE/'song_windows_gate.py')==SONG_HOOK_SHA,'project hook pin differs')
 r3=song.read_pinned(HERE,'r3-source-lock.json',song.R3_LOCK_SHA)
 peer=song.read_pinned(HERE,'peer34-lock.json',song.PEER_LOCK_SHA)
 song.load_peer_lock(peer)
 sources=song.source_snapshot(root,r3);report['source_sha256']={n:sha(b) for n,b in sources.items()}
 k=pinned(kit,FOUNDATION_PINS);common=load_engine(engine)
 gate=common.gate
 lock=json.loads(k['pins-windows.json'])['versions']['0.0.28'];compiler_hash=lock['exe']['bin/blood.exe']['sha256']
 probe=common.load_verified_probe(kit/'pe_probe.py',FOUNDATION_PINS['pe_probe.py']);sys.modules['pe_probe']=probe
 observer=verified_module('sealed_foundation_observer',k['win_observe.py'],kit/'win_observe.py').run_observed
 product_observer=verified_module('sealed_song_bounded_stdin',song.read_pinned(HERE,'win_observe-song-stdin-proposed.py',SONG_OBSERVER_SHA),HERE/'win_observe-song-stdin-proposed.py').run_observed
 stage=verified_module('sealed_stage',k['stage_archive.py'],kit/'stage_archive.py')
 host=probe.query_process();caller=probe.inspect(host['image_path']);common.require_x64_pe(caller,False)
 need(type(host['host_machine']) is int and host['host_machine']==X64 and type(host['reported_process_machine']) is int and host['reported_process_machine']==0,'native x64 Windows actual host/caller required')
 need(os.environ.get('VSCMD_ARG_TGT_ARCH')=='x64','x64 SDK required')
 cc=os.environ.get('BLOOD_CC') or shutil.which('clang.exe');lld=shutil.which('lld-link.exe')
 need(cc and lld,'reviewed Clang/lld-link unavailable')
 # Use a separate, explicitly versioned generic .28 canary for compiler qualification;
 # no Genome-specific component test, count or source is executed.
 generic=json.loads((proof/'receipt.json').read_bytes())
 common.check_fixture(generic,'songbridge-028','windows-2025',lock)
 need(common.verify_fixture_files(generic,proof,kit,probe,cc,lld,X64),'actual generic proof file binding failed')
 print('SONGBRIDGE_WINDOWS_COMPILER '+generic['cases'][2]['reported_version'],flush=True)
 report['generic_fixture_receipt_sha256']=digest(proof/'receipt.json')
 report['current_stage']='fresh-staged-compiler'
 rt=out/'runtime';stage_result=stage.stage(a.archive.resolve(strict=True),rt,'0.0.28')
 need(type(stage_result['proof_files_restored']) is int and stage_result['proof_files_restored']==22,'wrong restored proof timestamp count')
 b=rt/'bin/blood.exe';common.pinned(b,compiler_hash)
 report['staged_compiler_sha256']=compiler_hash;report['official_archive_sha256']=stage_result['archive_sha256'];save()
 w=out/'witness';wf={n:k['source/'+n] for n in ('main.blood','package.blood')};common.create_package(w,wf)
 we=common.build_env(rt,out/'witness-env',Path(cc).resolve());we['BLOOD_OFFLINE']='1';wb=w/'pair.exe'
 witness_rows=[]
 for label,args,kind in (
  ('check',['check'],'check'),('frozen-check',['--frozen','check'],'check'),
  ('release-build',['--frozen','build','pair_gate.main','--target','x86_64-pc-windows-msvc','--release','-o',str(wb)],'build')):
  obs,so,se=observer(b,args,w,we,X64,X64,timeout=180);rc=gate.check_observed(obs,compiler_hash,X64)
  need(rc==0 and common.compiler_output(so,se,kind,5),'fresh generic witness compilation failed')
  witness_rows.append({'stage':label,'rc':rc,'stdout_sha256':sha(so),'stderr_sha256':sha(se)})
 common.verify_package(w,wf);wi=probe.inspect(wb);common.require_x64_pe(wi,False)
 ob,so,se=observer(wb,[],w,we,X64,X64,timeout=180);rc=gate.check_observed(ob,wi['sha256'],X64)
 need(rc==0 and sha(common.normalize(so))==common.GENERIC_ORACLE and not common.normalize(se),'fresh actual generic release witness failed')
 report['fresh_witness']={'source_sha256':common.FIXTURE_SOURCE_PINS,'image_sha256':wi['sha256'],'architecture':ob['architecture'],'actual_image_matches':True,'process_executed':True,'normalized_stdout_sha256':sha(common.normalize(so)),'rc':rc,'compiler_cases':witness_rows};save()
 core=out/'candidate';members={n:sources['blood/songbridge_core/'+n] for n in song.SOURCE_PINS};common.create_package(core,members)
 env=common.build_env(rt,out/'candidate-env',Path(cc).resolve());env['BLOOD_OFFLINE']='1';exe=core/'songbridge-core.exe'
 plan=[('check',['check'],'check'),('frozen-check',['--frozen','check'],'check'),
  ('vm',['--frozen','test','--engine','vm','--all-reaching'],'test'),
  ('native-dev',['--frozen','test','--engine','native','--dev','--all-reaching'],'test'),
  ('native-release',['--frozen','test','--engine','native','--release','--all-reaching'],'test'),
  ('release-build',['--frozen','build','sb_core.main','--target','x86_64-pc-windows-msvc','--release','-o',str(exe)],'build')]
 report['compiler_cases']=[]
 for label,args,kind in plan:
  report['current_stage']=label;save()
  obs,so,se=observer(b,args,core,env,X64,X64,timeout=180);rc=gate.check_observed(obs,compiler_hash,X64)
  ok=rc==0 and common.compiler_output(so,se,kind,12)
  report['compiler_cases'].append({'stage':label,'rc':rc,'pass':ok,'compiler_sha256':compiler_hash,'architecture':obs['architecture'],'actual_image_matches':True,'process_executed':True,'stdout_sha256':sha(so),'stderr_sha256':sha(se)})
  save();need(ok,'actual SongBridge compiler stage failed')
 common.verify_package(core,members);im=probe.inspect(exe);common.require_x64_pe(im,False)
 p,extracted=package_extract(exe,sources['LICENSE'],song.SOURCE_PINS,out/'private-package')
 ei=probe.inspect(extracted);common.require_x64_pe(ei,False);need(p['extracted_exe_sha256']==ei['sha256']==im['sha256'],'built/extracted PE mismatch')
 report['private_package']=p;report['extracted_image']=ei;save()
 work=out/'synthetic';work.mkdir()
 report['current_stage']='portable22';save()
 report['portable22']=song.run_portable22(product_observer,gate.check_observed,extracted,ei['sha256'],work,env,sources['blood/songbridge_core/verify_candidate.py'])
 report['current_stage']='peer34';save()
 report['peer34']=song.run_peer34(product_observer,gate.check_observed,extracted,ei['sha256'],work,env,peer)
 need(digest(extracted)==ei['sha256'] and digest(exe)==im['sha256'] and digest(b)==compiler_hash and song.source_snapshot(root,r3)==sources,'source/package identity changed')
 need(song.tree_snapshot(work)=={},'synthetic scratch not clean')
 report['actual_windows_smoke_verified']=True
 report['current_stage']='live-producer-open-writer'
 save()
 livepath=HERE/'live_stdin.py'
 live=verified_module('sealed_song_live_pipe',song.read_pinned(HERE,livepath.name,'bf032fa3709e13d51f702eac33199c3289d426129201c79f258ab047a554dd3f'),livepath)
 report['live_pipe']=live.run(extracted,ei['sha256'],work,env,probe)
 need(song.tree_snapshot(work)=={} and digest(extracted)==ei['sha256'],'live probe changed fixture or executable')
 report['current_stage']='windows-shell-user-entry'
 save()
 entry=verified_module('sealed_song_windows_shell',song.read_pinned(HERE,'windows_entrypoints.py','179f76f14136ea73cb793822ccb7164adb9f4af9478edd8bb547dddb29d06a21'),HERE/'windows_entrypoints.py')
 report['user_entry']=entry.run(extracted,ei['sha256'],out,env)
 print('SONGBRIDGE_USER_ENTRY '+json.dumps(report['user_entry'],sort_keys=True,separators=(',',':')),flush=True)
 report.pop('current_stage',None)
 report.update(qualification='experimental-songbridge-windows-x64-file-and-live-pipe-CLI',production_release_qualified=False,live_pipe_pre_eof_verified=True,author42_windows_verified=False,native_arm64_qualified=False)
 print('SONGBRIDGE_LIVE_PIPE '+json.dumps(report['live_pipe'],sort_keys=True,separators=(',',':')),flush=True)
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('checkout','foundation-dir','engine-dir','generic-proof','archive','out'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();need(os.name=='nt','actual Windows native host required; no execution claim')
 root=a.checkout.resolve(strict=True);out=a.out.resolve();proof=a.generic_proof.resolve(strict=True)
 need(not out.exists() and not out.is_relative_to(root) and not out.is_relative_to(proof),'fresh private output outside checkout and generic proof required')
 out.mkdir(parents=True,exist_ok=False)
 report={'qualification':'HOLD','scope':'native x64 compiler and packaged CLI, file-backed and live producer; no app, release or ARM64 qualification','actual_windows_smoke_verified':False,'production_release_qualified':False,'live_pipe_pre_eof_verified':False,'author42_windows_verified':False,'native_arm64_qualified':False}
 def save():(out/'receipt.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
 save()
 try:run(a,report,save)
 except Exception as e:
  report['error_type']=type(e).__name__;save();print('HOLD: SongBridge Windows smoke failed at '+str(report.get('current_stage','initial'))+' ('+type(e).__name__+')',file=sys.stderr);return 2
 save();print(report['qualification']);return 0
if __name__=='__main__':raise SystemExit(main())
