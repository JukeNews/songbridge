"""Actual live pipe contract: timeout != rejection, and file stdin != a live producer."""
from __future__ import annotations
import hashlib, os, subprocess, sys, tempfile, threading
from pathlib import Path

CAP = 16 * 1024 * 1024
DEADLINE = 45
HEADER = b'Title,Artist,Album,Duration,Spotify URL'
EMPTY = b'0 tracks, 0 Spotify batch(es) of up to 50, total 0:00\n'
OVER = b'SongBridge: stdin exceeds the 16777216-byte input limit.\n'
def require(ok, msg):
    if not ok: raise RuntimeError(msg)
def digest(path):
    with path.open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()

def observe(p, exe, wanted, probe):
    if os.name == 'nt':
        who = probe.query_process(p._handle)
        im = probe.inspect(who['image_path'])
        require(who['host_machine'] == 0x8664 and who['reported_process_machine'] == 0 and
                im['machine'] == 0x8664 and not im['dll'], 'case did not run native Windows AMD64')
        probe.classify(0x8664, 0, im, expected_machine=0x8664)
        actual = Path(who['image_path'])
    elif sys.platform.startswith('linux'):
        actual = Path('/proc') / str(p.pid) / 'exe'
    else: raise RuntimeError('unsupported execution host for this gate')
    require(os.path.samefile(actual, exe) and digest(actual) == wanted, 'different live executable')

def live_case(exe, wanted, work, env, extra, probe=None):
    # No real library data and no inherited token-bearing environment in the product.
    measure = [0]; errors = []; done = threading.Event()
    def feed(pipe):
        try:
            total = CAP + extra
            block = b' ' * 65536
            while measure[0] < total:
                size = min(len(block), total - measure[0])
                chunk = b'[]' + block[2:size] if measure[0] == 0 else block[:size]
                offset = 0
                while offset < len(chunk):
                    written = pipe.write(chunk[offset:])
                    require(written is not None and written > 0, 'producer made no progress')
                    offset += written
                    measure[0] += written
        except Exception as exc: errors.append(type(exc).__name__)
        finally: done.set() # DO NOT close the writer: the test owns EOF, not this thread.
    t = None
    with tempfile.TemporaryFile(dir=work) as so, tempfile.TemporaryFile(dir=work) as se:
        p = subprocess.Popen([str(exe)], cwd=work, env=env, stdin=subprocess.PIPE, stdout=so, stderr=se, bufsize=0)
        try:
            observe(p, exe, wanted, probe)
            t = threading.Thread(target=feed, args=(p.stdin,), daemon=True)
            t.start()
            require(done.wait(DEADLINE), 'producer did not finish before deadline')
            require(not errors and measure[0] == CAP + extra, 'bounded payload not fully written')
            if extra:
                require(not p.stdin.closed, 'producer EOF was sent before rejection')
                rc = p.wait(timeout=DEADLINE)
                require(not p.stdin.closed, 'write end closed before child exit')
            else:
                # Child may have consumed all bytes; it must still need either EOF or an extra byte.
                try: p.wait(timeout=0.4)
                except subprocess.TimeoutExpired: pass
                else: raise RuntimeError('inclusive cap was answered before EOF')
                p.stdin.close()
                rc = p.wait(timeout=DEADLINE)
            so.seek(0); se.seek(0)
            out = so.read(1024); err = se.read(1024)
            require((rc,out,err) == ((1,b'',OVER) if extra else (0,HEADER,EMPTY)), 'exit or exact stdout/stderr differs')
            require(not so.read(1) and not se.read(1),'unexpected extra output')
            return {'input_bytes':measure[0], 'child_exit':rc, 'exited_with_writer_open':bool(extra),
                    'stdout_sha256':hashlib.sha256(out).hexdigest(),'stderr_sha256':hashlib.sha256(err).hexdigest()}
        finally:
            if p.poll() is None: p.kill()
            p.wait(timeout=8)
            if t: t.join(timeout=3)
            p.stdin.close()
            require(t is None or not t.is_alive(),'producer did not terminate')
def run(exe, wanted, work, env, probe=None):
    exe=Path(exe).resolve(strict=True)
    require(digest(exe)==wanted,'wrong executable before live test')
    result=[live_case(exe,wanted,work,env,extra,probe) for extra in (0,1)]
    require(digest(exe)==wanted,'executable changed during run')
    return {'cases':result,'executable_sha256':wanted,'pre_eof_over_cap_verified':True}
