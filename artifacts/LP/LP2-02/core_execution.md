# LP2-02 core execution: local safety gate

Date: 2026-12-15 (Asia/Shanghai)
Task: LP2-02 · execution role: Luna High (requested; backend model telemetry not exposed in this session)
Scope: pinned LiteratureDownloader source review and synthetic/local proof only. No publisher request, login, credential, real DOI navigation, PDF retrieval, Edge control, or outbound API call was made by this executor.

## Inputs and baseline

- Upstream checkout: `%LOCALAPPDATA%/Temp/CatalystKB-Issue1-614d36d82f98402e9e2f756b92f2969a/LiteratureDownloader`
- Commit: `e81ee014a7feb6d6fb247c533240f772306bbeba`
- `edge_csv.py` SHA-256: `374789F8F3BC6167B4733657A872568FDA2AC1C6B3E1336CB5DF9BE8A4245D69`
- `edge_publishers.py` SHA-256: `4C6561FF0BEB87790125D0FDC7F774A84B28D217F96AA7E88BD75DD7D710A7ED`
- `edge_webvpn.py` SHA-256: `EB07F08B0021C0C8E714FE536238D04ACF2538384817104FFE3F82ADA2CA1109`
- Current invocation environment: `uv 0.10.12`; bare `python` resolves to `F:/software/Anaconda3/python.exe` (Python 3.8.8), so it is not suitable and was not used for testing.
- Project Git worktree was already dirty before this task; no project source, contract, task ledger, or decision log was changed by this executor.

## Findings affecting the live gate

The pinned stock executable is not safe for this round's narrow boundary without an isolated guard or source-local changes:

1. `edge_csv.run()` defaults to OA discovery. Its `download_oa` path makes an Unpaywall request and follows the returned PDF URL. This is outbound identification and arbitrary-target navigation outside the approved direct publisher route.
2. The Elsevier strategy retries a detected 429 up to three times (2s/4s delays) and closes the reader tab on 429. That conflicts with first-challenge/first-block stop and may affect tabs not owned by the run.
3. Challenge handling can wait up to 300 seconds in the strategy. It does not establish the required immediate batch hard stop.
4. UI Automation selects browser tabs/windows and has cleanup paths that can close a reader tab. The adapter does not expose HTTP response status. Thus ambiguous error/access pages cannot safely be distinguished from a ready article by status code; the live gate must require positive visible evidence of the intended article and official PDF control, and stop on ambiguity.
5. The independent review in `artifacts/LP/LP2-02/independent_review.md` documents these tab-targeting and status-visibility limitations. Its author reports no browser operation; subsequent browser evidence is parent-reported, not independently observed by this executor.

A suitable isolated guard must therefore: disable OA discovery and all DOI-resolution/network identification; restrict publisher routing to the explicit Elsevier domain and exact provided DOI; bind to a dedicated, user-owned target tab/window; disable auto-selection and tab closing; turn first challenge/auth/access-denied/429/unknown state into a persisted stop before any next navigation; and require explicit resume after user review. If this cannot be shown in an offline synthetic harness, no real PDF action is allowed.

## Verification performed

- Re-read route review and LP2-02 authorization/task entry. Parent reports the user has allowed automatic downloading conditionally, but the parent has not yet cleared a real PDF action; require the additional go-ahead after guard evidence.
- Static code inspection at the pinned commit confirmed the default OA request, Elsevier retry/close behavior, long challenge wait, and UIA limitations above.
- An expanded isolated pytest invocation was attempted:

  ```powershell
  uv run --no-project --python 3.12.13 --with pytest==9.0.2 --with requests==2.34.2 --with openpyxl==3.1.5 --with rich==14.3.3 --with pymupdf==1.26.7 python -m pytest -q tests/test_v2_catalog.py tests/test_edge_batch.py tests/test_publisher_health.py tests/test_progress.py
  ```

  It stalled while downloading PyMuPDF and was interrupted after about 90 seconds. No tests from this invocation completed; this is not a pass. The route review records an earlier isolated result of 18 selected offline tests passing in 0.95 seconds, using `uv run --no-project --python 3.12.13 --with pytest==9.0.2 --with requests==2.34.2 --with openpyxl==3.1.5 python -m pytest -q tests/test_publisher_health.py tests/test_v2_catalog.py`. That prior result did not cover the hard-stop boundary identified above.
- No browser synthetic proof has yet been run. No real or user Edge instance was touched.

## Next executable step / blocker

Prepare a disposable copy or wrapper around the pinned checkout and add a deterministic fake-bridge test that emits a challenge/access-wall on the first target and asserts: exactly one navigation, no retry, no tab close, no OA/network-identification call, explicit stopped status, and no attempt on the next DOI until a separate resume action. Add positive/negative tests for `only-non-OA` and disabled OA discovery using a synthetic CSV; do not treat an empty OA flag as non-OA. The reusable command should use a Python 3.12.13 uv isolated environment and only dependencies actually imported by those selected tests, avoiding PyMuPDF if not needed. Keep all fixtures synthetic and output in this artifact directory or temp.

Once those assertions pass, report the guard diff/hash and isolated Edge target-window binding evidence to the parent. A subsequent live step still needs parent confirmation before it may inspect the already-authenticated, user-owned Edge tab. Start with row 31 only, establish page-visible non-OA/version and institutional entitlement, and do not click PDF unless both are clear. Stop on any challenge, auth wall, 429, ambiguity, wrong tab, or UIA selection mismatch; do not close tabs or retry. Rows 32 and 34 carry Green OA metadata and do not establish publisher Version of Record status. No batch 31–40 run is cleared by this record.

## Runtime accounting

Requested execution configuration: Luna High. Verifiable backend model/reasoning telemetry, token counts, cache hits, and tool-call totals were not supplied to this session. Wall time for the expanded pytest attempt was approximately 90 seconds before interruption; no completed test runtime. No subagents were spawned by this executor.

### Follow-up isolated test result

The smaller v0.1 offline selection was rerun successfully after the broader invocation was interrupted:

```powershell
uv run --no-project --python 3.12.13 --with pytest==9.0.2 --with requests==2.34.2 --with openpyxl==3.1.5 python -m pytest -q tests/test_publisher_health.py tests/test_v2_catalog.py
```

Result: `18 passed in 0.42s`. This confirms those selected catalog/broker/cooldown tests only; it does not validate the first-challenge hard-stop or permit live PDF action. The uv-created interpreter and locked transient environment are managed outside the CatalystKB project `.venv`; no project dependency files were changed.

## Synthetic guard predicate (new local evidence)

`synthetic_page_guard.py` is a deliberately non-browser admission predicate. It receives only synthetic snapshots and has no imports for browser control, HTTP, or filesystem downloads. It admits an exact configured publisher URL/DOI with explicit institution entitlement, explicit non-OA publisher-version label, and visible PDF control. Any challenge/blocked, unknown OA label, or other mismatch latches a stop; a later snapshot is rejected. The self-test command `python artifacts/LP/LP2-02/synthetic_page_guard.py` completed with `synthetic guard: 3 assertions passed; network/navigation/download calls: 0` under the resolved `F:/software/Anaconda3/python.exe` (Python 3.8.8). Script SHA-256: `67F26C1827B9FB0C8412998D4C152A899C24FEDBECB6CBB43AE09B7456FE36C3`.

This does not bind to or inspect a browser and does not authorize PDF action. Live read-only inspection still requires a separately designated authenticated Edge window and proof that the guard is bound to its foreground HWND and visible page controls without process-wide tab selection. The user has been asked to prepare that window; while pending, no browser action was taken.


## Main-agent live result and source follow-up (reported, not independently observed)

The main agent reports that the user designated an already-authenticated foreground Edge window for row 31 and supplied screenshot/attestation showing institution access and the article's Full text access / View PDF controls. The main agent then used its audited one-shot reader probe to issue one native Save invoke on the exact article reader. It reports no new PDF in Edge or known/default Downloads, no visible Save As dialog, no change to pre-existing file metadata, and a read-only Edge History SQLite attempt failed with `OperationalError`. The main agent also reports an earlier DOI/title match and reader binding. I did not operate the browser or independently inspect these results. No successful local PDF has been evidenced; no repeat invoke is authorized by this handoff.

### Pinned-source interpretation of the missing save

At `e81ee014a7feb6d6fb247c533240f772306bbeba`, `literature_downloader/elsevier_save.py::save_elsevier_pdf` first snapshots the bridge's configured download directories, raises Edge to foreground, waits up to 60 seconds for the enabled `保存(Ctrl+S)` viewer button, and invokes it. It then waits up to 8 seconds for a native Save As dialog. If no dialog appears, it checks for a newly created PDF for only 8 seconds; if not found, stock code proceeds to a WPS print fallback, which is out of scope here. The function emits `direct_save_no_dialog` before checking that short direct-download window. Therefore the reported absence of both a Save As dialog and an observed PDF is consistent with either an unsuccessful/stale UIA invoke or an automatic viewer download that did not appear in the watched directories within the short observation window; source alone cannot distinguish these. The stock path also foregrounds Edge by enumerating visible Edge windows and includes tab-selection/print fallback behavior, so it is not an appropriate retry harness.

Shortest no-duplicate follow-up: do not click Save again. On the same still-open exact reader, perform a read-only check that the URL remains the expected official reader, the PDF is still rendered, no blocker is visible, and the exact enabled Save control remains present. Then inspect Edge's Downloads UI read-only and a fresh metadata-only diff of all configured/default download directories (including partial `.crdownload` files). If a candidate already exists, validate size/hash/PDF structure/DOI-title match with the isolated native parser. If no candidate and no in-progress download exists, stop and report the one-shot attempt unresolved; any second invoke requires a new explicit decision. Do not use WPS print, retries, tab cleanup, or overwrite paths.

Runtime accounting for this follow-up: source review only; no network, browser operation, repeated Save, or parser-based PDF validation was performed by this executor. The browser outcome above is attributed to the main agent.

## Superseding live result and batch preflight (main-agent report)

The earlier “no dialog/no PDF” status above is superseded. The main agent reports that its guarded one-page ScienceDirect run produced the row31 PDF. It initially appeared that no Save As dialog or output was present; inspection later detected a nested modal dialog, which explains why the earlier observer missed the active save state. The main agent reports native validation succeeded: 6,965,287 bytes, SHA-256 `3d0f67755aa0b4937a7c0e5d9a74a7ea4c1745141025b81a7ffe917061191341`, 11 pages, first-page expected DOI/title, references on the final page, no preview. This executor recomputed the local file hash only; page-count/content validation is attributed to the main agent and an independent Luna audit, not independently rerun here. Main agent owns the live chronology and retains the browser slot.

I prepared `artifacts/LP/LP2-02/batch_probe.ps1` and `batch_probe_report.md`. The offline self-test and real frozen-input preflight pass: exact frozen CSV hash `e797f68762ea8a62c0639f13b7bcab1fd81886c9ea342c1b99f26c807087985e`; ten rows in original data order 31–40 before filtering; row31 DOI/title identity; ten Elsevier DOI prefixes; row31 PDF hash match and `validated_skip`; rows32–40 pending. The frozen candidate CSV has no OA columns. Rows32/34 are tagged only as parent-reported Green OA from a separate Scopus export; other OA classifications remain unknown. Test injection of a row32 challenge stops before later rows. The harness performed no browser/network calls. Independent review of this batch evidence is pending.

The initial attempt to read the frozen CSV with `Get-FileHash` failed because another process held it open. After the main agent provided a read-only `FileShare.ReadWrite` stream method, the exact frozen hash and CSV import succeeded without copying or modifying the source. Current batch probe report SHA-256: `A6E37E4CC8E4385DDEB97A69C506C204E1447D1C43251696C09169D998EDA083`.
