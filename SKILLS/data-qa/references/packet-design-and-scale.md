# Packet design and scale

## Chunk by evidence and reading cost

Inventory the in-scope targets against a versioned source snapshot. Give each target one owning packet. Record additional reader assignments as intentional overlap. Supply adjacent or related material as context. Readers can request more context and flag an unavailable source. Overlap never increases the number of unique targets covered.

| Source form | Possible decision unit and evidence locator | Useful packet boundary |
|---|---|---|
| Tables, logs, sensor series | Row and column, joined keys, or a time window with channel, unit and clock | Group by entity, episode, or instrument run. Include joins, neighboring events, and the time basis needed to interpret the target. |
| Documents, dialogue, or code | Attributed passage, reply pair, function, diff hunk, or test result at a pinned revision | Keep the complete interpretive unit nearby. Preserve speaker, quote boundaries, dependency context, and version. |
| Images, scans, or spatial data | Asset plus page, region, box or mask with dimensions and coordinate convention | Group related views of an object or scene. Include the original and identify any crop, rescaling, or rotation. |
| Audio or video | Recording, channel or track, start/end times or frame range, and playback timebase | Keep adjacent turns or lead-in/lead-out accessible. Group clips from the same recording or event. |
| Linked or multimodal records | Each endpoint and its locator, plus the alignment, join key or other evidence connecting them | Route connected records together when feasible. Record link direction, alignment uncertainty, and alternative endpoints. |
| Preference rankings or generated examples | Prompt, candidate IDs, comparison criterion, and evidence for the ranking | Group variants from the same prompt or source. Preserve candidate order or randomization, ties, and criteria that cannot be evaluated. |

Use the pilot to measure time per complete decision, including source retrieval and checking alternatives. Set budgets in the relevant units, such as words, frames, playback minutes, joins, or reviewer minutes. Split an oversized packet at a natural boundary with explicit shared context. Keep rare sources visible even if most records fit a cheaper path.

## Adjust the process to scale

Choose the review method by **cost of reading, cost of error, and dependence between records**. A few long recordings can take more review time than thousands of short, mechanically checkable rows.

| Situation | Assignment and verification | What the owner sees |
|---|---|---|
| A batch fits one review sitting, or the rubric is new | Review all targets in the pilot. For a small, affordable collection, extend full review to the whole collection. Double-read contentious cases. Resolve label meanings before increasing throughput. | Every pilot decision with evidence and a few exact model-facing examples. |
| Many packets with a stable mix | Give workers disjoint packets. Double-read a selected overlap. Primary fully reviews high-consequence decisions and audits routine decisions by group. A trailing reviewer checks a recurring hazard across packets. | Policy exceptions, estimates of their reach, and audit results split by source and outcome. |
| A large batch, a growing stream, or expensive media | Partition the inventory using stable keys and snapshot boundaries. Keep lightweight target and evidence indexes. Queue complex items by expected reading cost. Persist packet membership, attempts, completed decisions, and replay state. Reuse verified context by version. A retry of the same assignment must resolve to one current decision per target. | Changes since the last approved release, incoming source groups, sampling coverage and error counts, replayed records, unresolved holds, and the frozen release scope. |

Measure reader throughput and primary verification throughput separately. For example, four readers returning 12 packets a day each create a backlog if the primary can close only 20. Cap the number of open packets, hold back the next dispatch when evidence or adjudication queues grow, and use spare capacity to resolve missing sources or prepare the next snapshot. This limits the amount of work to replay if the owner changes a rule.

For a new source, modality, annotation policy, or upstream parser, run a focused pilot before pooling it with the mature population. Decide sample size from the error the owner needs to detect, the available independent units, and the consequence of missing it. With clustered data, record how many distinct groups were inspected and how each was selected. Track rare classes separately. Report errors over reviewed units within each stratum. For an overall record error estimate, use weights appropriate to the sampling design and retain the inclusion probabilities. Otherwise report the stratum findings individually. Keep targeted challenge-set findings separate.

Agree on escalation before production. For example, one confirmed wrong-speaker output could trigger a hold on all examples from the affected parser version, followed by corrected extraction, replay, and a fresh audit. For a small number of unpatterned label errors, the agreed rule might call for expanding the random audit first. When the available budget cannot meet the approved review standard, release a smaller verified tranche or leave the affected tranche pending.
