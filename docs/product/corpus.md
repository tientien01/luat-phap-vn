# Corpus

> Part of [SPEC](../../SPEC.md). Section numbers (§) are global across the spec.

## 3. Corpus Scope

### 3.1. Core documents for v1

Validity verified 2026-11-30/2026-12-01 (source per document in
`data/sources.yaml` → `verified_validity_from`). Dates are inclusive start →
exclusive end of the document as a whole; staged dates for single provisions
are listed separately below.

| Document | Role | Validity | Status (2026-12-01) |
|---|---|---|---|
| Decree 46/2016/NĐ-CP | Road & rail traffic administrative penalties | 2016-08-01 → 2020-01-01 | Expired; replaced by Decree 100/2019 |
| Decree 100/2019/NĐ-CP | Replaces Decree 46/2016 | 2020-01-01 → 2026-05-15 | Expired; partly repealed by Decree 168/2024 (2025-01-01) and Decree 336/2025 (2026-03-01), fully repealed by Decree 81/2026 (2026-05-15) |
| Decree 123/2021/NĐ-CP | Amends Decree 100/2019 and decrees outside scope (maritime, rail, aviation) | 2022-01-01 → | Partly expired; only its Decree 100/2019 amendments are in scope |
| Decree 168/2024/NĐ-CP | Road traffic order & safety penalties; license point deduction/restoration | 2025-01-01 → | In force; amended by Decree 238/2026 |
| Decree 238/2026/NĐ-CP | Amends Decree 168/2024 | 2026-08-15 → | In force |
| Road Traffic Law 2008 (23/2008/QH12) | Original law (traffic rules) | 2009-07-01 → 2025-01-01 | Expired; scope split between Laws 35/2024 and 36/2024 (mind their transitional provisions) |
| Law on Road Traffic Order and Safety 2024 (36/2024/QH15) | Traffic rules; replaces part of the 2008 law | 2025-01-01 → | In force; amended by Law 118/2025 |
| Road Law 2024 (35/2024/QH15) | Infrastructure, road management; replaces part of the 2008 law | 2025-01-01 → | In force; amended by Law 118/2025 |
| Law 118/2025/QH15 | Amends 10 security/order laws; only Art. 7 (→ 36/2024) and Art. 8 (→ 35/2024) are in scope | 2026-07-01 → | In force |
| Law on Handling Administrative Violations 2012 (15/2012/QH13) | Penalty principles, statute of limitations | 2013-07-01 → | In force; amended many times (incl. 67/2020, 88/2025) |
| Law 67/2020/QH14 | Amends 15/2012 | 2022-01-01 → | Partly superseded by later amendments |
| Law 88/2025/QH15 | Amends 15/2012 (incl. repeal of its Art. 38) | 2025-07-01 → | In force |

**Staged effective dates** (provision-level; the temporal model must store
these per provision version, not per document):

| Source | Provisions | Effective |
|---|---|---|
| 168/2024 Art. 53(2) | Point m cl. 3 Art. 6; point e cl. 4 Art. 26; point b cl. 1 Art. 27 | 2026-01-01 |
| 168/2024 Art. 53(2) | Point b cl. 1 Art. 32 (motorbike emissions) | Per environmental-protection law on emission inspection (no fixed date) |
| 238/2026 Art. 18 (adds 168/2024 Art. 53(3)) | Driver-camera penalties: point l cl. 5 Art. 20, point b cl. 3 Art. 21, point b cl. 9a Art. 32 | 2028-01-01 |
| 238/2026 Art. 18 (adds 168/2024 Art. 53(4)) | Passenger-cabin camera penalties: point n cl. 5 Art. 20, points k, l cl. 7 Art. 26 | 2029-01-01 (and per the law on cabin cameras) |
| 36/2024 Art. 88(2) | Cl. 3 Art. 10 (children in cars) | 2026-01-01 |
| 35/2024 Art. 85(2) | Points a, b cl. 2 Art. 42; Art. 43; Art. 50; cl. 1 Art. 84 | 2024-10-01 |
| 118/2025 Art. 11(2) | Point a cl. 20 Art. 7 (amends 36/2024) | 2026-01-01 |

**Relations** (who changes whom; edges for the `documents` metadata):

| Affected | By | Relation | From |
|---|---|---|---|
| 46/2016/NĐ-CP | 100/2019/NĐ-CP | Replaced | 2020-01-01 |
| 100/2019/NĐ-CP | 123/2021/NĐ-CP | Amended | 2022-01-01 |
| 100/2019/NĐ-CP | 168/2024/NĐ-CP (Art. 52) | Amended / partly repealed | 2025-01-01 |
| 100/2019/NĐ-CP | 336/2025/NĐ-CP (Art. 25) | Partly repealed | 2026-03-01 |
| 100/2019/NĐ-CP | 81/2026/NĐ-CP | Fully repealed | 2026-05-15 |
| 168/2024/NĐ-CP | 238/2026/NĐ-CP | Amended | 2026-08-15 |
| 23/2008/QH12 | 35/2024/QH15, 36/2024/QH15 | Replaced by scope | 2025-01-01 |
| 35/2024/QH15 | 118/2025/QH15 (Art. 8) | Amended | 2026-07-01 |
| 36/2024/QH15 | 118/2025/QH15 (Art. 7) | Amended | 2026-07-01 (one point 2026-01-01) |
| 15/2012/QH13 | 67/2020/QH14 | Amended | 2022-01-01 |
| 15/2012/QH13 | 88/2025/QH15 | Amended | 2025-07-01 (its Art. 2(1)) |

Not corpus documents: Decrees 336/2025/NĐ-CP (road activity penalties; it
does not amend Decree 168/2024, verified in its text) and 81/2026/NĐ-CP (rail
penalties) are recorded only as events ending Decree 100/2019's validity.
Decree 336/2025 is in the manifest with `role: amendments-only`: only its
Art. 25 repeals in 100/2019 are parsed; its own provisions are never answer
content.
Consolidated texts (VBHN 49/2026, 55/2026, 171/2026) are used only to
cross-check consolidation output, never as corpus input. Of the laws
amending 15/2012, only 67/2020 and 88/2025 are in v1 scope; 54/2014,
18/2017, 09/2022, 11/2022 and 56/2024 (listed in 88/2025's preamble) are
not in the corpus.

### 3.2. Data sources & acquisition

**Legal basis:** legal normative documents (văn bản quy phạm pháp luật) are excluded from copyright protection under the Law on Intellectual Property (Article 15 — verify exact clause). Site access rules (robots.txt, terms of use) are a separate concern and are respected regardless.

**v1 acquisition: manual download, no crawler.** The v1 corpus is ~10 documents, so a crawler is unnecessary. Each document is downloaded manually from an official government source and registered in a fixed manifest.

| Source | Use | robots.txt (checked 2026-11-29) |
|---|---|---|
| vanban.chinhphu.vn | Primary: official document text/files | `Allow: /` |
| congbao.chinhphu.vn (Official Gazette) | Primary: official published text | `Allow: /` |
| vbpl.vn (national legal database) | Primary: text + validity status | Unreachable from outside VN; check from a local machine |
| Official ministry portals (e.g. moit.gov.vn) | Fallback only, when no primary source offers the original file; the manifest entry says so | Not checked |
| thuvienphapluat.vn | **Not used as a data source.** Manual cross-check only. Exception: an official VBHN that no official portal offers may be downloaded by the user from here and used **locally** as a cross-check oracle (never corpus input, never in the manifest, never committed or redistributed; reports keep only provision ids and match status) | `Allow: /`, but returns 403 to bots; terms of use unverified; value-added content (validity annotations, consolidations) is the site's own work |

Manifest `data/sources.yaml`, one entry per document. A document published in several parts (e.g. a Công báo text split across issues) lists one file per part, in reading order. `source_url` is the official page for the document (number, dates, attached files), not a direct file link; it must be the page the files were actually downloaded from:
```yaml
- id: "168/2024/NĐ-CP"
  source_url: "https://..."
  files:
    - path: "data/raw/168-2024-ND-CP.docx"
      sha256: "..."
  downloaded_at: 2026-12-01
  verified_validity_from: "vbpl.vn"   # where effective dates were verified
```
`ingest/fetch.py` only reads the manifest, checks file hashes and (optionally) re-downloads listed URLs. It never discovers new URLs.

**Evaluation-only sources** (not shipped in the product): open HuggingFace Vietnamese legal datasets, Zalo AI 2021 Legal Text Retrieval. Check each dataset's license before use.

**v2 (corpus expansion):** a polite crawler may be added for official government sources only: re-check robots.txt and terms of use, rate limit ≤ 1 req/s, identify with a generic User-Agent, cache raw files.

README states: *"Data consists of public legal normative documents obtained from official Vietnamese government sources."*
