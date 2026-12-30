# SongBridge offline CSV CLI · Blood 0.0.28 candidate

This is source for an optional offline JSON-to-CSV command, not an installer or a replacement for the SongBridge browser app. It contains no songs, user libraries, compiler, or executable. The currently released browser and the original .23 prerelease have not changed.

**What changed since the .23 prerelease:** valid CSV and summary bytes stay compatible with the tested cases. Input is capped at 16 MiB and 50,000 rows (both inclusive). An invalid UTF-8 sequence, malformed input, too many rows, oversized input or overflowing total duration returns exit code 1 without writing a partial CSV. The parser and validation changes are in `main.blood`. The underlying `lib.blood` and `package.blood` are byte-identical to the .23 tag. The package manifest still says `0.1.0`; that is the component's declared version, not the compiler version and not a new app release.

## Build and run

Use the official [Blood v0.0.28 release](https://github.com/anomalyco/blood/releases/tag/v0.0.28). For Windows x64, use a Visual Studio x64 C++ Developer shell with the Windows SDK and Clang/LLD available. Work in `blood/songbridge_core` from a fresh directory. No sign-in, browser or Spotify API is necessary.

```text
blood --version
blood check
blood --frozen check
blood --frozen test --engine vm --all-reaching
blood --frozen test --engine native --release --all-reaching
blood --frozen build sb_core.main --target x86_64-pc-windows-msvc --release -o songbridge_core-windows-x64.exe
python verify_candidate.py --exe ./songbridge_core-windows-x64.exe
```

Run `.\songbridge_core-windows-x64.exe ".\tracks.json"` in PowerShell. On Linux x64, use the same checks, build with `blood --frozen build --release -o songbridge_core` and run `./songbridge_core tracks.json`. With no argument the program reads UTF-8 JSON from standard input. CSV goes to stdout; a short summary or failure goes to stderr. The input can be as small as `[{"title":"Example","artist":"Sample"}]`. Avoid shell redirection to an existing CSV; shells can truncate it even when the CLI rejects the input. Do not feed passwords or OAuth tokens to the CLI.

To save exact CSV bytes **only if the command succeeds**, without overwriting an existing file, use Python 3 on Windows:
```powershell
python -c "import pathlib,subprocess; data=subprocess.run([r'.\songbridge_core-windows-x64.exe','tracks.json'],stdout=subprocess.PIPE,check=True).stdout; pathlib.Path('tracks.csv').open('xb').write(data)"
```

**Scope:** the historical 50-ID batch estimate is retained only to preserve the legacy CLI summary. The current browser uses groups of up to 40 full track URIs. This CLI neither calls Spotify nor estimates actual browser requests. No OAuth login, GUI, updater, Windows ARM64 support, or automatic installation is supplied.

## Verification

The .28 [Linux/browser run](https://github.com/JukeNews/songbridge/actions/runs/52789979636) and [Windows AMD64 run](https://github.com/JukeNews/songbridge/actions/runs/52789979612) tested these exact three Blood source files at [f2fc94c4](https://github.com/JukeNews/songbridge/tree/f2fc94c4ef7a3609b2da7de7deb1b59992e72e29). They used store vintage `#b6a0044a`; official Windows and Linux compiler build stamps differ. Windows tested the actual native executable after packaging and re-extraction, including the 16 MiB live-writer boundary, not just simulated data flow. No distributable .28 binary was attached to a public release. No claim is made that a local Windows rebuild must have the exact same executable hash as CI. See the original, unchanged repository LICENSE.
