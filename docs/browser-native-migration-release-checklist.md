# SongBridge — planned migration and release checklist (not executed)

Reviewed 2027-01-01. This is a proposed operator checklist based on existing detached evidence. Neither release publication nor updater/network use is authorized by this document. Keep the current browser site, installed copies, default branch and release feed unchanged until an independent rollout decision.

## 1. Select the correct product and candidate

- [ ] Browser stable package: exact version-aligned v1.2.0 candidate at `3749a58f4ed198553e3ac5faf7fd7e03b9468a5d`, not the selected-CSV proof branch, old stable package or an arbitrary newer checkout. Its Linux/Windows package qualification [53099406971](https://github.com/JukeNews/songbridge/actions/runs/53099406971) passed 31 application tests, 10 staging tests and nine detached package negatives per host. Real Linux Chrome manual same-origin switching and synthetic visual/interaction checks also passed.
- [ ] Preserve the [separate four-host native component proof ledger](blood-030-selected-csv-proof-ledger.md). The optional Blood component accepts explicit local JSON/file or stdin and emits CSV; it is not the browser application, provider connection or updater. Its build and selected-export proofs do not imply browser integration.
- [ ] Before any approved integration, compare exact changes against the then-current public default branch and all three version markers. The reviewed main has app/companion 1.1.1 but package.json 1.0.0; the reviewed detached candidate has all three 1.2.0. If the intended source or published bytes differ from the tested commit, qualify the changed source before the rollout.

## 2. Stable browser release contract (future release operator)

Release evidence must identify the exact flat package, not a CI artifact ZIP, source archive, library or executable. The reviewed four-member browser payload is:

| Name | Bytes | SHA-256 |
|---|---:|---|
| index.html | 85534 | `36e981c2519ff6776ffd79968785c4327774731d061e0e47ccf49efd64cd52f9` |
| update_check.py | 14583 | `1ed1b6e776d70669f25446e12de12c4ed95d680444bf96712f0b2d0daf0e9d21` |
| LICENSE | 5183 | `36d211c1b71c7cfd2835a4a5d9963f2d2cb72bafc827461a4a75e05f90f2e46e` |
| SHA256SUMS.txt | 233 | `0c182dbad57bdd0ba4d4b1f71e7469330537fe49137f2ebbd94238c5b88f3ea8` |

- [ ] Use the immutable candidate source and independently check the exact output bytes. Its temporary [four-asset CI download](https://github.com/JukeNews/songbridge/actions/runs/53099406971/artifacts/18385322462) expires 2027-01-03 06:16:54 UTC. The outer artifact ZIP has a different hash and is not a release asset. No download continuity after expiry is promised.
- [ ] If the owner later authorizes a stable release, use the canonical numeric browser tag with matching embedded version and exactly these four file names, no additional uploaded assets, valid official SHA-256 metadata, and the exact manifest digest/size and file hashes. Independently verify the released bytes and identity, not only the draft or generated files. Treat any wrong name, duplicate, missing file, wrong version, stale hash or inconsistent metadata as HOLD. This step is not performed here.
- [ ] Keep native-only packages on a separately identified product/channel. The reviewed updater chooses the numerically highest stable release and then insists on its exact four-asset browser contract (`update_check.py` lines 103-142 at the v1.2.0 candidate). Adding a native executable ZIP to the same browser stable release, or publishing a newer native-only stable release on that same feed, blocks browser staging. A separate feed/product is the safest long-term option. The existing selector excludes drafts and prereleases and does not parse suffix tags as stable browser versions; preserving that distinction is essential. Do not create a tag or prerelease merely to satisfy this checklist.
- [ ] A future explicit product-selection extension, if desired, needs isolated tests for unrelated newer releases, duplicate/extra assets, malformed highest compatible release, version/digest disagreement and no downgrade. Do not loosen checksum or package identity checks to make unrelated assets pass.

## 3. Manual first upgrade from v1.1.1 (future user-guided operation)

The historical v1.1.1 helper's actual staging attempt exited 2 because it lacks `--stage`. Do not call that option on the old helper or represent first migration as automatic.

- [ ] Finish ongoing transfers; retain the entire old folder unchanged as the fallback. Record the exact previously registered loopback **scheme, host and port** used by the browser and provider redirect configuration. Do not read or export credentials, tokens or user-library contents.
- [ ] Only after approval and verification, obtain the four exact browser assets from the intended stable release into a new sibling directory. Verify the files and version markers before serving. Do not overwrite the old directory or launch a download automatically.
- [ ] Close the old browser tab and stop only its old local server after transfers finish. Start the new folder's local server on the **same** loopback host/port, then manually open the same origin. For a standard existing `http://127.0.0.1:8000/` setup the equivalent local command is `python -m http.server 8000 --bind 127.0.0.1` from the new folder. This is an example, not permission to assume port 8000 or alter an existing server. A different hostname or port is a different origin.
- [ ] Confirm the app opens and user-visible configuration and appearance are as expected. Actual detached Chrome checks preserved synthetic configuration and visual preferences at the same origin, but a different port deliberately preserved none. Do not claim real authorization tokens, provider sessions, or library transfers have been preserved without explicit separately authorized evidence. Do not copy browser profiles or tokens to make an origin-mismatch test pass.

## 4. Subsequent staging-capable browser package upgrade

For future staged browser packages with the exact reviewed helper, the source exposes `--release --stage --check` (metadata-only, no prompt or asset staging) and `--release --stage` (requires explicit interactive approval before fetching/staging). Neither is executed now. Explicit `--release` matters in a Git checkout: ordinary source-update mode is a distinct fast-forward process and is not stable-package staging.

- [ ] Review the reported official version/asset identities; no changes when no newer valid browser package exists. Approval is for one exact observed package, not an unspecified future version. The reviewed helper rereads metadata after approval and after download, verifies asset byte lengths and official SHA-256, manifest and embedded versions, and writes only a new exclusive sibling folder.
- [ ] A complete staging success has `UPDATE-RECEIPT.json` describing all four verified assets. A directory collision is untouched; a partial/corrupt staging folder without a valid matching success receipt must not be launched. Preserve it for diagnosis rather than silently deleting or overwriting it.
- [ ] Manually switch after finishing transfers, retaining the prior working folder and exact origin. The reviewed helper never installs over the live folder, starts the server or launches the browser. Its `--watch` option is a running daily check, not an always-running installed service; do not activate it without the intended user scope.

## 5. Rollback and stop conditions

- [ ] If integrity, version, browser origin or behavior is uncertain, stop the new instance, keep both folders, and restart the previously working folder/server on the same local origin if the owner requests rollback. Revalidate the old package identity and report any separate browser-storage/provider state uncertainty. Do not promise rollback of external transfers or browser database state.
- [ ] Do not modify historical release files, force-push, remove tags, overwrite live assets, or bypass an updater rejection. A published correction would require a separately approved, newly versioned and qualified browser release.
- [ ] Keep evidence separate: detached synthetic proofs, real native process receipts, temporary review artifacts, human live-account checks and actual publication are distinct. In this review, no account, real library, updater feed, installation, release, default-branch integration or site deployment was touched.

## Native Linux ARM64 standalone review package — observed delivery gate

**Completed 2027-01-01:** exact package-only candidate `db05a7089da9868ad4cec38794b91e359102bee0` (parent `10039b7ce9d33a29f7855483f34ad3c29aa954c3`), actual [run 53104347653](https://github.com/JukeNews/songbridge/actions/runs/53104347653), job 164444065763. This does not change the stable browser release contract.

| Receipt | Exact value |
|---|---|
| Temporary Actions artifact | [18387513125](https://github.com/JukeNews/songbridge/actions/runs/53104347653/artifacts/18387513125) — expires 2027-01-08 07:03:46 UTC |
| Outer Actions ZIP | 140780 bytes; SHA-256 `f2e030b0360251afeae28865bf30083e03fdc2be43a0e9aee0f2297ecc22d213` |
| Inner archive | SongBridge-Blood-0.0.30-Linux-ARM64-REVIEW.tar.gz; 138885 bytes; SHA-256 `2e41f50d1b8b1f07775dbfcec15785e78d9cfc386f27bef52c2f727cc32e065f` |
| Extracted executable | songbridge-core-linux-arm64; 232920 bytes; SHA-256 `96750e283e92c2aae59b645ca0585ef1fc17ff270b174d7996770e0c6f2791e6` (identical to earlier exact ARM selected-export build) |
| Runtime scope | Actual Ubuntu 24.04 ARM64, glibc 2.39, native ELF64 AArch64 machine 183; interpreter /lib/ld-linux-aarch64.so.1; dynamic libc.so.6 only |
| Compiler | Blood 0.0.30 (#a0f93d20, store vintage #0a10e4f8); SHA-256 `6619fcfba4e84a667992238244ff1f5ee4976969926751c405ee6ff948d14f4e` |
| Compiler archive | SHA-256 `db755c912a1de54152ba1cb7bebcc0cf7266356416df4f29e650df3bae96a387` |
| Matching standard-store fingerprint | `07907a13f59d6c757905e263680cfd702aa2190943c924c059077da155757414` |

The outer temporary Actions artifact contains only the inner review archive, ARCHIVE-SHA256SUMS.txt and REVIEW-RECEIPT.json. Verify each outer/inner hash against the corresponding file, not against the other archive. The inner exact flat package contained eight regular files:

| Name | Bytes | SHA-256 |
|---|---:|---|
| songbridge-core-linux-arm64 | 232920 | `96750e283e92c2aae59b645ca0585ef1fc17ff270b174d7996770e0c6f2791e6` |
| LICENSE | 5183 | `36d211c1b71c7cfd2835a4a5d9963f2d2cb72bafc827461a4a75e05f90f2e46e` |
| BLOOD-LICENSE | 1064 | `b1fe69afe2f6fe0884efc8936dab69bbdf3a319b3828a965ee1304fbd6a60021` |
| BLOOD-THIRD-PARTY-NOTICES.md | 28216 | `0be1dcd249c70068ec305d9ce9412d53a1934e66acb0cf0da09eec11f6a68f50` |
| BLOOD-UNICODE-LICENSE.txt | 1995 | `e7a93b009565cfce55919a381437ac4db883e9da2126fa28b91d12732bc53d96` |
| BUILD.json | 1793 | `2e7d28fa791216f50f5226e5133e7d28bea23e850ed428dc722f757697a4b47a` |
| README.txt | 1009 | `59c2345393bf6e4cd76d3207622942000cf0002415082b1456612ecb7a614360` |
| SHA256SUMS.txt | 589 | `1da1244cd409c251c1d17adc71bb8538dbafd35b03778a357888d109c48825df` |

Actual archive extraction used exclusive files in a fresh path with spaces and non-ASCII characters. The job independently matched membership, sizes, modes (executable 0755, others 0644), product/compiler notices, post-extraction checksums and native ELF identity. All **22/22** canonical synthetic subprocess cases ran against the extracted executable, including regular file/stdin, UTF-8, inclusive 16 MiB and 50,000-row boundaries, malformed inputs, missing file and overflow. The executable and archive hashes remained unchanged. No repeated selected-export proof was needed. The final receipt was emitted only after this actual success.

This archive is a standalone unsigned review candidate for the observed native environment, not a Linux-wide portability claim, signed distribution, actual browser feature, user installation or released version. No provider connection, actual library, account, compiler/store payload, browser updater/feed, live site, release or tag is included or changed. The temporary artifact is subject to expiry; this durable receipt does not imply download continuity.

## Remaining optional native-package delivery scope

The .30 Windows extended proof [53095038993](https://github.com/JukeNews/songbridge/actions/runs/53095038993) used a temporary exact ZIP and actual extracted CLI tests; .30 macOS ARM64 proof [53090077220](https://github.com/JukeNews/songbridge/actions/runs/53090077220) used a temporary five-member tarball and actual extracted CLI tests. Neither retained downloadable Actions artifacts. Linux x64 [53103291069](https://github.com/JukeNews/songbridge/actions/runs/53103291069) proved the selected exporter and binary checksum, not a retained public package. The older .28 Windows artifact [52793047283](https://github.com/JukeNews/songbridge/actions/runs/52793047283/artifacts/18258997388) is not .30; its packer hardcodes the historical compiler/notice identities. These are delivery and additional-runtime coverage distinctions, not observed defects in the existing green candidates. If a later separately approved task requires those review artifacts, use their own exact platform/compiler receipts and do not attach them to the browser stable feed. No additional rerun or publication for this documentation update.

## Optional native export adoption — source-only recommendation (not implemented)

**HOLD on transparent replacement of the browser exporter.** The browser product is a single-page, backend-free application. Ordinary in-page JavaScript cannot directly execute the native ELF, PE or Mach-O companion; a persistent local server/bridge, extension or other privileged integration would alter its deployment and trust model. A WebAssembly target/runtime has not been demonstrated by the native proofs. None of those alternatives is authorized or inferred ready.

**Recommended, optional future approach:** maintain the browser's existing CSV as the default and present a clearly separate, user-invoked **Prepare selected offline JSON for optional local CLI** action. The owner must explicitly choose it and manually invoke an independently obtained platform-specific CLI later. No automatic binary download/launch, shell command execution, local service, provider interaction, backend, updater integration or hosting change. No new persisted preference or automatic snapshot is required.

### Preserve existing behavior and narrow the data contract

At the reviewed v1.2.0 HTML Git blob `b6bcc565a9bcab25e72151325bbaaf1dc6e4d56e`, the existing desktop/mobile Amazon CSV controls (lines 1018/1222), `exportAmazonCSV` (1850-1877), and `transferAll` (1879 onward) already define the standard browser flow. Keep that exporter, its status badge, UI controls and transfer action unchanged. Spotify transfer has its own ID-required selection path (1378); it is not the CSV filter. The current public-main and v1.2.0 exporter functions are byte-identical to the tested selected-export functions, but that does not integrate the native binary into the browser.

- Snapshot the selected rows from the complete `state.songs` in existing order; do not substitute the visible filtered subset or require a nonempty track ID. Preserve duplicates and null-ID selections. Zero selected rows produces no optional JSON download, no CSV-success badge and no native work.
- Materialize only the explicit primitive fields from the proved adapter contract: `id`, `title`, `artist`, `album`, `duration_ms`, `spotify_url` (last mapped from browser `spotifyUrl`). Nullish text maps to the empty string, with strict string types otherwise. The optional ID contributes only to the CLI's legacy summary and not the CSV payload; dropping it for minimization would require separately checking the changed summary contract. Never serialize the whole state, attached objects, account/authorization details, session data, hidden image metadata, or any unrelated field. The user-invoked action should make clear that the selected textual metadata will be saved locally.
- Validate selection booleans and native eligibility without mutating selection. Require nonnegative safe-integer duration values, well-formed Unicode text, at most 50,000 selected rows, and exact UTF-8 serialized JSON size at most 16,777,216 bytes (both inclusive; do not use JavaScript string length). Guard the aggregate positive duration with exact integer arithmetic against the native signed 64-bit maximum. Do not silently coerce unsupported values or split oversized input. This eligibility check applies to the optional export, not existing browser export.
- A concrete compatibility boundary is negative duration: for -5 milliseconds the existing browser formatting yields `-1:-1`, whereas native formatting clamps to `0:00`. Reject negative duration from the optional path rather than silently claiming equivalence or changing browser behavior. If eligibility fails, offer the existing browser CSV path, preserving its previous semantics.
- Create only the explicitly requested local JSON download, no automatic persistence in local/session storage, upload, application import, execution or status indicating CSV generation from a JSON handoff. The native CLI consumes that file or stdin manually and writes CSV to stdout. An unsuccessful CLI run leaves the browser-only choice available; never overwrite an existing CSV or display provider-transfer success based on the CLI's legacy batch summary.

### Acceptance gate if future implementation is authorized

Use fabricated fixtures only; the existing independent 205-byte expected CSV and SHA-256 `03394a6df043a7f1197a8e6bb5ef1e99e58c7430c3943fac377cce4a6e056b55` are useful continuity anchors, not permission to retest real provider data or claim completed integration.

1. Validate the actual new JSON adapter: full selected list versus filtered list, duplicates/null IDs, missing/null strings, escaping/non-ASCII, no selection, wrong types, lone surrogates, negative/fractional/nonfinite/unsafe durations, total overflow, exact UTF-8 and row boundaries including cap+1. Confirm no mutation and no extra metadata fields.
2. With the actual generated JSON from the new adapter and exact proved native executable, compare file/stdin CSV bytes against the existing browser exporter on the same fabricated selections. Preserve existing literal-cell guarding and summary distinction. Run additional native/platform checks only for changed boundaries; do not rerun green suites just to generate more receipts.
3. In a disconnected synthetic browser session, verify the separate option is truly opt-in, produces only one intended download with appropriate object-URL cleanup, retains the ordinary desktop/mobile CSV controls and `transferAll`, and leaves storage, authorization, network activity, selection and hosting untouched. No live account or provider needed.
4. If this narrow contract cannot be met without altering provider/hosting behavior, retain the standalone manual CLI and unchanged browser CSV. Do not introduce a bridge as a workaround. Existing tested native packages and the separate browser release remain separate products.

No browser application, provider/account access, live updater, site, CI, release or deployment was changed to create this guidance.
