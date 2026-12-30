#!/usr/bin/env python3
"""Pack only exact allowlisted Blood source. No compiler, runtime or publish claim."""
import argparse, hashlib, json, sys, zipfile
from pathlib import Path, PurePosixPath

HERE=Path(__file__).resolve().parent
PROFILES=json.loads((HERE/'source_profiles.json').read_text(encoding='utf-8'))['profiles']
def sha(b):return hashlib.sha256(b).hexdigest()
def require(condition,message):
    if not condition:raise ValueError(message)
def source_bytes(root,rel,expected):
    selector=PurePosixPath(rel)
    require(not selector.is_absolute() and '..' not in selector.parts and '\\' not in rel and '.' not in selector.parts,'unsafe source path')
    require(selector.name=='LICENSE' or selector.suffix in {'.blood','.py','.md'},'non-source member')
    path=root
    for part in selector.parts:
        path=path/part
        require(not path.is_symlink(),'linked source member: '+rel)
    require(path.is_file() and path.stat().st_size<=1_000_000,'missing or oversized source member: '+rel)
    data=path.read_bytes()
    require(sha(data)==expected,'source hash mismatch: '+rel)
    return data
def pack(profile,checkout,output):
    p=PROFILES[profile]
    checkout=Path(checkout)
    require(not checkout.is_symlink(),'linked project root')
    root=checkout.resolve(strict=True)
    require(root.is_dir(),'project root must be directory')
    output=Path(output).resolve()
    require(not output.is_relative_to(root),'output must be outside source checkout')
    require(output.suffix=='.zip' and output.parent.is_dir() and not output.exists(),'choose new standalone ZIP in an existing output folder')
    files={rel:source_bytes(root,rel,h) for rel,h in sorted(p['source_sha256'].items())}
    manifest={'profile':profile,'repo':p['repo'],'source_pin':p['source_pin'],'compiler_pin':p['compiler_pin'],
        'source_sha256':{name:sha(raw) for name,raw in files.items()},'scope':'experimental source artifact, source identity only. Does not certify CI/platform/application or grant publish approval.',
        'includes_generated_binary':False}
    data={**files,'SOURCE-MANIFEST.json':(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()}
    with zipfile.ZipFile(output,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name in sorted(data):
            zi=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
            zi.compress_type=zipfile.ZIP_DEFLATED
            zi.external_attr=0o100644<<16
            z.writestr(zi,data[name])
    with zipfile.ZipFile(output) as z:
        require(z.testzip() is None,'failed CRC')
        require(set(z.namelist())==set(data),'unexpected member')
        require(all(z.read(n)==raw for n,raw in data.items()),'archive identity mismatch')
    return {'profile':profile,'bytes':output.stat().st_size,'archive_sha256':sha(output.read_bytes()),'members':sorted(data)}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--profile',required=True,choices=sorted(PROFILES));p.add_argument('--checkout',required=True,type=Path);p.add_argument('--out',required=True,type=Path)
    a=p.parse_args()
    try:print(json.dumps(pack(a.profile,a.checkout,a.out),sort_keys=True))
    except (ValueError,OSError) as e:
        print('STOP: '+str(e),file=sys.stderr);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())

