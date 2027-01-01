"""Read-only official Blood 0.0.30 archive census and isolated extraction."""
import hashlib,json,os,re,stat,struct,tarfile
from decimal import Decimal
from pathlib import Path
PINS={
 "linux-arm64":(132586960,"db755c912a1de54152ba1cb7bebcc0cf7266356416df4f29e650df3bae96a387",246849397,"blood 0.0.30 (#a0f93d20, store vintage #0a10e4f8)"),
 "macos-arm64":(130740091,"302e8fa1c7cdf15822870f8c4577eb7fd1f4796f06beedba6f545f2ac55007ed",232273224,"blood 0.0.30 (#76630ce8, store vintage #0a10e4f8)")}
ROOT={"blood","blood-dev","std-store","share","LICENSE","README.md","THIRD-PARTY-NOTICES.md","UNICODE-LICENSE.txt"}
NOTICES={"LICENSE":"b1fe69afe2f6fe0884efc8936dab69bbdf3a319b3828a965ee1304fbd6a60021","UNICODE-LICENSE.txt":"e7a93b009565cfce55919a381437ac4db883e9da2126fa28b91d12732bc53d96","THIRD-PARTY-NOTICES.md":"0be1dcd249c70068ec305d9ce9412d53a1934e66acb0cf0da09eec11f6a68f50"}
def need(ok,s):
 if not ok:raise ValueError(s)
def canonical(obj):return (json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False)+"\n").encode("ascii")
def digest(p):
 with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def native_header(b,target):
 if target=="linux-arm64":
  need(len(b)>=64 and b[:7]==b"\x7fELF\x02\x01\x01" and struct.unpack_from("<H",b,18)[0]==183 and struct.unpack_from("<H",b,16)[0] in (2,3),"not ELF AArch64 executable")
  return {"format":"ELF64","machine":183,"type":struct.unpack_from("<H",b,16)[0]}
 need(len(b)>=32 and b[:4]==b"\xcf\xfa\xed\xfe" and struct.unpack_from("<I",b,4)[0]==0x0100000c and struct.unpack_from("<I",b,12)[0]==2,"not thin Mach-O ARM64 executable")
 return {"format":"Mach-O 64","cpu":0x0100000c,"type":2}
def check_path(m):
 n=m.name;parts=n.split("/")
 need(re.fullmatch(r"[A-Za-z0-9._/-]+",n) is not None and not n.startswith("/") and all(x not in ("",".","..") and not x.endswith(".") for x in parts),"unsafe member")
 need(parts[0] in ROOT and (len(parts)==1 or parts[0] in ("std-store","share")),"unexpected root")
 need(m.isfile() or m.isdir(),"nonregular member")
 need(m.uid==m.gid==0 and not m.mode&0o7000 and (m.mode&0o777) in (0o444,0o555,0o644,0o755),"unexpected member metadata")
 need(0<=m.size<600_000_000 and m.sparse is None,"oversized/sparse entry")
 mt=Decimal(m.pax_headers.get("mtime",str(m.mtime)))*1_000_000_000
 need(mt==mt.to_integral_value() and 0<=mt<=4_102_444_800_000_000_000,"invalid mtime")
 return n,str(int(mt))
def census(archive,target,dest=None,expected=None):
 size,h,expanded,banner=PINS[target]; archive=Path(archive)
 need(archive.is_file() and not archive.is_symlink() and archive.stat().st_size==size and digest(archive)==h,"official tar hash mismatch")
 if dest is not None:
  dest=Path(dest);need(expected is not None and not dest.exists(),"staging requires exact prior profile and fresh destination")
  dest.mkdir()
 members={};seen=set();sumsize=0;headers={};dirs=[]
 with tarfile.open(archive,"r|gz") as t:
  for m in t:
   n,mt=check_path(m);key=n.casefold();need(key not in seen,"duplicate casefold path");seen.add(key)
   need(len(seen)<=113,"too many entries");sumsize+=m.size;need(sumsize<=expanded,"archive expanded bound")
   row={"type":"dir" if m.isdir() else "file","bytes":m.size,"mode":m.mode&0o777,"mtime_ns":mt}
   if dest is not None and (n not in expected["members"] or any(expected["members"][n].get(k)!=v for k,v in row.items())):raise ValueError("unexpected staged member metadata")
   p=dest.joinpath(*n.split("/")) if dest is not None else None
   if m.isdir():
    if p is not None:
     p.mkdir(exist_ok=True);dirs.append((p,row))
   else:
    sha=hashlib.sha256();read=0;first=b""
    f=p.open("xb") if p is not None else None
    try:
     with t.extractfile(m) as src:
      while True:
       block=src.read(1<<20)
       if not block:break
       if not first:first=block[:64]
       read+=len(block);need(read<=m.size,"entry excessive");sha.update(block)
       if f is not None:f.write(block)
    finally:
     if f is not None:f.close()
    need(read==m.size,"entry truncated");row["sha256"]=sha.hexdigest()
    if n in ("blood","blood-dev"):headers[n]=native_header(first,target)
    if p is not None:
     need(row==expected["members"][n] and digest(p)==row["sha256"],"staged byte identity")
     os.chmod(p,row["mode"]);os.utime(p,ns=(int(mt),int(mt)))
     need(p.stat().st_mtime_ns==int(mt),"file mtime mismatch")
   members[n]=row
 need(len(members)==113 and sumsize==expanded and set(x.split("/")[0] for x in members)==ROOT,"archive census")
 need(sum(x["type"]=="file" for x in members.values())==95 and len(headers)==2,"archive member type census")
 for name,h in NOTICES.items():need(members[name]["sha256"]==h,"notice mismatch")
 st=[[k.removeprefix("std-store/"),v["bytes"],v["sha256"],v["mtime_ns"]] for k,v in sorted(members.items()) if k.startswith("std-store/") and v["type"]=="file"]
 for k,v in members.items():
  if "/" in k:
   parent=k.rsplit("/",1)[0];need(parent in members and members[parent]["type"]=="dir","missing or non-dir parent")
 need(len(st)==39 and "std-store/sysroot.k2" in members,"unexpected store census")
 out={"target":target,"archive_size":size,"archive_sha256":PINS[target][1],"banner":banner,"headers":headers,"members":members,"store_files":len(st),"store_bytes":sum(x[1] for x in st),"store_sha256":hashlib.sha256(canonical(st)).hexdigest(),"store_rows":st}
 if dest is not None:
  for p,row in reversed(dirs):
   os.chmod(p,row["mode"]);os.utime(p,ns=(int(row["mtime_ns"]),int(row["mtime_ns"])))
  need(out==expected and len([p for p in dest.rglob("*") if p.is_file()])==95,"full stage census mismatch")
 return out
if __name__=="__main__":
 import sys
 target=sys.argv[1];p=Path(sys.argv[2]);print(canonical(census(p,target)).decode(),end="")
