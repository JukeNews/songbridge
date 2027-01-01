"""Optional update companion. Python 3.10+, no third-party dependencies."""
import argparse
import hashlib
import ssl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import webbrowser

PROJECT = "songbridge"
VERSION = "1.1.1"
ROOT = Path(__file__).resolve().parent
URL = "https://github.com/JukeNews/" + PROJECT


def git(*args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["GIT_TERMINAL_PROMPT"] = "0"
    cmd = ["git", "-c", "core.hooksPath=" + os.devnull, "-c", "protocol.allow=never",
           "-c", "protocol.https.allow=always", "-c", "fetch.recurseSubmodules=false"]
    return subprocess.check_output(cmd + list(args), cwd=ROOT, env=env, timeout=90).decode().strip()


def approve(question, check_only):
    print(question, flush=True)
    if check_only or not sys.stdin or not sys.stdin.isatty():
        return False
    return input("Type yes to approve, or press Enter to skip: ").strip().lower() == "yes"


def clean(head):
    if (git("symbolic-ref", "--short", "HEAD") != "main"
            or git("rev-parse", "HEAD") != head
            or git("status", "--porcelain", "--untracked-files=normal")):
        raise RuntimeError("Requires a clean, unchanged main checkout. No installation performed.")


def update_source(check_only):
    head = git("rev-parse", "HEAD")
    target = git("ls-remote", "--exit-code", URL + ".git", "refs/heads/main").split()[0]
    if not re.fullmatch("[0-9a-f]{40}", target):
        raise RuntimeError("Invalid Git revision")
    if head == target:
        print(PROJECT, "is current.")
        return
    if not approve(f"Review {URL}/compare/{head}...{target}\nInstall this source revision?", check_only):
        return
    clean(head)
    git("fetch", "--no-tags", "--no-recurse-submodules", URL + ".git", "refs/heads/main")
    if git("rev-parse", "FETCH_HEAD") != target:
        raise RuntimeError("Upstream changed. Check again before approving.")
    git("merge-base", "--is-ancestor", head, target)
    clean(head)
    git("merge", "--ff-only", "--no-overwrite-ignore", target)
    print("Source updated. Restart or rebuild as appropriate. Previous revision:", head)


def version(tag):
    if not re.fullmatch(r"v?[0-9]+\.[0-9]+\.[0-9]+", tag):
        return None
    return tuple(map(int, tag.lstrip("v").split(".")))


def release_tag(releases):
    tags = [r["tag_name"] for r in releases if not r.get("draft")
            and not r.get("prerelease") and version(r.get("tag_name", ""))]
    return max(tags, key=version, default=None)


def update_package(check_only, stage=False):
    if stage:
        return stage_update(check_only)
    tag = release_tag(read_release_feed())
    if tag is None or version(tag) <= version(VERSION):
        print(PROJECT, "has no newer stable release.")
        return
    page = URL + "/releases/tag/" + tag
    if approve(f"{PROJECT} {tag} available. Open the official download page? {page}", check_only):
        webbrowser.open(page)


RELEASES_API = 'https://api.github.com/repos/JukeNews/songbridge/releases?per_page=30'
ASSET_LIMITS = {'index.html': 4*1024*1024, 'update_check.py': 1024*1024, 'LICENSE': 128*1024, 'SHA256SUMS.txt': 4096}
DATA_FILES = ('index.html', 'update_check.py', 'LICENSE')
CDN_HOSTS = frozenset({'release-assets.githubusercontent.com', 'objects.githubusercontent.com', 'github-releases.githubusercontent.com'})

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def sha256(data):
    return hashlib.sha256(data).hexdigest()

def asset_url(tag, name):
    return URL + '/releases/download/' + tag + '/' + name

def stable_plan(rows, current=VERSION):
    require(type(rows) is list and len(rows) <= 30, 'invalid release feed')
    stable = []
    for row in rows:
        require(type(row) is dict, 'invalid release entry')
        tag = row.get('tag_name')
        if type(tag) is not str or version(tag) is None:
            continue
        require(type(row.get('draft')) is bool and type(row.get('prerelease')) is bool, 'invalid release flags')
        if row['draft'] or row['prerelease']:
            continue
        stable.append((version(tag), row))
    if not stable:
        return None
    highest = max(v for v, _ in stable)
    if highest <= version(current):
        return None
    matches = [row for v, row in stable if v == highest]
    require(len(matches) == 1, 'ambiguous newest stable version')
    row = matches[0]
    tag = row['tag_name']
    require(tag == 'v' + '.'.join(str(n) for n in highest), 'noncanonical stable release tag; review manually')
    page = URL + '/releases/tag/' + tag
    require(row.get('html_url') == page and type(row.get('id')) is int and row['id'] > 0, 'release identity differs')
    assets = row.get('assets')
    require(type(assets) is list and len(assets) == len(ASSET_LIMITS), 'stable browser package asset set differs; review manually')
    pins = {}
    ids = set()
    for a in assets:
        require(type(a) is dict, 'invalid release asset')
        n, ident, size, digest = (a.get(k) for k in ('name', 'id', 'size', 'digest'))
        require(type(n) is str and n in ASSET_LIMITS and n not in pins, 'unexpected or duplicate release asset')
        require(type(ident) is int and ident > 0 and ident not in ids and a.get('state') == 'uploaded', 'invalid release asset identity')
        require(type(size) is int and 0 < size <= ASSET_LIMITS[n], 'unexpected release asset size')
        require(type(digest) is str and re.fullmatch(r'sha256:[0-9a-f]{64}', digest) is not None, 'missing/invalid official asset SHA256')
        expected = asset_url(tag, n)
        require(a.get('browser_download_url') == expected, 'unexpected release asset URL')
        ids.add(ident)
        pins[n] = {'id': ident, 'size': size, 'sha256': digest[7:], 'url': expected}
    require(set(pins) == set(ASSET_LIMITS), 'missing browser package assets')
    return {'id': row['id'], 'tag': tag, 'page': page, 'assets': pins}

def parse_sums(data):
    require(type(data) is bytes and len(data) <= ASSET_LIMITS['SHA256SUMS.txt'], 'invalid sums')
    parsed = {}
    for line in data.decode('ascii').splitlines():
        m = re.fullmatch(r'([0-9a-f]{64}) [ *](index\.html|update_check\.py|LICENSE)', line)
        require(m is not None and m[2] not in parsed, 'unexpected or duplicate checksum filename')
        parsed[m[2]] = m[1]
    require(set(parsed) == set(DATA_FILES), 'checksum set differs')
    return parsed

def verify_bytes(pin, data):
    require(type(data) is bytes and len(data) == pin['size'] and sha256(data) == pin['sha256'], 'release asset size or SHA256 mismatch')
    return data

def collect_verified(plan, fetch):
    pins = plan['assets']
    m = pins['SHA256SUMS.txt']
    manifest = verify_bytes(m, fetch(m['url'], m['size']))
    sums = parse_sums(manifest)
    require(all(sums[n] == pins[n]['sha256'] for n in DATA_FILES), 'release metadata and checksum file disagree')
    out = {'SHA256SUMS.txt': manifest}
    for n in DATA_FILES:
        p = pins[n]
        out[n] = verify_bytes(p, fetch(p['url'], p['size']))
    validate_package_version(plan, out)
    return out

def validate_package_version(plan, payloads):
    expected = version(plan['tag'])
    companion = payloads['update_check.py'].decode('utf-8', 'strict')
    html = payloads['index.html'].decode('utf-8', 'strict')
    py = re.findall(r'^VERSION = "([0-9]+\.[0-9]+\.[0-9]+)"$', companion, re.MULTILINE)
    browser = re.findall(r'const current = \[([0-9]+), ([0-9]+), ([0-9]+)\];', html)
    require(len(py) == len(browser) == 1 and version(py[0]) == expected
            and tuple(map(int, browser[0])) == expected,
            'stable package version markers differ; review manually')

def asset_initial(url):
    return re.fullmatch(re.escape(URL)+r'/releases/download/v[0-9]+\.[0-9]+\.[0-9]+/(?:index\.html|update_check\.py|LICENSE|SHA256SUMS\.txt)', url) is not None

def allowed_download_url(url, initial, asset=False):
    if not (asset_initial(initial) if asset else initial == RELEASES_API):
        return False
    p = urllib.parse.urlsplit(url)
    if p.scheme != 'https' or p.username is not None or p.password is not None or p.port not in (None,443) or p.fragment:
        return False
    return url == initial or (asset and p.hostname in CDN_HOSTS)

class ReleaseRedirect(urllib.request.HTTPRedirectHandler):
    max_redirections = 5
    max_repeats = 2
    def __init__(self, initial, asset):
        self.initial, self.asset = initial, asset

    def redirect_request(self, req, fp, code, msg, hdrs, newurl):
        target = urllib.parse.urljoin(req.full_url, newurl)
        require(allowed_download_url(target, self.initial, self.asset), 'release redirect outside approved HTTPS origins')
        return super().redirect_request(req, fp, code, msg, hdrs, target)

def fetch_https(url, limit, *, asset=False):
    require(allowed_download_url(url, url, asset), 'unapproved initial update URL')
    cap = max(ASSET_LIMITS.values()) if asset else 4_000_000
    require(type(limit) is int and 0 < limit <= cap, 'invalid download limit')
    headers = {'User-Agent':'songbridge-update-check','Accept-Encoding':'identity','Accept':'application/octet-stream' if asset else 'application/vnd.github+json'}
    req = urllib.request.Request(url, headers=headers)
    opener = urllib.request.build_opener(ReleaseRedirect(url,asset), urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    with opener.open(req, timeout=20) as r:
        require(allowed_download_url(r.geturl(), url, asset), 'download ended outside approved origins')
        length = r.headers.get('Content-Length')
        if length is not None:
            require(length.isdecimal() and int(length) <= limit, 'download too large')
        data = r.read(limit+1)
        require(len(data) <= limit, 'download exceeds bound')
        return data

def read_release_feed():
    return json.loads(fetch_https(RELEASES_API,4_000_000))

def fetch_release_asset(url,size):
    return fetch_https(url,size,asset=True)

def stage_destination(parent,tag):
    require(re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+',tag) is not None,'invalid stage tag')
    return Path(parent).resolve(strict=True)/('SongBridge-'+tag)

def write_verified_stage(dest, plan, payloads):
    pins = plan['assets']
    require(set(payloads) == set(ASSET_LIMITS), 'missing staged bytes')
    for n in ASSET_LIMITS:
        verify_bytes(pins[n], payloads[n])
    sums = parse_sums(payloads['SHA256SUMS.txt'])
    require(all(sums[n] == pins[n]['sha256'] for n in DATA_FILES), 'manifest differs before stage')
    validate_package_version(plan, payloads)
    dest = Path(dest)
    require(dest == stage_destination(dest.parent,plan['tag']), 'unexpected stage destination')
    dest.mkdir(mode=0o700)
    try:
        for n in DATA_FILES+('SHA256SUMS.txt',):
            require(not dest.is_symlink() and dest.resolve(strict=True) == dest, 'stage directory changed')
            with (dest/n).open('xb') as f:
                f.write(payloads[n])
                f.flush()
                os.fsync(f.fileno())
            with (dest/n).open('rb') as f:
                verify_bytes(pins[n], f.read(pins[n]['size']+1))
        receipt = {'scope':'verified staged browser package, not installed','tag':plan['tag'],'release_id':plan['id'],'page':plan['page'],'assets':{n:{'size':p['size'],'sha256':p['sha256']} for n,p in pins.items()}}
        receipt_tmp = dest / '.UPDATE-RECEIPT.tmp'
        with receipt_tmp.open('xb') as f:
            f.write((json.dumps(receipt,sort_keys=True,indent=2)+'\n').encode('utf-8'))
            f.flush()
            os.fsync(f.fileno())
        receipt_tmp.rename(dest / 'UPDATE-RECEIPT.json')
    except (OSError,ValueError,RuntimeError) as exc:
        raise RuntimeError(f'Incomplete new stage at {dest}; original package untouched. Do not launch it.') from exc
    return dest

def stage_update(check_only, *, parent=None, get_feed=read_release_feed, fetch=fetch_release_asset, ask=approve):
    plan = stable_plan(get_feed())
    if plan is None:
        print(PROJECT,'has no newer stable release.')
        return None
    dest = stage_destination(ROOT.parent if parent is None else parent,plan['tag'])
    print('Stable browser package:',plan['tag'],plan['page'])
    for n,p in sorted(plan['assets'].items()):
        print(n,p['size'],p['sha256'])
    if check_only:
        return None
    if dest.exists() or dest.is_symlink():
        print('Stage destination exists; untouched:',dest)
        return None
    if not ask(f'Download and stage the verified package in {dest}? The current copy is unchanged.',False):
        return None
    require(stable_plan(get_feed()) == plan,'release changed after approval; check again')
    data = collect_verified(plan,fetch)
    require(stable_plan(get_feed()) == plan,'release changed during download; check again')
    result = write_verified_stage(dest,plan,data)
    print('Verified new package:',result)
    print('Current copy untouched. Finish transfers, close the old tab/server, then run python -m http.server 8000 --bind 127.0.0.1 from the new folder and visit the same registered loopback URL. No automatic installation or launch.')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Report only, never prompt")
    parser.add_argument("--watch", action="store_true", help="Check now and daily while open")
    parser.add_argument("--release", action="store_true", help="Check releases even in a checkout")
    parser.add_argument("--stage", action="store_true", help="Verify and stage a newer stable browser package; never replace or launch")
    args = parser.parse_args()
    if args.stage and (ROOT / ".git").exists() and not args.release:
        parser.error("--stage in a checkout requires --release")
    while True:
        try:
            source = (ROOT / ".git").exists() and not args.release
            if source:
                update_source(args.check)
            else:
                update_package(args.check, args.stage)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, EOFError, IndexError, KeyError) as exc:
            print("Update check failed:", exc, file=sys.stderr)
            if not args.watch:
                return 1
        if not args.watch:
            return 0
        time.sleep(86400)


if __name__ == "__main__":
    sys.exit(main())
