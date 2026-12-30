#!/usr/bin/env python3
"""Manual component-specific Windows smoke using foundation observed runner.
This script is proposed, not executed on Windows in the current cloud job.
Only trusted pinned compiler-built local candidates and synthetic fixtures.
"""
import argparse, contextlib, hashlib, types, io, json, os, sys
from pathlib import Path
from windows_component_hooks import load_verified_probe, qualify_genome_current_process, require_windows_host, require_x64_pe

X64,ARM64=0x8664,0xAA64
FOUNDATION_OBSERVER_SHA='6fae5cfa6be645d4a861e4e8e0f5facfab04aa3e162d0222633b0d3d3ce28bbc'
GENOME_PARITY_RECEIPT_SHA='f34af34a69429a17329982ab4561bc2fdf7176b498de677555c07ba8f9c18f57'
GENOME_EXPECTED_STAGES_SHA='6e634445dcddcdc559f45756f1e24db2d4f00a0d483b012ef4b742c8d4d5ea5a'
def canonical_sha(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')).hexdigest()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def file_sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def route_for(host):
    need(type(host) is int and host in (X64,ARM64),'unknown expected Windows host')
    return 'windows-x64-native-host' if host==X64 else 'windows-x64-on-arm64-compatibility'
def skew(n,right):
    return "1100"*n+"00" if right else "11"*n+"00"*(n+1)
def xeno_fixtures():
    v=[(("prime","0"),"false"),(("prime","97"),"true"),(("prime","100"),"false"),
        (("prime","1000000000000"),"false"),(("prime","00000000000000000097"),"true"),
        (("factor","6"),"2 3"),(("factor","9"),"3 3"),(("factor","12"),"none"),
        (("factor","1000000000000"),"none"),(("pack",""),"bytes=0 bits=0"),(("pack","101"),"bytes=1 bits=8"),
        (("pack","0"*4096),"bytes=512 bits=4096"),(("ski","00"),"ops=1 consumed=2 reencoded_bits=6"),
        (("ski","110001"),"ops=3 consumed=6 reencoded_bits=6")]
    stages=["Idle","Presence","Recognition","Position","Mimicry","Orientation","Intention"]
    v.extend((("stage",str(i)),f"{s} -> {stages[i+1]} legal=true" if i<6 else f"{s} -> end") for i,s in enumerate(stages))
    v.extend((("ski",skew(16,r)),"ops=33 consumed=66 reencoded_bits=6") for r in (False,True))
    bad=[(),("prime",),("prime","97","extra"),("unknown","0"),("prime","bad"),("prime","+97"),
        ("prime","９７"),("prime","18446744073709551615"),("factor","1000000000001"),("factor","bad"),
        ("stage","7"),("pack","10x01"),("pack","0"*4097),("ski",""),("ski","1100"),("ski","0000"),
        ("ski",skew(17,False)),("ski",skew(17,True)),("prime","PRIVATE_SENTINEL_NOT_DATA")]
    return v,bad
def check_observed(result,expected_sha,expected_host):
    expected_route=route_for(expected_host)
    image=result['image']
    require_x64_pe(image,False)
    need(image['sha256']==expected_sha,'wrong executable image receipt')
    need(result.get('actual_image_matches') is True and result.get('process_executed') is True,'actual child not executed/verified')
    arch=result['architecture']
    need(type(arch['artifact_machine']) is int and arch['artifact_machine']==X64 and arch['artifact_machine']==image['machine'],'architecture and image machine mismatch')
    need(type(arch['host_machine']) is int and arch['host_machine']==expected_host and arch['route']==expected_route,'observed route/host mismatch')
    pm=arch['reported_process_machine']
    need(type(pm) is int and (pm==0 if expected_host==X64 else pm in (0,X64)),'reported process machine incompatible with observed host/artifact')
    need(arch['native_arm64_qualified'] is False and arch['execution_verified'] is False,'unsupported architecture claim before real execution')
    rc=result['rc'];need(type(rc) is int and 0<=rc<=0xffffffff,'invalid native exit status')
    return rc

def xeno_gate(run_observed,candidate,candidate_sha,original,original_sha,cwd,env,expected_host):
    valid,invalid=xeno_fixtures(); receipts=[]
    def run(path,sha,args):
        r,out,err=run_observed(path,list(args),cwd,env,expected_host,X64,timeout=10)
        rc=check_observed(r,sha,expected_host)
        receipts.append((rc,hashlib.sha256(out).hexdigest(),hashlib.sha256(err).hexdigest()))
        return rc,out,err
    for args,expected in valid:
        c=run(candidate,candidate_sha,args);old=run(original,original_sha,args)
        # Independent mathematical oracle tolerates the platform's newline;
        # original/candidate bytes must still agree exactly.
        need(c[0]==0 and not c[2] and c[1] in ((expected+'\n').encode(),(expected+'\r\n').encode()),'valid CLI output differs')
        need(c==old,'valid Windows original bytes differ')
    for args in invalid:
        c=run(candidate,candidate_sha,args)
        need(c[0]==2 and c[1]==b'' and bool(c[2]) and b'PRIVATE_SENTINEL_NOT_DATA' not in c[2],'invalid Windows CLI contract differs')
    return {'component':'xeno-rosetta','contract_satisfied':True,'observed_route':route_for(expected_host),'valid_oracle_and_original':len(valid),'malformed_exit2':len(invalid),
        'observed_child_calls':len(receipts),'observed_output_hash':hashlib.sha256(json.dumps(receipts,separators=(',',':')).encode()).hexdigest(),
        'scope':'subset Windows architecture-bound smoke only; require full application gates separately'}
def validate_genome_report(report,expected_sha,expected_stages):
    need(report['library_sha256']==expected_sha and type(report['total_cases']) is int and report['total_cases']==130901,'wrong DLL result identity/fixture count')
    need(canonical_sha(expected_stages)==GENOME_EXPECTED_STAGES_SHA,'expected stage oracle is not the sealed independently verified fixture')
    need(canonical_sha(report['stages'])==GENOME_EXPECTED_STAGES_SHA,'native synthetic stage digest/trap mismatch')
    rows=[]
    for k,v in report['stages'].items():rows.extend(v if isinstance(v,list) else [v])
    for row in rows:
        need(all(type(row[q]) is int for q in ('cases','fits','exceeds','traps')) and row['cases']>0 and row['fits']>=0 and row['exceeds']>=0 and row['fits']+row['exceeds']==row['cases'] and row['traps']==0,'malformed numeric stage receipt')
    need(sum(row['cases'] for row in rows)==130901,'stage count mismatch')
    return True
def verified_module(path,sha,name):
    raw=Path(path).read_bytes();need(hashlib.sha256(raw).hexdigest()==sha,'module source digest mismatch')
    mod=types.ModuleType(name);mod.__file__=str(path);exec(compile(raw,str(path),'exec'),mod.__dict__);return mod
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--foundation-dir',type=Path,required=True);p.add_argument('--pe-sha',required=True);p.add_argument('--host',choices=['x64','arm64'],required=True)
    sub=p.add_subparsers(dest='component',required=True)
    x=sub.add_parser('xeno');x.add_argument('--runner-sha',required=True);x.add_argument('--candidate',type=Path,required=True);x.add_argument('--candidate-sha',required=True);x.add_argument('--original',type=Path,required=True);x.add_argument('--original-sha',required=True);x.add_argument('--cwd',type=Path,required=True)
    g=sub.add_parser('genome');g.add_argument('--dll',type=Path,required=True);g.add_argument('--dll-sha',required=True);g.add_argument('--parity-script',type=Path,required=True);g.add_argument('--expected-parity',type=Path,required=True);g.add_argument('--expected-parity-sha',required=True)
    a=p.parse_args();require_windows_host();host=X64 if a.host=='x64' else ARM64
    probe=load_verified_probe(a.foundation_dir/'pe_probe.py',a.pe_sha)
    if a.component=='xeno':
        # Foundation uses the verified PE module; no arbitrary module on PATH.
        sys.modules['pe_probe']=probe
        need(a.runner_sha==FOUNDATION_OBSERVER_SHA,'foundation observer must match sealed upstream pin')
        observer=verified_module(a.foundation_dir/'win_observe.py',a.runner_sha,'verified_win_observe')
        need(file_sha(a.candidate)==a.candidate_sha and file_sha(a.original)==a.original_sha,'candidate/original file changed')
        # Explicit CI environment allowlist; no credentials or unrelated env.
        env={k:os.environ[k] for k in ('SystemRoot','WINDIR','ComSpec','PATH','TEMP','TMP') if k in os.environ}
        result=xeno_gate(observer.run_observed,a.candidate,a.candidate_sha,a.original,a.original_sha,a.cwd.resolve(strict=True),env,host)
    else:
        parity_bytes=a.expected_parity.read_bytes()
        need(a.expected_parity_sha==GENOME_PARITY_RECEIPT_SHA and hashlib.sha256(parity_bytes).hexdigest()==GENOME_PARITY_RECEIPT_SHA,'expected synthetic oracle receipt is not the sealed pin')
        expected=json.loads(parity_bytes)['stages']
        arch=qualify_genome_current_process(probe,a.dll,a.dll_sha)
        need(arch['architecture']['route']==route_for(host),'observed current host differs from required route')
        # Exact source from the sealed candidate, numeric-only fixtures.
        parity=verified_module(a.parity_script,'51eeb45748b84da435d7ab7a71959b3dd2e57d4e80b241fcb519a85eaeac1530','sealed_native_parity')
        previous=sys.argv[:];buf=io.StringIO()
        try:
            sys.argv=[str(a.parity_script),str(a.dll.resolve())]
            with contextlib.redirect_stdout(buf):parity.main()
        finally:sys.argv=previous
        report=json.loads(buf.getvalue());validate_genome_report(report,a.dll_sha,expected)
        result={'component':'genome-byte-budget','architecture':arch,'actual_numeric_calls':report['total_cases'],'abi_calls_verified':True}
    print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()

