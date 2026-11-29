# Temporal Model

> Part of [SPEC](../../SPEC.md). Section numbers (§) are global across the spec.

## 4. Temporal Model (core of the project)

### 4.1. Concepts
- **Provision:** a specific Article (Điều), Clause (Khoản) or Point (Điểm).
- **Provision version:** content of a provision within `[valid_from, valid_to)`. One provision may have multiple versions due to amendments.
- **Reference date `as_of`:** date used to select versions. Default: today; if the question states a violation date, use that.

### 4.2. Version selection rule
```
valid version ⇔ valid_from ≤ as_of < (valid_to ?? +∞)
```

### 4.3. Amendment consolidation
Example: Decree 123/2021 amends several clauses of Decree 100/2019.
1. Parse the amending document and detect edit commands: "sửa đổi điểm a khoản 2 Điều 5 như sau:" (amend), "bổ sung khoản 4a vào sau khoản 4" (insert), "bãi bỏ điểm c khoản 3" (repeal).
2. For each command: close the old version (`valid_to = amendment effective date`), create a new version.
3. Result: the **consolidated text** at any date, plus a change history per provision.

v1: handle common amendment patterns with regex; failed parses go to a manual review queue (`data/manual_review/*.yaml`).

### 4.4. Temporal applicability principle
General principle (exact legal basis in the Law on Handling Administrative Violations and the Law on Promulgation of Legal Documents must be verified and cited): a violation is governed by the rules in force **at the time it was committed**. Exception: newer rules that are **more favorable** to the violator (no liability or lighter liability) may apply.

System behavior:
- Answer using the document in force at the violation date.
- If the current document has a **lighter** penalty, add a note: *"Current rules impose a lighter penalty; under the more-favorable-law principle, consult the competent authority."*
