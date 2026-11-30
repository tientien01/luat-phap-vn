# Corpus

> Part of [SPEC](../../SPEC.md). Section numbers (§) are global across the spec.

## 3. Corpus Scope

### 3.1. Core documents for v1

Decrees 336/2025/NĐ-CP (road activity penalties) and 81/2026/NĐ-CP (rail penalties) are not corpus documents; they are recorded only as the events that end Decree 100/2019's validity. Consolidated texts (VBHN) are used only to cross-check consolidation output, never as corpus input.

> ⚠️ All document numbers and effective dates below **must be verified against vbpl.vn** during data collection (milestone M1). Also check for amending documents issued after 2024.

| Document | Role | Validity (to verify) |
|---|---|---|
| Decree 46/2016/NĐ-CP | Road & rail traffic administrative penalties | 2016-08-01 → 2019-12-31 |
| Decree 100/2019/NĐ-CP | Replaces Decree 46/2016 | 2020-01-01 → 2024-12-31 (road traffic order part, replaced by Decree 168/2024); remaining provisions repealed by Decree 336/2025 (2026-03-01) and Decree 81/2026 (2026-05-15) |
| Decree 123/2021/NĐ-CP | Amends Decree 100/2019 (and others) | 2022-01-01 → |
| Decree 168/2024/NĐ-CP | Road traffic order & safety penalties; license point deduction/restoration | 2025-01-01 → |
| Decree 238/2026/NĐ-CP | Amends Decree 168/2024 | 2026-08-15 → |
| Road Traffic Law 2008 (23/2008/QH12) | Original law (traffic rules) | 2009-07-01 → 2024-12-31 |
| Law on Road Traffic Order and Safety 2024 (36/2024/QH15) | Replaces most of the 2008 law | 2025-01-01 → |
| Road Law 2024 (35/2024/QH15) | Infrastructure, road management | 2025-01-01 → |
| Law on Handling Administrative Violations 2012 (+ 2020 amendment) | Penalty principles, statute of limitations | — |

### 3.2. Data sources & acquisition

**Legal basis:** legal normative documents (văn bản quy phạm pháp luật) are excluded from copyright protection under the Law on Intellectual Property (Article 15 — verify exact clause). Site access rules (robots.txt, terms of use) are a separate concern and are respected regardless.

**v1 acquisition: manual download, no crawler.** The v1 corpus is ~10 documents, so a crawler is unnecessary. Each document is downloaded manually from an official government source and registered in a fixed manifest.

| Source | Use | robots.txt (checked 2026-11-29) |
|---|---|---|
| vanban.chinhphu.vn | Primary: official document text/files | `Allow: /` |
| congbao.chinhphu.vn (Official Gazette) | Primary: official published text | `Allow: /` |
| vbpl.vn (national legal database) | Primary: text + validity status | Unreachable from outside VN; check from a local machine |
| thuvienphapluat.vn | **Not used as a data source.** Manual cross-check only | `Allow: /`, but returns 403 to bots; terms of use unverified; value-added content (validity annotations, consolidations) is the site's own work |

Manifest `data/sources.yaml`, one entry per document. A document published in several parts (e.g. a Công báo text split across issues) lists one file per part, in reading order:
```yaml
- id: "168/2024/NĐ-CP"
  source_url: "https://..."
  files:
    - path: "data/raw/168-2024-ND-CP.docx"
      sha256: "..."
  downloaded_at: "2026-12-01"
  verified_validity_from: "vbpl.vn"   # where effective dates were verified
```
`ingest/fetch.py` only reads the manifest, checks file hashes and (optionally) re-downloads listed URLs. It never discovers new URLs.

**Evaluation-only sources** (not shipped in the product): open HuggingFace Vietnamese legal datasets, Zalo AI 2021 Legal Text Retrieval. Check each dataset's license before use.

**v2 (corpus expansion):** a polite crawler may be added for official government sources only: re-check robots.txt and terms of use, rate limit ≤ 1 req/s, identify with a generic User-Agent, cache raw files.

README states: *"Data consists of public legal normative documents obtained from official Vietnamese government sources."*
