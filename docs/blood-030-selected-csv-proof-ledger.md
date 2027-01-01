# SongBridge — Blood 0.0.30 selected CSV proof ledger

Recorded 2027-01-01. This documents synthetic, detached evidence. It is not a release notice, a provider-transfer claim, an integration commit, or an updater activation.

## Exact input and output contract

All four jobs built the same public native component source (the pinned tree at `4f0d846a9e868509987282a70a450f88ad40d038`, directory `blood/songbridge_core`):

| Source | SHA-256 |
|---|---|
| main.blood | `2ab42206d15f0854a633f0f64abbc0c5289c1c030f180d446d985950ff67a91b` |
| lib.blood | `c6f4f8285066ae3958848813decea3a2a635be2af938d6f25317434a38122835` |
| package.blood | `3dede13a0e47cd8ec668fa34e1c93d7e306365e410c9de1990f5d250a99b5f45` |

The exact parity script `tests/selected_csv_parity.mjs` has Git blob `511c41d676f118e96b565473d6df319b0e0b3fa3` and SHA-256 `6f68731f3bd4a2f7944d21d7a47cafe2152295c301b7c938acdddc54f5502375`. It evaluates three functions extracted verbatim from the pinned candidate HTML (Git blob `51b7e8f7c37e898435e2bb82f37083f6a4466cae`) using synthetic browser interfaces. This is **not** a full live-browser or provider-account test. Five fabricated tracks include four selected and one excluded row, quoting, non-ASCII text, multiline fields, literal formula-like values, duration formatting, null/empty values and a separate negative-duration input boundary. The selected normalized rows are sent to the actual native executable through a file and stdin.

In every host job, both processes exited 0 and emitted exactly **205 bytes**, SHA-256 `03394a6df043a7f1197a8e6bb5ef1e99e58c7430c3943fac377cce4a6e056b55`, matching the captured exporter and the independently specified expected bytes. The stderr summary also matched. This is eight actual selected-export process cases in total, two per host, with the same fixture.

## Four native host receipts

| Native host | Exact proof commit / successful workflow | Compiler identifier | Executable SHA-256 |
|---|---|---|---|
| macOS ARM64 | `c8a98118d240f5134c307465db63b44039d26c2d`; [53098900977](https://github.com/JukeNews/songbridge/actions/runs/53098900977) | #76630ce8 | `71daac8af35b5579d1d7d03552fc6bf51c9609830b9d1088e265495748db53fa` |
| Windows x86_64 | `a4fd5450f8c2e34e47d52c317d547aa2f8e4454d`; [53099113577](https://github.com/JukeNews/songbridge/actions/runs/53099113577) | #29ac5249 | `174b77c2875a4f3a0aea8dfa19af211c29c7cb7575b76dbc950f3d17ee8012c1` |
| Linux ARM64 | `10039b7ce9d33a29f7855483f34ad3c29aa954c3`; [53101130485](https://github.com/JukeNews/songbridge/actions/runs/53101130485) | #a0f93d20 | `96750e283e92c2aae59b645ca0585ef1fc17ff270b174d7996770e0c6f2791e6` |
| Linux x86_64 | `2a3ec8abf8d19ab151ff85b5396861aed7e78c23`; [53103291069](https://github.com/JukeNews/songbridge/actions/runs/53103291069) | #b47e811c | `96a165be45eed2d8b5616dd16f8d61f5b8a3eabfb6e34abe43611a2f476c9310` |

All compiler banners reported Blood 0.0.30, store vintage #0a10e4f8. Actual job logs recorded archive and store identities. The Windows run observed native process machine 0 and host machine 0x8664. macOS required thin ARM64; both Linux runs required actual native ELF host architecture. The Linux ARM64 job additionally passed three 12-case component suites and 22 baseline CLI cases. The new Linux x64 job repeated only compiler check/build and the two selected-export cases, verifying executable identity before and after. These are separate executable hashes, not a cross-host bit-reproducibility claim. The historical local Linux x64 executable hash `20f89d32fe848b3431b749c31b6228fb7b222b579a9b05898b12183e4b8c1025` belongs to a prior distinct 22-case proof, not the new hosted run.

## Current-main comparison

The selected proof HTML differs from public main as a complete file. Read-only exact comparison at public main `6e29af21730fec1ae3e87dce521e4a553bc5457c`, HTML Git blob `f45d1f8fa8ba41dd77a515efba55dc23d71f63b5`, found the three extracted functions byte-identical to the proof HTML. The separate v1.2.0 candidate `3749a58f4ed198553e3ac5faf7fd7e03b9468a5d`, HTML Git blob `b6bcc565a9bcab25e72151325bbaaf1dc6e4d56e`, also has these same complete extracted functions.

| Exact extracted function | UTF-8 bytes | SHA-256 |
|---|---:|---|
| formatDuration | 131 | `8c9a2cad6ce0635eb69c56b7589386e3cc5e8fdab6c42ec4a0217a2f14e8df3d` |
| csvEsc | 341 | `52fbffba27f6a082a2026b73ff93c59ae66f592e2d054277ffbc57969fac3003` |
| exportAmazonCSV | 846 | `3dc388c8f710fcbc166b03a177aa0aa54589ba2ad155c461d2a8a84689da3240` |

This comparison qualifies those function bytes only. It does not prove the whole main application, actual native integration in the browser, or handling of real provider data.

## Separate browser package and updater readiness

The exact detached v1.2.0 candidate at `3749a58f4ed198553e3ac5faf7fd7e03b9468a5d` has a separate successful [Linux/Windows qualification run 53099406971](https://github.com/JukeNews/songbridge/actions/runs/53099406971): 31 application tests and 10 updater tests per host, nine detached package negative controls, and actual Linux Chrome manual-switch and synthetic visual/interaction checks. No provider requests were made. Its four reviewed flat candidate assets are:

| File | Bytes | SHA-256 |
|---|---:|---|
| index.html | 85534 | `36e981c2519ff6776ffd79968785c4327774731d061e0e47ccf49efd64cd52f9` |
| update_check.py | 14583 | `1ed1b6e776d70669f25446e12de12c4ed95d680444bf96712f0b2d0daf0e9d21` |
| LICENSE | 5183 | `36d211c1b71c7cfd2835a4a5d9963f2d2cb72bafc827461a4a75e05f90f2e46e` |
| SHA256SUMS.txt | 233 | `0c182dbad57bdd0ba4d4b1f71e7469330537fe49137f2ebbd94238c5b88f3ea8` |

Temporary [four-asset candidate](https://github.com/JukeNews/songbridge/actions/runs/53099406971/artifacts/18385322462), outer artifact 28721 bytes, SHA-256 `8e0520ea371bf4108d684c4e57fa53ab0c8249c247398aa217f566d4e7b45f6e`, expires 2027-01-03 06:16:54 UTC. Temporary [synthetic visual captures](https://github.com/JukeNews/songbridge/actions/runs/53099406971/artifacts/18385737106) expire 2027-01-03 06:16:55 UTC. Neither is a published release. The future-package v1.2.1 used in the test was only a synthetic version-marker change in detached staging; not a real tag, release, update or installation.

Remaining decisions and limits:
- The historical v1.1.1 companion does not support `--stage` (actual exit 2). First migration to a staging-capable browser package therefore requires a manual download/switch. The candidate's staged updater cannot retrospectively update that installed old helper. Verified same-origin Chrome switching preserved synthetic configuration and appearance; a different port correctly retained none, so preserve the original loopback origin when manually switching.
- At the reviewed public main ref, UI and companion markers are 1.1.1 while package.json is 1.0.0. The detached candidate aligns all three at 1.2.0; the default-branch version mismatch remains until an explicitly approved integration. No main files changed for this ledger.
- The candidate staging contract accepts **exactly four** flat assets on the newest stable browser release, with matching official asset digest, manifest hash, observed bytes and embedded version markers. An additional native CLI asset on that same stable release, or a newer unrelated stable native-only release in the same repo, would fail closed (see `update_check.py` lines 103-142 at the exact v1.2.0 candidate). Keep native component packaging separate from the stable browser feed unless a separately reviewed/tested product-selection contract changes this interpretation. Do not fix a fail-closed result by weakening the checksum or version checks.
- No live feed or account, provider OAuth/transfer, signing, installation, auto-launch, site deployment, default-branch merge or actual release was performed in this review. The selected CSV proof belongs to the separate optional native component and does not establish it is wired into the browser application.
