# Human review

Use the release form when a candidate is ready. Use either short checkpoint at the end when a decision is needed earlier.

## Release decision

**Awaiting your decision.** Candidate `<release ID>` contains <examples> examples for <training task and intended behavior>. I recommend <approve this candidate / rework a named group and why>. The decision with the largest effect is <one issue, how it affects training, and how many targets it touches>.

| What you are approving | Frozen candidate |
|---|---|
| Export and split scope | <files, train/validation/test splits and any excluded source groups> |
| Candidate fingerprint | <immutable release-manifest path and SHA-256 covering the export files and split assignments> |
| Provenance | <source snapshot, rubric revision, adjudication ledger revision and renderer version> |
| Changes since your last review | <policy or output change, affected group and number re-reviewed, or first release> |

### What the model would see

For each selected example, show the **exact input, target, and roles in their exported order**, including retrieved context where applicable. For media or arrays, link the actual transformed asset and identify its crop, channel, interval, units, or preprocessing as applicable. Pair any human-readable preview with the exported payload or its fingerprint. Show at least one randomly selected inclusion and an example affected by a correction when available. Keep evidence and reviewer commentary outside the model input.

**Example** `<example ID>` · <split> · <reason selected>

```text
<verbatim model-facing example>
```

**Trace** · <decision ID> → <target ID> → <snapshot, source ID and exact locator>. **Why included** · <applied rule and relevant evidence>.

**One exclusion and one hold, if present** · For each, show <target ID, decision ID, excerpt with locator, and reason>. For the hold, add <what could resolve it>. Link to the complete hold list.

### What was checked

| Measure | Result |
|---|---|
| Target coverage | <unique targets> = <accepted> + <excluded> + <held>. Unaccounted or duplicate current decisions: <count and affected IDs>. |
| Exported examples | <train> + <validation> + <test> = <total>. Explain any accepted targets yielding zero or multiple examples. |
| Independent random audit | <errors / reviewed> from <eligible population> for each sampled group, including accepts and exclusions. Give selection method, material errors and preset tolerance or decision rule. |
| Targeted and mandatory checks | <errors / checked> for each challenge group or required full reread, selection reason and resolution. Report these separately from the random audit. |
| Release validation | <lineage, rendering, held-target exclusion, duplicates and cross-split source-family checks, with failures or result links> |
| Consequences of corrections | <affected IDs or query, rule revision, how many were replayed, outstanding holds and remaining uncertainty> |

### Record your decision

| Status | Scope or requested correction | Decision maker and time |
|---|---|---|
| **Pending** | <candidate ID and digest above> | <leave blank until the human decides> |

Choose **approve this frozen candidate**, **request a narrower candidate** (name the scope), or **return for correction** (name the rule or group). Record the human's words. Approval applies to the named export and splits. If the content or scope changes, build a new candidate, show the differences and return it for approval.

## Earlier checkpoints

**Pilot approval.** Show the proposed rubric revision, the intended training behavior, and a small batch with source excerpts, proposed decisions and rendered inclusions. Include a clear accept, exclusion and ambiguous case when available. Ask which decisions the human would change and whether this rubric can be used for production. Record the approved examples, edits and decision.

**Policy question during production.** Show one disputed source item at its exact locator and the two plausible decisions. Give the rule interpreted each way, the training consequence, your recommendation and the estimated affected population. Ask the human to choose a rule or keep the cases held. Record their wording, the new rubric revision and the earlier decisions that need replay.
