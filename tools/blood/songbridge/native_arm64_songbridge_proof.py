"""Standalone native Windows ARM64 SongBridge Blood 0.0.28 qualification.
Modeled self-tests are not native Windows execution. Isolated experimental proof only.
"""
from __future__ import annotations
import hashlib,json,os,re,shutil,struct,subprocess,sys,tempfile,urllib.request,zipfile,time,types,io
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
REPO="JukeNews/songbridge"
PARENT="e4f87bc10b9942c972046fb505814b39848ddc1a"
PARENT_TREE="9f1c50aa35b958615846f4984646c4dddb327163"
MAIN="36965367b6136c571a9c7df3acc9012c81fc842d"
BRANCH="verify/songbridge-native-arm64-028"
WORKFLOW=".github/workflows/blood-songbridge-native-arm64-proof.yml"
SCRIPT="tools/blood/songbridge/native_arm64_songbridge_proof.py"
TARGET="aarch64-pc-windows-msvc"
ARM=0xAA64
X64=0x8664
CAP=16777216
ROWCAP=50000
PRODUCT="songbridge_core-windows-arm64.exe"
PACKAGE="SongBridge-Blood-0.0.28-Windows-native-ARM64-RC.zip"
PORTABLE_ORACLE="58ef6fa67c745ee4ec64138dec7083a78111fe814a3402894bd2f5015da90c61"
PORTABLE_FULL_ORACLE="e1d914b6ae0781de1ed1935a33cd039d912367b5bdde2398948a5c30c95b9bf1"
PEER_ORACLE="3f00e85a9a04b3bc0f397f54868b1c79fe0b77ebe65d44a72b6b2e5c53d27491"
STORE_EXPECTED={"files":31,"bytes":173197749,"proof_files":22,"sha256":"15e3784c1d7cfc9f69f74c7c8b9c4c44d11491e0fe038a0eea5667a346c59698"}
ARCHIVE_SHA="096ab95093b94792736121437f43f5eed7a240d14030196c126db79dd1f6aa0b"
ARCHIVE_SIZE=129425723
COMPILER_SHA="e2a1d678905cff4d0b4b49f8431a51142958643cea372db82a0faef96617b911"
COMPILER_BANNER="blood 0.0.28 (#905363dd, store vintage #b6a0044a)"
URL="https://github.com/anomalyco/blood/releases/download/v0.0.28/blood-0.0.28-windows-x86_64.zip"
NOTICES={
"LICENSE":"b1fe69afe2f6fe0884efc8936dab69bbdf3a319b3828a965ee1304fbd6a60021",
"THIRD-PARTY-NOTICES.md":"64e61d840d0c7d7ed629eccf392f2845a9e1ab32f03d3ea94bc3eb0575fc179d",
"UNICODE-LICENSE.txt":"e7a93b009565cfce55919a381437ac4db883e9da2126fa28b91d12732bc53d96"}
PURE={"load-config-absent","load-config-older-than-CHPE-field","no-CHPE-pointer-in-declared-load-config"}
RUNTIME={"kernel32.dll","ntdll.dll","vcruntime140.dll","vcruntime140_1.dll","ucrtbase.dll",
"api-ms-win-core-synch-l1-2-0.dll","api-ms-win-crt-environment-l1-1-0.dll","api-ms-win-crt-heap-l1-1-0.dll",
"api-ms-win-crt-locale-l1-1-0.dll","api-ms-win-crt-math-l1-1-0.dll","api-ms-win-crt-runtime-l1-1-0.dll",
"api-ms-win-crt-stdio-l1-1-0.dll","api-ms-win-crt-string-l1-1-0.dll","api-ms-win-crt-convert-l1-1-0.dll"}
ALLOWED={"PATH","PATHEXT","SystemRoot","WINDIR","SystemDrive","ComSpec","ProgramFiles","ProgramFiles(x86)","ProgramW6432","INCLUDE","LIB","LIBPATH","VSINSTALLDIR","VCINSTALLDIR","VCToolsInstallDir","WindowsSdkDir","WindowsSDKVersion","UniversalCRTSdkDir","UCRTVersion","VSCMD_ARG_TGT_ARCH","VSCMD_ARG_HOST_ARCH"}
PARENT_FILES={'.github/workflows/blood-core-candidate.yml': ('e192e9d938a10082d46be0d5b00f8f2e9c3bdfde', 'df750e7034e92924b3900dff459488a77937acb6e4f1e1c1d4b23691f22e031b', 4822), '.github/workflows/blood-songbridge-windows.yml': ('9492c78b208b41c91ee5c7dbbc9206452bfb6fcc', '896225a24c201aa9bfe801e93460a5f3c82b75a1d76a9157d3cdbac555801930', 1659), '.gitignore': ('3948309991080cfb3e9517ac9c284400b23005fc', 'ff950e0a43063ef60660e87902ecfce6b25de9bc8ac851f714bbb8af79492cbf', 32), 'LICENSE': ('86334f69ee03d5d95527cd839a2abf23576b7f09', '36d211c1b71c7cfd2835a4a5d9963f2d2cb72bafc827461a4a75e05f90f2e46e', 5183), 'README.md': ('9e2bb9a542e0f948141f0e65555b4d4bc5965b1d', '34d729b37bcd977593cfb2307c4992332746489a9a31ee6e1da4bd34a12d39b6', 4371), 'blood/songbridge_core/.gitignore': ('5311c248dcdd1b822c69fde30d6a623fbed781b9', '0baf5fc3bb69e0f9c01b3bb9d3f415c3b4805c8ce8bb3d0e23b70f1648396980', 69), 'blood/songbridge_core/README.md': ('361c2b2deeda6a804d71f774b23cc4fd313e150a', '6ca743a81b9b95189ece2b629583ac922578b8737a2bb8ee614e8f51258c01f3', 3116), 'blood/songbridge_core/lib.blood': ('065a602b83d915a01902ca3e397145e482489d6d', 'c6f4f8285066ae3958848813decea3a2a635be2af938d6f25317434a38122835', 5290), 'blood/songbridge_core/main.blood': ('98d93c52266f4a77d5e8bd92b77f254e65425512', '2ab42206d15f0854a633f0f64abbc0c5289c1c030f180d446d985950ff67a91b', 6986), 'blood/songbridge_core/package.blood': ('078746b97620d794b4d361139bf529e75fe36f28', '3dede13a0e47cd8ec668fa34e1c93d7e306365e410c9de1990f5d250a99b5f45', 79), 'blood/songbridge_core/verify_candidate.py': ('533ecd3bdc11b83ee0ae0d372bcf8e5074a2d200', '87ff1a1ff0342972de0ac330b86faa98abfa4dfd48034391c48644fabfdf45a3', 3364), 'index.html': ('db7efa753cf5e3d2ae0b2f3c7f0f78840ce8f1e7', '7a64c77aa41e825f28267e0d221ff9b0a0782bbf20d2859c10ba754c5d40855f', 70983), 'package.json': ('b6d6e3930a26e35783c4d3fe112bcf99393e6ecf', '938c4749bf199d33dceaf4f155fcc2e993d07cc16750f24f07f16a9fb9682721', 271), 'tests/songbridge.test.mjs': ('6b23dff5b538f28ee73848041d89e275e7ae3941', '729780dc63072014c8519eb657ab5fed43610cb5ca52de38d57801d192bcedaa', 8738), 'tools/blood/shared/engine/pack_source.py': ('2a9667252db982bbb138d7d30041fbbe100b6357', 'e6f3c17dfd8d899b8ae87784994bb8a56481e91931d238a3a263628f1548854a', 3347), 'tools/blood/shared/engine/run_windows_component.py': ('cdee063229c01d026d51e5d887add5d5e4edbc81', '2179d97031365f11237e749baf5d08ec9bc92e9f1b54ab6c10e5be7b62f51d85', 18045), 'tools/blood/shared/engine/source_profiles.json': ('6b003afe14426760847cb99c3c6a68d25e5db45c', '0bd97c0b6c9a8c257ff907039a2ea5fa23527b3ce0b8638ac89678a5cd9f73b7', 4917), 'tools/blood/shared/engine/windows_component_gate.py': ('ebda92bf68ee7c2c1d97f955c39707521482fe7b', '30ac7cd875f71f25acf3abab19710df4920975d9c47a381c7bf12fc9d8dbc3d9', 9546), 'tools/blood/shared/engine/windows_component_hooks.py': ('c3487f7c6f1df389f85cf248455bb319a903ea41', 'f77fd8a60ffec95d46b12069e6adf142b1f194fdff3ffc9bf5b91ee842475bad', 3828), 'tools/blood/shared/windows/README.md': ('7ee4ed9efd85a230e6ae74a1f80b060a163894c3', '22dcf2dcc3baa18cc641423c78fef7d573df8053d05053ba17e94f8c6d5d022b', 9219), 'tools/blood/shared/windows/UPSTREAM-MIT.txt': ('66aed1269d38e8aa2c090fbe20c52775e0fa9b32', 'b1fe69afe2f6fe0884efc8936dab69bbdf3a319b3828a965ee1304fbd6a60021', 1064), 'tools/blood/shared/windows/example/run-hosted.ps1': ('507e15bee8164ba5a8b36e3d1996e93f9c125231', 'b23f4221d0e6ace6aec7a05fb110216f4cdb9ab8b44845afdd5ee61c8612607c', 3756), 'tools/blood/shared/windows/oracle.py': ('41470de60710a9d45dbfb3c274829bdcc27def2f', '83ac24ca5707c01b046f84c32e767373f2335b7502d0935263a324185456e89e', 1039), 'tools/blood/shared/windows/pe_probe.py': ('6331cf29e1e5e362510018f0e2561217bf101e34', 'd7be789fff9b3d47cc5b3a2ec03e93c7d070e69f0137e1fa888ee918247dd953', 7141), 'tools/blood/shared/windows/pins-windows.json': ('424f194f15404006a5bdf2feb518baec26a9a85c', 'c22c80da6403973b8aa6efa365e68879ca2a69f0e58dbf3ef0f6f1bdbbe2e18a', 3359), 'tools/blood/shared/windows/source/main.blood': ('ee7511d1c88cefbb7b5ed58c3fc4b24e881d0812', '31df6f196d6970a090e615985ad39e8c14d481df32aef06b387fc89d091929c6', 5466), 'tools/blood/shared/windows/source/package.blood': ('41417b4b8354d746c218b15d79a3fe3519017561', '13046fdb93d1eeb4d29a362445b2c40aae987d219a5d427c0caad7f15fddf4e2', 83), 'tools/blood/shared/windows/stage_archive.py': ('74a312cf210389df3eb4917038e786bfd93a04cb', 'c75ba1f6cd11c2289af0c4dcf1ba6ad1ebe89a56c54ee340159e3ee6c7c69533', 3215), 'tools/blood/shared/windows/win_observe.py': ('447d8bd32da91f49dbb5e1dabe1c262607d4b49a', '6fae5cfa6be645d4a861e4e8e0f5facfab04aa3e162d0222633b0d3d3ce28bbc', 6452), 'tools/blood/shared/windows/windows_gate.py': ('29856716c38fd7057b91afc803db55cfe068b489', 'b37590d0563714ea515fad3a7afd0d536c5955e5c53495d6a89dc787becbec76', 7162), 'tools/blood/songbridge/live_stdin.py': ('1f91a4efbad658ed6ff2696a58925e5f40edf8c2', 'bf032fa3709e13d51f702eac33199c3289d426129201c79f258ab047a554dd3f', 4540), 'tools/blood/songbridge/peer34-lock.json': ('9abd6108d164da1d1f970bdef8bbc0bb00838322', '91854df61ef4d6880e068de517130f109a0bb3555c5bf73ca3dff237dc8d89f7', 16445), 'tools/blood/songbridge/r3-source-lock.json': ('ac5b90168eae8810b0a59ca2eee7a9f704b3520d', '8744a0e53f7da29c166c8bd63cda7ee0703dd448a03f9263fc6ab81c87c789ca', 1904), 'tools/blood/songbridge/run-song-hosted.ps1': ('39469f634861b9c54a57199e19e4fbd78d6dfbe6', 'f83658346a77c3d9313af79b1c08b9fa31e00fa6ecac9287dc7e7f749550e7b0', 3331), 'tools/blood/songbridge/run_song_windows_component.py': ('576e2b104b817f3d56e8840ed14ecdde7ce0de9d', '4a324c67a4c15f951a0ae6a6e564dffef8a3a21c86a8b99730f17ab9936b17c6', 13831), 'tools/blood/songbridge/song_windows_gate.py': ('1cecb29f8b026f9c7f8d5392a97836401fc9cd53', '6d8bec8de9938c0345c0ceabf7ed243833c84b546128c6aec477c9fddf775bf5', 10421), 'tools/blood/songbridge/win_observe-song-stdin-proposed.py': ('3deb946b1ea006de10d6f3393bdb365a76c8a523', '834c4fd10f7c8b217b785358c14bb3133f358e45d3a685187d6792e364a8b738', 6906), 'tools/blood/songbridge/windows_entrypoints.py': ('96110b5918c598d45a6c829a41560892fd29f89c', '179f76f14136ea73cb793822ccb7164adb9f4af9478edd8bb547dddb29d06a21', 3351), 'update_check.py': ('8d7405d8efb5ec52d48efa00941f07604c32bbee', '389844255108d205cc9258eff999f4f2c79f50fe0c59637aed8f0a9a0e306850', 4153)}
SOURCE_DIR="blood/songbridge_core/"
SONG_DIR="tools/blood/songbridge/"
SHARED_DIR="tools/blood/shared/windows/"
SOURCES={n:PARENT_FILES[SOURCE_DIR+n][1] for n in ("main.blood","lib.blood","package.blood")}
FIXTURES=(SOURCE_DIR+"verify_candidate.py",SONG_DIR+"peer34-lock.json",SONG_DIR+"r3-source-lock.json",SONG_DIR+"song_windows_gate.py",SONG_DIR+"live_stdin.py",SONG_DIR+"windows_entrypoints.py")
HELPERS=tuple(SHARED_DIR+n for n in ("pe_probe.py","win_observe.py","stage_archive.py","pins-windows.json"))+(SONG_DIR+"win_observe-song-stdin-proposed.py",)
SELECTED=("LICENSE",)+tuple(SOURCE_DIR+n for n in SOURCES)+FIXTURES+HELPERS
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def hashfile(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def canonical(obj):return (json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False)+"\n").encode("ascii")
def native_int(v,n):return type(v) is int and v==n
def pure(im,digest):
    need(native_int(im["machine"],ARM) and im["format"]=="PE32+" and im["dll"] is False,"not an ARM64 EXE")
    need(im["hybrid_evidence"] in PURE and im["dynamic_reloc_table_present"] is False,"hybrid or dynamic relocation evidence")
    need(im["sha256"]==digest,"PE digest mismatch")
def observed_record(res,digest,out,err):
    im=res["image"];a=res["architecture"];pure(im,digest)
    need(res["actual_image_matches"] is True and res["process_executed"] is True,"actual child not executed/pinned")
    need(native_int(a["artifact_machine"],ARM) and native_int(a["host_machine"],ARM) and native_int(a["reported_process_machine"],0),"actual child/host not native ARM64")
    need(a["route"]=="windows-arm64-abi-observation-held" and a["native_arm64_qualified"] is False and a["execution_verified"] is False,"unexpected base observer scope")
    rc=res["rc"];need(type(rc) is int and 0<=rc<=0xffffffff,"invalid child status")
    return {"rc":rc,"stdout_sha256":sha(out),"stderr_sha256":sha(err),"image_sha256":digest,
            "artifact_machine":im["machine"],"host_machine":a["host_machine"],"process_machine":a["reported_process_machine"],"actual_image_matches":True,"process_executed":True}
def direct_imports(path,allow_song_ws=False):
    b=path.read_bytes()
    def u(o,n):
        need(0<=o and o+n<=len(b),"truncated PE field");return int.from_bytes(b[o:o+n],"little")
    pe=u(0x3c,4);need(b[pe:pe+4]==b"PE\0\0","invalid PE")
    n=u(pe+6,2);sz=u(pe+20,2);o=pe+24
    need(u(o,2)==0x20b and sz>=112,"not PE32+")
    dirs=u(o+108,4);need(dirs*8<=sz-112,"PE directories out of range")
    t=o+sz;sec=[(u(t+40*i+12,4),u(t+40*i+20,4),u(t+40*i+16,4)) for i in range(n)]
    def at(rva,size):
        matches=[raw+rva-va for va,raw,count in sec if va<=rva and rva-va+size<=count]
        need(len(matches)==1,"unmapped/ambiguous PE RVA");x=matches[0];u(x,size) if size<=8 else need(x+size<=len(b),"truncated PE extent")
        return x
    def directory(i):return (u(o+112+8*i,4),u(o+116+8*i,4)) if i<dirs else (0,0)
    need(directory(13)==(0,0) and directory(14)==(0,0) and directory(4)==(0,0),"delay imports, CLR or signature outside this artifact gate")
    rva,size=directory(1);need(rva>0 and size>=20 and size<=65536,"unexpected import directory")
    pos=at(rva,size);names=[];ended=False;ws_ordinals=[]
    for off in range(pos,pos+size-19,20):
        if b[off:off+20]==b"\0"*20:ended=True;break
        name_rva=u(off+12,4);name_pos=at(name_rva,1);end=b.find(b"\0",name_pos,name_pos+256)
        need(end>name_pos,"bad PE import DLL name")
        name=b[name_pos:end].decode("ascii").lower();need(re.fullmatch(r"[a-z0-9_.-]+\.dll",name) is not None,"invalid DLL name")
        need(at(name_rva,end-name_pos+1)==name_pos,"unbacked import name")
        names.append(name)
        if name=="ws2_32.dll":
            # Existing verified Blood .28 SongBridge x64 PE already statically links
            # these four exact ordinal entries. This is dependency evidence only,
            # never execution of networking or a network/security seal.
            need(allow_song_ws is True,"unexpected Winsock import in native C preflight")
            thunk=u(off,4) or u(off+16,4)
            need(thunk!=0,"missing historical runtime import thunk")
            terminated=False
            for j in range(5):
                value=u(at(thunk+8*j,8),8)
                if value==0:terminated=True;break
                need(value & 0x8000000000000000!=0 and value & 0x7fffffffffff0000==0,"named or malformed Winsock import outside existing dependency evidence")
                ws_ordinals.append(value&0xffff)
            need(terminated and len(ws_ordinals)==4 and sorted(ws_ordinals)==[3,10,21,111],"unexpected Winsock ordinal set outside exact historical component linkage")
    need(ended and names and len(set(names))==len(names),"unterminated or duplicate import entries")
    unexpected=[n for n in names if n not in RUNTIME and re.fullmatch(r"api-ms-win-crt-[a-z0-9-]+\.dll",n) is None and not (allow_song_ws is True and n=="ws2_32.dll" and sorted(ws_ordinals)==[3,10,21,111])]
    need(not unexpected and "kernel32.dll" in names,"unexpected direct DLL imports: "+repr(unexpected))
    return sorted(names),sorted(ws_ordinals)

def llvm_printed_tokens(line):
    """LLVM22 Command::Print / sys::printArg: quoted args escape backslash, quote and dollar."""
    tokens=[];i=0
    while i<len(line):
        if line[i].isspace():i+=1;continue
        if line[i]=='"':
            i+=1;buf=[]
            while i<len(line) and line[i]!='"':
                if line[i]=='\\':
                    i+=1;need(i<len(line) and line[i] in ('"','\\','$'),"unexpected LLVM quoted escape")
                buf.append(line[i]);i+=1
            need(i<len(line) and line[i]=='"',"unterminated LLVM argument");i+=1
            need(i==len(line) or line[i].isspace(),"ambiguous LLVM token boundary")
            tokens.append("".join(buf));continue
        j=i
        while i<len(line) and not line[i].isspace(): i+=1
        tokens.append(line[j:i])
    return tokens
def dry_plan(raw,clang,lld):
    """Check actual executable and target switches, not incidental arm64 path spellings."""
    import ntpath
    need(len(raw)<=64*1024,"unexpectedly large Clang dry plan")
    def path(s):return ntpath.normcase(ntpath.normpath(str(s)))
    commands=[llvm_printed_tokens(line.strip()) for line in raw.decode("utf-8","strict").splitlines() if line.lstrip().startswith('"')]
    need(len(commands)==2 and all(commands),"expected exactly one cc1 and one link command")
    cc,link=commands
    need(ntpath.isabs(cc[0]) and path(cc[0])==path(clang) and cc.count("-cc1")==1,"wrong Clang cc1 executable")
    need(cc.count("-triple")==1 and cc.index("-triple")+1<len(cc),"missing/duplicate cc1 target")
    triple=cc[cc.index("-triple")+1]
    need(re.fullmatch(r"aarch64-pc-windows-msvc(?:[0-9]+(?:\.[0-9]+)*)?",triple,re.I) is not None,"cc1 target is not plain Windows AArch64 MSVC")
    # LLVM22 on Windows actually prints the absolute sibling without ".exe".
    # Admit exactly that spelling, never a PATH lookup or another executable.
    shown=link[0];want=str(lld)
    need(ntpath.isabs(shown) and ntpath.isabs(want) and ntpath.basename(want).lower()=="lld-link.exe","wrong lld-link absolute path")
    suffix=ntpath.splitext(shown)[1].lower()
    need(suffix in ("",".exe"),"wrong lld-link executable suffix")
    candidate=shown+".exe" if not suffix else shown
    need(path(candidate)==path(want),"wrong lld-link executable")
    if sys.platform=="win32":
        # The extensionless spelling is only accepted if it cannot denote a
        # different existing file. Check the actual known sibling on disk.
        need(bool(suffix) or not Path(shown).exists(),"ambiguous extensionless linker file")
        expected=Path(want).resolve(strict=True);resolved=Path(candidate).resolve(strict=True)
        need(expected.is_file() and resolved.is_file() and resolved.samefile(expected),"wrong resolved pinned linker file")
    machines=[s.lower() for s in link[1:] if re.match(r"^[-/]machine:",s,re.I)]
    need(len(machines)==1 and machines[0] in ("/machine:arm64","-machine:arm64"),"missing/ambiguous/non-native linker machine switch")
    return {"cc1_triple":triple,"linker_machine":"ARM64","linker_printed_token":shown,"resolved_lld_candidate":candidate,"actual_dry_plan_sha256":sha(raw),"commands":len(commands)}

def selftest():
    from copy import deepcopy
    im={"machine":ARM,"format":"PE32+","dll":False,"hybrid_evidence":"load-config-absent","dynamic_reloc_table_present":False,"sha256":"a"*64}
    x={"image":im,"architecture":{"artifact_machine":ARM,"host_machine":ARM,"reported_process_machine":0,"route":"windows-arm64-abi-observation-held","native_arm64_qualified":False,"execution_verified":False},"actual_image_matches":True,"process_executed":True,"rc":0}
    need(native_int(observed_record(x,"a"*64,b"",b"")["rc"],0),"valid modeled tuple rejected")
    mutations=[("image","machine",X64),("image","machine",0xA641),("image","machine",0xA64E),("image","hybrid_evidence","CHPE-metadata-present"),("image","dynamic_reloc_table_present",True),("image","sha256","b"*64),("image","dll",True),("architecture","host_machine",X64),("architecture","reported_process_machine",X64),("architecture","reported_process_machine",False),("architecture","native_arm64_qualified",True),("architecture","execution_verified",True),("architecture","artifact_machine",X64),(None,"process_executed",False),(None,"actual_image_matches",False),(None,"rc",False)]
    for key,field,value in mutations:
        y=deepcopy(x);(y if key is None else y[key])[field]=value
        try:observed_record(y,"a"*64,b"",b"")
        except RuntimeError:continue
        raise RuntimeError("invalid modeled receipt accepted: "+field)
    print("PASS modeled tuple admission only: 1 valid, "+str(len(mutations))+" rejected; no Windows execution",flush=True)

def run(args,cwd,env,timeout=180):
    return subprocess.run([str(x) for x in args],cwd=cwd,env=env,capture_output=True,timeout=budget(timeout))
def checked(args,cwd,env,label,timeout=180):
    r=run(args,cwd,env,timeout)
    if r.returncode!=0:
        print("FAIL",label,"exit",r.returncode,(r.stdout+r.stderr)[-12000:].decode("utf-8","replace"),flush=True)
        raise RuntimeError(label+" exit "+str(r.returncode))
    return r
def fresh_env(tmp):
    allowed={s.upper() for s in ALLOWED}
    env={k:v for k,v in os.environ.items() if k.upper() in allowed}
    home=tmp/"home";cache=tmp/"cache";scratch=tmp/"tmp"
    for p in (home,home/"local",home/"roaming",cache,scratch):p.mkdir()
    env.update(HOME=str(home),USERPROFILE=str(home),LOCALAPPDATA=str(home/"local"),APPDATA=str(home/"roaming"),TEMP=str(scratch),TMP=str(scratch),TMPDIR=str(scratch),BLOOD_CACHE_DIR=str(cache),BLOOD_OFFLINE="1",BLOOD_NO_VERDICT_CACHE="1",BLOOD_CPU="generic",BLOOD_JOBS="2")
    return env
def env_value(env,name,default=""):
    matches=[v for k,v in env.items() if k.upper()==name.upper()]
    need(len(matches)<=1,"duplicate case-insensitive environment key")
    return matches[0] if matches else default
def product_env(env):
    allowed={s.upper() for s in ("SystemRoot","WINDIR","SystemDrive","ComSpec","ProgramFiles","ProgramFiles(x86)","ProgramW6432","PATHEXT","TEMP","TMP")}
    e={k:v for k,v in env.items() if k.upper() in allowed}
    root=env_value(env,"SystemRoot");need(bool(root),"SystemRoot unavailable")
    e["PATH"]=str(Path(root)/"System32")+os.pathsep+root
    return e
def obtain_seed(path):
    class HTTPSOnly(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,req,fp,code,msg,headers,newurl):
            need(newurl.startswith("https://"),"non-HTTPS seed redirect")
            return super().redirect_request(req,fp,code,msg,headers,newurl)
    req=urllib.request.Request(URL,headers={"User-Agent":"SongBridge-isolated-Blood-native-target-proof"})
    h=hashlib.sha256();count=0
    with urllib.request.build_opener(HTTPSOnly).open(req,timeout=90) as r,path.open("xb") as f:
        while True:
            b=r.read(1024*1024)
            if not b:break
            count+=len(b);need(count<=ARCHIVE_SIZE,"archive exceeds pinned byte count");h.update(b);f.write(b)
    need(count==ARCHIVE_SIZE and h.hexdigest()==ARCHIVE_SHA,"official archive identity differs")

DEADLINE=None
def budget(max_seconds):
    if DEADLINE is None:return max_seconds
    remaining=DEADLINE-time.monotonic()
    need(remaining>=1,"global proof deadline exhausted")
    return max(1,min(max_seconds,int(remaining)))
def no_link_file(p):
    need(p.is_file() and not p.is_symlink() and p.resolve(strict=True)==p.absolute(),"unexpected linked or missing input: "+p.name)
def read_exact(p,pin):
    no_link_file(p);b=p.read_bytes();need(sha(b)==pin,"input SHA mismatch: "+p.name);return b
def git_at(root,*args):
    r=subprocess.run(["git","-C",str(root),*args],capture_output=True,check=True,timeout=budget(30))
    return r.stdout.decode("ascii").strip()
def git(*args):return git_at(ROOT,*args)
def write_bytes(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("xb") as f:f.write(data)
def checked_tree(root,manifest):
    for n,h in sorted(manifest.items()):read_exact(root/n,h)
def package_zip(packet,files):
    need(len(files)==len(set(files)) and all(n and "/" not in n and "\\" not in n and ":" not in n for n in files),"unsafe component package membership")
    entries=dict(files)
    entries["SHA256SUMS.txt"]="".join(sha(b)+"  "+n+"\n" for n,b in sorted(entries.items())).encode("ascii")
    with zipfile.ZipFile(packet,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for n,b in sorted(entries.items()):
            zi=zipfile.ZipInfo(n,date_time=(2026,12,30,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;zi.external_attr=0o100644<<16
            z.writestr(zi,b)
    return entries
def store_snapshot(root):
    need(root.is_dir() and not root.is_symlink(),"standard store missing")
    rows=[];proofs=0;total=0
    for p in sorted(root.rglob("*"),key=lambda x:x.relative_to(root).as_posix()):
        need(not p.is_symlink() and p.resolve(strict=True)==p.absolute(),"nonordinary standard store member")
        if p.is_dir():continue
        need(p.is_file(),"unexpected standard store item")
        name=p.relative_to(root).as_posix()
        isproof=re.match(r"^k2-std/[0-9a-fA-F]+/proofs/",name) is not None
        before=p.stat();h=hashfile(p);after=p.stat()
        need(before.st_size==after.st_size and before.st_mtime_ns==after.st_mtime_ns,"standard store changed during snapshot")
        rows.append([name,before.st_size,h,str(before.st_mtime_ns) if isproof else None])
        proofs+=int(isproof);total+=before.st_size
    need(proofs==22 and len(rows)>22 and total>0,"official standard store proof/file census differs")
    return {"files":len(rows),"bytes":total,"proof_files":proofs,"sha256":sha(canonical(rows))}


PORTABLE_LABELS=(
 ("header-only bytes","stdin"),("known quoting/formula/UTF8/default bytes","stdin"),
 ("regular file exact bytes","file"),("stdin exact 16 MiB","stdin"),("stdin cap+1","stdin"),
 ("file exact 16 MiB","file"),("file cap+1","file"),("UTF8 exact byte cap","stdin"),
 ("UTF8 cap+1 bytes","stdin"),("exact 50k rows","stdin"),("row cap+1 stdin","stdin"),
 ("row cap+1 file","file"),("nested metadata does not count as rows","stdin"),
 ("malformed stdin","stdin"),("malformed file","file"),("wrong type stdin","stdin"),
 ("wrong type file","file"),("UTF8 invalid stdin","stdin"),("UTF8 invalid file","file"),
 ("duration overflow stdin","stdin"),("duration overflow file","file"),("missing file","missing"))
FIELDS=("exit","stdout_bytes","stdout_sha256","stderr_bytes","stderr_sha256")
HEADER=b"Title,Artist,Album,Duration,Spotify URL"
EMPTY=b"0 tracks, 0 Spotify batch(es) of up to 50, total 0:00\n"
OVER=b"SongBridge: stdin exceeds the 16777216-byte input limit.\n"
UNICODE_INPUT=json.dumps([{"title":"Árbol 車","artist":"Artist"}],ensure_ascii=False).encode("utf-8")
UNICODE_OUT=HEADER+b"\n"+"Árbol 車,Artist,,0:00,".encode("utf-8")
UNICODE_ERR=b"1 tracks, 0 Spotify batch(es) of up to 50, total 0:00\n"
UNICODE_DIR="Taller con espacio, Ñ y 車"
UNICODE_NAME="Álbum de prueba 車.json"
def compact(obj):return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def output_tuple(rc,out,err):
    need(type(rc) is int and rc in (0,1) and type(out) is bytes and type(err) is bytes,"unexpected actual CSV process result")
    need(len(out)<=2*1024*1024 and len(err)<=65536 and (rc==0 and bool(out) or rc==1 and not out and bool(err)),"unexpected raw CLI output size or rejection emitted CSV")
    return {"exit":rc,"stdout_bytes":len(out),"stdout_sha256":sha(out),"stderr_bytes":len(err),"stderr_sha256":sha(err)}
def select_bytes(root):
    root=root.resolve(strict=True)
    data={}
    for n in SELECTED:
        need(n in PARENT_FILES,"unsealed source member")
        gitpin,h,size=PARENT_FILES[n]
        b=read_exact(root/n,h)
        need(len(b)==size and hashlib.sha1(b"blob "+str(len(b)).encode("ascii")+b"\0"+b).hexdigest()==gitpin,"source path Git identity differs: "+n)
        data[n]=b
    return data
def actual_tree_rows(root,ref):
    rows={}
    for line in git_at(root,"ls-tree","-r","--full-tree",ref).splitlines():
        mode,kind,rest=line.split(" ",2);h,n=rest.split("\t",1)
        need(mode=="100644" and kind=="blob" and n not in rows and re.fullmatch(r"[0-9a-f]{40}",h) is not None,"nonregular, duplicate or malformed Git tree member")
        rows[n]=h
    return rows
def verify_checkout():
    head=git("rev-parse","HEAD")
    need(head==os.environ["GITHUB_SHA"] and re.fullmatch(r"[0-9a-f]{40}",head) is not None and git("rev-parse","HEAD^")==PARENT and git("rev-parse",PARENT+"^{tree}")==PARENT_TREE,"unexpected source proof branch parent/head/tree")
    need(git("rev-list","--parents","-n","1",head)==head+" "+PARENT,"proof commit must have exactly one pinned parent")
    base=actual_tree_rows(ROOT,PARENT)
    need(base=={n:v[0] for n,v in PARENT_FILES.items()} and len(base)==39,"parent Git blob/tree membership differs")
    cur=actual_tree_rows(ROOT,head)
    need(set(cur)==set(base)|{WORKFLOW,SCRIPT} and {n:cur[n] for n in base}==base,"proof head changed unrelated source")
    need(set(git("diff","--name-only",PARENT,head).splitlines())=={WORKFLOW,SCRIPT},"unexpected proof-only additions")
    for n in (WORKFLOW,SCRIPT):
        p=ROOT/n;no_link_file(p);b=p.read_bytes()
        need(hashlib.sha1(b"blob "+str(len(b)).encode("ascii")+b"\0"+b).hexdigest()==cur[n],"proof source differs from Git object")
    return head,select_bytes(ROOT)
def sealed_module(name,root,rel,data,register=False):
    need(rel in data and data[rel]==read_exact(root/rel,PARENT_FILES[rel][1]),"module bytes changed")
    if register:need(name not in sys.modules,"ambient module already loaded: "+name)
    mod=types.ModuleType(name);mod.__file__=str(root/rel)
    exec(compile(data[rel],mod.__file__,"exec"),mod.__dict__)
    if register:sys.modules[name]=mod
    return mod
def load_observers(root,data):
    # Pin transitive module imports instead of resolving an ambient path or pyc.
    probe=sealed_module("pe_probe",root,SHARED_DIR+"pe_probe.py",data,True)
    base=sealed_module("song_base_observer",root,SHARED_DIR+"win_observe.py",data)
    stage=sealed_module("song_stage_archive",root,SHARED_DIR+"stage_archive.py",data)
    songobs=sealed_module("song_stdin_observer",root,SONG_DIR+"win_observe-song-stdin-proposed.py",data)
    return probe,base.run_observed,stage.stage,songobs.run_observed
def staged_source(root,data):
    pkg=root/"source";pkg.mkdir()
    for n,h in SOURCES.items():write_bytes(pkg/n,data[SOURCE_DIR+n])
    verify_source(pkg)
    return pkg
def verify_source(pkg):
    need({p.relative_to(pkg).as_posix() for p in pkg.rglob("*.blood") if p.is_file()}==set(SOURCES),"staged Blood source membership differs")
    for n,h in SOURCES.items():read_exact(pkg/n,h)
def payload_metadata(work,args,data,group):
    need(type(args) is list and len(args)<=1 and all(type(x) is str for x in args),"invalid synthetic argument")
    need(data is None or type(data) is bytes and len(data)<=CAP+1,"invalid or oversized synthetic stdin")
    need(not args or data is None,"mixed file/stdin input")
    if not args:
        need(type(data) is bytes,"stdin fixture has no payload")
        return {"carrier":"stdin","input_bytes":len(data),"input_sha256":sha(data),"argv":[],"argv_sha256":sha(canonical([]))}
    target=Path(args[0]);need(target.is_absolute() and target.resolve().is_relative_to(work),"file argument outside isolated scratch")
    parts=list(target.relative_to(work).parts);q=work
    for part in parts:
        need(part not in ("..","."),"unsafe path component")
        q=q/part;need(not q.is_symlink() and q.resolve()==q.absolute(),"linked or ambiguous synthetic path")
    if group=="portable22":
        need(len(parts)==2 and parts[0].startswith("sb-candidate-") and parts[1] in ("synthetic.json","missing.json"),"unexpected portable fixture path")
        parts[0]="sb-candidate-<isolated>" # stable logical path, actual random temp root never persisted
    elif group=="peer34":
        need(len(parts)==1 and (re.fullmatch(r"fixture-[0-9]{2}\.json",parts[0]) is not None or parts[0]=="synthetic-directory"),"unexpected peer fixture argument")
    else:
        need(group=="unicode" and parts==[UNICODE_DIR,UNICODE_NAME],"unexpected Unicode path")
    argv=["/".join(parts)]
    if target.is_file():
        n=target.stat().st_size;need(n<=CAP+1,"oversized regular synthetic file")
        b=target.read_bytes();need(len(b)==n,"synthetic file size drift")
        c="file";h=sha(b)
    else:
        need(target.is_dir() or not target.exists(),"nonordinary synthetic target")
        c="directory" if target.is_dir() else "missing";n=h=None
    return {"carrier":c,"input_bytes":n,"input_sha256":h,"argv":argv,"argv_sha256":sha(canonical(argv))}
def actual_file_gate(obs,digest,out,err):
    native=observed_record(obs,digest,out,err)
    output=output_tuple(native["rc"],out,err)
    image_fields={k:native[k] for k in ("image_sha256","artifact_machine","host_machine","process_machine","actual_image_matches","process_executed")}
    return output,image_fields
def fixture_pass(product,work,env,root,data,observer,expected_image,probe=None,live=True):
    """Actual hosted mode supplies the exact native observer and live handle probe.
    Local self-test supplies a deliberately modeled observer and never runs or admits Windows.
    """
    work=work.resolve(strict=True);product=product.resolve(strict=True)
    need(hashfile(product)==expected_image and work.is_dir(),"wrong product or work path")
    song=sealed_module("song_known_fixtures",root,SONG_DIR+"song_windows_gate.py",data)
    need(song.tree_snapshot(work)=={},"fixture scratch not empty")
    original=song.observed_call
    portable=tuple(PORTABLE_LABELS)
    peer_raw=data[SONG_DIR+"peer34-lock.json"];lock=song.load_peer_lock(peer_raw)
    peer_labels=tuple((n,c) for n,c,_ in song.peer_cases())+(("directory","directory"),)
    need(len(peer_labels)==35 and len(portable)==22,"fixture label census differs")
    result=[];current="portable22";start=0;group_rows=[]
    def adapter(obs_fn,check_fn,exe,sha0,cwd,case_env,args,stdin):
        nonlocal current,start
        need(obs_fn is observer and check_fn is actual_file_gate and Path(exe).resolve()==product and sha0==expected_image and Path(cwd).resolve()==work and case_env==env,"pinned observer invocation differs")
        labels=portable if current=="portable22" else peer_labels if current=="peer34" else (("unicode-file-path","file"),)
        i=len(result)-start;need(i<len(labels),"unexpected extra case")
        label,carrier=labels[i]
        meta=payload_metadata(work,args,stdin,current);need(meta["carrier"]==carrier,"fixture carrier differs")
        if current=="peer34" and i<34:
            witness=lock["rows"][i]
            need(witness["case"]==label and witness["input_bytes"]==meta["input_bytes"] and witness["input_sha256"]==meta["input_sha256"],"actual peer input differs from independent lock")
        before=song.tree_snapshot(work)
        need(hashfile(product)==expected_image,"product changed before case")
        obs,out,err=observer(product,args,work,env,ARM,ARM,timeout=budget(45),stdin_data=stdin)
        exact,mach=actual_file_gate(obs,expected_image,out,err)
        need(hashfile(product)==expected_image and song.tree_snapshot(work)==before,"object or fixture changed during observed child")
        row={"index":len(result),"group":current,"case":label,**meta,**exact,**mach}
        result.append(row);return exact,out,err
    song.observed_call=adapter
    try:
        p=song.run_portable22(observer,actual_file_gate,product,expected_image,work,env,data[SOURCE_DIR+"verify_candidate.py"])
        rows=result[:22];need(len(rows)==22 and p=={"portable_case_count":22,"observed_contract_digest":PORTABLE_ORACLE},"raw portable22 output digest differs")
        projection=[{"case":x["case"],"carrier":x["carrier"],"input_bytes":x["input_bytes"],"input_sha256":x["input_sha256"],"expected":{k:x[k] for k in FIELDS}} for x in rows]
        need(sha(compact(projection))==PORTABLE_FULL_ORACLE,"portable22 exact input/output oracle mismatch")
        need(sum(x["exit"]==0 for x in rows)==8 and sum(x["exit"]==1 for x in rows)==14,"portable22 raw exit census differs")
        current="peer34";start=len(result)
        r=song.run_peer34(observer,actual_file_gate,product,expected_image,work,env,peer_raw)
        need(r=={"peer_case_count":34,"raw_output_digests":PEER_ORACLE,"directory_case_exact":True},"raw peer34/directory oracle differs")
        rows=result[start:]
        need(len(rows)==35 and sum(x["exit"]==0 for x in rows[:34])==14 and sum(x["exit"]==1 for x in rows[:34])==20 and {k:rows[-1][k] for k in FIELDS}==lock["extra_directory"],"peer34/directory raw exit census differs")
        current="unicode";start=len(result)
        ud=work/UNICODE_DIR;ud.mkdir();named=ud/UNICODE_NAME
        try:
            write_bytes(named,UNICODE_INPUT)
            exact,out,err=adapter(observer,actual_file_gate,product,expected_image,work,env,[str(named)],None)
            need((exact["exit"],out,err)==(0,UNICODE_OUT,UNICODE_ERR),"Unicode spaced-path bytes differ")
        finally:
            if named.exists():named.unlink()
            ud.rmdir()
        need(len(result)==58 and song.tree_snapshot(work)=={},"file-backed fixture census or cleanup differs")
    finally:
        song.observed_call=original
    if live:
        need(probe is not None and sys.platform=="win32","real live writer requires Windows process handle probe")
        result.extend(actual_live_cases(product,work,env,root,data,probe,expected_image,58))
        need(len(result)==60 and all(x["index"]==i for i,x in enumerate(result)) and song.tree_snapshot(work)=={},"actual file/live case census or cleanup differs")
    else:
        need(len(result)==58,"modeled file case census differs")
    need(hashfile(product)==expected_image,"product changed after cases")
    return result
def live_expected(extra):
    n=CAP+extra
    payload=sha(b"[]"+b" "*(n-2))
    rc,out,err=(1,b"",OVER) if extra else (0,HEADER,EMPTY)
    prior={"input_bytes":n,"child_exit":rc,"exited_with_writer_open":bool(extra),"stdout_sha256":sha(out),"stderr_sha256":sha(err)}
    return prior,output_tuple(rc,out,err),payload
def live_admission(raw,arch,extra,index,wanted):
    prior,exact,ph=live_expected(extra)
    need(type(raw) is dict and set(raw)==set(prior) and raw==prior,"live pre-EOF exact status/output or writer evidence differs")
    need(type(raw["child_exit"]) is int and type(raw["input_bytes"]) is int and type(raw["exited_with_writer_open"]) is bool,"live proof field types differ")
    need(type(arch) is dict and set(arch)=={"image_sha256","artifact_machine","host_machine","process_machine","actual_image_matches"},"missing actual live child observation")
    need(arch["image_sha256"]==wanted and native_int(arch["artifact_machine"],ARM) and native_int(arch["host_machine"],ARM) and native_int(arch["process_machine"],0) and arch["actual_image_matches"] is True,"live child not exact native ARM64")
    return {"index":index,"group":"live-writer","case":("cap+1-before-EOF" if extra else "cap-wait-for-EOF"),
            "carrier":"live-stdin","input_bytes":raw["input_bytes"],"input_sha256":ph,"argv":[],"argv_sha256":sha(canonical([])),**exact,**arch,
            "process_executed":True,"exited_with_writer_open":raw["exited_with_writer_open"],"bounded_inclusive_no_answer_seconds":None if extra else 0.4}
def actual_live_cases(product,work,env,root,data,probe,wanted,start):
    live=sealed_module("song_live_writer",root,SONG_DIR+"live_stdin.py",data)
    rows=[]
    for extra in (0,1):
        observation={}
        def observe(p,exe,sha0,pr):
            need(pr is probe and Path(exe).resolve()==product and sha0==wanted and p.poll() is None,"unexpected live process before producer starts")
            who=probe.query_process(p._handle)
            actual=Path(who["image_path"])
            need(actual.is_file() and actual.samefile(product),"live child image path differs")
            im=probe.inspect(actual);pure(im,wanted)
            need(native_int(who["host_machine"],ARM) and native_int(who["reported_process_machine"],0),"live child process/host not ARM64")
            route=probe.classify(who["host_machine"],who["reported_process_machine"],im,expected_machine=ARM)
            need(route["route"]=="windows-arm64-abi-observation-held" and route["native_arm64_qualified"] is False and route["execution_verified"] is False and p.poll() is None,"live child no longer in observed starting state")
            need(not observation,"duplicate live process observation")
            observation.update(image_sha256=wanted,artifact_machine=im["machine"],host_machine=who["host_machine"],process_machine=who["reported_process_machine"],actual_image_matches=True)
        live.observe=observe
        # The preserved writer implementation performs two bounded waits plus cleanup;
        # allocate no more than half the remaining controller time per wait.
        live.DEADLINE=max(1,budget(90)//2)
        raw=live.live_case(product,wanted,work,env,extra,probe)
        need(hashfile(product)==wanted,"live writer product changed")
        rows.append(live_admission(raw,observation,extra,start+len(rows),wanted))
    return rows
def process_summary(rows,long=False):
    want=60 if long else 58;need(len(rows)==want and all(type(x["index"]) is int and x["index"]==i for i,x in enumerate(rows)),"actual process order/census differs")
    need(all(x["image_sha256"]==rows[0]["image_sha256"] and x["actual_image_matches"] is True and x["process_executed"] is True and native_int(x["artifact_machine"],ARM) and native_int(x["host_machine"],ARM) and native_int(x["process_machine"],0) for x in rows),"process tuple identity/architecture differs")
    successes=sum(x["exit"]==0 for x in rows);rejects=sum(x["exit"]==1 for x in rows)
    need((successes,rejects)==((24,36) if long else (23,35)),"overall result census differs")
    return {"case_count":len(rows),"success":successes,"reject":rejects,"ordered_exact_process_rows_sha256":sha(compact(rows)),
            "portable22_raw_sha256":PORTABLE_ORACLE,"portable22_input_output_sha256":PORTABLE_FULL_ORACLE,"peer34_raw_sha256":PEER_ORACLE}
def status_save(status):
    if sys.platform=="win32" and "RUNNER_TEMP" in os.environ:
        p=Path(os.environ["RUNNER_TEMP"])/"native-arm64-songbridge-diagnostic.json";p.write_bytes(canonical(status))
STATUS={"stage":"entry","verified":False}
def set_stage(s):
    STATUS["stage"]=s;status_save(STATUS)
def selftest_song():
    selftest()
    d="a"*64
    a={"image_sha256":d,"artifact_machine":ARM,"host_machine":ARM,"process_machine":0,"actual_image_matches":True}
    for extra in (0,1):
        raw,_,_=live_expected(extra)
        row=live_admission(raw,a,extra,58+extra,d);need(row["process_executed"] is True and row["exit"]==extra,"valid modeled live gate rejected")
        for key,bad in (("child_exit",False),("exited_with_writer_open",not raw["exited_with_writer_open"]),("input_bytes",raw["input_bytes"]-1),("stdout_sha256","0"*64),("stderr_sha256","0"*64)):
            val=dict(raw);val[key]=bad
            try:live_admission(val,a,extra,58+extra,d)
            except RuntimeError:pass
            else:raise RuntimeError("invalid modeled live status admitted: "+key)
        for key,bad in (("artifact_machine",X64),("host_machine",X64),("process_machine",False),("process_machine",X64),("image_sha256","b"*64),("actual_image_matches",False)):
            val=dict(a);val[key]=bad
            try:live_admission(raw,val,extra,58+extra,d)
            except RuntimeError:pass
            else:raise RuntimeError("invalid modeled live architecture admitted: "+key)
    print("PASS modeled live admission only: 2 valid, 22 negative controls; no Windows execution",flush=True)
def component(tmp,rt,blood,clang,lld,tool,seed,cpre,cpre_imports,stage_info,head,data,probe,observer,archive,store_pin):
    work=tmp/"component";work.mkdir();pkg=staged_source(work,data)
    env=fresh_env(work);env["PATH"]=str(clang.parent)+os.pathsep+env["PATH"];env["BLOOD_CC"]=str(clang);env["BLOOD_STD_STORE"]=str(rt/"share/blood/std-store")
    pe=product_env(env)
    set_stage("compiler-check-and-vm")
    need(store_snapshot(rt/"share/blood/std-store")==store_pin,"standard store changed before component")
    test_summary="ok listed=0 picked=12 executed=12 passed=12 failed=0 skipped=0 refused=0"
    commands=[(["check","--offline"],"ok: check"),(["--frozen","check","--offline"],"ok: check"),(["--frozen","test","--engine","vm","--all-reaching"],test_summary)]
    gates=[]
    for args,want in commands:
        r=checked([blood,*args],pkg,env," ".join(args),timeout=budget(180))
        need((r.stdout+r.stderr).decode("utf-8","strict").strip()==want,"compiler gate summary differs")
        gates.append({"args":args,"summary":want})
    set_stage("native-arm64-link")
    product=work/PRODUCT
    checked([blood,"--frozen","build","sb_core.main","--target",TARGET,"--release","--offline","-o",product],pkg,env,"native ARM64 SongBridge build",timeout=budget(300))
    image=probe.inspect(product);psha=hashfile(product);pure(image,psha);imports,ws_ordinals=direct_imports(product,allow_song_ws=True)
    set_stage("actual-native-file-and-live-fixtures")
    tests=work/"fixtures";tests.mkdir()
    rows=fixture_pass(product,tests,pe,ROOT,data,observer,psha,probe,True);summary=process_summary(rows,True)
    need(hashfile(product)==psha,"product changed after actual fixture pass")
    verify_source(pkg);need(select_bytes(ROOT)==data,"source/fixture bytes changed")
    need(store_snapshot(rt/"share/blood/std-store")==store_pin,"standard store changed after component build")
    need(hashfile(blood)==COMPILER_SHA and hashfile(archive)==ARCHIVE_SHA and hashfile(clang)==tool["clang_sha256"] and hashfile(lld)==tool["lld_sha256"],"pinned tool bytes changed")
    files={PRODUCT:product.read_bytes(),"LICENSE-Project.txt":data["LICENSE"]}
    for n,h in NOTICES.items():files["BLOOD-"+("LICENSE.txt" if n=="LICENSE" else n)]=read_exact(rt/n,h)
    files["README.txt"]=("SongBridge | experimental optional native Windows ARM64 offline JSON-to-CSV CLI, Blood 0.0.28.\n"
       "Use a regular JSON file containing track objects: .\\"+PRODUCT+" .\\tracks.json\n"
       "CSV bytes on stdout; summary or errors on stderr. 16 MiB and 50000 top-level tracks inclusive. No Spotify account needed; the supplied CLI does not contact Spotify. "
       "Use byte-preserving stdout capture and save only after a successful exit (avoid accidental overwrite). Shell-specific ARM64 redirection/non-overwrite was not qualified; PowerShell versions may differ.\n"
       "Native Windows ARM64 standalone only; not x64 compatibility, ARM64EC, a native compiler distribution, Spotify OAuth or browser app. Unsigned; compatible Microsoft VC++ v14 ARM64 runtime and Windows UCRT may be necessary. No installer or compiler included. The executable may retain the same linked system runtime dependencies as the tested x64 build; this proof does not establish a network/security seal. Preserve licenses/notices. Do not bypass security warnings.\n"
       "Exact current-main-based component source: https://github.com/JukeNews/songbridge/commit/"+PARENT+"\nProof source: https://github.com/JukeNews/songbridge/commit/"+head+"\nCI: https://github.com/JukeNews/songbridge/actions/runs/"+os.environ["GITHUB_RUN_ID"]+"\n").encode("utf-8")
    receipt={"scope":"Standalone native Windows ARM64 offline SongBridge CLI incl file-backed and live-writer bounds; no app/OAuth or native compiler claim",
             "source_parent":PARENT,"source_parent_tree":PARENT_TREE,"production_base":MAIN,"head":head,"run_id":os.environ["GITHUB_RUN_ID"],"target":TARGET,
             "source_sha256":SOURCES,"fixture_pins":{n:PARENT_FILES[n][1] for n in FIXTURES},"helper_pins":{n:PARENT_FILES[n][1] for n in HELPERS},
             "official_archive_sha256":ARCHIVE_SHA,"seed_banner":COMPILER_BANNER,"seed_sha256":COMPILER_SHA,"seed_architecture":seed,"restored_std_proofs":stage_info["proof_files_restored"],"standard_store_invariant":store_pin,
             "native_c_preflight":cpre,"native_c_preflight_imports":cpre_imports,"toolchain":tool,"compiler_gates":gates,"image":image,"direct_import_dlls":imports,"ws2_32_static_ordinals":ws_ordinals,"runtime_dependency_scope":"Static dependency observation only; no networking or security-seal qualification.","delay_imports":False,
             "native_arm64_execution_verified_for_component":True,"actual_native_processes":len(rows),"actual_process_receipts":rows,"actual_summary":summary,"file_sha256":{n:sha(b) for n,b in sorted(files.items())}}
    files["build-receipt.json"]=canonical(receipt)
    set_stage("exact-extracted-zip-native-rerun")
    packet=work/PACKAGE;entries=package_zip(packet,files)
    repack=work/"extracted";repack.mkdir()
    with zipfile.ZipFile(packet) as z:
        need(z.testzip() is None and len(z.namelist())==len(entries) and set(z.namelist())==set(entries),"package membership/CRC differs")
        for n,b in entries.items():need(z.read(n)==b,"package member bytes differ");write_bytes(repack/n,b)
    rex=repack/PRODUCT;need(hashfile(rex)==psha,"extracted product differs")
    work2=work/"extracted-fixtures";work2.mkdir()
    second=fixture_pass(rex,work2,pe,ROOT,data,observer,psha,probe,True)
    summary2=process_summary(second,True)
    need(rows==second and summary2==summary and hashfile(rex)==psha,"extracted actual native process results differ")
    need(store_snapshot(rt/"share/blood/std-store")==store_pin,"standard store changed before final qualification")
    verify_source(pkg);head2,data2=verify_checkout();need(head2==head and data2==data,"source proof identity changed")
    need(hashfile(blood)==COMPILER_SHA and hashfile(archive)==ARCHIVE_SHA and hashfile(clang)==tool["clang_sha256"] and hashfile(lld)==tool["lld_sha256"],"pinned tool bytes changed at qualification")
    ext={"scope":receipt["scope"],"head":head,"run_id":receipt["run_id"],"archive":packet.name,"archive_bytes":packet.stat().st_size,"archive_sha256":hashfile(packet),"product_sha256":psha,
         "members":{n:sha(b) for n,b in sorted(entries.items())},"extracted_actual_processes":len(second),"actual_summary":summary2,"actual_process_receipts":second,"native_arm64_execution_verified_for_component":True}
    pending=work/"finished-artifact";pending.mkdir();shutil.copy2(packet,pending/packet.name);write_bytes(pending/"extracted-proof.json",canonical(ext))
    need(hashfile(pending/packet.name)==ext["archive_sha256"],"final archive identity differs")
    final=Path(os.environ["RUNNER_TEMP"])/"native-arm64-songbridge-qualified";need(not final.exists(),"final proof output already exists")
    os.replace(pending,final)
    STATUS.update(stage="complete",verified=True,actual_processes=120,product_sha256=psha,archive_sha256=ext["archive_sha256"],actual_summary=summary)
    status_save(STATUS);print("QUALIFIED_NATIVE_ARM64_SONGBRIDGE",json.dumps(STATUS,sort_keys=True),flush=True)
def main():
    global DEADLINE
    DEADLINE=time.monotonic()+20*60
    need(sys.platform=="win32" and struct.calcsize("P")==8 and sys.version_info>=(3,12) and sys.flags.optimize==0,"requires Windows Python 3.12+ 64-bit unoptimized")
    need(os.environ.get("GITHUB_REPOSITORY")==REPO and os.environ.get("GITHUB_REF")=="refs/heads/"+BRANCH and os.environ.get("RUNNER_OS")=="Windows" and os.environ.get("RUNNER_ARCH")=="ARM64","wrong exact standard Windows ARM proof route")
    workspace=Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True)
    need(ROOT==workspace,"wrong SongBridge checkout path")
    head,data=verify_checkout()
    probe,run_observed,stage,song_observer=load_observers(ROOT,data)
    inspect,query_process=probe.inspect,probe.query_process
    selftest_song()
    pre=query_process();need(native_int(pre["host_machine"],ARM),"runner actual host is not ARM64")
    temp=Path(os.environ["RUNNER_TEMP"]);need(shutil.disk_usage(temp).free>=2*1024**3,"insufficient free storage")
    import ctypes
    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_=[("length",ctypes.c_uint32),("load",ctypes.c_uint32)]+[(n,ctypes.c_uint64) for n in ("totalPhys","availPhys","totalPageFile","availPageFile","totalVirtual","availVirtual","availExtendedVirtual")]
    ms=MEMORYSTATUSEX();ms.length=ctypes.sizeof(ms);f=ctypes.WinDLL("kernel32.dll",use_last_error=True).GlobalMemoryStatusEx;f.argtypes=[ctypes.POINTER(MEMORYSTATUSEX)];f.restype=ctypes.c_int
    need(f(ctypes.byref(ms)) and ms.availPhys>=4*1024**3,"insufficient actual free physical memory")
    need(os.environ.get("VSCMD_ARG_TGT_ARCH","").lower()=="arm64" and os.environ.get("VSCMD_ARG_HOST_ARCH","").lower()=="arm64","ARM64 developer environment unavailable")
    libs=("msvcrt.lib","ucrt.lib","vcruntime.lib","legacy_stdio_definitions.lib","kernel32.lib","synchronization.lib","bcrypt.lib","ws2_32.lib")
    vc_value=env_value(os.environ,"VCToolsInstallDir");sdk_value=env_value(os.environ,"WindowsSdkDir");sdk_ver=env_value(os.environ,"WindowsSDKVersion")
    need(bool(vc_value and sdk_value and sdk_ver),"ARM64 MSVC/Windows SDK paths/version missing")
    vc_root=Path(vc_value).resolve(strict=True);sdk_root=Path(sdk_value).resolve(strict=True)
    need(vc_root.is_dir() and sdk_root.is_dir(),"MSVC/SDK roots unavailable")
    lib_dirs=[Path(x.strip('"')).resolve() for x in os.environ.get("LIB","").split(os.pathsep) if x.strip('"')]
    for n in libs:
        need(any(p.name.lower()=="arm64" and (p.is_relative_to(vc_root) or p.is_relative_to(sdk_root)) and (p/n).is_file() for p in lib_dirs),"missing matching ARM64 SDK/CRT library: "+n)
    clang_s=shutil.which("clang.exe");need(bool(clang_s),"preinstalled Clang unavailable")
    clang=Path(clang_s).resolve();lld=clang.with_name("lld-link.exe");need(lld.is_file(),"matching sibling lld-link absent")
    with tempfile.TemporaryDirectory(prefix="song arm native ",dir=temp) as td:
        tmp=Path(td);env=fresh_env(tmp);env["PATH"]=str(clang.parent)+os.pathsep+env["PATH"];env["BLOOD_CC"]=str(clang)
        c=checked([clang,"--version"],tmp,env,"Clang version");l=checked([lld,"--version"],tmp,env,"lld-link version")
        ver=(c.stdout+c.stderr).decode("utf-8","replace");lver=(l.stdout+l.stderr).decode("utf-8","replace")
        need(re.search(r"clang version (?:1[6-9]|[2-9][0-9])\.",ver,re.I) is not None,"Clang below 16")
        tool={"clang_sha256":hashfile(clang),"clang_version":ver.strip(),"lld_sha256":hashfile(lld),"lld_version":lver.strip(),"vs_target":"arm64","sdk_version":env_value(env,"WindowsSDKVersion"),"msvc_version":Path(env_value(env,"VCToolsInstallDir")).name}
        print("PREINSTALLED_TOOLCHAIN",json.dumps(tool,sort_keys=True),flush=True)
        STATUS["stage"]="native-toolchain-preflight";status_save(STATUS)
        source=tmp/"preflight.c";source.write_bytes(b"int main(void){return 0;}\n");cbin=tmp/"preflight.exe"
        flags=[clang,"--target="+TARGET,"-fuse-ld=lld","-fms-runtime-lib=dll","-Wl,/machine:ARM64","-Wl,/NODEFAULTLIB:libcmt",source,"-o",cbin]
        dry=checked([*flags,"-###"],tmp,env,"Clang native target plan");raw=dry.stdout+dry.stderr
        print("CLANG_DRY_PLAN",raw[:65536].decode("utf-8","replace"),flush=True)
        plan=dry_plan(raw,clang,lld);need(hashfile(lld)==tool["lld_sha256"],"pinned linker bytes changed after dry plan");tool["dry_plan"]=plan
        checked(flags,tmp,env,"C ARM64 compile/link")
        ps=hashfile(cbin);pure(inspect(cbin),ps);ci,cws=direct_imports(cbin);need(not cws,"unexpected native C Winsock imports")
        pe=product_env(env)
        r,out,err=run_observed(cbin,[],tmp,pe,ARM,ARM,timeout=10);cr=observed_record(r,ps,out,err)
        need(cr["rc"]==0 and not out and not err,"actual native C preflight failed")
        STATUS.update(stage="official-x64-seed",native_c_preflight=cr);status_save(STATUS)
        archive=tmp/"blood-0.0.28-windows-x86_64.zip";obtain_seed(archive)
        rt=tmp/"official";stage_info=stage(archive,rt,"0.0.28")
        need(stage_info["proof_files_restored"]==22,"official standard store proof timestamp count differs")
        store_pin=store_snapshot(rt/"share/blood/std-store")
        need(store_pin==STORE_EXPECTED,"official standard store digest/count/mtime snapshot differs from prior qualified seed")
        blood=rt/"bin/blood.exe";need(hashfile(blood)==COMPILER_SHA and inspect(blood)["machine"]==X64,"official emulated seed mismatch")
        env["BLOOD_STD_STORE"]=str(rt/"share/blood/std-store")
        sr,so,se=run_observed(blood,["--version"],tmp,env,ARM,X64,timeout=10)
        a=sr["architecture"];need(sr["actual_image_matches"] is True and sr["process_executed"] is True and sr["image"]["sha256"]==COMPILER_SHA and native_int(a["artifact_machine"],X64) and native_int(a["host_machine"],ARM) and a["route"]=="windows-x64-on-arm64-compatibility" and type(a["reported_process_machine"]) is int and a["reported_process_machine"] in (0,X64) and a["native_arm64_qualified"] is False and a["execution_verified"] is False and native_int(sr["rc"],0) and not se and so.decode().strip()==COMPILER_BANNER,"actual x64 compiler seed identity differs")
        STATUS.update(stage="component-compiler-gates",seed_architecture=a,seed_sha256=COMPILER_SHA);status_save(STATUS)

        component(tmp,rt,blood,clang,lld,tool,a,cr,ci,stage_info,head,data,probe,song_observer,archive,store_pin)
        need(STATUS.get("verified") is True and STATUS.get("actual_processes")==120,"native component remained HOLD")
if __name__=="__main__":
    if sys.argv[1:]==["--self-test"]:selftest_song()
    else:
        need(sys.argv[1:]==[],"unexpected proof command arguments")
        try:main()
        except Exception as e:
            STATUS.update(verified=False,error_type=type(e).__name__,error=str(e)[:2000]);status_save(STATUS);raise
