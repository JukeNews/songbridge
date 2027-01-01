"""Build one pinned native macOS ARM64 Blood 0.0.30 synthetic-only CLI."""
import hashlib,json,os,platform,shutil,subprocess,sys
from pathlib import Path
PINS={"main.blood":"2ab42206d15f0854a633f0f64abbc0c5289c1c030f180d446d985950ff67a91b","lib.blood":"c6f4f8285066ae3958848813decea3a2a635be2af938d6f25317434a38122835","package.blood":"3dede13a0e47cd8ec668fa34e1c93d7e306365e410c9de1990f5d250a99b5f45"}
ARCH="302e8fa1c7cdf15822870f8c4577eb7fd1f4796f06beedba6f545f2ac55007ed"
BANNER="blood 0.0.30 (#76630ce8, store vintage #0a10e4f8)"
def need(ok,why):
 if not ok: raise RuntimeError(why)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(args,env,cwd,timeout=300):
 r=subprocess.run([str(x) for x in args],cwd=cwd,env=env,capture_output=True,timeout=timeout)
 t=(r.stdout+r.stderr).decode("utf-8","replace");print(t,end="",flush=True)
 need(r.returncode==0,"command failed: "+str(args[0]));return t
def main():
 proof,archive,work=map(lambda p:Path(p).resolve(strict=True),sys.argv[1:4])
 need(platform.system()=="Darwin" and platform.machine()=="arm64" and os.environ.get("RUNNER_ARCH")=="ARM64","native ARM64 host required")
 trans=subprocess.run(["/usr/sbin/sysctl","-in","sysctl.proc_translated"],capture_output=True,text=True)
 need(trans.returncode==0 and trans.stdout.strip() in ("","0"),"unexpected Rosetta/translation")
 mac=proof/"blood/macos030";sys.path.insert(0,str(mac))
 from census_arm import census,native_header
 profile=json.loads((mac/"mac-profile.json").read_text())
 need(sha(archive)==ARCH and profile["archive_sha256"]==ARCH and profile["banner"]==BANNER,"profile/archive identity")
 tc=work/"toolchain";census(archive,"macos-arm64",tc,profile)
 def arm(p):
  with p.open("rb") as f:native_header(f.read(64),"macos-arm64")
  need(run(["/usr/bin/lipo","-archs",p],os.environ.copy(),p.parent).strip()=="arm64","expected thin ARM64")
 for n in ("blood","blood-dev"):
  p=tc/n;arm(p);run(["/usr/bin/codesign","--verify","--strict",p],os.environ.copy(),work)
 source=proof/"blood/songbridge_core";sub=work/"source";sub.mkdir()
 for n,h in PINS.items():
  p=source/n;need(sha(p)==h,"source pin: "+n);shutil.copyfile(p,sub/n);need(sha(sub/n)==h,"staged source pin")
 for n in ("home","tmp","cache"):(work/n).mkdir()
 cc=Path(os.environ["BLOOD_CC"]);sdk=os.environ["SDKROOT"];need(Path(sdk).is_dir(),"SDK absent")
 env={"HOME":str(work/"home"),"TMPDIR":str(work/"tmp"),"PATH":str(cc.parent)+":/usr/bin:/bin:/usr/sbin","SDKROOT":sdk,"DEVELOPER_DIR":os.environ["DEVELOPER_DIR"],"BLOOD_TOOLCHAIN":"local","BLOOD_STD_STORE":str(tc/"std-store"),"BLOOD_CC":str(cc),"BLOOD_PKG_CACHE":str(work/"cache"),"BLOOD_OFFLINE":"1","BLOOD_NO_VERDICT_CACHE":"1","SOURCE_DATE_EPOCH":"0"}
 b=tc/"blood";need(run([b,"--version"],env,sub).strip()==BANNER,"banner")
 run([b,"check","--offline"],env,sub)
 exe=sub/"native-core";run([b,"--frozen","build","--release","--offline","-o",exe],env,sub);arm(exe)
 deps=run(["/usr/bin/otool","-L",exe],env,sub)
 for line in deps.splitlines()[1:]:need(line.strip().startswith(("/usr/lib/","/System/Library/")),"unexpected non-system dependency")
 print(json.dumps({"scope":"synthetic selected CSV fixture build only","compiler":BANNER,"archive_sha256":ARCH,"store_sha256":profile["store_sha256"],"host":platform.machine(),"exe_sha256":sha(exe),"source_sha256":PINS,"release":False},sort_keys=True))
if __name__=="__main__":main()
