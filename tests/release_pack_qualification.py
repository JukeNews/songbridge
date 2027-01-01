"""Detached, synthetic release-pack qualification; no release/API/provider calls."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
FILES = ("index.html", "update_check.py", "LICENSE")
MANIFEST = "SHA256SUMS.txt"
SHA = lambda b: hashlib.sha256(b).hexdigest()
LEGACY = {
    "index.html": "7a64c77aa41e825f28267e0d221ff9b0a0782bbf20d2859c10ba754c5d40855f",
    "update_check.py": "389844255108d205cc9258eff999f4f2c79f50fe0c59637aed8f0a9a0e306850",
    "LICENSE": "36d211c1b71c7cfd2835a4a5d9963f2d2cb72bafc827461a4a75e05f90f2e46e",
    MANIFEST: "e7eb92181c484f4d580c0700d4a901d02792fc0633fba92607eecddabdd7b76f",
}
PRE_VERSION_REVIEWED = {
    "index.html": "82128329f4c642cc83073d8cfb5509ec1f3dbe16963392b20df705295c150254",
    "update_check.py": "81edaf60d990250ee3955ee10612788458cee13cb211700bd0b186eba38a724e",
    "LICENSE": LEGACY["LICENSE"],
}
CANDIDATE = {
    "index.html": "36e981c2519ff6776ffd79968785c4327774731d061e0e47ccf49efd64cd52f9",
    "update_check.py": "1ed1b6e776d70669f25446e12de12c4ed95d680444bf96712f0b2d0daf0e9d21",
    "LICENSE": LEGACY["LICENSE"],
}
CANDIDATE_PACKAGE_JSON = "67bcc38fb7d904d5330ed7cf1b82606f847b7c797adbb8b55c69fae6d3cbe7e0"
def require(ok, message):
    if not ok:
        raise AssertionError(message)
def seal(data):
    require(set(data) == set(FILES), "expected exact three source assets")
    return {**data, MANIFEST: "".join(f"{SHA(data[n])}  {n}\n" for n in FILES).encode("ascii")}
def asset_hashes(data):
    return {n: SHA(b) for n, b in data.items()}
def payloads(directory):
    return seal({n: (directory / n).read_bytes() for n in FILES})
def read_package(directory):
    return {n: (directory / n).read_bytes() for n in (*FILES, MANIFEST)}
def write_package(directory, data):
    directory.mkdir(exist_ok=False)
    for n, b in data.items():
        with (directory/n).open("xb") as stream:
            stream.write(b)
    require(read_package(directory) == data, "packaging did not round trip")
def version_of(data):
    p = re.findall(rb'^VERSION = "([0-9]+\.[0-9]+\.[0-9]+)"$', data["update_check.py"], re.M)
    h = re.findall(rb'const current = \[([0-9]+), ([0-9]+), ([0-9]+)\];', data["index.html"])
    require(len(p) == len(h) == 1 and p[0] == b".".join(h[0]), "single marker in both files expected")
    return tuple(map(int, p[0].split(b".")))
def version_text(v):
    return ".".join(map(str, v))
def bump(data, old, new):
    require(version_of(data) == old, "previous version mismatch")
    source = {n: data[n] for n in FILES}
    for n, before, after in (
        ("update_check.py", f'VERSION = "{version_text(old)}"', f'VERSION = "{version_text(new)}"'),
        ("index.html", "const current = ["+", ".join(map(str,old))+"];", "const current = ["+", ".join(map(str,new))+"];"),
    ):
        a,b = before.encode(), after.encode()
        require(source[n].count(a) == 1, "nonunique marker")
        source[n] = source[n].replace(a,b)
        require(source[n].count(b) == 1 and source[n].replace(b,a) == data[n], "non-version payload changed")
    result = seal(source)
    require(version_of(result) == new and result["LICENSE"] == data["LICENSE"], "bump failed")
    return result
def help_result(path, *args):
    return subprocess.run([sys.executable, "-I", "-B", str(path), *args],
                          capture_output=True, text=True, timeout=10, check=False)
def row_for(u, tag, data, number=900010):
    return {
        "id": number, "tag_name": tag, "draft": False, "prerelease": False,
        "html_url": u.URL + "/releases/tag/" + tag,
        "assets": [
            {"id": number*10+i+1, "name": n, "size": len(b), "digest": "sha256:"+SHA(b), "state": "uploaded",
             "browser_download_url": u.asset_url(tag,n)}
            for i,(n,b) in enumerate(data.items())],
    }
def load_companion(path):
    spec = importlib.util.spec_from_file_location("songbridge_fixture", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
def reject(fn):
    try:
        fn()
    except (ValueError, RuntimeError):
        return
    raise AssertionError("expected fixture rejection")
def run(legacy_dir, out):
    original_inputs = payloads(ROOT)
    stable_inputs = payloads(legacy_dir)
    require(asset_hashes(stable_inputs) == LEGACY, "legacy source/reconstructed released manifest differs")
    require(all(SHA(original_inputs[n]) == CANDIDATE[n] for n in FILES), "exact versioned candidate source differs")
    before_old = version_of(stable_inputs)
    before_new = version_of(original_inputs)
    require(before_old == (1,1,1) and before_new == (1,2,0), "expected legacy and proposed release versions")
    prior = bump(original_inputs,before_new,before_old)
    require(all(SHA(prior[n]) == PRE_VERSION_REVIEWED[n] for n in FILES), "candidate differs beyond single version marker")
    package_bytes = (ROOT/"package.json").read_bytes()
    require(SHA(package_bytes) == CANDIDATE_PACKAGE_JSON and json.loads(package_bytes)["version"] == version_text(before_new), "package metadata differs")
    old_cli = help_result(legacy_dir/"update_check.py","--help")
    old_stage = help_result(legacy_dir/"update_check.py","--release","--stage","--check")
    new_cli = help_result(ROOT/"update_check.py","--help")
    require(old_cli.returncode == 0 and "--stage" not in old_cli.stdout
            and old_stage.returncode == 2 and "unrecognized arguments: --stage" in old_stage.stderr
            and new_cli.returncode == 0 and "--stage" in new_cli.stdout, "bootstrap CLI evidence differs")
    # Detached temporary versions only, never a live tag or release.
    boot_v = before_new
    next_v = (*boot_v[:2], boot_v[2]+1)
    boot_tag, next_tag = "v"+version_text(boot_v), "v"+version_text(next_v)
    bootstrap = original_inputs
    newer = bump(bootstrap,boot_v,next_v)
    out.mkdir(exist_ok=False)
    old_path = out/("legacy-v"+version_text(before_old))
    boot_path = out/("bootstrap-"+boot_tag)
    write_package(old_path,stable_inputs)
    write_package(boot_path,bootstrap)
    # The staging-capable bootstrap module is the actual staged source with only version changed.
    u = load_companion(boot_path/"update_check.py")
    require(u.VERSION == version_text(boot_v), "boot module version mismatch")
    r = row_for(u,next_tag,newer)
    feed_calls=[]; fetch_calls=[]; asked=[]; network=[]
    def forbidden_network(event, args):
        if event in ("socket.connect", "socket.getaddrinfo", "socket.gethostbyname"):
            network.append(event); raise RuntimeError("fixture denies network")
    sys.addaudithook(forbidden_network)
    def get_feed():
        feed_calls.append(1); return [copy.deepcopy(r)]
    def fetch(url,size):
        name=url.rsplit("/",1)[-1]
        require(name in newer and url == u.asset_url(next_tag,name) and size == len(newer[name]), "wrong fetch")
        fetch_calls.append(name)
        return newer[name]
    def ask(prompt,check_only):
        require(not check_only and str(boot_path.parent/("SongBridge-"+next_tag)) in prompt,"unexpected prompt")
        asked.append(1); return True
    staged = u.stage_update(False,parent=out,get_feed=get_feed,fetch=fetch,ask=ask)
    require(staged == out/("SongBridge-"+next_tag), "stage missing")
    require(len(feed_calls)==3 and asked==[1] and fetch_calls==[MANIFEST,*FILES], "real stage transaction order changed")
    require(set(p.name for p in staged.iterdir())==set(newer)|{"UPDATE-RECEIPT.json"} and read_package(staged)==newer, "staged bytes or contents differ")
    receipt = json.loads((staged/"UPDATE-RECEIPT.json").read_bytes())
    require(receipt == {
        "tag": next_tag, "release_id": r["id"], "page": r["html_url"], "scope": "verified staged browser package, not installed",
        "assets": {n: {"size":len(b),"sha256":SHA(b)} for n,b in newer.items()},
    }, "success receipt does not describe staged bytes")
    # Collision cannot prompt, redownload, or mutate.
    def stop(*a): raise AssertionError("unexpected prompt/download")
    require(u.stage_update(False,parent=out,get_feed=get_feed,fetch=stop,ask=stop) is None and read_package(staged)==newer,
            "existing stage collision")
    require(u.stable_plan([row_for(u,boot_tag,bootstrap),row_for(u,"v"+version_text(before_old),stable_inputs)]) is None, "current/old plan accepted")
    negatives = ["stage-collision", "current-and-older"]
    def test_rejected(name, rr, fetcher):
        directory = out/("negative-"+name)
        directory.mkdir()
        reject(lambda:u.stage_update(False,parent=directory,get_feed=lambda:[rr],fetch=fetcher,ask=lambda *_:True))
        require(not list(directory.iterdir()), "rejected stage wrote assets")
        negatives.append(name)
    for n in (*FILES,MANIFEST):
        def tamper(url,size,name=n):
            b=newer[url.rsplit("/",1)[1]]
            return bytes([b[0]^1])+b[1:] if url.endswith("/"+name) else b
        test_rejected("bytes-"+n.replace(".","_"),r,tamper)
    for n in ("index.html","update_check.py"):
        # Feed+manifest hashes agree, but one embedded version remains old.
        changed={k: newer[k] for k in FILES};changed[n]=bootstrap[n]
        changed=seal(changed)
        test_rejected("marker-"+n.replace(".","_"),row_for(u,next_tag,changed),
                      lambda url,size,p=changed:p[url.rsplit("/",1)[1]])
    changed=dict(newer)
    a=changed[MANIFEST]; changed[MANIFEST]=bytes([ord("0") if a[0]!=ord("0") else ord("1")])+a[1:]
    test_rejected("manifest-conflict",row_for(u,next_tag,changed),lambda url,size:changed[url.rsplit("/",1)[1]])
    require(read_package(old_path)==stable_inputs and read_package(boot_path)==bootstrap and payloads(ROOT)==original_inputs
            and payloads(legacy_dir)==stable_inputs and (ROOT/"package.json").read_bytes()==package_bytes and network==[], "originals or network fence changed")
    report = {"scope":"synthetic local release metadata, exact reviewed v1.2.0 candidate (four flat release assets), version-only future copy; not a real release or install",
              "candidate":{"tag":boot_tag,"packageJsonVersion":version_text(before_new),"packageJsonSHA256":SHA(package_bytes),"assetSizes":{n:len(b) for n,b in bootstrap.items()},"sha256":asset_hashes(bootstrap),"priorReviewedSourceVerified":True},
              "legacy":{"folder":old_path.name,"version":version_text(before_old),"sha256":asset_hashes(stable_inputs),"oldStageExit":old_stage.returncode},
              "bootstrap":{"folder":boot_path.name,"tag":boot_tag,"sha256":asset_hashes(bootstrap),"stageHelpExit":new_cli.returncode},
              "staged":{"folder":staged.name,"tag":next_tag,"sha256":asset_hashes(newer),"receipt":receipt,
                        "receiptSHA256":SHA((staged/"UPDATE-RECEIPT.json").read_bytes())},
              "positive":{"metadataReads":3,"approvalCount":len(asked),"assetFetchOrder":fetch_calls,"originalsUnchanged":True},
              "negatives":negatives,"network":network}
    (out/"qualification.json").write_text(json.dumps(report, indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps(report,sort_keys=True))
if __name__ == "__main__":
    require(len(sys.argv)==3,"usage: script LEGACY_CHECKOUT NEW_OUTPUT_DIRECTORY")
    run(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]).resolve())
