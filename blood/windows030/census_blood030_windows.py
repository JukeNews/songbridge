import hashlib,json,os,re,stat,struct,sys,zipfile
from pathlib import Path
URL='https://github.com/anomalyco/blood/releases/download/v0.0.30/blood-0.0.30-windows-x86_64.zip'
ARCH='cd2afe5aeeb4a63d72cf7800b27bb349a99b069ddbae7592852778dbf9fddbec'; SIZE=117221685
EXES={'bin/blood.exe':'b140ce823490fffd26022b20d885490147b599a667d5eb3be40050dd8a7fad71','bin/bdev.exe':'fe8fa170800536f776c6b2cca4ef3e729a16a7a74a1106213d58dd44ec832054'}
NOTICES={'LICENSE':'b1fe69afe2f6fe0884efc8936dab69bbdf3a319b3828a965ee1304fbd6a60021','UNICODE-LICENSE.txt':'e7a93b009565cfce55919a381437ac4db883e9da2126fa28b91d12732bc53d96','THIRD-PARTY-NOTICES.md':'0be1dcd249c70068ec305d9ce9412d53a1934e66acb0cf0da09eec11f6a68f50'}
META='.blood-proof-mtimes'; PREFIX='share/blood/std-store/'
ROOT=set(EXES)|set(NOTICES)|{META,'README.md','uninstall.ps1'}
PROOF=re.compile(r'^share/blood/std-store/k2-std/[0-9A-Fa-f]+/proofs/.+')
PACK=re.compile(r'^share/blood/std-store/k2-std/[0-9A-Fa-f]+/std\.pack$')
RESERVED={'CON','PRN','AUX','NUL','CONIN$','CONOUT$'}|{f'{a}{i}' for a in ('COM','LPT') for i in range(1,10)}
def need(ok,why):
 if not ok: raise ValueError(why)
def canonical(x):return (json.dumps(x,sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False)+'\n').encode('ascii')
def digest(b):return hashlib.sha256(b).hexdigest()
def file_digest(f):
 f.seek(0); h=hashlib.file_digest(f,'sha256').hexdigest();f.seek(0);return h
def safe_info(i):
 n=i.filename;p=n.split('/')
 need(i.orig_filename==n and re.fullmatch(r'[A-Za-z0-9._/-]+',n) is not None,'unsafe name')
 need(not n.startswith('/') and all(x not in ('','.','..') and not x.endswith('.') and x.split('.')[0].upper() not in RESERVED for x in p),'unsafe path component')
 need(not i.is_dir() and stat.S_IFMT(i.external_attr>>16) in (0,stat.S_IFREG) and not (i.external_attr&0x410),'nonregular member')
 need(not i.flag_bits&1 and i.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED),'encrypted/unsupported member')
 need(n in ROOT or n.startswith('share/blood/'),'unexpected package root')
 need(0<=i.file_size<=600_000_000 and 0<=i.compress_size<=SIZE,'member bounds')
 return n
def member_sha(z,i):
 h=hashlib.sha256();count=0
 with z.open(i,'r') as src:
  while True:
   b=src.read(1024*1024)
   if not b:break
   count+=len(b);need(count<=i.file_size,'actual size overrun');h.update(b)
 need(count==i.file_size,'short member');return h.hexdigest()
def pe_summary(z,i):
 with z.open(i) as x:
  dos=x.read(64);need(len(dos)==64 and dos[:2]==b'MZ','DOS header')
  off=struct.unpack_from('<I',dos,60)[0];need(64<=off<=min(i.file_size-24,1048576),'PE offset')
  x.seek(off);coff=x.read(24);need(len(coff)==24 and coff[:4]==b'PE\0\0','PE header')
  machine=struct.unpack_from('<H',coff,4)[0];optsize,flags=struct.unpack_from('<HH',coff,20)
  need(machine==0x8664 and flags&2 and not flags&0x2000 and 152<=optsize<=4096,'not x64 executable')
  opt=x.read(optsize);need(len(opt)==optsize and struct.unpack_from('<H',opt)[0]==0x20b,'not PE32+')
  need(struct.unpack_from('<I',opt,108)[0]>=5,'certificate directory absent')
  cert_off,cert_size=struct.unpack_from('<II',opt,144)
  need(cert_size>=8 and cert_off>=off+24+optsize and cert_off%8==0 and cert_off+cert_size<=i.file_size,'certificate directory bounds')
  x.seek(cert_off);hdr=x.read(8);need(len(hdr)==8,'short certificate header')
  length,revision,kind=struct.unpack('<IHH',hdr)
  need(8<=length<=cert_size and revision==0x200 and kind==2,'invalid WIN_CERTIFICATE envelope')
 return {'machine':machine,'format':'PE32+','dll':False,'certificate_table_present_static':True,'certificate_bytes':cert_size}
def census(path):
 st=path.lstat();need(stat.S_ISREG(st.st_mode) and not getattr(st,'st_file_attributes',0)&0x400,'expected ordinary file')
 with path.open('rb') as f:
  need(os.fstat(f.fileno()).st_size==SIZE and file_digest(f)==ARCH,'official archive pin mismatch')
  with zipfile.ZipFile(f) as z:
   infos=z.infolist();names=[safe_info(i) for i in infos];keys=[n.casefold() for n in names]
   need(len(names)==89 and names==sorted(names) and len(set(keys))==len(keys),'entry count/order/duplicate')
   need(ROOT<=set(names) and sum(i.file_size for i in infos)<=600_000_000,'required files or expanded bounds')
   kset=set(keys);need(all('/'.join(k.split('/')[:j]) not in kset for k in keys for j in range(1,len(k.split('/')))),'file/parent collision')
   byname={i.filename:i for i in infos};proof_names=[n for n in names if PROOF.fullmatch(n)]
   need(proof_names and byname[META].file_size==8*len(proof_names),'proof metadata count')
   ticks=struct.unpack('<'+'q'*len(proof_names),z.read(META));epoch=621355968000000000
   need(all(epoch<=t<=3155378975999999999 for t in ticks),'proof ticks out of range')
   proof_ns={n:str((t-epoch)*100) for n,t in zip(proof_names,ticks)}
   rows={n:{'bytes':byname[n].file_size,'sha256':member_sha(z,byname[n]),'crc32':f'{byname[n].CRC:08x}'} for n in names}
   for n,want in (EXES|NOTICES).items():need(rows[n]['sha256']==want,'inner pinned digest mismatch: '+n)
   need(PREFIX+'sysroot.k2' in rows and rows[PREFIX+'sysroot.k2']['bytes']>0 and any(PACK.fullmatch(n) and rows[n]['bytes']>0 for n in names),'sealed standard store missing')
   exes={n:{'bytes':rows[n]['bytes'],'sha256':rows[n]['sha256'],**pe_summary(z,byname[n])} for n in EXES}
   store_rows=[[n[len(PREFIX):],rows[n]['bytes'],rows[n]['sha256'],proof_ns.get(n)] for n in names if n.startswith(PREFIX)]
   store={'files':len(store_rows),'bytes':sum(r[1] for r in store_rows),'proof_files':len(proof_names),'sha256':digest(canonical(store_rows))}
  need(os.fstat(f.fileno()).st_size==SIZE and file_digest(f)==ARCH,'archive changed during census')
 return {'scope':'static official archive census only; no native execution, no signature trust validation or extraction','source_ref':'c28f09053cb2fdabfd3bd6ee6aa8222ad3614309','profile':{'archive_url':URL,'archive_bytes':SIZE,'archive_sha256':ARCH,'exe':{n:{k:v[k] for k in ('bytes','sha256','machine')} for n,v in exes.items()},'notices':NOTICES,'abi':'x86_64-pc-windows-msvc','experimental':True},'pe_static':exes,'store':store,'metadata_sha256':rows[META]['sha256'],'store_rows':store_rows,'member_rows':rows,'expected_upstream_banner':'blood 0.0.30 (#29ac5249, store vintage #0a10e4f8)','native_execution_verified':False,'authenticode_trust_verified':False}
if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('usage: census_blood030_windows.py <already obtained official ZIP>')
 print(canonical(census(Path(sys.argv[1]))).decode(),end='')
