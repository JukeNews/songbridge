# SongBridge optional Blood core

An **experimental independent offline JSON-to-CSV CLI**, not a replacement
for the browser app. The current client-side UI, PKCE OAuth and network code
remain unchanged. No account credentials or network use are needed by this core.

The original evaluation was published under tag `v1.1.0-blood.1` with
Blood 0.0.23. The sole source repair bounds file/stdin input at 16,777,216 bytes
(16 MiB) and 50,000 top-level rows, rejects malformed/invalid UTF-8 data and
aggregate duration overflow with exit code 1 and empty stdout, and preserves
the valid CSV byte contract. It also builds under Blood 0.0.24 on Linux x86-64.
Neither the existing release/tag nor production main is changed by this experiment.

## Compatibility boundary: current browser vs legacy offline report

At public main `36965367b6136c571a9c7df3acc9012c81fc842d`, the browser sends
Spotify Personal API `PUT /v1/me/library` requests with up to **40 full track
URIs** per request. The offline CLI retains the historical .23 report's count
of valid 22-character IDs in groups of 50 solely for byte-compatible legacy
summary output. That estimate is **not** current Spotify transfer batching.
It performs no requests, URI payload construction, OAuth, account access or
transfer simulation. Its CSV metadata output remains independently useful.
Do not use the historical summary to forecast browser API request counts.
Nothing in the browser transfer flow, updater, or its tests is replaced.

## Test with synthetic data

This migration branch pins Blood 0.0.28. It does not re-label the .23 release or the working .24 experiment. With the official, hash-verified Blood 0.0.28 toolchain and Clang/LLD 19.1.7:

```sh
blood check
blood --frozen check
blood --frozen test --engine vm --all-reaching
blood --frozen test --engine native --release --all-reaching
blood --frozen build --release -o native-core
python3 verify_candidate.py --exe ./native-core
```

`./native-core tracks.json > tracks.csv` accepts a regular input file,
or read JSON from stdin with no argument. CSV goes to stdout and the summary
to stderr. Use synthetic fixtures for public verification; do not commit real
library exports. Use a fresh output filename or stage output and only
publish it after a successful exit; shell redirection may truncate an
existing file before the CLI validates input. This Linux proof does not
qualify Windows-shell byte behavior.

The branch-specific Linux CI uses the exact compiler and core source hashes,
disposable build profiles, two independent builds, and the portable synthetic
CLI verifier. Browser regression tests run separately. It does not upload
executables, use account credentials, publish releases or deploy the app.
Windows x64 requires the separately staged, architecture-checked official
compiler and real Windows developer environment; the branch workflow exercises the packaged executable with file-backed and genuine live-pipe input. Check its result for the commit you use. The portable verifier alone cannot certify the compiler or host.

The repository's existing LICENSE applies unchanged.
