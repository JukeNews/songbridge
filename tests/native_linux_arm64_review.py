"""Assemble a review-only native Linux ARM64 SongBridge archive and test extracted executable."""
import gzip
import hashlib
import io
import json
import os
import platform
import re
import shutil
import stat
import struct
import subprocess
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REF = "4f0d846a9e868509987282a70a450f88ad40d038"
ARCH = "db755c912a1de54152ba1cb7bebcc0cf7266356416df4f29e650df3bae96a387"
BANNER = "blood 0.0.30 (#a0f93d20, store vintage #0a10e4f8)"
CENSUS = "60fb933453a9d5e0dddef6c6349734ef1daa0e4cd1d1b2b02d1ecc499ffe72b6"
PROFILE = "65088aa6a9e1a1806522bcd65673791bda1c25504b71d2edb6b4c20a531bb598"
PINS = {
    "main.blood": "2ab42206d15f0854a633f0f64abbc0c5289c1c030f180d446d985950ff67a91b",
    "lib.blood": "c6f4f8285066ae3958848813decea3a2a635be2af938d6f25317434a38122835",
    "package.blood": "3dede13a0e47cd8ec668fa34e1c93d7e306365e410c9de1990f5d250a99b5f45",
    "verify_candidate.py": "87ff1a1ff0342972de0ac330b86faa98abfa4dfd48034391c48644fabfdf45a3",
}
PRODUCT = "36d211c1b71c7cfd2835a4a5d9963f2d2cb72bafc827461a4a75e05f90f2e46e"
NOTICES = {
    "LICENSE": "b1fe69afe2f6fe0884efc8936dab69bbdf3a319b3828a965ee1304fbd6a60021",
    "THIRD-PARTY-NOTICES.md": "0be1dcd249c70068ec305d9ce9412d53a1934e66acb0cf0da09eec11f6a68f50",
    "UNICODE-LICENSE.txt": "e7a93b009565cfce55919a381437ac4db883e9da2126fa28b91d12732bc53d96",
}
NAME = "songbridge-core-linux-arm64"
ARCHIVE = "SongBridge-Blood-0.0.30-Linux-ARM64-REVIEW.tar.gz"
MEMBERS = {NAME, "LICENSE", "BLOOD-LICENSE", "BLOOD-THIRD-PARTY-NOTICES.md",
           "BLOOD-UNICODE-LICENSE.txt", "README.txt", "BUILD.json", "SHA256SUMS.txt"}
README = """SongBridge — optional offline JSON-to-CSV CLI review candidate.
Native Linux ARM64 (AArch64), built with experimental Blood 0.0.30.
Not the browser app, official stable product release, updater, installer or signed package.
No provider connection, account, OAuth, library transfer or automatic installation.

Verify SHA256SUMS.txt against these files before review. On native ARM64 Linux, run
./songbridge-core-linux-arm64 tracks.json
or provide UTF-8 JSON via stdin. CSV goes to stdout; summary/error to stderr.
Inclusive limits: 16 MiB input and 50,000 rows. Save bytes only after successful exit 0
into a fresh output path; do not redirect into an existing CSV or provide secrets.
The original project LICENSE and exact toolchain notices accompany this binary.
No actual provider requests are made. The legacy batch summary is not a provider estimate.
BUILD.json identifies the source and compiler; consult the external REVIEW-RECEIPT.json
for executed extraction proof. This package is for review only.
""".encode("utf-8")


def need(ok, why):
    if not ok:
        raise RuntimeError(why)


def h(b):
    return hashlib.sha256(b).hexdigest()


def sha(p):
    with Path(p).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def pin(p, digest):
    need(p.is_file() and not p.is_symlink() and sha(p) == digest, "source pin: " + p.name)


def readpin(p, digest):
    pin(p, digest)
    b = p.read_bytes()
    need(h(b) == digest, "changed input during read")
    return b


def canon(obj):
    return (json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=True,
                       allow_nan=False) + "\n").encode("ascii")


def sums(files):
    return "".join(h(v) + "  " + n + "\n" for n, v in sorted(files.items())).encode("ascii")


def run(args, env, cwd, timeout=300):
    r = subprocess.run([str(x) for x in args], cwd=cwd, env=env, capture_output=True, timeout=timeout)
    t = (r.stdout + r.stderr).decode("utf-8", "replace")
    print(t, end="", flush=True)
    need(r.returncode == 0, "command failed: " + str(args[0]))
    return t


def main():
    need(len(sys.argv) == 4, "usage: proof compiler-archive work")
    proof, archive, work = [Path(p).resolve(strict=True) for p in sys.argv[1:]]
    need(platform.system() == "Linux" and platform.machine() == "aarch64"
         and struct.calcsize("P") == 8 and os.environ.get("RUNNER_ARCH") == "ARM64"
         and not sys.flags.optimize, "native Linux ARM64 runner required")
    os.umask(0o077)
    shared = proof / "blood/macos030"
    pin(shared / "census_arm.py", CENSUS)
    sys.path.insert(0, str(shared))
    from census_arm import census, native_header

    def arm(p):
        with Path(p).open("rb") as f:
            head = native_header(f.read(64), "linux-arm64")
        need(head["machine"] == 183 and head["format"] == "ELF64", "not native AArch64 executable")
        return head

    process_header = arm("/proc/self/exe")
    pp = HERE / "selected_csv_linux_arm64_profile.json"
    profile = json.loads(readpin(pp, PROFILE))
    need(sha(archive) == ARCH and profile["archive_sha256"] == ARCH
         and profile["banner"] == BANNER and profile["store_files"] == 39,
         "compiler archive/profile identity")
    tc = work / "toolchain"
    census(archive, "linux-arm64", tc, profile)
    for n in ("blood", "blood-dev"):
        arm(tc / n)
    source = proof / "blood/songbridge_core"
    sub = work / "source"
    sub.mkdir()
    for n, digest in PINS.items():
        p = source / n
        pin(p, digest)
        if n.endswith(".blood"):
            shutil.copyfile(p, sub / n)
            pin(sub / n, digest)
    project_license = readpin(proof / "LICENSE", PRODUCT)
    notice_bytes = {"BLOOD-" + n: readpin(tc / n, digest) for n, digest in NOTICES.items()}
    need(len(project_license) == 5183 and {n: len(v) for n, v in notice_bytes.items()} ==
         {"BLOOD-LICENSE": 1064, "BLOOD-THIRD-PARTY-NOTICES.md": 28216,
          "BLOOD-UNICODE-LICENSE.txt": 1995}, "fixed notice byte counts")
    for n in ("home", "tmp", "cache", "out"):
        (work / n).mkdir()
    cc = Path(os.environ["BLOOD_CC"])
    need(cc.is_absolute() and cc.is_file(), "explicit Clang required")
    env = {"HOME": str(work / "home"), "TMPDIR": str(work / "tmp"),
           "PATH": str(cc.parent) + ":/usr/bin:/bin", "BLOOD_TOOLCHAIN": "local",
           "BLOOD_STD_STORE": str(tc / "std-store"), "BLOOD_CC": str(cc),
           "BLOOD_PKG_CACHE": str(work / "cache"), "BLOOD_OFFLINE": "1",
           "BLOOD_NO_VERDICT_CACHE": "1", "SOURCE_DATE_EPOCH": "0"}
    need(run([cc, "-dumpmachine"], env, sub).strip().startswith("aarch64"), "Clang target")
    b = tc / "blood"
    need(run([b, "--version"], env, sub).strip() == BANNER, "compiler banner")
    exe = sub / NAME
    run([b, "--frozen", "build", "--release", "--offline", "-o", exe], env, sub)
    header = arm(exe)
    need(0 < exe.stat().st_size <= 32 * 1024 * 1024, "review binary size bound")
    exe_digest = sha(exe)
    candidate_commit = os.environ.get("GITHUB_SHA", "")
    need(re.fullmatch("[0-9a-f]{40}", candidate_commit), "build commit identity")
    run_id = os.environ.get("GITHUB_RUN_ID", "")
    need(re.fullmatch("[0-9]+", run_id), "run identity")
    distro = platform.freedesktop_os_release()
    glibc = os.confstr("CS_GNU_LIBC_VERSION")
    need(distro.get("ID") == "ubuntu" and distro.get("VERSION_ID") == "24.04"
         and isinstance(glibc, str) and glibc.startswith("glibc "), "runner distribution")
    build = {"scope": "native Linux ARM64 offline CLI review; release false",
             "component_source": REF, "candidate_commit": candidate_commit,
             "proof_parent": "10039b7ce9d33a29f7855483f34ad3c29aa954c3", "ci_run": run_id,
             "host": platform.machine(), "process_elf": process_header,
             "runner_distribution": "ubuntu-24.04-arm", "glibc": glibc,
             "product_license_sha256": PRODUCT,
             "compiler_notice_sha256": {"BLOOD-" + n: digest for n, digest in NOTICES.items()},
             "source_sha256": PINS, "compiler": BANNER, "compiler_archive_sha256": ARCH,
             "compiler_sha256": profile["members"]["blood"]["sha256"],
             "store_sha256": profile["store_sha256"], "native_elf": header,
             "binary_sha256": exe_digest, "release": False}
    files = {NAME: readpin(exe, exe_digest), "LICENSE": project_license,
             "README.txt": README, "BUILD.json": canon(build), **notice_bytes}
    files["SHA256SUMS.txt"] = sums(files)
    need(set(files) == MEMBERS and sum(map(len, files.values())) <= 33 * 1024 * 1024
         and all(re.fullmatch("[A-Za-z0-9._-]+", n) for n in files),
         "fixed allowlisted flat package census")
    out = work / "out"
    packet = out / ARCHIVE
    with packet.open("xb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0, compresslevel=9) as gz:
            with tarfile.open(fileobj=gz, mode="w", format=tarfile.USTAR_FORMAT) as tf:
                for n, data in sorted(files.items()):
                    info = tarfile.TarInfo(n)
                    info.size = len(data)
                    info.mode = 0o755 if n == NAME else 0o644
                    info.uid = info.gid = info.mtime = 0
                    tf.addfile(info, io.BytesIO(data))
    packet_hash = sha(packet)
    dest = work / "extracted review - Ñ 車"
    dest.mkdir()
    with tarfile.open(packet, "r:gz") as tf:
        rows = tf.getmembers()
        need(len(rows) == 8 and len({m.name.casefold() for m in rows}) == 8
             and set(m.name for m in rows) == MEMBERS
             and sum(m.size for m in rows) <= 33 * 1024 * 1024, "archive membership/bound")
        for m in rows:
            mode = 0o755 if m.name == NAME else 0o644
            need(m.isfile() and m.size == len(files[m.name])
                 and m.mode == mode and m.uid == m.gid == m.mtime == 0
                 and not m.pax_headers and m.sparse is None, "archive metadata")
            with tf.extractfile(m) as f:
                data = f.read(m.size + 1)
                need(data == files[m.name], "archive member bytes")
            path = dest / m.name
            with path.open("xb") as f:
                f.write(data)
            os.chmod(path, mode)
            pin(path, h(files[m.name]))
            need(stat.S_IMODE(path.stat().st_mode) == mode, "extracted mode differs")
    pin(dest / "LICENSE", PRODUCT)
    for n, digest in NOTICES.items():
        pin(dest / ("BLOOD-" + n), digest)
    received_build = json.loads((dest / "BUILD.json").read_bytes())
    need(received_build == build and received_build["release"] is False
         and received_build["scope"] == "native Linux ARM64 offline CLI review; release false",
         "extracted build identity")
    extracted = dest / NAME
    need(arm(extracted) == header and sha(extracted) == exe_digest, "extracted ELF identity")
    manifest = (dest / "SHA256SUMS.txt").read_bytes()
    need(manifest == sums({n: (dest / n).read_bytes() for n in files if n != "SHA256SUMS.txt"}),
         "independent extracted checksum manifest")
    dyn = run(["/usr/bin/readelf", "-dW", extracted], env, dest)
    deps = re.findall(r"\(NEEDED\).*?Shared library: \[([^\]]+)\]", dyn)
    need("libc.so.6" in deps and set(deps) <=
         {"libc.so.6", "libm.so.6", "libgcc_s.so.1", "libdl.so.2", "libpthread.so.0",
          "librt.so.1", "libatomic.so.1"} and "(RPATH)" not in dyn and "(RUNPATH)" not in dyn,
         "unexpected dynamic dependencies")
    hdr = run(["/usr/bin/readelf", "-lW", extracted], env, dest)
    interp = re.findall(r"Requesting program interpreter: ([^\]]+)\]", hdr)
    need(len(interp) == 1 and interp[0] in
         ("/lib/ld-linux-aarch64.so.1", "/lib64/ld-linux-aarch64.so.1",
          "/lib/aarch64-linux-gnu/ld-linux-aarch64.so.1"), "unexpected interpreter")
    test_tmp = work / "fixtures - Ñ 車"
    test_tmp.mkdir()
    test_env = {"PATH": "/usr/bin:/bin", "HOME": str(work / "home"), "TMPDIR": str(test_tmp)}
    t = run([Path(sys.executable), source / "verify_candidate.py", "--exe", extracted], test_env, dest)
    passed = [x for x in t.splitlines() if x.startswith("PASS ")]
    need(t.splitlines()[-1] == "PORTABLE_CLI 22/22 passed"
         and len(passed) == len(set(passed)) == 22, "extracted CLI qualification")
    for n, digest in PINS.items():
        pin(source / n, digest)
        if n.endswith(".blood"):
            pin(sub / n, digest)
    need(sha(exe) == sha(extracted) == exe_digest and sha(packet) == packet_hash,
         "candidate binary/archive changed")
    receipt = {**build, "archive": ARCHIVE, "archive_sha256": packet_hash,
               "archive_bytes": packet.stat().st_size,
               "members": {n: {"bytes": len(data), "sha256": h(data)} for n, data in sorted(files.items())},
               "executed_extracted_portable_cli": 22, "native_dependencies": deps,
               "interpreter": interp[0], "temporary_review_artifact": True}
    for n, data in (("REVIEW-RECEIPT.json", canon(receipt)),
                    ("ARCHIVE-SHA256SUMS.txt", (packet_hash + "  " + ARCHIVE + "\n").encode("ascii"))):
        with (out / n).open("xb") as f:
            f.write(data)
    print(json.dumps(receipt, sort_keys=True))


if __name__ == "__main__":
    main()
