# Environment design: reading others', writing your own

Two related jobs. Reading someone else's environment carefully is what tells you whether to believe
a number it produced; the failure modes you find doing that are the same ones to design out of your
own.

**Contents**

- [Part 1 — Auditing a published environment](#part-1--auditing-a-published-environment)
- [Part 2 — Designing an environment for training](#part-2--designing-an-environment-for-training)
- [Reward design](#reward-design)
- [Designing the exploit out, rather than patching it](#designing-the-exploit-out-rather-than-patching-it)
- [Calibrating difficulty](#calibrating-difficulty)

---

## Part 1 — Auditing a published environment

A score is only as trustworthy as the rubric that produced it, and rubrics are short enough to read.
Do this before citing anyone's benchmark number, and certainly before training on their environment.

**Read the source without installing it:**

```bash
prime env inspect owner/name@latest              # list files
prime env inspect owner/name@latest README.md
prime env inspect owner/name@latest TheEnv.py    # usually one module, a few hundred lines
```

**Read the source, not the README.** Published READMEs drift from the code they describe — default
argument values, container image tags, test runners, exercise counts and even the described parsing
strategy can all be stale. When they disagree, the source is what runs, but don't assume the source
is *right* either: sometimes the README describes a better design that was never implemented.

**The question that matters most: can the thing being graded reach the grader?** Trace the path from
"the model produced text" to "reward is 1.0" and look for any point where the model's output
influences the grading apparatus rather than just being measured by it. Concretely:

- Does the model choose filenames that get written to disk? Are they validated against an allowlist?
- Does the reward come from an exit code of a command whose inputs the model can modify?
- Can a path escape the working directory (`../`)?
- Are hidden tests hidden *from the prompt* but still writable at execution time?

A real published example: an environment hid test files from the prompt (correct) and then wrote
every filename the model asked for into the same directory (not correct) — so a "solution" naming
the test file could replace it with a trivially passing stub and score 1.0 having solved nothing.
The fix existed in the code already; the list of legitimate filenames was stored in `info` and never
checked against.

**Check the reward's shape, not just its correctness.** Binary pass/fail throws away most of what a
rollout tells you. If the environment reports one number, ask what a partially-correct answer scores
— usually zero, indistinguishable from garbage.

**Look for the environment's own past results.** Pulled environments sometimes ship
`outputs/evals/<run>/metadata.json`, recording a real run's date, model, score and `verifiers`
version. That tells you what it scored when it last worked, and what to pin to.

## Part 2 — Designing an environment for training

The most common structural mistake is **inheriting a benchmark's difficulty calibration for a
training task.** They want opposite things.

A benchmark is deliberately hard — often selected so that frontier models land in some band and the
ranking has headroom. A training task needs the model *you are actually training* to succeed
sometimes and fail sometimes. Point a small open model at a set curated to defeat frontier models
and you get a baseline near zero, no variance, no gradient, and a flat reward curve you paid for.

Practical consequences:

- **Don't reuse a hard public benchmark as your training set** just because it exists and is in the
  right domain. Its virtue — comparability to published numbers — is a benchmark virtue you don't
  need when training one model.
- **Generate tasks programmatically** where the domain allows it. Hosted Training recipes commonly
  run `batch_size` 128–256; a few dozen hand-written tasks is an eval set, not a training set.
  Generation also gives you difficulty as a *parameter* rather than a fixed property.
- **Build a curriculum.** Levels — one diagnostic level that should be easy (if reward doesn't climb
  toward 1.0 within ~15 steps there's a bug, not a hard problem), a working level, and a stretch
  level — let you shift the mix as the model improves, weighted via `[[env]] ratio`.

## Reward design

**Prefer graduated to binary.** If a task has ten checkable cases, reward the fraction passed rather
than all-or-nothing. That turns one bit of signal per rollout into roughly ten, and it means a model
producing valid-but-wrong output scores above one producing garbage — which is the gradient you
want it to climb.

**Separate competence from compliance, and record both.** `Rubric` offers two registration methods
and the distinction matters:

```python
rubric.add_reward_func(correctness, weight=1.0)   # what the model is paid for
rubric.add_metric(format_compliance, weight=0.0)  # observed, not priced
```

Weight-0.0 metrics are how you learn how often output failed to parse, how often a constraint was
violated, or how often the model solved it on the first attempt versus needing feedback — without
teaching it that formatting tidily is the goal. Observe first, price later: watch a metric for a few
hundred rollouts before deciding it deserves real weight.

`verifiers` already ships `Parser.get_format_reward_func()`, so format compliance usually doesn't
need writing from scratch.

**Watch for hacks the graduated reward itself introduces.** Partial credit means a constant output
matching one common expected value earns free points. Spread your expected values, and log the
per-case pass pattern — a model passing exactly the same subset every time is gaming, not learning.

## Designing the exploit out, rather than patching it

The durable rule, learned the expensive way: **defences that enumerate what is forbidden are
always circumventable; defences that enumerate what is permitted are not.**

Applied at design time, that usually means removing the model's ability to influence the apparatus
at all rather than validating what it sends:

- **Don't let the model choose filenames.** Have it return one code block and write it to a name
  *you* chose. There is then no filename to validate, because there's no filename in its output.
- **Compute expected values ahead of time**, at dataset build, and write the checking harness
  *after* the model's code. Ground truth then never exists on disk while the model is producing
  output, and no reference solution ever ships to the sandbox.
- **If you must accept multiple files, allowlist them** — and note that restoring or hashing known
  files is not sufficient on its own. A model can *add* a file (`conftest.py`, `pytest.ini`) that
  changes test behaviour while every existing file's hash stays untouched. Catching that requires
  diffing the whole directory manifest, which requires knowing what's legitimate — the allowlist,
  rebuilt as a detector.
- **Prefer structured output over exit codes.** Have the harness print something like
  `RESULT passed=7 total=10` and parse it. Exit-code-only scoring cannot distinguish a
  partially-correct solution from a syntax error.

## Calibrating difficulty

Before scaling anything:

1. Build **one** task family and ~20 tasks. Get the image, harness and reward reporting working.
2. Evaluate with **the model you actually intend to train** — not a frontier model. The only number
   that matters is that model's baseline, and the target is roughly **10–35%**.
3. Interpret the result carefully. Near 100% means turn difficulty up. Near 0% has *three* possible
   causes — tasks too hard, interface documentation insufficient, or the harness broken — and the
   third is common and looks exactly like the first. Distinguish them before adjusting difficulty.
4. Only then generate at scale, and do one short calibration run (`--override max_steps=10`) before
   committing budget.

**A note on model selection:** training and inference are separately metered with separate model
lists. If you want to baseline a model, train it, and re-measure, pick one present on *both* lists —
otherwise you'll calibrate against a model you can't train, or train one you can't evaluate. Check
`prime train models` and `prime inference models` and take the intersection; don't assume a model on
one is on the other, and note that free-tier availability does not overlap.
