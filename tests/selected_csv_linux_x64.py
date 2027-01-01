"""Build the pinned public SongBridge component and join exact selected-CSV fixture on native Linux x64."""
import hashlib
import json
import os
import platform
import re
import shutil
import struct
import subprocess
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARCH = "634709a5df3dcea0b6922ad6d48c426cfe92987f1457c4a13e678ab4915cf1ab"
ARCH_BYTES = 136224757
CENSUS = "63f46e4d8c39f597825714806634fe10296befa0a53bd63bb7bd64a788fe6d0e"
STORE = "5a7f6bbac5dc0ce6415d557a7c3490f572f382856b9c392c66b7598cca0ab511"
BANNER = "blood 0.0.30 (#b47e811c, store vintage #0a10e4f8)"
PINS = {
    "main.blood": "2ab42206d15f0854a633f0f64abbc0c5289c1c030f180d446d985950ff67a91b",
    "lib.blood": "c6f4f8285066ae3958848813decea3a2a635be2af938d6f25317434a38122835",
    "package.blood": "3dede13a0e47cd8ec668fa34e1c93d7e306365e410c9de1990f5d250a99b5f45",
}
PARITY = "6f68731f3bd4a2f7944d21d7a47cafe2152295c301b7c938acdddc54f5502375"
COMPILER = "40aa10632fa7fbcbbbd40fef9c830db6f9e4e7b67546ec5d76a7f82db5a077d4"
DEV = "948ad17f91f29e1e4888ad1f4150db68e8416aad6b699172f740f14f30eb3b26"
ROOTS = {"blood", "blood-dev", "std-store", "share", "LICENSE", "README.md",
         "THIRD-PARTY-NOTICES.md", "UNICODE-LICENSE.txt"}


def need(ok, why):
    if not ok:
        raise RuntimeError(why)


def sha(f):
    with Path(f).open("rb") as s:
        return hashlib.file_digest(s, "sha256").hexdigest()


def canon(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("ascii")


def pin(p, h):
    need(p.is_file() and not p.is_symlink() and sha(p) == h, "source pin: " + p.name)


def x64_header(block):
    need(len(block) >= 64 and block[:7] == b"\x7fELF\x02\x01\x01"
         and struct.unpack_from("<H", block, 16)[0] in (2, 3)
         and struct.unpack_from("<H", block, 18)[0] == 62, "not native ELF x86_64 executable")


def x64(p):
    with Path(p).open("rb") as f:
        x64_header(f.read(64))


def census(archive, dest=None):
    pin(archive, ARCH)
    need(archive.stat().st_size == ARCH_BYTES, "archive length")
    if dest is not None:
        need(not dest.exists(), "fresh toolchain destination required")
        dest.mkdir(mode=0o700)
    rows, stores, seen, dirs, headers = [], [], {}, [], set()
    total = 0
    with tarfile.open(archive, "r|gz") as t:
        for m in t:
            name = m.name
            parts = name.split("/")
            need(re.fullmatch(r"[A-Za-z0-9._/-]+", name) is not None
                 and all(p not in ("", ".", "..") and not p.endswith(".") for p in parts)
                 and parts[0] in ROOTS
                 and (len(parts) == 1 or parts[0] in ("share", "std-store")), "unsafe path")
            need(name.casefold() not in seen and len(seen) < 118, "duplicate/extra member")
            if len(parts) > 1:
                need(seen.get("/".join(parts[:-1]).casefold()) == "dir", "absent parent")
            need((m.isfile() or m.isdir()) and m.mode in (0o444, 0o555, 0o644, 0o755)
                 and m.uid == m.gid == 0 and m.mtime == 0 and m.sparse is None
                 and (not m.pax_headers or m.pax_headers in
                      ({"path": name}, {"path": name + "/"}))
                 and 0 <= m.size <= 600_000_000, "unexpected member metadata")
            total += m.size
            need(total <= 257343802, "expanded archive bound")
            kind = "file" if m.isfile() else "dir"
            seen[name.casefold()] = kind
            path = dest.joinpath(*parts) if dest is not None else None
            digest = ""
            if m.isdir():
                need(m.size == 0, "nonempty directory member")
                if path is not None:
                    path.mkdir(mode=0o700)
                    dirs.append((path, m.mode))
            else:
                h, n = hashlib.sha256(), 0
                out = path.open("xb") if path is not None else None
                try:
                    with t.extractfile(m) as f:
                        while block := f.read(1 << 20):
                            if n == 0 and name in ("blood", "blood-dev"):
                                x64_header(block)
                                headers.add(name)
                            n += len(block)
                            need(n <= m.size, "oversized member data")
                            h.update(block)
                            if out is not None:
                                out.write(block)
                finally:
                    if out is not None:
                        out.close()
                need(n == m.size, "truncated member")
                digest = h.hexdigest()
                if path is not None:
                    pin(path, digest)
                    os.chmod(path, m.mode)
                    os.utime(path, ns=(0, 0))
                    need(path.stat().st_mtime_ns == 0, "member mtime")
                if name.startswith("std-store/"):
                    stores.append([name, m.size, digest])
            rows.append([name, kind, m.size, m.mode, 0, digest])
    rows.sort()
    stores.sort()
    need(len(rows) == 118 and total == 257343802
         and sum(r[1] == "file" for r in rows) == 97
         and set(r[0].split("/")[0] for r in rows) == ROOTS
         and headers == {"blood", "blood-dev"}
         and hashlib.sha256(canon(rows)).hexdigest() == CENSUS, "whole archive census")
    need(len(stores) == 41 and sum(r[1] for r in stores) == 196690941
         and hashlib.sha256(canon(stores)).hexdigest() == STORE, "store census")
    if dest is not None:
        for path, mode in reversed(dirs):
            os.chmod(path, mode)
            os.utime(path, ns=(0, 0))
        need(sum(p.is_file() for p in dest.rglob("*")) == 97, "stage file census")
        pin(dest / "blood", COMPILER)
        pin(dest / "blood-dev", DEV)
    return {"archive": ARCH, "archive_census": CENSUS, "store_census": STORE,
            "store_files": len(stores), "store_bytes": sum(r[1] for r in stores)}


def run(args, env, cwd, timeout=300):
    r = subprocess.run([str(x) for x in args], cwd=cwd, env=env, capture_output=True,
                       timeout=timeout)
    t = (r.stdout + r.stderr).decode("utf-8", "replace")
    print(t, end="", flush=True)
    need(r.returncode == 0, "command failed: " + str(args[0]))
    return t


def main():
    need(len(sys.argv) == 4, "usage: proof archive work")
    proof, archive, work = [Path(p).resolve(strict=True) for p in sys.argv[1:]]
    need(platform.system() == "Linux" and platform.machine() == "x86_64"
         and struct.calcsize("P") == 8 and os.environ.get("RUNNER_ARCH") == "X64"
         and not sys.flags.optimize, "native Linux x64 host required")
    x64("/proc/self/exe")
    os.umask(0o077)
    tc = work / "toolchain"
    profile = census(archive, tc)
    source = proof / "blood/songbridge_core"
    sub = work / "source"
    sub.mkdir()
    for n, h in PINS.items():
        p = source / n
        pin(p, h)
        shutil.copyfile(p, sub / n)
        pin(sub / n, h)
    pin(HERE / "selected_csv_parity.mjs", PARITY)
    for n in ("home", "tmp", "cache"):
        (work / n).mkdir()
    cc = Path(os.environ["BLOOD_CC"])
    need(cc.is_absolute() and cc.is_file(), "explicit compiler required")
    env = {"HOME": str(work / "home"), "TMPDIR": str(work / "tmp"),
           "PATH": str(cc.parent) + ":/usr/bin:/bin", "BLOOD_TOOLCHAIN": "local",
           "BLOOD_STD_STORE": str(tc / "std-store"), "BLOOD_CC": str(cc),
           "BLOOD_PKG_CACHE": str(work / "cache"), "BLOOD_OFFLINE": "1",
           "BLOOD_NO_VERDICT_CACHE": "1", "SOURCE_DATE_EPOCH": "0"}
    need(run([cc, "-dumpmachine"], env, sub).strip().startswith("x86_64"), "compiler target")
    b = tc / "blood"
    need(run([b, "--version"], env, sub).strip() == BANNER, "compiler banner")
    need(run([b, "check", "--offline"], env, sub).strip() == "ok: check", "compiler check")
    exe = sub / "native-core"
    run([b, "--frozen", "build", "--release", "--offline", "-o", exe], env, sub)
    x64(exe)
    dyn = run(["/usr/bin/readelf", "-dW", exe], env, sub)
    deps = re.findall(r"\(NEEDED\).*?Shared library: \[([^\]]+)\]", dyn)
    need("libc.so.6" in deps and set(deps) <=
         {"libc.so.6", "libm.so.6", "libgcc_s.so.1", "libdl.so.2", "libpthread.so.0",
          "librt.so.1", "libatomic.so.1"} and "(RPATH)" not in dyn
         and "(RUNPATH)" not in dyn, "unexpected dependency")
    hdr = run(["/usr/bin/readelf", "-lW", exe], env, sub)
    interp = re.findall(r"Requesting program interpreter: ([^\]]+)\]", hdr)
    need(interp == ["/lib64/ld-linux-x86-64.so.2"], "unexpected interpreter")
    for n, h in PINS.items():
        pin(source / n, h)
        pin(sub / n, h)
    digest = sha(exe)
    print(json.dumps({"scope": "native Linux x64 synthetic selected-CSV candidate build",
                      "compiler": BANNER, "compiler_sha256": COMPILER, "store": profile,
                      "native_exe_sha256": digest, "source_sha256": PINS,
                      "parity_script_sha256": PARITY, "host": platform.machine(),
                      "dependencies": deps, "release": False}, sort_keys=True))


if __name__ == "__main__":
    main()
