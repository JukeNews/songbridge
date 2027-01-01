"""Native Windows x64 synthetic offline CLI temporary package verification."""
import hashlib,json,os,sys,types,zipfile,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PINS={
 'blood/windows030/run.py':'2566cb8750cdf9cc6150e7f0d5c9f48250ea7374422bfbbd4fe839998ce8a04b',
 'blood/windows030/census_blood030_windows.py':'1f75f9dc8a6b1c34f81da356ae96b5483f7158a42275c1d6753bd4cf32ddf971',
 'blood/windows030/full-census.json':'2590a0effa88feff6625a0fe128ef76fc9e83fe338c4de91a28a262a47e0c634',
 'tools/blood/songbridge/song_windows_gate.py':'6d8bec8de9938c0345c0ceabf7ed243833c84b546128c6aec477c9fddf775bf5',
 'tools/blood/songbridge/live_stdin.py':'bf032fa3709e13d51f702eac33199c3289d426129201c79f258ab047a554dd3f',
 'tools/blood/songbridge/windows_entrypoints.py':'179f76f14136ea73cb793822ccb7164adb9f4af9478edd8bb547dddb29d06a21',
 'tools/blood/songbridge/win_observe-song-stdin-proposed.py':'834c4fd10f7c8b217b785358c14bb3133f358e45d3a685187d6792e364a8b738',
 'tools/blood/songbridge/peer34-lock.json':'91854df61ef4d6880e068de517130f109a0bb3555c5bf73ca3dff237dc8d89f7',
 'tools/blood/shared/windows/pe_probe.py':'d7be789fff9b3d47cc5b3a2ec03e93c7d070e69f0137e1fa888ee918247dd953',
 'tools/blood/shared/engine/windows_component_gate.py':'30ac7cd875f71f25acf3abab19710df4920975d9c47a381c7bf12fc9d8dbc3d9',
 'tools/blood/shared/engine/windows_component_hooks.py':'f77fd8a60ffec95d46b12069e6adf142b1f194fdff3ffc9bf5b91ee842475bad',
 'blood/songbridge_core/verify_candidate.py':'87ff1a1ff0342972de0ac330b86faa98abfa4dfd48034391c48644fabfdf45a3',
 'blood/songbridge_core/lib.blood':'c6f4f8285066ae3958848813decea3a2a635be2af938d6f25317434a38122835',
 'blood/songbridge_core/main.blood':'2ab42206d15f0854a633f0f64abbc0c5289c1c030f180d446d985950ff67a91b',
 'blood/songbridge_core/package.blood':'3dede13a0e47cd8ec668fa34e1c93d7e306365e410c9de1990f5d250a99b5f45',
 'LICENSE':'36d211c1b71c7cfd2835a4a5d9963f2d2cb72bafc827461a4a75e05f90f2e46e'}
NOTICES={'LICENSE':'b1fe69afe2f6fe0884efc8936dab69bbdf3a319b3828a965ee1304fbd6a60021','UNICODE-LICENSE.txt':'e7a93b009565cfce55919a381437ac4db883e9da2126fa28b91d12732bc53d96','THIRD-PARTY-NOTICES.md':'0be1dcd249c70068ec305d9ce9412d53a1934e66acb0cf0da09eec11f6a68f50'}
ARCH='cd2afe5aeeb4a63d72cf7800b27bb349a99b069ddbae7592852778dbf9fddbec'; BANNER='blood 0.0.30 (#29ac5249, store vintage #0a10e4f8)'
STORE={'bytes':149940709,'files':31,'proof_files':22,'sha256':'d38ca5365b9f53000c72fba54d249bae3fe527cb021a64beb2f229758f86518e'}
def need(ok,why):
 if not ok:raise RuntimeError(why)
def h(b):return hashlib.sha256(b).hexdigest()
def pin(p,want,limit=64*1024*1024):
 need(p.is_file() and not p.is_symlink() and not (hasattr(p,'is_junction') and p.is_junction()) and p.stat().st_size<=limit,'missing, linked or oversized pin');b=p.read_bytes();need(h(b)==want,'pin mismatch: '+p.name);return b
def canon(x):return (json.dumps(x,ensure_ascii=True,sort_keys=True,indent=2)+'\n').encode()
def mod(name,path):
 raw=pin(ROOT/path,PINS[path]);m=types.ModuleType(name);m.__file__=str(ROOT/path);sys.modules[name]=m;exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def verify_sources():
 for rel,want in PINS.items():pin(ROOT/rel,want)
def main():
 need(os.name=='nt','actual Windows required');scratch=Path(sys.argv[1]).resolve(strict=True);log=Path(sys.argv[2]).read_text(encoding='utf-8-sig')
 matches=[x.strip() for x in log.splitlines() if x.strip().startswith('{"archive_sha256":')];need(len(matches)==1,'exact narrow receipt count');row=json.loads(matches[0])
 need(set(row)=={'archive_sha256','cli','compiler','exe_sha256','host_machine','release','scope','store','test_suites_each'} and row['scope']=='narrow native Windows x64 SongBridge component only' and row['archive_sha256']==ARCH and row['compiler']==BANNER and row['store']==STORE and row['host_machine']=='0x8664' and type(row['cli']) is int and row['cli']==22 and type(row['test_suites_each']) is int and row['test_suites_each']==12 and row['release'] is False and re.fullmatch('[0-9a-f]{64}',row['exe_sha256']),'narrow prerequisite receipt differs')
 verify_sources()
 probe=mod('pe_probe','tools/blood/shared/windows/pe_probe.py');mod('windows_component_hooks','tools/blood/shared/engine/windows_component_hooks.py');common=mod('verified_engine_gate','tools/blood/shared/engine/windows_component_gate.py')
 song=mod('verified_song_gate','tools/blood/songbridge/song_windows_gate.py');observer=mod('verified_song_observer','tools/blood/songbridge/win_observe-song-stdin-proposed.py').run_observed
 live=mod('verified_live','tools/blood/songbridge/live_stdin.py');shell=mod('verified_shell','tools/blood/songbridge/windows_entrypoints.py')
 who=probe.query_process();caller=probe.inspect(who['image_path']);common.require_x64_pe(caller,False);need(who['host_machine']==0x8664 and who['reported_process_machine']==0,'not native AMD64 caller')
 wanted=row['exe_sha256'];exe=scratch/'source/native-core.exe';raw=pin(exe,wanted);common.require_x64_pe(probe.inspect(exe),False)
 work=scratch/'extended';work.mkdir();name='songbridge_core-windows-x64.exe'
 files={name:raw,'LICENSE':pin(ROOT/'LICENSE',PINS['LICENSE']),'README.txt':b'Experimental offline JSON-to-CSV CLI only. No browser, Spotify, OAuth or installer. Input 16 MiB / 50000 rows inclusive. Save CSV only after successful exit; use no-overwrite output. Unsigned candidate.\n','NARROW-RECEIPT.json':canon(row)}
 for n,want in NOTICES.items():files['blood-notices/'+n]=pin(scratch/'toolchain'/n,want)
 files['SHA256SUMS.txt']=''.join(h(b)+'  '+n+'\n' for n,b in sorted(files.items())).encode();need(len(files)==8,'package member census')
 packet=work/'temporary-candidate.zip'
 with zipfile.ZipFile(packet,'x') as z:
  for n,b in sorted(files.items()):
   i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
 packet_hash=h(packet.read_bytes());dest=work/'extracted - Ñ 車';dest.mkdir()
 with zipfile.ZipFile(packet) as z:
  need(z.testzip() is None and len(z.namelist())==len(files) and set(z.namelist())==set(files),'package member mismatch')
  for n,b in files.items():
   need(z.getinfo(n).file_size==len(b),'package length differs');got=z.read(n);need(got==b,'extracted bytes differ');p=dest/n;p.parent.mkdir(parents=True,exist_ok=True)
   with p.open('xb') as f:f.write(got)
 product=dest/name;pin(product,wanted);common.require_x64_pe(probe.inspect(product),False)
 allowed={'PATH','PATHEXT','SYSTEMROOT','WINDIR','SYSTEMDRIVE','COMSPEC','PROGRAMFILES','PROGRAMFILES(X86)','PROGRAMW6432'}
 env={k:v for k,v in os.environ.items() if k.upper() in allowed}
 for n in ('home','tmp','portable','peer','live','shell'):(work/n).mkdir()
 env.update(HOME=str(work/'home'),USERPROFILE=str(work/'home'),TEMP=str(work/'tmp'),TMP=str(work/'tmp'))
 p22=song.run_portable22(observer,common.check_observed,product,wanted,work/'portable',env,pin(ROOT/'blood/songbridge_core/verify_candidate.py',PINS['blood/songbridge_core/verify_candidate.py']))
 lock='tools/blood/songbridge/peer34-lock.json';p34=song.run_peer34(observer,common.check_observed,product,wanted,work/'peer',env,pin(ROOT/lock,PINS[lock]))
 lv=live.run(product,wanted,work/'live',env,probe);sh=shell.run(product,wanted,work/'shell',env)
 need(p22['portable_case_count']==22 and p34['peer_case_count']==34 and p34['directory_case_exact'] is True and lv['pre_eof_over_cap_verified'] is True and sh['unicode_directory_and_input_observed'] is True,'extended tests incomplete')
 for shell_name in ('powershell.exe','pwsh.exe'):
  need(all(sh['shells'][shell_name][x] is True for x in ('valid_exact','existing_preserved','invalid_creates_nothing')),'shell preservation missing')
 pin(product,wanted);pin(packet,packet_hash,66*1024*1024);verify_sources()
 print(json.dumps({'scope':'native Windows x64 experimental offline CLI; temporary ZIP extracted; no publication','archive_sha256':packet_hash,'archive_bytes':packet.stat().st_size,'exe_sha256':wanted,'caller_sha256':caller['sha256'],'host_machine':who['host_machine'],'reported_process_machine':who['reported_process_machine'],'portable22':p22,'peer34_plus_directory':p34,'live_writer':lv,'user_entry':sh,'release':False},sort_keys=True))
if __name__=='__main__':
 if sys.argv[1:]==['--verify-sources']:verify_sources();print('exact extended sources verified before prerequisite')
 else:main()
