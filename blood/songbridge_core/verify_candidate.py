#!/usr/bin/env python3
"""Synthetic SongBridge CLI behavior only; not compiler or architecture attestation."""
import argparse, json, subprocess, tempfile
from pathlib import Path
CAP=16777216
ROWS=50000
HEADER=b"Title,Artist,Album,Duration,Spotify URL"

def validate(exe):
 exe=exe.resolve(); n=0
 def run(payload=None,path=None):
  return subprocess.run([str(exe)]+([str(path)] if path else []),input=payload,capture_output=True,timeout=40)
 def ck(ok,name):
  nonlocal n
  if not ok:raise RuntimeError("FAIL: "+name)
  n+=1;print("PASS",name,flush=True)
 def bad(r,token,name):
  ck(r.returncode==1 and not r.stdout and token in r.stderr,name)
 def good(r,out,err,name):
  ck(r.returncode==0 and r.stdout==out and r.stderr==err,name)
 def summary(count,batches,total):return f"{count} tracks, {batches} Spotify batch(es) of up to 50, total {total}\n".encode()
 empty=summary(0,0,"0:00")
 fixture=json.dumps([{"id":"A"*22,"title":"Fixture, alpha","artist":"=synthetic","album":"Quote \"x\"","duration_ms":61000,"spotify_url":"https://example.invalid/track"},{"title":"Unicode café 零","duration_ms":-5,"unknown":{"arr":[1,2,3]}}],ensure_ascii=False,separators=(",",":")).encode()
 csv=HEADER+b"\n"+'"Fixture, alpha",\'=synthetic,"Quote ""x""",1:01,https://example.invalid/track\nUnicode café 零,,,0:00,'.encode()
 good(run(b"[]"),HEADER,empty,"header-only bytes")
 good(run(fixture),csv,summary(2,1,"1:01"),"known quoting/formula/UTF8/default bytes")
 with tempfile.TemporaryDirectory(prefix="sb-candidate-") as d:
  p=Path(d)/"synthetic.json"
  p.write_bytes(fixture);good(run(path=p),csv,summary(2,1,"1:01"),"regular file exact bytes")
  boundary=b"[]"+b" "*(CAP-2)
  good(run(boundary),HEADER,empty,"stdin exact 16 MiB")
  bad(run(boundary+b" "),b"16777216-byte","stdin cap+1")
  p.write_bytes(boundary);good(run(path=p),HEADER,empty,"file exact 16 MiB")
  p.write_bytes(boundary+b" ");bad(run(path=p),b"16777216 bytes","file cap+1")
  start=b'[{"unknown":"';end=b'"}]'
  rem=CAP-len(start)-len(end)
  uni=start+"é".encode()*(rem//2)+b"x"*(rem%2)+end
  good(run(uni),HEADER+b"\n,,,0:00,",summary(1,0,"0:00"),"UTF8 exact byte cap")
  bad(run(uni+b" "),b"16777216-byte","UTF8 cap+1 bytes")
  rows=b"["+b",".join([b"{}"]*ROWS)+b"]"
  good(run(rows),HEADER+b"\n,,,0:00,"*ROWS,summary(ROWS,0,"0:00"),"exact 50k rows")
  more=rows[:-1]+b",{}]"
  bad(run(more),b"50000-row","row cap+1 stdin")
  p.write_bytes(more);bad(run(path=p),b"50000-row","row cap+1 file")
  nested=b'[{"unknown":['+b",".join([b"0"]*(ROWS+1))+b"]}]"
  good(run(nested),HEADER+b"\n,,,0:00,",summary(1,0,"0:00"),"nested metadata does not count as rows")
  for label,raw,token in [("malformed",b"[invalid",b"invalid track JSON"),("wrong type",b'[{"title":1}]',b"invalid track JSON"),("UTF8 invalid",b'[{"title":"\xff"}]',b"not valid UTF-8"),("duration overflow",b'[{"duration_ms":9223372036854775807},{"duration_ms":1}]',b"total duration is too large")]:
   bad(run(raw),token,label+" stdin")
   p.write_bytes(raw);bad(run(path=p),token,label+" file")
  bad(run(path=Path(d)/"missing.json"),b"could not read input","missing file")
 print(f"PORTABLE_CLI {n}/{n} passed")
 return n


if __name__=="__main__":
 p=argparse.ArgumentParser()
 p.add_argument("--exe",type=Path,required=True)
 a=p.parse_args()
 try:
  validate(a.exe)
 except Exception as e:
  print("HOLD:",e)
  raise SystemExit(1)
