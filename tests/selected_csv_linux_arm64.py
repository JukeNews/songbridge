"""Build exact native Linux ARM64 Blood 0.0.30 SongBridge CLI, synthetic inputs only."""
import hashlib,json,os,platform,re,shutil,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
PINS={"main.blood":"2ab42206d15f0854a633f0f64abbc0c5289c1c030f180d446d985950ff67a91b","lib.blood":"c6f4f8285066ae3958848813decea3a2a635be2af938d6f25317434a38122835","package.blood":"3dede13a0e47cd8ec668fa34e1c93d7e306365e410c9de1990f5d250a99b5f45","verify_candidate.py":"87ff1a1ff0342972de0ac330b86faa98abfa4dfd48034391c48644fabfdf45a3"}
ARCH="db755c912a1de54152ba1cb7bebcc0cf7266356416df4f29e650df3bae96a387"
BANNER="blood 0.0.30 (#a0f93d20, store vintage #0a10e4f8)"
CENSUS="60fb933453a9d5e0dddef6c6349734ef1daa0e4cd1d1b2b02d1ecc499ffe72b6"
PROFILE="65088aa6a9e1a1806522bcd65673791bda1c25504b71d2edb6b4c20a531bb598"
PARITY="6f68731f3bd4a2f7944d21d7a47cafe2152295c301b7c938acdddc54f5502375"
def need(ok,why):
 if not ok:raise RuntimeError(why)
def sha(p):
 with Path(p).open("rb") as s:return hashlib.file_digest(s,"sha256").hexdigest()
def pin(p,h):need(p.is_file() and not p.is_symlink() and sha(p)==h,"source pin: "+p.name)
def run(args,env,cwd,timeout=300):
 r=subprocess.run([str(x) for x in args],cwd=cwd,env=env,capture_output=True,timeout=timeout)
 t=(r.stdout+r.stderr).decode("utf-8","replace");print(t,end="",flush=True)
 need(r.returncode==0,"command failed: "+str(args[0]));return t
def main():
 proof,archive,work=map(lambda p:Path(p).resolve(strict=True),sys.argv[1:4])
 need(platform.system()=="Linux" and platform.machine()=="aarch64" and struct.calcsize("P")==8 and not sys.flags.optimize and os.environ.get("RUNNER_ARCH")=="ARM64","native Linux ARM64 host required")
 mac=proof/"blood/macos030";pin(mac/"census_arm.py",CENSUS);sys.path.insert(0,str(mac))
 from census_arm import census,native_header
 def arm(p):
  with p.open("rb") as f:header=native_header(f.read(64),"linux-arm64")
  need(header["machine"]==183 and header["format"]=="ELF64","ELF AArch64 required")
 # Inspect actual Python executable, not uname alone.
 arm(Path("/proc/self/exe"))
 p=HERE/"selected_csv_linux_arm64_profile.json";pin(p,PROFILE)
 profile=json.loads(p.read_text())
 need(sha(archive)==ARCH and profile["archive_sha256"]==ARCH and profile["banner"]==BANNER and profile["store_files"]==39,"profile/archive identity")
 tc=work/"toolchain";census(archive,"linux-arm64",tc,profile)
 for n in ("blood","blood-dev"):arm(tc/n)
 source=proof/"blood/songbridge_core";sub=work/"source";sub.mkdir()
 for n,h in PINS.items():
  p=source/n;pin(p,h)
  if n.endswith(".blood"):shutil.copyfile(p,sub/n);pin(sub/n,h)
 pin(HERE/"selected_csv_parity.mjs",PARITY)
 for n in ("home","tmp","cache"):(work/n).mkdir()
 cc=Path(os.environ["BLOOD_CC"]);need(cc.is_absolute() and cc.is_file(),"Clang absent")
 env={"HOME":str(work/"home"),"TMPDIR":str(work/"tmp"),"PATH":str(cc.parent)+":/usr/bin:/bin","BLOOD_TOOLCHAIN":"local","BLOOD_STD_STORE":str(tc/"std-store"),"BLOOD_CC":str(cc),"BLOOD_PKG_CACHE":str(work/"cache"),"BLOOD_OFFLINE":"1","BLOOD_NO_VERDICT_CACHE":"1","SOURCE_DATE_EPOCH":"0"}
 need(run([cc,"-dumpmachine"],env,sub).strip().startswith("aarch64"),"Clang is not native AArch64")
 b=tc/"blood";need(run([b,"--version"],env,sub).strip()==BANNER,"banner")
 need(run([b,"check","--offline"],env,sub).strip()=="ok: check","compiler check")
 for engine,mode in (("vm","--dev"),("native","--dev"),("native","--release")):
  t=run([b,"--frozen","test","--engine",engine,mode,"--offline"],env,sub)
  need("picked=12 executed=12 passed=12 failed=0 skipped=0 refused=0" in t,"suite census")
 exe=sub/"native-core";run([b,"--frozen","build","--release","--offline","-o",exe],env,sub);arm(exe)
 dyn=run(["/usr/bin/readelf","-dW",exe],env,sub)
 deps=re.findall(r"\(NEEDED\).*?Shared library: \[([^\]]+)\]",dyn)
 need("libc.so.6" in deps and set(deps)<={"libc.so.6","libm.so.6","libgcc_s.so.1","libdl.so.2","libpthread.so.0","librt.so.1","libatomic.so.1"} and "(RPATH)" not in dyn and "(RUNPATH)" not in dyn,"non-system dependency")
 hdr=run(["/usr/bin/readelf","-lW",exe],env,sub)
 interp=re.findall(r"Requesting program interpreter: ([^\]]+)\]",hdr)
 need(len(interp)==1 and interp[0] in ("/lib/ld-linux-aarch64.so.1","/lib64/ld-linux-aarch64.so.1","/lib/aarch64-linux-gnu/ld-linux-aarch64.so.1"),"wrong interpreter")
 digest=sha(exe)
 t=run([Path(sys.executable),source/"verify_candidate.py","--exe",exe],{"PATH":"/usr/bin:/bin","HOME":str(work/"home"),"TMPDIR":str(work/"tmp")},sub)
 need("PORTABLE_CLI 22/22 passed" in t,"original native CLI cases")
 for n,h in PINS.items():
  pin(source/n,h)
  if n.endswith(".blood"):pin(sub/n,h)
 need(sha(exe)==digest,"native binary changed")
 print(json.dumps({"scope":"synthetic selected CSV fixture build; actual native ARM64 component tests, no provider or release","compiler":BANNER,"compiler_sha256":profile["members"]["blood"]["sha256"],"archive_sha256":ARCH,"store_sha256":profile["store_sha256"],"host":platform.machine(),"suite_runs":3,"suite_each":12,"baseline_cli":22,"exe_sha256":digest,"source_sha256":PINS,"parity_script_sha256":PARITY,"system_dependencies":deps,"release":False},sort_keys=True))
if __name__=="__main__":main()
