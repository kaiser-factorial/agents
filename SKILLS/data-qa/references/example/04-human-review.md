# Worked example · fan sensor training data

**Simulated release review · decision pending.** Four synthetic sensor windows yielded two eligible training examples, one exclusion, and one hold. I recommend accepting the two-example candidate under the agreed fixed-input rules. The example worth inspecting first is W01. It vibrates strongly while the synchronized tachometer reads zero. Its correct training label is **stopped**.

## What went through the pipeline

The classifier receives three one-second vibration measurements and predicts whether a test fan was running or stopped throughout the window. A separate tachometer supplies reference labels. Only the vibration measurements are available to the classifier. All records, rules, and reviewer judgments in this demonstration are fictional.

| Stage | What you can inspect |
|---|---|
| Packet | [Four complete source windows](source.json) belong to one [packet plan](01-packet-plan.json). Each window has one owning packet. W01 was also assigned to a blind second reader. |
| Worker proposals | [Reader A](02-report-A.json) proposed accepting W01 as running on the strength of the vibration signal. [Reader B](02-report-B.json) proposed accepting it as stopped and cited the synchronized RPM readings. |
| Adjudication | The [primary decision record](03-adjudication.json) traces both proposals to decision D-W01. The primary checked the three vibration inputs, clock alignment, and all three reference readings. They used the reference instrument to assign the label and rechecked every window touched by reader A. |
| Candidate | [Exact exported examples](candidate.train.jsonl) and their [separate source and split map](lineage.json). Sensor and reference data, reviewer notes, group IDs, and the hold record remain available in the audit files. The training inputs contain only the specified vibration channel. |

## What the model would see

Both eligible examples are shown exactly as exported. The first is the corrected example, EX-W01, line 1 of the training file. The second is EX-W02, line 2.

```jsonl
{"input":{"vibration_rms_m_s2":[0.8,0.7,0.8]},"target":"stopped"}
{"input":{"vibration_rms_m_s2":[0.6,0.7,0.6]},"target":"running"}
```

| Target | Decision | Source evidence and training effect |
|---|---|---|
| W01 · run-A | Accept · stopped | `/windows/W01/reference_tach` is `[0,0,0]` and `aligned` is true. This is a valid negative-class example. |
| W02 · run-B | Accept · running | `/windows/W02/reference_tach` is `[705,710,700]` and `aligned` is true. The model receives three vibration measurements. |
| W03 · run-C | Exclude | `/windows/W03/vibration` is `[0.2,null,0.3]`. The middle measurement is permanently missing and the agreed task needs three. No example is emitted. |
| W04 · run-D | Hold | `/windows/W04/aligned` is `null`. Resolve with a synchronization record for run-D, then reassess this window. No example is emitted. |

## What was checked

- **Coverage.** Four unique targets = two accepted + one excluded + one held. Five proposals map to four primary decisions. The overlapping read of W01 counts once toward target coverage.
- **Verification.** The primary reviewed the source for all four targets. One of reader A's four labels or dispositions required correction. Both readers judged W01 and disagreed. Its deliberate selection makes that disagreement a finding about this case. No random error estimate was calculated.
- **Replay.** Reader A's use of vibration as reference evidence triggered a recheck of their full assignment. W01 changed. The other three dispositions held. The rubric stayed at fan-r1.
- **Export.** Two training examples, zero validation examples, zero test examples. Each maps to one accepted target and a distinct run. The export excludes W03, W04, reference readings, synchronization flags, and reviewer notes. An evaluation split and performance estimates are outside this synthetic demonstration.

## Owner decision

| Candidate | Frozen scope | Decision |
|---|---|---|
| fan-demo-v1 | The two training lines, split assignments, source, and decisions pinned in the [release manifest](release-manifest.json) | **Pending** |

Manifest SHA-256: `3a7d7e678ee7cec7abcd15b33e0440cf6153e7337fe0493805e4b2b280827d58`.

The owner can approve this candidate, request a narrower candidate, or return a named group or rule for correction. For example, allowing imputed sensor readings would change rule R1 and the population eligible for training. That would require reviewing the missing-input windows under the new rubric and presenting a new candidate.
