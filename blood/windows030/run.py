"""Isolated official Windows compiler and SongBridge component canary; never publishes."""
import ctypes,hashlib,json,os,platform,re,shutil,struct,subprocess,sys,tempfile,zipfile
from pathlib import Path
from census_blood030_windows import census,canonical,digest
ROOT=Path(__file__).resolve().parents[2]
PINS={"main.blood":"2ab42206d15f0854a633f0f64abbc0c5289c1c030f180d446d985950ff67a91b","lib.blood":"c6f4f8285066ae3958848813decea3a2a635be2af938d6f25317434a38122835","package.blood":"3dede13a0e47cd8ec668fa34e1c93d7e306365e410c9de1990f5d250a99b5f45","verify_candidate.py":"87ff1a1ff0342972de0ac330b86faa98abfa4dfd48034391c48644fabfdf45a3"}
def need(ok,why):
 if not ok:raise RuntimeError(why)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stage(archive,dest,pin):
 actual=census(archive)
 need(actual==pin,"official archive census differs from independent pin")
 dest.mkdir()
 with zipfile.ZipFile(archive) as z:
  for name,row in pin["member_rows"].items():
   if name==".blood-proof-mtimes":continue
   p=dest.joinpath(*name.split("/"));p.parent.mkdir(parents=True,exist_ok=True)
   with p.open("xb") as f,z.open(name) as s:shutil.copyfileobj(s,f)
   need(p.stat().st_size==row["bytes"] and sha(p)==row["sha256"],"staged file differs")
 for path,n,h,t in pin["store_rows"]:
  p=dest/"share/blood/std-store"/path
  if t is not None:
   os.utime(p,ns=(p.stat().st_atime_ns,int(t)))
   need(p.stat().st_mtime_ns==int(t),"proof timestamp restoration differs")
  need(p.stat().st_size==n and sha(p)==h,"store mismatch")
 need(len([s for s in dest.rglob("*") if s.is_file()])==88,"staged file count mismatch")
 return actual
def pe_x64(path):
 with path.open("rb") as f:
  dos=f.read(64);need(dos[:2]==b"MZ","not PE")
  f.seek(struct.unpack_from("<I",dos,60)[0]);h=f.read(26)
  need(h[:4]==b"PE\0\0" and struct.unpack_from("<H",h,4)[0]==0x8664 and struct.unpack_from("<H",h,24)[0]==0x20b,"not AMD64 PE32+")
def run(argv,env,cwd,timeout=240):
 r=subprocess.run([str(x) for x in argv],env=env,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout)
 t=r.stdout.decode("utf-8","replace");print(t,end="",flush=True);need(r.returncode==0,"command failed: "+str(argv[0].name if isinstance(argv[0],Path) else argv[0]));return t
def main():
 need(os.name=="nt" and platform.machine().lower() in ("amd64","x86_64") and struct.calcsize("P")==8,"need native Windows x64 runner")
 a,b=ctypes.c_ushort(),ctypes.c_ushort()
 k=ctypes.WinDLL("kernel32",use_last_error=True)
 k.GetCurrentProcess.restype=ctypes.c_void_p
 k.IsWow64Process2.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_ushort),ctypes.POINTER(ctypes.c_ushort)]
 need(k.IsWow64Process2(k.GetCurrentProcess(),ctypes.byref(a),ctypes.byref(b)) and a.value==0 and b.value==0x8664,"host is not native AMD64")
 archive,dest,scratch=map(Path,sys.argv[1:4])
 pin=json.loads(Path(__file__).with_name("full-census.json").read_text())
 stage(archive,dest,pin)
 # Native trust before ever invoking the compiler; both official binaries.
 for name in pin["profile"]["exe"]:
  p=dest/name;code="param([string]$p) $s=Get-AuthenticodeSignature -LiteralPath $p; if ($s.Status -ne 'Valid' -or !$s.TimeStamperCertificate -or $s.SignerCertificate.Subject -notmatch 'Anomaly Innovations') { exit 1 }; Write-Output 'Official signed compiler trust PASS'"
  script=scratch/"verify-signature.ps1";script.write_text(code,encoding="utf-8")
  run(["pwsh","-NoProfile","-File",script,p],os.environ.copy(),scratch)
 store=dest/"share/blood/std-store";compiler=dest/"bin/blood.exe"; pe_x64(compiler)
 source=ROOT/"blood/songbridge_core"; work=scratch/"source";work.mkdir()
 for n,h in PINS.items():
  p=source/n;need(sha(p)==h,"candidate source checksum mismatch: "+n)
  if n.endswith(".blood"):shutil.copyfile(p,work/n)
 # No repository token or external service is passed to the fixtures.
 allowed=("PATH","SystemRoot","SYSTEMROOT","WINDIR","COMSPEC","PATHEXT","INCLUDE","LIB","LIBPATH","TEMP","TMP","ProgramFiles","ProgramFiles(x86)","ProgramW6432","SYSTEMDRIVE","VSINSTALLDIR","VCINSTALLDIR","VCToolsInstallDir","WindowsSdkDir","WindowsSDKVersion","UniversalCRTSdkDir","UCRTVersion")
 env={k:v for k,v in os.environ.items() if k.upper() in {x.upper() for x in allowed}}
 for name in ("home","cache","temp"): (scratch/name).mkdir()
 env.update(HOME=str(scratch/"home"),USERPROFILE=str(scratch/"home"),LOCALAPPDATA=str(scratch/"home"),APPDATA=str(scratch/"home"),TEMP=str(scratch/"temp"),TMP=str(scratch/"temp"),BLOOD_PKG_CACHE=str(scratch/"cache"),BLOOD_TOOLCHAIN="local",BLOOD_STD_STORE=str(store),BLOOD_CC=os.environ["BLOOD_CC"],BLOOD_OFFLINE="1",BLOOD_NO_VERDICT_CACHE="1",SOURCE_DATE_EPOCH="0")
 banner=run([compiler,"--version"],env,work);need(pin["expected_upstream_banner"] in banner,"compiler banner mismatch")
 run([compiler,"check","--offline"],env,work)
 for engine,mode in (("vm","--dev"),("native","--dev"),("native","--release")):
  t=run([compiler,"--frozen","test","--engine",engine,mode,"--offline"],env,work)
  need("picked=12 executed=12 passed=12 failed=0 skipped=0 refused=0" in t,"unexpected test census")
 exe=work/"native-core.exe";run([compiler,"--frozen","build","--target","x86_64-pc-windows-msvc","--release","--offline","-o",exe],env,work);pe_x64(exe)
 t=run([Path(sys.executable),source/"verify_candidate.py","--exe",exe],env,work,timeout=300);need("PORTABLE_CLI 22/22 passed" in t,"CLI coverage incomplete")
 print(json.dumps({"scope":"narrow native Windows x64 SongBridge component only","compiler":pin["expected_upstream_banner"],"archive_sha256":pin["profile"]["archive_sha256"],"store":pin["store"],"host_machine":hex(b.value),"exe_sha256":sha(exe),"test_suites_each":12,"cli":22,"release":False},sort_keys=True))
if __name__=="__main__":main()
