# Verification and release

## Dispatch and collect worker reports

Give each worker the packet revision, target IDs, context IDs, rubric revision, evidence access, and a private place to write its report. For blind overlap, withhold earlier verdicts until both reports arrive. While workers read the next packets, adjudicate finished ones. A trailing reviewer can also audit a recurring issue across packet boundaries.

**Copyable worker instruction**

> Review only your assigned targets under the named rubric. Inspect the source at its stated version and the context needed for each decision. Return one entry per target using 02-worker-report.json. Give the label and proposed disposition, the rule you applied, and a locator with an observation another reader can verify. For a relationship, inspect both ends. Identify the strongest plausible alternative when it matters. Record what was missing, inaccessible, or truncated and what could resolve a hold. Report source-wide patterns separately. Write only your report.

A valid **negative label** can be a valuable accepted example. An **excluded** item is unsuitable for the named training use under an established rule. A **hold** records an unresolved fact or policy choice and what would resolve it. Keep source eligibility separate from the label, and keep training eligibility separate from a valid research annotation.

## Adjudicate against the original evidence

1. **Reconcile every return.** Compare assigned IDs with returned IDs, check source and rubric versions, and verify that locators resolve. Account for missing items, duplicates, errors, and deliberate overlap. If the source changed mid-review, isolate affected targets and reassign them against the new version.
2. **Read independently where errors matter most.** Inspect original evidence for high-consequence claims, disagreements, new rules, and cases where a missed relationship or mistaken exclusion matters. For relationships, compare the candidate endpoints and credible alternatives. Record your own observation and which proposals you accepted or overrode.
3. **Audit routine decisions under the approved plan.** Perform structural checks on every record. Draw a reproducible random sample of records or independent groups across relevant sources, labels, and provisional outcomes, including unflagged agreements and exclusions. Separately select challenging or rare cases. Record the population, sample size, selection method and findings for each. Agreement helps find ambiguous rules. An independently established reference or source check is needed to determine who was right.
4. **Record a decision and its reach.** Preserve worker proposals, verification depth, applied rule, final label, disposition, training role, and allowed source portions. If a correction changes a rule, identify affected targets across *earlier* packets, version the rubric, replay that population, and audit the correction. Keep previous decisions and point to their replacements.

A packet can close when every target has a disposition, every proposal is accounted for, and any remaining holds are visible. A reviewed hold can remain outside the release. An unread or unassigned item belongs in the outstanding queue. If historical research or another task requires every source to have an independent full reading, retain that standard as the corpus grows.

## Prepare the owner's final review

Build a frozen candidate from the current decisions. Reconcile unique targets as **accepted + excluded + held**. Count exported examples separately because one target may emit zero, one, or several examples. For each exported unit retain a sidecar link to its decision, source version and exact selected portions. Check split membership by the relevant source family, duplicates, target leakage into inputs or retrieval, and the exported roles, transforms or alignment.

Fill in [the review form](../assets/templates/04-human-review.md). Show representative exact inputs and targets, a corrected case, an exclusion, and a hold if available. Include provenance, what was checked in full or sampled, the largest remaining uncertainty, and the actual decision you need. Record the owner's response against the candidate identifier and digest. A content or split change creates a new candidate. Freeze the approved subset explicitly if approval covers only part of the proposed data.

## Resume a run

Open the last source and rubric versions, packet manifest, reports, current decisions, audit selections, replay queue, and latest owner decision. Reconcile completed and outstanding target IDs against those artifacts. Resume from the first unverified handoff. Preserve old reports and superseded decisions. Training and evaluation can then refer to the exact approved data release.
