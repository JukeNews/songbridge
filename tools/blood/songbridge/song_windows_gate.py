#!/usr/bin/env python3
"""Project-only synthetic SongBridge known-answer hooks.
Use actual architecture-bound observed children supplied by the reviewed engine.
Linux/static tests of this module do not qualify Windows. No audio/accounts/OAuth.
"""
from __future__ import annotations
import contextlib,hashlib,io,json,re,tempfile,types
from pathlib import Path
CAP=16777216
ROWCAP=50000
X64=0x8664
PEER_LOCK_SHA='91854df61ef4d6880e068de517130f109a0bb3555c5bf73ca3dff237dc8d89f7'
PEER_RECEIPT_SHA='b6edf0fa86c9c55df3ff94139c6e7084f2b2540d96dc921b40d8b5570a8bc45c'
R3_LOCK_SHA='8040aff0ad0406e590ee44d280ca296f3358490f4f5de416fb1500364c05057a'
PORTABLE_SHA='87ff1a1ff0342972de0ac330b86faa98abfa4dfd48034391c48644fabfdf45a3'
SOURCE_PINS={'lib.blood':'c6f4f8285066ae3958848813decea3a2a635be2af938d6f25317434a38122835',
 'main.blood':'2ab42206d15f0854a633f0f64abbc0c5289c1c030f180d446d985950ff67a91b',
 'package.blood':'3dede13a0e47cd8ec668fa34e1c93d7e306365e410c9de1990f5d250a99b5f45'}
FIELDS=('exit','stdout_bytes','stdout_sha256','stderr_bytes','stderr_sha256')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def hexsha(s):return type(s) is str and re.fullmatch(r'[0-9a-f]{64}',s) is not None
def read_pinned(root,rel,expected,limit=2*1024*1024):
 root=Path(root).resolve(strict=True);part=Path(rel)
 need(not part.is_absolute() and '..' not in part.parts and bool(part.parts),'unsafe relative source path')
 p=root
 for n in part.parts:
  p=p/n;need(not p.is_symlink(),'linked source path')
 need(p.is_file() and p.resolve(strict=True).is_relative_to(root) and p.stat().st_size<=limit,'missing/oversize source member')
 data=p.read_bytes();need(sha(data)==expected,'source/fixture digest differs')
 return data
def source_snapshot(root,lock_bytes):
 need(sha(lock_bytes)==R3_LOCK_SHA,'R3 source lock not sealed')
 lock=json.loads(lock_bytes);checks={**lock['main_unchanged'],**lock['proposed_additions_only']}
 need(len(checks)==14 and len(lock['main_unchanged'])==7 and len(lock['proposed_additions_only'])==7 and set(lock['main_unchanged']).isdisjoint(lock['proposed_additions_only']) and lock['proposal_branch']=='experiment/blood-024-songbridge','R3 source fence differs')
 return {p:read_pinned(root,p,h) for p,h in checks.items()}
def peer_cases():
 # Exact SongBridge branch of independently sealed peer_24.py make_cases.
 row={'id':'0123456789012345678901','title':'Synthetic, test "quoted"\nline','artist':'@test','album':'Árbol','duration_ms':61000,'spotify_url':'https://example.invalid/track/test'}
 row2={'title':'=1+1','artist':'-test','album':'\tguard','duration_ms':-1,'spotify_url':'+literal'}
 base=json.dumps([row,row2],ensure_ascii=False,separators=(',',':')).encode()
 for carrier in ('stdin','file'):
  def case(label,data):return label+':'+carrier,carrier,data
  yield case('empty-array',b'[]')
  yield case('CSV-unicode-formula-and-quoting',base)
  yield case('JSON-escaped-array-delimiters',b'[{"title":"A,[B]\\\"C\\\"","artist":"X"},{}]')
  yield case('inclusive-byte-cap',b'[]'+b' '*(CAP-2))
  yield case('one-over-byte-cap',b'[]'+b' '*(CAP-1))
  u=json.dumps([{'title':'é'}],ensure_ascii=False,separators=(',',':')).encode()
  yield case('utf8-exact-byte-cap',u+b' '*(CAP-len(u)))
  yield case('utf8-one-over-byte-cap',u+b' '*(CAP-len(u)+1))
  yield case('inclusive-row-cap',b'['+b'{},'*(ROWCAP-1)+b'{}]')
  yield case('one-over-row-cap',b'['+b'{},'*ROWCAP+b'{}]')
  tricky=json.dumps([{'title':'[{},],"x"','ignored':{'a':[1,2,3],'b':','}},{'title':'end'}],separators=(',',':')).encode()
  yield case('nested-unknown-parity',tricky)
  for label,data in [('broken',b'[broken'),('truncated',b'[{"title":"x"'),('invalid-utf8',b'[{"title":"\xff"}]'),('wrong-root',b'{}'),('wrong-row',b'[false]'),('trailing-data',b'[] broken')]:
   yield 'malformed:'+carrier+':'+label,carrier,data
 yield 'missing-file','missing',None
 yield 'duration-overflow','stdin',b'[{"duration_ms":9223372036854775807},{"duration_ms":9223372036854775807}]'
def validate_expected(row):
 need(set(row)==set(FIELDS) and type(row['exit']) is int and row['exit'] in (0,1),'malformed exact expected exit')
 for k in ('stdout_bytes','stderr_bytes'):need(type(row[k]) is int and 0<=row[k]<=2*1024*1024,'malformed expected output count')
 for k in ('stdout_sha256','stderr_sha256'):need(hexsha(row[k]),'malformed expected output digest')
 need(row['exit']!=1 or (row['stdout_bytes']==0 and row['stdout_sha256']==sha(b'')),'expected rejection wrote stdout')
def load_peer_lock(raw):
 need(sha(raw)==PEER_LOCK_SHA,'peer34 projection digest differs');r=json.loads(raw)
 need(r['source_receipt_sha256']==PEER_RECEIPT_SHA and r['candidate_source_sha256']==SOURCE_PINS and r['live_producer_not_covered_here'] is True,'peer receipt provenance differs')
 rows=r['rows'];need(len(rows)==34 and len({x['case'] for x in rows})==34,'peer row census differs')
 for row,(name,carrier,data) in zip(rows,peer_cases(),strict=True):
  need(row['case']==name and row['input_bytes']==(len(data) if data is not None else None) and row['input_sha256']==(sha(data) if data is not None else None),'sealed fixture data disagrees')
  if data is not None:need(type(row['input_bytes']) is int and len(data)<=CAP+1,'fixture bytes exceed bounded scope')
  validate_expected(row['expected'])
 validate_expected(r['extra_directory']);return r
def tree_snapshot(root):
 """Only bounded synthetic fixture directory, not arbitrary source or user paths."""
 root=Path(root);need(root.is_dir() and not root.is_symlink(),'wrong scratch root')
 entries={}
 for p in root.rglob('*'):
  need(len(entries)<32 and not p.is_symlink(),'unexpected generated paths or links')
  rel=p.relative_to(root).as_posix()
  if p.is_dir():entries[rel]=('dir',)
  else:
   need(p.is_file() and p.stat().st_size<=CAP+1,'unexpected oversized/special fixture file')
   entries[rel]=('file',p.stat().st_size,digest(p))
 return entries
def observed_call(observer,check_observed,exe,exe_sha,cwd,env,args,data):
 from pathlib import Path
 cwd=Path(cwd).resolve(strict=True);exe=Path(exe).resolve(strict=True)
 need(hexsha(exe_sha) and digest(exe)==exe_sha,'candidate executable bytes differ')
 need(type(args) is list and len(args)<=1 and all(type(x) is str for x in args),'only synthetic no-arg or one file allowed')
 need(data is None or type(data) is bytes and len(data)<=CAP+1,'invalid or oversized synthetic stdin')
 need(not args or data is None,'unexpected mixed file/stdin')
 if args:
  target=Path(args[0]);need(target.is_absolute() and target.resolve().is_relative_to(cwd),'file argument outside synthetic scratch')
  q=cwd
  for part in target.relative_to(cwd).parts:
   need(part not in ('..','.'),'invalid fixture path');q=q/part;need(not q.is_symlink(),'linked fixture path')
 before=tree_snapshot(cwd)
 obs,stdout,stderr=observer(exe,args,cwd,env,X64,X64,timeout=45,stdin_data=data)
 rc=check_observed(obs,exe_sha,X64)
 need(type(rc) is int and rc==obs['rc'] and rc in (0,1),'unexpected actual CLI exit')
 need(type(stdout) is bytes and type(stderr) is bytes,'observed output must be raw binary bytes')
 need(len(stdout)<=2*1024*1024 and len(stderr)<=65536,'unexpected output size')
 need(digest(exe)==exe_sha and tree_snapshot(cwd)==before,'candidate or fixture filesystem changed')
 record={'exit':rc,'stdout_bytes':len(stdout),'stdout_sha256':sha(stdout),'stderr_bytes':len(stderr),'stderr_sha256':sha(stderr)}
 return record,stdout,stderr
def exact_output(actual,expected):
 # Deliberately do not normalize newlines: CSV can contain meaningful embedded LF/CRLF.
 validate_expected(expected);need(actual==expected,'actual raw CSV/stderr/exit differs from sealed peer')
def run_peer34(observer,check_observed,exe,exe_sha,work,env,lock_bytes):
 lock=load_peer_lock(lock_bytes);work=Path(work).resolve(strict=True);results=[]
 for i,(row,(name,carrier,data)) in enumerate(zip(lock['rows'],peer_cases(),strict=True)):
  path=work/('fixture-%02d.json'%i);need(not path.exists(),'fixture path already exists')
  if carrier=='file':path.write_bytes(data)
  args=[] if carrier=='stdin' else [str(path)]
  try:
   actual,_,_=observed_call(observer,check_observed,exe,exe_sha,work,env,args,data if carrier=='stdin' else None)
   exact_output(actual,row['expected']);results.append({'case':name,**actual})
  finally:
   if carrier=='file':path.unlink()
  need(not path.exists(),'unexpected created path')
 need(len(results)==34,'peer case census differs')
 # One portable nonregular path case has exact prior Linux receipt; no FIFO on Windows.
 d=work/'synthetic-directory';d.mkdir()
 try:actual,_,_=observed_call(observer,check_observed,exe,exe_sha,work,env,[str(d)],None);exact_output(actual,lock['extra_directory'])
 finally:d.rmdir()
 return {'peer_case_count':34,'raw_output_digests':sha(json.dumps(results,sort_keys=True,separators=(',',':')).encode()),'directory_case_exact':True}
def run_portable22(observer,check_observed,exe,exe_sha,work,env,verifier_bytes):
 # Execute only the original hash-verified 22-case fixture logic. Replace its
 # module-local subprocess entry point, never the global subprocess module.
 need(sha(verifier_bytes)==PORTABLE_SHA,'portable fixture source differs')
 m=types.ModuleType('sealed_song_portable');exec(compile(verifier_bytes,'verify_candidate.py','exec'),m.__dict__)
 work=Path(work).resolve(strict=True);calls=[]
 def call(args,input=None,capture_output=False,timeout=None):
  need(type(args) is list and len(args) in (1,2) and Path(args[0]).resolve()==Path(exe).resolve() and capture_output is True and type(timeout) is int and timeout==40,'original fixture invocation contract differs')
  record,o,e=observed_call(observer,check_observed,exe,exe_sha,work,env,args[1:],input)
  calls.append(record);return types.SimpleNamespace(returncode=record['exit'],stdout=o,stderr=e)
 m.subprocess=types.SimpleNamespace(run=call)
 m.tempfile=types.SimpleNamespace(TemporaryDirectory=lambda **kwargs:tempfile.TemporaryDirectory(dir=work,**kwargs))
 log=io.StringIO()
 with contextlib.redirect_stdout(log):n=m.validate(Path(exe))
 need(type(n) is int and n==22 and len(calls)==22 and log.getvalue().splitlines()[-1]=='PORTABLE_CLI 22/22 passed','portable proof count mismatch')
 return {'portable_case_count':22,'observed_contract_digest':sha(json.dumps(calls,sort_keys=True,separators=(',',':')).encode())}
