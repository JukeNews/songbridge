"""Isolated authenticated Blood Windows archive extractor; no installer or registry writes."""
import hashlib,json,os,re,shutil,stat,struct,zipfile
from pathlib import Path,PurePosixPath
from pe_probe import inspect
PINS=json.loads(Path(__file__).with_name('pins-windows.json').read_text())

def sha_file(file):
 with open(file,'rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def stage(archive,target,version):
 lock=PINS['versions'][version];target=Path(target)
 if target.exists():raise ValueError('stage destination must not exist')
 if Path(archive).stat().st_size!=lock['archive_bytes'] or sha_file(archive)!=lock['archive_sha256']:
  raise ValueError('archive bytes do not match official pinned release')
 # Check the entire archive's members before opening any staged payload.
 with zipfile.ZipFile(archive) as z:
  entries=z.infolist();seen=set();total=0;proof=[]
  for e in entries:
   n=e.filename.rstrip('/');parts=n.split('/');p=PurePosixPath(n)
   if not n or p.is_absolute() or any(not x or x in ('.','..') or x[-1] in ' .' or re.search(r'[\\:<>"|?*\x00-\x1f]',x) or x.split('.')[0].upper() in ('CON','PRN','AUX','NUL',*['COM'+str(i) for i in range(1,10)],*['LPT'+str(i) for i in range(1,10)]) for x in parts):
    raise ValueError('unsafe Windows path in ZIP')
   key=n.casefold()
   if key in seen:raise ValueError('duplicate normalized ZIP member')
   seen.add(key);mode=(e.external_attr>>16)&0xffff
   if stat.S_IFMT(mode) not in (0,stat.S_IFREG,stat.S_IFDIR):raise ValueError('nonordinary ZIP member')
   total+=e.file_size
   if total>600_000_000:raise ValueError('archive expanded beyond limit')
   if not e.is_dir() and re.match(r'^share/blood/std-store/k2-std/[0-9a-fA-F]+/proofs/',n):proof.append(e.filename)
  meta=z.read('.blood-proof-mtimes')
  if len(meta)!=8*len(proof) or len(proof)==0:raise ValueError('proof timestamp metadata count mismatch')
  ticks=list(struct.unpack('<'+'q'*len(proof),meta))
  if any(t<621355968000000000 or t>3155378975999999999 for t in ticks):raise ValueError('invalid proof time')
  target.mkdir(parents=True)
  for e in entries:
   if e.filename=='.blood-proof-mtimes':continue
   dst=target.joinpath(*e.filename.rstrip('/').split('/'))
   if e.is_dir():dst.mkdir(parents=True,exist_ok=True);continue
   dst.parent.mkdir(parents=True,exist_ok=True)
   with z.open(e) as src,dst.open('xb') as out:shutil.copyfileobj(src,out)
  for name,t in zip(proof,ticks):
   file=target.joinpath(*name.split('/'));ns=(t-621355968000000000)*100
   os.utime(file,ns=(file.stat().st_atime_ns,ns))
   if file.stat().st_mtime_ns!=ns:raise ValueError('proof mtime cannot be restored exactly')
 result={'archive_sha256':lock['archive_sha256'],'archive_bytes':lock['archive_bytes'],'proof_files_restored':len(proof),'expanded_bytes':total,'executables':{},'notices':{}}
 for n,pin in lock['exe'].items():
  info=inspect(target.joinpath(*n.split('/')))
  if any(info[k]!=pin[k] for k in ['sha256','bytes','machine']):raise ValueError('staged PE differs from official pin')
  result['executables'][n]=info
 for name,h in lock['notices'].items():
  if sha_file(target/name)!=h:raise ValueError('notice mismatch')
  result['notices'][name]=h
 return result
