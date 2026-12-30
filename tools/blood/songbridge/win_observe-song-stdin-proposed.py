"""Observed child execution for separately authorized, trusted PE fixtures on Windows.
Uses documented suspended creation so even a very fast child can be inspected before it runs.
The Windows API path has not been exercised on this Linux development host.
"""
import ctypes,os,subprocess,tempfile
from pathlib import Path
from pe_probe import inspect,query_process,classify,X64

def run_observed(exe,args,cwd,env,expected_host,expected_machine=X64,timeout=180,stdin_data=None):
 if os.name!='nt':raise RuntimeError('Windows process execution is not available on this host')
 import msvcrt
 from ctypes import wintypes as W
 executable=Path(exe).resolve(strict=True);before=inspect(executable)
 if before['machine']!=expected_machine or before['dll']:raise ValueError('wrong PE machine or role before invocation')
 if timeout<=0 or timeout>600:raise ValueError('invalid timeout')
 if stdin_data is not None and (not isinstance(stdin_data,bytes) or len(stdin_data)>16777217):
  raise ValueError('synthetic stdin exceeds test bound')
 if any('\0' in str(x) for x in [executable,*args,cwd,*env.keys(),*env.values()]):raise ValueError('NUL in process arguments')
 class STARTUPINFO(ctypes.Structure):
  _fields_=[('cb',W.DWORD),('lpReserved',W.LPWSTR),('lpDesktop',W.LPWSTR),('lpTitle',W.LPWSTR),
    *[(name,W.DWORD) for name in ['dwX','dwY','dwXSize','dwYSize','dwXCountChars','dwYCountChars','dwFillAttribute','dwFlags']],
    ('wShowWindow',W.WORD),('cbReserved2',W.WORD),('lpReserved2',ctypes.POINTER(W.BYTE)),
    ('hStdInput',W.HANDLE),('hStdOutput',W.HANDLE),('hStdError',W.HANDLE)]
 class STARTUPINFOEX(ctypes.Structure):
  _fields_=[('StartupInfo',STARTUPINFO),('lpAttributeList',ctypes.c_void_p)]
 class PROCESS_INFORMATION(ctypes.Structure):
  _fields_=[('hProcess',W.HANDLE),('hThread',W.HANDLE),('dwProcessId',W.DWORD),('dwThreadId',W.DWORD)]
 k=ctypes.WinDLL('kernel32.dll',use_last_error=True)
 create=k.CreateProcessW
 create.argtypes=[W.LPCWSTR,W.LPWSTR,ctypes.c_void_p,ctypes.c_void_p,W.BOOL,W.DWORD,ctypes.c_void_p,W.LPCWSTR,ctypes.c_void_p,ctypes.POINTER(PROCESS_INFORMATION)]
 create.restype=W.BOOL
 init=k.InitializeProcThreadAttributeList;init.argtypes=[ctypes.c_void_p,W.DWORD,W.DWORD,ctypes.POINTER(ctypes.c_size_t)];init.restype=W.BOOL
 update=k.UpdateProcThreadAttribute;update.argtypes=[ctypes.c_void_p,W.DWORD,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_void_p];update.restype=W.BOOL
 delete=k.DeleteProcThreadAttributeList;delete.argtypes=[ctypes.c_void_p];delete.restype=None
 resume=k.ResumeThread;resume.argtypes=[W.HANDLE];resume.restype=W.DWORD
 wait=k.WaitForSingleObject;wait.argtypes=[W.HANDLE,W.DWORD];wait.restype=W.DWORD
 code=k.GetExitCodeProcess;code.argtypes=[W.HANDLE,ctypes.POINTER(W.DWORD)];code.restype=W.BOOL
 terminate=k.TerminateProcess;terminate.argtypes=[W.HANDLE,W.UINT];terminate.restype=W.BOOL
 close=k.CloseHandle;close.argtypes=[W.HANDLE];close.restype=W.BOOL
 command=ctypes.create_unicode_buffer(subprocess.list2cmdline([str(executable),*map(str,args)]))
 # Sorted explicit process environment; never inherit credentials implicitly.
 block=ctypes.create_unicode_buffer('\0'.join(f'{name}={val}' for name,val in sorted(env.items(),key=lambda x:x[0].upper()))+'\0\0')
 if len({n.upper() for n in env})!=len(env):raise ValueError('duplicate environment variables')
 with tempfile.TemporaryDirectory(dir=env.get('TEMP')) as temp:
  temp=Path(temp);out=temp/'stdout';err=temp/'stderr';run=None
  # Caller-selected bounded synthetic fixture; file-backed stdin is explicit
  # and permits binary bytes without shell interpolation or ambient handles.
  stdin_path=os.devnull
  if stdin_data is not None:
   stdin_path=temp/'stdin-fixture'
   Path(stdin_path).write_bytes(stdin_data)
  with open(stdin_path,'rb') as stdin,out.open('wb') as stdout,err.open('wb') as stderr:
   hs=[msvcrt.get_osfhandle(f.fileno()) for f in (stdin,stdout,stderr)]
   startup=STARTUPINFOEX();startup.StartupInfo.cb=ctypes.sizeof(startup);startup.StartupInfo.dwFlags=0x100
   startup.StartupInfo.hStdInput,startup.StartupInfo.hStdOutput,startup.StartupInfo.hStdError=hs
   pi=PROCESS_INFORMATION();started=False;finished=False;list_initialized=False
   attributes_size=ctypes.c_size_t()
   init(None,1,0,ctypes.byref(attributes_size))
   if not attributes_size.value:raise OSError('Failed to size process handle allowlist')
   attributes_buffer=ctypes.create_string_buffer(attributes_size.value)
   attributes=ctypes.cast(attributes_buffer,ctypes.c_void_p)
   startup.lpAttributeList=attributes
   allowed_handles=(W.HANDLE*3)(*hs)
   try:
    # Explicit PROC_THREAD_ATTRIBUTE_HANDLE_LIST, not ambient inherited handles.
    for h in hs:os.set_handle_inheritable(h,True)
    if not init(attributes,1,0,ctypes.byref(attributes_size)):raise ctypes.WinError(ctypes.get_last_error())
    list_initialized=True
    if not update(attributes,0,0x00020002,ctypes.cast(allowed_handles,ctypes.c_void_p),ctypes.sizeof(allowed_handles),None,None):
     raise ctypes.WinError(ctypes.get_last_error())
    # CREATE_SUSPENDED | CREATE_UNICODE_ENVIRONMENT | CREATE_NO_WINDOW | EXTENDED_STARTUPINFO_PRESENT
    if not create(str(executable),command,None,None,True,0x4|0x400|0x08000000|0x00080000,ctypes.cast(block,ctypes.c_void_p),str(cwd),ctypes.cast(ctypes.byref(startup),ctypes.c_void_p),ctypes.byref(pi)):
     raise ctypes.WinError(ctypes.get_last_error())
    started=True
    for h in hs:os.set_handle_inheritable(h,False)
    evidence=query_process(pi.hProcess)
    if evidence['host_machine']!=expected_host or not os.path.samefile(evidence['image_path'],executable):
     raise ValueError('unexpected actual process image/host')
    actual=inspect(evidence['image_path'])
    if actual['sha256']!=before['sha256']:raise ValueError('actual process image differs from pinned bytes')
    route=classify(evidence['host_machine'],evidence['reported_process_machine'],actual,expected_machine)
    if resume(pi.hThread)!=1:raise OSError('ResumeThread did not release exactly the initial suspend')
    status=wait(pi.hProcess,int(timeout*1000))
    if status==0x102:raise TimeoutError('actual child timed out')
    if status!=0:raise OSError('actual child wait failed')
    finished=True
    rc=W.DWORD()
    if not code(pi.hProcess,ctypes.byref(rc)):raise ctypes.WinError(ctypes.get_last_error())
    if inspect(executable)['sha256']!=before['sha256']:raise ValueError('child PE changed during execution')
    run={'rc':rc.value,'image':actual,'actual_image_matches':True,'process_executed':True,'architecture':route}
   finally:
    if list_initialized:delete(attributes)
    for h in hs:os.set_handle_inheritable(h,False)
    if started:
     if not finished:
      terminate(pi.hProcess,124);wait(pi.hProcess,5000)
     close(pi.hThread);close(pi.hProcess)
  if run is None:raise RuntimeError('no process result')
  return run,out.read_bytes(),err.read_bytes()
