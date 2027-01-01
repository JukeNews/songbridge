"""Native ARM64 macOS SongBridge .30 test-only component qualification."""
import hashlib,json,os,platform,shutil,subprocess,sys,tarfile
from pathlib import Path
from census_arm import census,native_header
ROOT=Path(__file__).resolve().parents[2]
PINS={"main.blood":"2ab42206d15f0854a633f0f64abbc0c5289c1c030f180d446d985950ff67a91b","lib.blood":"c6f4f8285066ae3958848813decea3a2a635be2af938d6f25317434a38122835","package.blood":"3dede13a0e47cd8ec668fa34e1c93d7e306365e410c9de1990f5d250a99b5f45","verify_candidate.py":"87ff1a1ff0342972de0ac330b86faa98abfa4dfd48034391c48644fabfdf45a3"}
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(args,env,cwd,timeout=300):
 r=subprocess.run([str(x) for x in args],cwd=cwd,env=env,capture_output=True,timeout=timeout)
 t=(r.stdout+r.stderr).decode("utf-8","replace");print(t,end="",flush=True);need(r.returncode==0,"command failed: "+str(args[0]));return t
def arm(p):
 with p.open("rb") as f:native_header(f.read(64),"macos-arm64")
 out=run(["/usr/bin/lipo","-archs",p],os.environ.copy(),p.parent);need(out.strip()=="arm64","expected thin native ARM64")
def main():
 need(platform.system()=="Darwin" and platform.machine()=="arm64" and os.environ.get("RUNNER_ARCH")=="ARM64","requires native Mac ARM64")
 # Native architecture and no translation; sysctl may omit key on native ARM.
 trans=subprocess.run(["/usr/sbin/sysctl","-in","sysctl.proc_translated"],capture_output=True,text=True)
 need(trans.returncode==0 and trans.stdout.strip() in ("","0"),"Rosetta or unknown translation state")
 archive,work=map(Path,sys.argv[1:3]);profile=json.loads(Path(__file__).with_name("mac-profile.json").read_text())
 tc=work/"toolchain";census(archive,"macos-arm64",tc,profile)
 for n in ("blood","blood-dev"):
  p=tc/n;arm(p);run(["/usr/bin/codesign","--verify","--strict",p],os.environ.copy(),work)
 source=ROOT/"blood/songbridge_core";cc=Path(os.environ["BLOOD_CC"])
 sdk=os.environ["SDKROOT"];need(Path(sdk).is_dir(),"SDK absent")
 for n,h in PINS.items():need(sha(source/n)==h,"source checksum: "+n)
 bins=[]
 for i in range(2):
  d=work/f"build-{i+1}";d.mkdir()
  sub=d/"source";sub.mkdir()
  for n in PINS:
   if n.endswith(".blood"):shutil.copyfile(source/n,sub/n)
  for n in ("home","tmp","cache"):(d/n).mkdir()
  env={"HOME":str(d/"home"),"TMPDIR":str(d/"tmp"),"PATH":str(cc.parent)+":/usr/bin:/bin:/usr/sbin","SDKROOT":sdk,"DEVELOPER_DIR":os.environ["DEVELOPER_DIR"],"BLOOD_TOOLCHAIN":"local","BLOOD_STD_STORE":str(tc/"std-store"),"BLOOD_CC":str(cc),"BLOOD_PKG_CACHE":str(d/"cache"),"BLOOD_OFFLINE":"1","BLOOD_NO_VERDICT_CACHE":"1","SOURCE_DATE_EPOCH":"0"}
  b=tc/"blood";need(run([b,"--version"],env,sub).strip()==profile["banner"],"compiler banner")
  run([b,"check","--offline"],env,sub)
  for eng,mode in (("vm","--dev"),("native","--dev"),("native","--release")):
   t=run([b,"--frozen","test","--engine",eng,mode,"--offline"],env,sub);need("picked=12 executed=12 passed=12 failed=0 skipped=0 refused=0" in t,"test census")
  exe=sub/"native-core";run([b,"--frozen","build","--release","--offline","-o",exe],env,sub);arm(exe)
  deps=run(["/usr/bin/otool","-L",exe],env,sub)
  for line in deps.splitlines()[1:]:
   need(line.strip().startswith(("/usr/lib/","/System/Library/")),"unexpected dynamic non-system dependency")
  t=run([Path(sys.executable),source/"verify_candidate.py","--exe",exe],env,sub);need("PORTABLE_CLI 22/22 passed" in t,"CLI coverage")
  bins.append(exe)
 # A private, component-only extraction proof. No upload/tag/release.
 archive_out=work/"component.tar.gz"
 license_path=ROOT/"LICENSE";need(sha(license_path)=="36d211c1b71c7cfd2835a4a5d9963f2d2cb72bafc827461a4a75e05f90f2e46e","project license changed")
 inputs={"native-core":bins[0],"LICENSE":license_path,"BLOOD-LICENSE":tc/"LICENSE","THIRD-PARTY-NOTICES.md":tc/"THIRD-PARTY-NOTICES.md","UNICODE-LICENSE.txt":tc/"UNICODE-LICENSE.txt"}
 with tarfile.open(archive_out,"w:gz") as tf:
  for n,p in inputs.items():tf.add(p,arcname=n,recursive=False)
 recovered=work/"extracted component with spaces";recovered.mkdir()
 with tarfile.open(archive_out) as tf:
  rows=tf.getmembers();need(len(rows)==len(inputs) and {m.name for m in rows}==set(inputs) and all(m.isfile() for m in rows),"unexpected package members")
  for m in rows:
   p=recovered/m.name
   with tf.extractfile(m) as s,p.open("xb") as f:shutil.copyfileobj(s,f)
   os.chmod(p,m.mode&0o777);need(sha(p)==sha(inputs[m.name]),"extraction checksum")
  need(os.access(recovered/"native-core",os.X_OK),"lost executable bit")
 env={"PATH":"/usr/bin:/bin:/usr/sbin","HOME":str(work/"build-1/home"),"TMPDIR":str(work/"build-1/tmp")}
 exe=recovered/"native-core";arm(exe);t=run([Path(sys.executable),source/"verify_candidate.py","--exe",exe],env,recovered);need("PORTABLE_CLI 22/22 passed" in t,"extracted CLI coverage")
 print(json.dumps({"scope":"native macOS ARM64 synthetic SongBridge component only","host":platform.machine(),"compiler":profile["banner"],"store":profile["store_sha256"],"archive":profile["archive_sha256"],"suite_runs":6,"suite_each":12,"cli_runs":3,"cli_each":22,"exe_hashes":[sha(p) for p in bins],"repeat_binary_identical":sha(bins[0])==sha(bins[1]),"extracted_sha":sha(exe),"release":False},sort_keys=True))
if __name__=="__main__":main()
