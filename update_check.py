"""Optional update companion. Python 3.10+, no third-party dependencies."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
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


def update_package(check_only):
    req = urllib.request.Request("https://api.github.com/repos/JukeNews/" + PROJECT + "/releases?per_page=30",
                                 headers={"User-Agent": PROJECT + "-update-check"})
    with urllib.request.urlopen(req, timeout=12) as response:
        tag = release_tag(json.loads(response.read(4_000_000)))
    if tag is None or version(tag) <= version(VERSION):
        print(PROJECT, "has no newer stable release.")
        return
    page = URL + "/releases/tag/" + tag
    if approve(f"{PROJECT} {tag} available. Open the official download page? {page}", check_only):
        webbrowser.open(page)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Report only, never prompt")
    parser.add_argument("--watch", action="store_true", help="Check now and daily while open")
    parser.add_argument("--release", action="store_true", help="Check releases even in a checkout")
    args = parser.parse_args()
    while True:
        try:
            source = (ROOT / ".git").exists() and not args.release
            (update_source if source else update_package)(args.check)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, EOFError, IndexError, KeyError) as exc:
            print("Update check failed:", exc, file=sys.stderr)
            if not args.watch:
                return 1
        if not args.watch:
            return 0
        time.sleep(86400)


if __name__ == "__main__":
    sys.exit(main())
