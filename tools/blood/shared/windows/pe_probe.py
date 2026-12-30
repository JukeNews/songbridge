"""Read declared Windows PE machine/header evidence. This is NOT a PE loader.
No Windows API is touched until query_process() is called on Windows.
"""
import ctypes
import hashlib
import os
import struct
from pathlib import Path
MACHINES={0x014C:'x86',0x8664:'x64',0xAA64:'arm64',0xA641:'arm64ec-tag',0xA64E:'arm64x-tag'}
X64=0x8664; ARM64=0xAA64; ARM64EC=0xA641; ARM64X=0xA64E

def parse_bytes(data):
 def checked(off,size):
  if off<0 or size<0 or off+size>len(data):raise ValueError('truncated or out-of-range PE extent')
  return data[off:off+size]
 def h(off):return struct.unpack('<H',checked(off,2))[0]
 def w(off):return struct.unpack('<I',checked(off,4))[0]
 def q(off):return struct.unpack('<Q',checked(off,8))[0]
 if len(data)<64 or data[:2]!=b'MZ':raise ValueError('not a DOS/PE image')
 pe=w(0x3c)
 if pe<64 or checked(pe,4)!=b'PE\0\0':raise ValueError('invalid PE signature or offset')
 checked(pe,24)
 machine=h(pe+4); n=h(pe+6); optlen=h(pe+20);flags=h(pe+22); start=pe+24
 if machine not in MACHINES:raise ValueError('unknown or unsupported raw machine tag')
 if not 1<=n<=96 or not flags&0x0002:raise ValueError('not an executable image header')
 checked(start,optlen)
 if optlen<2:raise ValueError('missing optional header')
 magic=h(start)
 if machine==0x14c:
  if magic!=0x10b:raise ValueError('declared x86 does not match optional-header type')
  base=96
 else:
  if magic!=0x20b:raise ValueError('declared 64-bit machine does not match optional-header type')
  base=112
 if optlen<base:raise ValueError('truncated optional header')
 directories=w(start+base-4)
 if directories*8>optlen-base:raise ValueError('data directories extend beyond optional header')
 # Validate actual section table and file-backed extents. No interpretation of arbitrary code.
 table=start+optlen; checked(table,n*40); sections=[]
 for i in range(n):
  off=table+40*i; va=w(off+12); virtual=w(off+8); rawsize=w(off+16); raw=w(off+20)
  if rawsize:
   if raw<table+40*n:raise ValueError('section data overlaps headers')
   checked(raw,rawsize)
  sections.append((va,virtual,raw,rawsize))
 hybrid='explicit-machine-tag' if machine in (ARM64EC,ARM64X) else 'load-config-absent'
 dynamic_reloc=False
 if directories>10:
  rva=w(start+base+10*8); size=w(start+base+10*8+4)
  if (rva==0)!=(size==0):raise ValueError('inconsistent load configuration directory')
  if rva:
   # Conservative: require entire declared table to be within a single file-backed section.
   matches=[raw+(rva-va) for va,_,raw,count in sections if va<=rva and rva-va+size<=count]
   if len(matches)!=1 or size<4:raise ValueError('invalid or ambiguous load configuration mapping')
   loc=matches[0]; declared=w(loc)
   if declared<4 or declared>size:raise ValueError('invalid load configuration structure length')
   if magic==0x20b:
    if declared>=200:dynamic_reloc=q(loc+192)!=0
    if 200<declared<208:raise ValueError('partial CHPE metadata pointer')
    if declared>=208:
     if q(loc+200):hybrid='CHPE-metadata-present'
     elif hybrid!='explicit-machine-tag':hybrid='no-CHPE-pointer-in-declared-load-config'
    elif hybrid!='explicit-machine-tag':hybrid='load-config-older-than-CHPE-field'
   elif hybrid!='explicit-machine-tag':hybrid='PE32-hybrid-status-unqualified'
 return {'machine':machine,'machine_hex':f'0x{machine:04X}','machine_name':MACHINES[machine],
         'format':'PE32+' if magic==0x20b else 'PE32','dll':bool(flags&0x2000),
         'sections':n,'hybrid_evidence':hybrid,'dynamic_reloc_table_present':dynamic_reloc,
         'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),
         'scope':'header evidence only; not loader, Authenticode, code-generation, or pure-architecture certification'}

def inspect(path):
 return parse_bytes(Path(path).read_bytes())

def classify(host,process_machine,artifact_pe,expected_machine=X64,expected_role='exe'):
 if expected_role not in ('exe','dll'):raise ValueError('unknown artifact role')
 if artifact_pe['dll']!=(expected_role=='dll'):raise ValueError('artifact executable/DLL role mismatch')
 machine=artifact_pe['machine']
 if machine!=expected_machine:raise ValueError('artifact PE machine does not match required ABI')
 if artifact_pe['hybrid_evidence'] in ('explicit-machine-tag','CHPE-metadata-present','PE32-hybrid-status-unqualified'):
  raise ValueError('explicit or possible hybrid ABI is outside this gate')
 if host not in (X64,ARM64):raise ValueError('host not qualified by this gate')
 if machine==X64:
  if (host==X64 and process_machine!=0) or (host==ARM64 and process_machine not in (0,X64)):raise ValueError('x64 image conflicts with observed process machine')
  route='windows-x64-native-host' if host==X64 else 'windows-x64-on-arm64-compatibility'
 elif machine==ARM64:
  if host!=ARM64 or process_machine!=0:raise ValueError('ARM64 image conflicts with process/host evidence')
  route='windows-arm64-abi-observation-held'
 else:raise ValueError('image machine has no supported route')
 # Even a correct-looking ARM64 image is never promoted by this x64-only compiler gate.
 return {'route':route,'artifact_machine':machine,'host_machine':host,
         'reported_process_machine':process_machine,'native_arm64_qualified':False,
         'execution_verified':False,'scope':'architecture consistency only; successful actual output must be observed separately'}

def inprocess_pair(host,process_machine,caller,library):
 if caller['dll'] or not library['dll']:raise ValueError('caller and DLL roles required')
 if caller['machine']!=library['machine']:raise ValueError('caller and DLL ABIs differ')
 a=classify(host,process_machine,caller,expected_machine=caller['machine'],expected_role='exe')
 b=classify(host,process_machine,library,expected_machine=caller['machine'],expected_role='dll')
 if a['route']!=b['route'] or caller['machine']!=X64:raise ValueError('not a supported x64 caller/DLL route')
 return {'route':a['route'],'caller_sha256':caller['sha256'],'dll_sha256':library['sha256'],
         'abi_calls_verified':False,'native_arm64_qualified':False}

def query_process(handle=None):
 """Query actual Windows process handle, not environment variables or runner labels."""
 if os.name!='nt':raise RuntimeError('Windows process evidence unavailable on this host')
 from ctypes import wintypes as wt
 k=ctypes.WinDLL('kernel32.dll',use_last_error=True)
 current=k.GetCurrentProcess;current.argtypes=[];current.restype=wt.HANDLE
 process=wt.HANDLE(int(handle)) if handle is not None else current()
 probe=k.IsWow64Process2
 probe.argtypes=[wt.HANDLE,ctypes.POINTER(wt.USHORT),ctypes.POINTER(wt.USHORT)]
 probe.restype=wt.BOOL
 actual=wt.USHORT();native=wt.USHORT()
 if not probe(process,ctypes.byref(actual),ctypes.byref(native)):raise ctypes.WinError(ctypes.get_last_error())
 query=k.QueryFullProcessImageNameW
 query.argtypes=[wt.HANDLE,wt.DWORD,wt.LPWSTR,ctypes.POINTER(wt.DWORD)]
 query.restype=wt.BOOL
 buf=ctypes.create_unicode_buffer(32768);n=wt.DWORD(len(buf))
 if not query(process,0,buf,ctypes.byref(n)):raise ctypes.WinError(ctypes.get_last_error())
 return {'reported_process_machine':actual.value,'host_machine':native.value,'image_path':buf.value}
