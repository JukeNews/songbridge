"""Build one pinned native Windows x64 Blood .30 CLI for the synthetic selected CSV gate."""
import ctypes,json,os,platform,shutil,struct,sys
from pathlib import Path
ARCH="cd2afe5aeeb4a63d72cf7800b27bb349a99b069ddbae7592852778dbf9fddbec"
BANNER="blood 0.0.30 (#29ac5249, store vintage #0a10e4f8)"
def need(ok,why):
 if not ok:raise RuntimeError(why)
def main():
 proof,archive,scratch=map(lambda p:Path(p).resolve(strict=True),sys.argv[1:4])
 need(os.name=="nt" and platform.machine().lower() in ("amd64","x86_64") and struct.calcsize("P")==8 and os.environ.get("RUNNER_ARCH")=="X64","native Windows x64 required")
 a,b=ctypes.c_ushort(),ctypes.c_ushort()
 k=ctypes.WinDLL("kernel32",use_last_error=True)
 k.GetCurrentProcess.restype=ctypes.c_void_p
 k.IsWow64Process2.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_ushort),ctypes.POINTER(ctypes.c_ushort)]
 need(k.IsWow64Process2(k.GetCurrentProcess(),ctypes.byref(a),ctypes.byref(b)) and a.value==0 and b.value==0x8664,"host is not native AMD64")
 win=proof/"blood/windows030";sys.path.insert(0,str(win))
 from run import stage,pe_x64,run,sha,PINS
 pin=json.loads((win/"full-census.json").read_text())
 need(pin["profile"]["archive_sha256"]==ARCH and pin["expected_upstream_banner"]==BANNER and sha(archive)==ARCH,"archive/profile identity")
 dest=scratch/"toolchain";stage(archive,dest,pin)
 for name in pin["profile"]["exe"]:
  p=dest/name;code="param([string]$p) $s=Get-AuthenticodeSignature -LiteralPath $p; if ($s.Status -ne 'Valid' -or !$s.TimeStamperCertificate -or $s.SignerCertificate.Subject -notmatch 'Anomaly Innovations') { exit 1 }; Write-Output 'Official signed compiler trust PASS'"
  script=scratch/"verify-signature.ps1";script.write_text(code,encoding="utf-8")
  run(["pwsh","-NoProfile","-File",script,p],os.environ.copy(),scratch)
 compiler=dest/"bin/blood.exe";pe_x64(compiler);source=proof/"blood/songbridge_core";work=scratch/"source";work.mkdir()
 for n,h in PINS.items():
  p=source/n;need(sha(p)==h,"source checksum: "+n)
  if n.endswith(".blood"):shutil.copyfile(p,work/n);need(sha(work/n)==h,"staged source checksum")
 allowed=("PATH","SystemRoot","SYSTEMROOT","WINDIR","COMSPEC","PATHEXT","INCLUDE","LIB","LIBPATH","TEMP","TMP","ProgramFiles","ProgramFiles(x86)","ProgramW6432","SYSTEMDRIVE","VSINSTALLDIR","VCINSTALLDIR","VCToolsInstallDir","WindowsSdkDir","WindowsSDKVersion","UniversalCRTSdkDir","UCRTVersion")
 env={k:v for k,v in os.environ.items() if k.upper() in {x.upper() for x in allowed}}
 for n in ("home","cache","temp"):(scratch/n).mkdir()
 env.update(HOME=str(scratch/"home"),USERPROFILE=str(scratch/"home"),LOCALAPPDATA=str(scratch/"home"),APPDATA=str(scratch/"home"),TEMP=str(scratch/"temp"),TMP=str(scratch/"temp"),BLOOD_PKG_CACHE=str(scratch/"cache"),BLOOD_TOOLCHAIN="local",BLOOD_STD_STORE=str(dest/"share/blood/std-store"),BLOOD_CC=os.environ["BLOOD_CC"],BLOOD_OFFLINE="1",BLOOD_NO_VERDICT_CACHE="1",SOURCE_DATE_EPOCH="0")
 need(run([compiler,"--version"],env,work).strip()==BANNER,"banner")
 run([compiler,"check","--offline"],env,work)
 exe=work/"native-core.exe";run([compiler,"--frozen","build","--target","x86_64-pc-windows-msvc","--release","--offline","-o",exe],env,work);pe_x64(exe)
 print(json.dumps({"scope":"native Windows x64 synthetic selected CSV fixture build only","compiler":BANNER,"archive_sha256":ARCH,"store":pin["store"],"host_machine":hex(b.value),"reported_process_machine":hex(a.value),"exe_sha256":sha(exe),"source_sha256":PINS,"release":False},sort_keys=True))
if __name__=="__main__":main()
