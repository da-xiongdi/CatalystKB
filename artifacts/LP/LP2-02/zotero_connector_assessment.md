# LP2-02 Zotero Connector route assessment

Date: 2026-12-15 · Executor role: Luna High (continued) · Read-only only

## Local readiness and scope

The Zotero skill status probe succeeded: Zotero 10.0.10, local API HTTP 200, Connector HTTP 200, preference enabling the local API set. Main agent independently reports the same local readiness. No browser session was inspected or controlled; no Connector save, Zotero write, preference change, or sync was initiated.

The documented `selected-target --json` helper calls `POST /connector/getSelectedCollection`. This is a read-only connector operation in the helper; it returned a list of 213 selectable targets and editability flags, not a single confirmed save destination. Only the count and field names were retained. The active destination must therefore be confirmed from the Connector/Zotero save popup by the user/main agent before any save.

The default profile `prefs.js` had no explicit value for `extensions.zotero.sync.autoSync` or `extensions.zotero.sync.storage.enabled`; this does not establish the effective runtime settings. Zotero's official sync documentation says data sync is enabled automatically by default when configured, and sync can propagate local item changes within seconds. A true no-sync trial must first have an operator verify that automatic sync is disabled and leave it disabled; this executor did not change settings. Keep the desktop app open during Connector save so the Connector targets the local app. If the desktop app is closed, the Connector can instead save directly to the online library if authorized there, which is outside a no-sync trial.

## Shortest technically valid candidate path

1. Keep Zotero Desktop open and Connector status connected. Before writing anything, the user/main agent confirms the exact destination library/collection in the Connector save popup; do not rely on a previously selected destination.
2. From the authenticated ScienceDirect article page (not the PDF viewer tab), inspect that the toolbar action identifies a journal article. Use the normal Connector button once only after the exact destination and no-sync state are confirmed.
3. Zotero's official ScienceDirect translator reads citation data and attempts to identify a publisher PDF URL directly from the article DOM/page data. The source first declines PDF attachment if visible access-wall markers exist; otherwise it checks page PDF links, embedded JSON, or canonical page URL. Where it obtains a PDF URL it requests an `application/pdf` attachment and marks it `proxy:false`; the translator also adds a ScienceDirect web snapshot. This can bypass waiting for the Edge PDF viewer UI to finish rendering, while still using the currently authenticated publisher page/session and standard PDF URL.
4. A Connector success toast or parent item alone is insufficient. After the user-approved write, use local read-only Zotero API inspection to require an expected DOI/title parent plus a child attachment identified as `application/pdf`, with a local stored file present. Validate that file's PDF signature, page count, title/DOI, and expected full-text markers with the existing native PDF validator. A `text/html` snapshot, metadata-only parent, attachment link without local bytes, failed PDF fetch, or mismatch does not count as an acquired full text.
5. Stop on any Connector save error, access/auth/challenge marker, unexpected target, missing PDF child, sync indication, or identifier mismatch. Do not retry in a loop or manually sync.

## Caveats

- The official translator's current upstream source is dated 2026-06-05. The installed translator file was not found at the profile-default path; the actual translator version loaded by the user's Connector remains unverified.
- Connector saves publisher metadata and an article snapshot in addition to the PDF attachment, so even with attachment file sync disabled the bibliographic item/metadata may sync if data sync remains active.
- The translator's own PDF URL discovery can interact with ScienceDirect page controls and publisher-hosted endpoints. This is normal Connector behavior, not an independent OA/DOI resolver; do not log URLs or signed query parameters.
- The Connector UI may save a webpage snapshot or metadata without a PDF, depending on the page/translator result. Only local child-file validation distinguishes the successful full-text route.
- This local route has not been exercised in this round. No Zotero data was added and no auto-sync state was altered.

## Official sources reviewed

- [Zotero Adding Items: Connector behavior, PDF and page saves, destination selection](https://www.zotero.org/support/adding_items_to_zotero)
- [Official Zotero ScienceDirect translator source](https://raw.githubusercontent.com/zotero/translators/master/ScienceDirect.js), current source metadata reports `lastUpdated: 2026-06-05`
- [Zotero Connector preferences: local-client status and online fallback](https://www.zotero.org/support/connector_preferences)
- [Zotero Syncing: default automatic sync and data/file sync distinction](https://www.zotero.org/support/sync)
- [Zotero Connector permission and save destination behavior](https://www.zotero.org/support/kb/connector_permissions)

## Runtime accounting

Only one local readiness probe, one sanitized read-only target lookup, and local preference-key presence check were run. No separate agents, browser activity, network fetches beyond the official-source review, or Zotero writes. Backend token, cache, and exact reasoning telemetry were not exposed.
