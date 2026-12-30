# Experimental Blood Windows validation foundation (source only)

**Status: static/local proof completed; Windows execution and hosted CI have not been run.** No owner PC, public repository write, dispatch, release, installer, credential or binary delivery occurred. This kit is reusable preflight source, not a certified Windows build.

| Intended runner | Required actual Windows host machine | Required compiler and fixture | Possible future real-execution qualification |
|---|---|---|---|
| windows-2025 | 0x8664 AMD64 | x64 PE32+ | Experimental x64 fixture on x64 host |
| windows-11-arm | 0xAA64 ARM64 | x64 PE32+ | Experimental x64 fixture on ARM64 host via compatibility/emulation |
| Native ARM64 | 0xAA64 ARM64 | Separate native ARM64 toolchain, artifact, caller, ABI and tests | **Held; no official ARM64 Windows compiler archive verified** |

[GitHub standard runner reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners#standard-github-hosted-runners-for-public-repositories) lists both runners as standard public-repo capacity; this does not guarantee an individual run or installed SDK. The official Blood [0.0.24 Windows guide](https://github.com/anomalyco/blood/blob/v0.0.24/docs/windows-bootstrap.md) and [target matrix](https://github.com/anomalyco/blood/blob/v0.0.24/docs/targets.md) classify Windows x64 as experimental and Windows ARM64 as a cross-compile/ABI-check route. The guide mentions a historical ARM64 laptop experiment, not a current official ARM64 compiler archive or verified hosted ARM64 release.

## Inputs pinned and actually checked on Linux

Both official release ZIPs were downloaded and verified by archive SHA-256, CRC and by parsing their actual compiler PE files without executing them. pins-windows.json contains exact per-version archive, both packaged executable digests, sizes, raw machine values and notice hashes.

| Pin | Official archive bytes | Actual blood.exe bytes | Header |
|---|---:|---:|---|
| [0.0.23](https://github.com/anomalyco/blood/releases/tag/v0.0.23) | 119,491,657 | 47,217,152 | x64 PE32+, 0x8664 |
| [0.0.24](https://github.com/anomalyco/blood/releases/tag/v0.0.24) | 123,969,269 | 49,842,688 | x64 PE32+, 0x8664 |

The exact Windows binaries have **not** reported their version or passed runtime tests here. The actual gate requires the pinned version and captures the reported string before compilation. Keep .23 only for source that actually pins it; .24 is a separate new-component candidate. Original llama.blood .22 remains historical and not a Windows release candidate.

Critical packaging finding: the official ZIPs carry .blood-proof-mtimes, a binary UTC tick sequence for K2 proof files. Generic unzip can lose these values. stage_archive.py authenticates the exact ZIP, rejects unsafe or duplicate Windows member names, extracts into a new isolated directory, restores original proof timestamps in archive order and checks the exact 100ns values. Then it verifies every pinned executable and notice. Actual Linux staging restored 21/21 .23 and 22/22 .24 timestamps exactly; Windows NTFS restoration remains a future gate. No installer, registry, global PATH or existing Blood installation is touched.

## Candidate execution: manual only

example/workflow.yml.sample is a review copy **not enabled or executed**. It declares only workflow_dispatch, fixed standard-hosted labels, a 25-minute job bound, read-only repository permission, commit-pinned checkout with persistence disabled, and no release/tag/push/asset upload. If authorized later, the job summary contains only the sanitized proof receipt. PowerShell wrapper and Win32 process code have been source-reviewed but not executed on Windows.

Both runner images must already provide Python 3.11+, Visual Studio desktop C++ x64 target SDK/UCRT, Clang 16+ and LLD. The wrapper selects a host-appropriate x64-target developer environment for that process only. Missing SDK tools fail instead of installing more software. Linux IR/COFF is not a linked Windows test.

For a separately authorized Windows clean Developer Command Prompt, with the exact official archive already obtained:

    python .\windows_gate.py --profile new-024-candidate --archive .\blood-0.0.24-windows-x86_64.zip --host windows-2025 --out .\new-proof-dir

Use --profile tagged-023-baseline with .23 archive, or --host windows-11-arm on that runner. The host label is not architecture evidence; the actual host is queried independently. Fresh HOME/LOCALAPPDATA/BLOOD_CACHE_DIR outside source, explicit staged standard store. The gate executes identified Clang/LLD preflights and records machine, executable hashes, developer SDK/target metadata and actual Blood compiler version. Discovered linker/SDK evidence is not proof of exact downstream linker invocation or CRT-byte reproducibility.

Each actual process is created suspended with explicit stdio handle allowlist; the gate calls IsWow64Process2 and QueryFullProcessImageNameW on the actual process, checks the exact image/path/hash, resumes and waits. It records exit status and raw stdout/stderr hashes, not local private paths. Timeout terminates the directly observed child. Raw logs remain local. Non-Windows hosts refuse runtime invocation.

The same independent compiler canary runs five tests in VM, native dev and native release, then builds three separate x64 PEs (dev, release optimization 0, optimized release). Each must actually execute and match the independent 707-byte ordered-pair/carried-index oracle including counts, sums, index order and dedup controls. Only ordinary CRLF-to-LF newline normalization is allowed; raw and normalized output hashes are recorded. No fictitious optimized VM claim. Zero compiler exit status alone cannot pass.

## Actual PE evidence and native ABI hooks

[Microsoft PE machine reference](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format#machine-types) and [ARM64EC guidance](https://learn.microsoft.com/en-us/windows/arm/arm64ec#identifying-arm64ec-binaries-and-apps) distinguish AMD64, ARM64, ARM64EC and ARM64X. Raw A641/A64E tags are held rather than treated as native ABI. Some final hybrid images advertise AMD64 or ARM64; separately check the PE32+ load-configuration CHPE metadata pointer and refuse explicit hybrid evidence. Absence of an observed CHPE pointer is not blanket proof all code or dependencies are pure native. Header parser is not a Windows loader, signing or security verifier.

[IsWow64Process2](https://learn.microsoft.com/en-us/windows/win32/api/wow64apiset/nf-wow64apiset-iswow64process2) reports raw process/host machine. [Windows on Arm emulation](https://learn.microsoft.com/en-us/windows/arm/apps-on-arm-x86-emulation) explains x64 compatibility does not use classic WOW64. Thus x64 PE + confirmed ARM64 host + raw UNKNOWN or AMD64 process indication is only x64 compatibility, never pure native ARM64. Native x64 host requires raw UNKNOWN; conflicting tuples fail. Native ARM64 qualification remains false even with a synthetic native-looking tuple.

Project hooks:
- pe_probe.inspect(path): strict header and SHA metadata; no execution.
- pe_probe.query_process(): actual current process and host/image evidence, Windows only.
- win_observe.run_observed(exe,args,cwd,env,expected_host,expected_machine=0x8664): observed actual child architecture/image/rc and stdout/stderr, only approved verified smoke artifacts in isolated CI.
- pe_probe.inprocess_pair(host,process_machine,caller_pe,dll_pe): requires actual caller and exact extracted DLL matching x64 ABI/role; returns architecture consistency only, abi_calls_verified=False. Each repo must independently load exact packaged DLL, prove loaded image identity, resolve generated header exports/calling conventions, run actual success/failure/parity calls and verify established fallback. Generic fixture is CLI, not DLL product certification.

Always build in isolated clone and extract the exact proposed package into another clean folder before tests. Do not substitute another build-tree binary. Preserve portable/default install routes; record package digest, extracted artifact digest, caller digest, actual machine, outputs and counts. Windows x64 success is not Android, macOS or native ARM64 proof.

## Local verification

python -B local_checks.py passed 8 groups including every prefix truncation of a synthetic 1,024-byte header, hybrid/machine/ABI mismatch, archive refusal before staging, CRLF oracle, non-Windows refusal. Independent static review passed 1,591/1,591 synthetic/header checks and 23/23 additional archive/stage checks, including both real ZIP CRCs, archive member bytes and restored timestamps. Evidence contains archive/exact staging receipts, peer proof, validated workflow structure and module digests. No hosted CI/Windows runtime claim.

Carried-index loop shape adapts upstream MIT-licensed source tests from [Blood v0.0.23, issue #4872](https://github.com/anomalyco/blood/pull/4872), with independent data and known answers. Included upstream MIT notice retained. Compiler distribution also contains third-party and Unicode notices; pin lock records exact notice hashes, not clearance for arbitrary downstream binary redistribution.
