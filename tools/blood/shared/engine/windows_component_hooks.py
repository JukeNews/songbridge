#!/usr/bin/env python3
"""Component-specific hooks for the foundation Windows PE/process gate.
Pure adapter tests on Linux do not qualify Windows execution. Integrator must
supply the exact trusted foundation pe_probe module and an actual Win32 process
handle from a suspended/running child, not a fabricated host architecture.
"""
import hashlib, types, os
from pathlib import Path

X64=0x8664
NONHYBRID_PE32P=frozenset(("load-config-absent","load-config-older-than-CHPE-field","no-CHPE-pointer-in-declared-load-config"))
FOUNDATION_PE_SHA="d7be789fff9b3d47cc5b3a2ec03e93c7d070e69f0137e1fa888ee918247dd953"
def need(condition,message):
    if not condition:raise ValueError(message)
def require_x64_pe(image,dll):
    need(type(image['machine']) is int and image['machine']==X64 and image['dll'] is dll,'wrong x64 PE role')
    need(image.get('format')=='PE32+' and image.get('hybrid_evidence') in NONHYBRID_PE32P,'unqualified or hybrid PE format')

def load_verified_probe(module_path, expected_sha256):
    need(expected_sha256==FOUNDATION_PE_SHA,'foundation probe must match sealed upstream pin')
    p=Path(module_path)
    need(p.is_file() and not p.is_symlink(),'missing or linked foundation probe')
    raw=p.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==expected_sha256,'foundation probe pin mismatch')
    mod=types.ModuleType('verified_pe_probe');mod.__file__=str(p)
    exec(compile(raw,str(p),'exec'),mod.__dict__)
    return mod

def qualify_xeno_child(probe, executable, expected_sha256, process_handle):
    """Call on actual compiler-built rosetta_core.exe child BEFORE it exits.
    The foundation runner owns safe suspended launch/resume and stdout capture.
    This hook does not run a child or infer actual execution from PE evidence.
    """
    need(process_handle is not None,'actual Windows child process handle required')
    exe=probe.inspect(executable)
    require_x64_pe(exe,False)
    need(exe['sha256']==expected_sha256,'Xeno executable digest mismatch')
    observed=probe.query_process(process_handle)
    actual=probe.inspect(observed['image_path'])
    require_x64_pe(actual,False)
    need(exe['sha256']==actual['sha256'] and exe['machine']==actual['machine'] and exe['dll']==actual['dll'],'observed child image is not the verified artifact')
    arch=probe.classify(observed['host_machine'],observed['reported_process_machine'],exe,expected_machine=X64,expected_role='exe')
    return {'component':'xeno-rosetta','artifact_sha256':exe['sha256'],'architecture':arch,
      'execution_verified':False,'stdout_exit_parity_verified':False,'native_arm64_qualified':False}

def qualify_genome_current_process(probe, dll, expected_sha256):
    """Must be called in the SAME actual Windows Python process that will
    load this verified native DLL and execute numeric-only parity tests.
    A different process/interpreter cannot reuse this preflight receipt.
    """
    library=probe.inspect(dll)
    require_x64_pe(library,True)
    need(library['sha256']==expected_sha256,'genome DLL digest mismatch')
    observed=probe.query_process()
    caller=probe.inspect(observed['image_path'])
    require_x64_pe(caller,False)
    arch=probe.inprocess_pair(observed['host_machine'],observed['reported_process_machine'],caller,library)
    need(arch['caller_sha256']==caller['sha256'] and arch['dll_sha256']==library['sha256'] and arch['abi_calls_verified'] is False and arch['native_arm64_qualified'] is False,'in-process architecture receipt mismatch')
    return {'component':'genome-byte-budget','artifact_sha256':library['sha256'],'caller_sha256':caller['sha256'],'architecture':arch,
      'abi_calls_verified':False,'native_arm64_qualified':False}

def require_windows_host():
    if os.name!='nt':raise RuntimeError('actual Windows process gate unavailable here; no execution claim')

