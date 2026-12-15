# LP2-02 ten-row batch probe (offline)

Date: 2026-12-15, Windows PowerShell 5.1. Execution requested as Luna High; no backend token/cache telemetry available. The live Edge slot remained with the main agent throughout this work.

## Scope and input

This is a queue and stop-controller probe, not a downloader feature. It reads the frozen source and the already validated row31 asset, emits DOI hashes rather than DOI values, and makes zero browser/network calls. It does not change the three guarded UIA scripts.

- Input: `.catalystkb/lp-stage2/priority-pool-v1.0/CatalystKB_first_batch_79.csv`
- Required frozen SHA-256: `e797f68762ea8a62c0639f13b7bcab1fd81886c9ea342c1b99f26c807087985e`
- Exact pre-filter slice: data rows 31–40, ten records, all `10.1016/` DOI prefix; row31 DOI/title matched the main-agent-supplied expected identity.
- Candidate CSV contains no OA metadata columns. Row32 and row34 are separately tagged “parent-reported Scopus: Green OA”; all other OA states are marked absent from this frozen CSV. No flag was inferred from a blank value.
- Row31 validated asset path: `.catalystkb/lp2-02-validation/row31-1dfdad45ceb94a13bebf726c1625e4b0/row31.pdf`; its SHA-256 independently recomputed here: `3d0f67755aa0b4937a7c0e5d9a74a7ea4c1745141025b81a7ffe917061191341`. Main reports native-PDF validation as 11 pages with exact DOI/title and final References, no preview; this executor did not rerun the native parser.

The frozen source CSV was held open by another process. Read-only hashing/import was completed using a stream opened with `FileShare.ReadWrite`; the file was not copied or changed.

## Probe and verification

Run:

```powershell
artifacts/LP/LP2-02/batch_probe.ps1 -SelfTest
artifacts/LP/LP2-02/batch_probe.ps1
```

Results:

- Self-test passed: slice-before-filter order 31–40, row31 verified-asset skip, OA metadata retained as separate context, and a simulated row32 `challenge` latched stop before any later row. Assertions report zero browser/network calls.
- Frozen queue preflight passed: exact source hash, ten ordered ordinals 31–40, row31 DOI/title identity, ten Elsevier prefixes, and row31 asset hash. Output reports only SHA-256 hashes for DOIs. Row31=`validated_skip`; rows32–40=`pending`.
- Windows PowerShell parser checks passed for `foreground_edge_guard.ps1`, `reader_edge_probe.ps1`, `save_edge_dialog.ps1`, and `batch_probe.ps1`.

Source hashes at this probe:

- `foreground_edge_guard.ps1`: `6ff5df8630676faa3d6048ee5846c561870840ef35603834eb976206b9846cce`
- `reader_edge_probe.ps1`: `4d5e4685c365360e13adee59e4634af82bc5f02ba89e60a3d201ae68f436cb16`
- `save_edge_dialog.ps1`: `5a3a7b3d8235a3f74d1caa6a0a5af2fc86da6c0feca0a97b0681989e46aa17e3`
- `batch_probe.ps1`: `bc40194288d02620057ec3ffbb02415f653b1df412e4fe7bb4109c26b357bc39`

The three UIA guard scripts are read-only references for controlled, single-row use; this harness does not call their entry points. `batch_probe.ps1` is temporary validation tooling, not a production batch runner. Actual later rows still require the main agent's serial browser execution and per-row guarded verification. The independent reviewer’s batch evidence review is pending.

## Calls and limits

This executor performed only local filesystem reads, PowerShell parser/self-tests, hash computation, and queue simulation. It did not launch Edge, make DOI requests, run the batch, invoke save controls, or alter existing assets. No subagents were called. Runtime/model backend telemetry was not exposed.
