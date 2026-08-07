# matlab-livescript skill — improvement notes
*From the LoveSmarter Aspec KW-screen session (2026-07-09). Each item below was
earned by a real incident this session; incidents are cited so the skill-author
Claude can judge generality. Drafted to match the skill's existing voice.*

---

## 0. Structural recommendations first (per skill-creator guidance)

- **SKILL.md is ~340 lines now; these additions would roughly double it.** Recommend:
  keep §§1–9 in SKILL.md (reproducibility mechanics — always relevant), and move the
  new statistical-robustness material into `references/stats-robustness.md`, with a
  short pointer section in SKILL.md ("running many tests? doing group comparisons?
  read references/stats-robustness.md first"). Progressive disclosure: the mechanics
  apply to every script; the stats patterns apply to analysis scripts specifically.
- **Description update.** Current description triggers on .mlx/live-script/plotting
  language. This session the skill would ALSO have been useful during pure
  stats-design conversation (choosing tests, FDR, effect sizes) before any code
  existed. Suggested additions to the description: "…mass univariate testing
  (FDR/Bonferroni, effect sizes, permutation checks), group-comparison hygiene,
  sentinel and reverse-coded item screens…" so it triggers on analysis-design talk,
  not just file-format talk.
- **Two bestiary entries and one §2 amendment go straight into existing sections**
  (below) — they're reproducibility mechanics, not stats.

---

## 1. Additions to existing sections

### §3 Naming: new collision bestiary entries

| Collision | What happened | Rule |
|---|---|---|
| `R.nAroAce` vs preallocated `R.nAroace` | Case-typo in a table dot-assignment. MATLAB does NOT error — `T.NewName(i) = v` silently **creates a new column**, leaving the preallocated one at its default zeros. Downstream reads of the real column were silently all-zero. | Table columns are case-sensitive and dot-assignment auto-creates. After populating a preallocated table, assert width: `assert(width(R) == nColsExpected, 'a typo created a phantom column')` |

*(Incident: nAce/nAro/nAroace rename during the KW screen.)*

### §2 Cells own their dependencies: the snippet-handoff amendment

Add a paragraph:

> **Replacing a setup cell is a diff operation, not a paste operation.** When a
> setup cell gets regenerated — by you, by a collaborator, by an AI assistant —
> parameters that lived in the old version can silently vanish while every
> downstream consumer still references them. The cold run catches this loudly
> (`Unrecognized variable 'minPerGroup'`), which is the good outcome; the bad
> outcome is a stale copy still in the workspace. Before overwriting a setup
> cell, list what the old one defined; after, confirm the new one defines the
> same names (or that downstream references were removed on purpose).

*(Incident: the gvar-swap snippet dropped `minPerGroup`; script errored mid-block.)*

### §4 Asserts: guard empty result sets

Add to the assert examples:

```matlab
sigIdx = find(R.q < alpha);
if isempty(sigIdx), fprintf('no survivors at alpha=%.3g — skipping viz\n', alpha); return, end
```

Downstream reductions over empty selections (`max(abs(D(:)))` of a 0×3) throw
confusing errors far from the cause. Guard at the selection, with a message that
states the parameter that produced the emptiness.

### §7 Plot style: color-scale ↔ data-centering agreement

Add a bullet:

- **Color limits must share the data's center.** A percentile-scaled matrix
  (centered at 0.5) rendered with zero-centered limits (`max(abs(D))*[-1 1]`)
  crams all data into the top half of the colormap — everything renders as
  indistinct same-hue and the figure looks broken while being "correct."
  Symmetric limits are computed around the *null value of the quantity*, not
  around zero by habit: `cl = nullVal + max(abs(D(:)-nullVal))*[-1 1]`.
  Corollary: when a column of cells slams into the cap (saturation), you are
  losing resolution exactly where the effect is largest — widen limits to the
  true data max rather than hard-coding round numbers.
- **`heatmap` works with `tiledlayout`/`nexttile` (R2019b+), not `subplot`.**
  For faceted heatmaps: shared ColorLimits across facets (cells comparable
  across panels), one colorbar (last tile only), rows sorted within facet by
  effect size so the informative edge survives label-crowding.

*(Incidents: the washed-out yellow overall heatmap; SE facet saturating at the
0.7 cap right where Aro's effect peaked.)*

---

## 2. New reference file: `references/stats-robustness.md`

Proposed content, in the skill's voice. These are analysis-validity patterns —
the "is the result real" counterpart to the SKILL.md's "is the script honest."

### 2a. Mass univariate testing discipline

When looping a test over many items (the 170-item KW screen), the script should
carry its own multiplicity audit:

- **Report three tiers, always:** raw p count (with expected false positives:
  `alpha * nTested` printed in the same line), BH-FDR count, Bonferroni count.
  One fprintf each. The reader instantly sees whether findings are threshold-fragile.
- **BH-FDR as a local function** — no toolbox dependency, ~6 lines
  (sort, `p*m./(1:m)'`, reverse-cummin for monotonicity, unsort). Include the
  canonical implementation in the reference so it's copy-ready.
- **Alpha is computed once; sweeps are free.** q-values don't depend on alpha, so
  threshold-sensitivity is a zero-cost loop over `[.05 .01 .005 .001]` printing
  survivor counts per block. Never rerun tests to change a threshold.
- **When (nearly) everything is significant, alpha is no longer the interesting
  dial — switch to effect size.** Report eps² (KW: `H*(n+1)/(n²-1)`) or
  rank-biserial per item; filter/rank by effect-size gates (.01/.06/.14
  small/moderate/large) instead of p. "168 of 170 significant" is a finding about
  the *dial*, not about the items.
- **Results tables audit themselves: a `note` column records WHY each skipped item
  was skipped** ("group n < 15", "no variance"). Skipped-silently is how a
  battery's worth of underpowered items disappears from the record.
- **Subgroup tests get an explicit n floor** (`minPerGroup`), defined in setup,
  echoed in the skip note, with per-group n's as table columns. Small-group tests
  don't fail loudly — they return plausible garbage.

### 2b. Cheap robustness checks

- **Permutation check on survivors:** ranks are permutation-invariant, so
  `tiedrank` once, then recompute the rank-sum statistic per shuffle — thousands
  of permutations per item are cheap. Fixed seed (`rng`) per §1 of SKILL.md.
- **Empirical p has a floor of 1/(nPerm+1).** At 5000 perms that's 2e-4 — fine
  for judging p<.005, useless for p<1e-5. Size nPerm to the threshold you plan
  to quote, and use the +1 correction: `(1+nnz(null>=obs))/(nPerm+1)`.
- **Two-line "quick peek" before building the full machinery.** Before writing a
  170-item loop, run the test on 2–3 hand-picked items and read the result
  against intuition. This session a two-line ranksum peek surfaced a
  scale-semantics misreading (see 2d) before it could contaminate a full analysis.

### 2c. Likert / ordinal data specifics

- **Identical medians + significant rank test = tail-mass difference.** On floor-
  or ceiling-heavy items the median is pinned; ranksum/KW detect what fraction of
  each group sits off the floor. Report `%>floor` and means alongside medians, and
  expect "significant but medians agree" rows — they're shape findings, not noise.
- **Medians are coarse on 5-point scales; mean percentile is the legible effect
  scale.** `mean(rank)/(n+1)` per group = "this group's average respondent
  out-ranks X% of the pooled sample" — comparable across items with different n
  (critical under randomized item exposure, where raw rank deviations scale with
  per-item n), interpretable without training.
- **KS on discrete likert is poorly behaved** (heavy ties → conservative). Prefer
  rank tests (ranksum/KW) for location/shape screens on ordinal scales.
- **Floor/ceiling nulls are not consensus.** A non-significant item where all
  groups sit at median 1 with eps²≈0 says "no variance to test," not "groups
  agree this matters." Check medians/floors before narrating a null.

### 2d. Interpretation guards (where this session's real bugs lived)

- **Restate the item stem and anchors before interpreting a group difference.**
  The costly bug was reading a "how much do I NEED this to be satisfied" item as
  a "how much do I ENDORSE this" item — every group-difference gloss inverts.
  A name is a claim; the anchor text is its citation (extends SKILL.md §3's
  coding-comment rule from values to *meaning*).
- **The test's population bounds the conclusion.** A KW run within subgroups
  2/3/4 says nothing about group 1 — "the groups agree" silently became "everyone
  agrees" in conversation until a two-line check against group 1 showed p=.0099.
  When summarizing, name the population tested in the same sentence as the finding.
- **Anomaly triage: clusters are substance, singletons are suspects.** In a
  screen where one pattern dominates, extract the pattern-breakers
  programmatically (order-swaps vs block-modal ordering; sign-flips past a noise
  floor). Then: multiple thematically-coherent items breaking the same way =
  substructure worth naming; a single perfect inversion = check the codebook —
  it's the fingerprint of a reverse-coded item. (This session: 12-item
  "nonexclusive romance" cluster = real; the one aroace-topped item = reverse-coded.)

### 2e. Reverse-coded item screen (belongs next to SKILL.md §8's sentinel scan)

Before composites, direction-sensitive viz, or PCA on a new battery:

```matlab
% avg within-block correlation; conforming items run well positive
C    = corr(blkResp, 'type','Spearman', 'rows','pairwise');
avgR = (sum(C,2,'omitnan') - 1) / (size(C,2)-1);
% flag avgR < ~.05; a KNOWN reversed item should light up (positive control)
```

- Docs are cross-reference, correlations are ground truth: name-scans
  (`endsWith(...,"R")`, `contains(...,"Rev")`) false-positive on innocent names.
- **Recode ONCE, in setup, to construct direction (`6 - x` for a 1–5 scale),
  before any analysis cell.** Per-analysis sign-flipping is how the same item
  points two directions in one writeup. Comment the recode with the item's
  original anchor text (§5 comment–code agreement).
- Reversal maps percentiles to complements (p → 1−p, up to ties) — useful for
  mentally un-reversing a suspect result before rerunning anything.

---

## 3. Candidate for SKILL.md §9 freeze checklist (one new step)

Insert between current steps 4 and 5:

> 4.5 Interpretation audit: for every headline group-difference, confirm (a) the
> item/scale anchors were quoted, not assumed; (b) the population tested is named
> in the claim; (c) any null being narrated has variance to test (not floor/ceiling).

---

## 4. Meta-notes for the skill-author Claude

- Written to match the existing voice: incident → rule, tables for bestiary,
  code only where copy-ready. Per skill-creator guidance, "explain the why" is
  preserved — each rule states its failure mode rather than bare imperative.
- Generality check performed: every entry above generalizes beyond this survey
  (case-typo table columns, color-centering, FDR tiers, reverse-coding screens
  are dataset-agnostic). The one borderline-specific item — percentile scale
  under randomized exposure — was kept because varying-n-per-item is common
  (planned missingness, attrition, branching).
- If adding `references/stats-robustness.md`, remember the skill-creator's TOC
  rule kicks in only >300 lines; the draft above lands well under.
- Possible eval prompts if you run the skill-creator loop: (1) "write a MATLAB
  loop testing 200 survey items across 3 groups" — does it produce FDR tiers,
  skip-notes, n-floors unprompted? (2) "this heatmap looks washed out" with a
  0.5-centered matrix — does it check limit centering? (3) "my KW says groups
  differ but medians are identical — is it broken?" — does it explain tail mass?
