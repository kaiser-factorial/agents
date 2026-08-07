# Version drift: why an environment that used to work no longer does

Read this **first** whenever a `verifiers` environment fails to run, throws a `TypeError` about
arguments, or produces a suspiciously instant zero-reward eval. The most common cause of a broken
environment on this platform is not a bug in the environment — it's that `verifiers` changed
underneath it.

**Contents**

- [The two API generations](#the-two-api-generations)
- [Diagnosing a broken environment in under a minute](#diagnosing-a-broken-environment-in-under-a-minute)
- [The three failure signatures](#the-three-failure-signatures)
- [Pin or migrate?](#pin-or-migrate)
- [Turn accounting: you get fewer attempts than max_turns suggests](#turn-accounting-you-get-fewer-attempts-than-max_turns-suggests)
- [The systemic pattern](#the-systemic-pattern)
- [A testing blind spot this creates](#a-testing-blind-spot-this-creates)

---

## The two API generations

`verifiers` has had two incompatible `MultiTurnEnv` contracts. Environments written against the
older one do not run on the newer library, and the break was shipped in a **minor** version bump
with no compatibility shim.

| | v0 (≤ 0.1.7) | v1 (≥ 0.1.8) |
|---|---|---|
| `is_completed` | `(self, messages, state, **kwargs)` | `(self, state, **kwargs)` — called as `await self.is_completed(state)` |
| `env_response` | `-> tuple[Messages, State]` | `-> Messages` (result fed straight to `concat_messages`) |
| turn tracking | `state["turn"]`, initialised **and incremented** by the base class | **`state["turn"]` does not exist** — replaced by `state["trajectory"]`; `max_turns_reached` uses `len(state["trajectory"])` |

The break landed in **0.1.8 (2025-11-19)**. 0.1.4 through 0.1.7 are mutually compatible on all three
surfaces; 0.1.8 onward (including 0.2.x) is the new contract.

An environment can therefore be perfectly correct and still be completely unrunnable, purely because
its dependency floated forward. When you see a `MultiTurnEnv` subclass with
`is_completed(self, messages, state)`, you are looking at a v0 environment — check what `verifiers`
it will actually resolve before assuming anything else about it.

## Diagnosing a broken environment in under a minute

Three checks, in order:

1. **What `verifiers` is installed?** `pip show verifiers` or the `vf_version` field in any eval
   output under `outputs/evals/<run>/metadata.json`.
2. **What does the environment pin?** Look at `pyproject.toml`. `verifiers>=X` with **no upper
   bound** is the hazard — a fresh install resolves whatever is current.
3. **Which generation does the code target?** Check the signature of `is_completed` in the
   environment's own module (see the table above).

If the environment targets v0 and the resolved `verifiers` is ≥ 0.1.8, you've found it. Stop
debugging the environment.

**A useful trick:** environments pulled with `prime env pull` sometimes ship their own past eval
artifacts under `outputs/evals/`. Those `metadata.json` files record the date, model, score and
`vf_version` of a run that actually worked — which both dates the regression and tells you a known
good version to pin to. That's stronger evidence than a dashboard.

## The three failure signatures

A v0 environment on v1 `verifiers` fails in this order, one after the other as you fix each:

| Symptom | Cause |
|---|---|
| `TypeError: missing 1 required positional argument: 'state'` | The base class calls `is_completed(state)`; the v0 override binds `state` to its `messages` parameter and leaves `state` unfilled. Crashes before turn 1. |
| `KeyError: 'turn'` | The v0 environment does `state["turn"] += 1`, but nothing created the key — v1 tracks `state["trajectory"]` instead. |
| `TypeError: Invalid env_response item type: list. Expected vf.Message-like objects.` | The v0 `env_response` returns `(messages, state)`; v1 expects `Messages` alone. |

**Also watch for the silent version of this**: an eval that "completes" in a fraction of a second
with `avg_reward: 0.0`, `usage: null` and no `results.jsonl`. That is not a score of zero — that is
nothing having run. Real rollouts against a hosted model with sandboxes take tens of seconds
minimum. Check `time` and `usage` before believing any zero.

## Pin or migrate?

Both are legitimate; they trade off differently.

**Pinning** (`verifiers>=0.1.4,<0.1.8`) restores function in one line and changes no behaviour.
Right choice for a minimal patch, or when you don't own the environment.

- **Cost:** `prime eval run`'s local path imports `verifiers.cli.commands.eval`, and
  `verifiers/cli/` did not exist before the reorganisation — in 0.1.7 the entry points live in
  `verifiers/scripts/` (`vf-eval = "verifiers.scripts.eval:main"`). So a correctly-pinned old
  environment fails `prime eval run` locally with `ModuleNotFoundError: No module named
  'verifiers.cli'`.
- **Mitigation:** `vf-eval` still works, and it's what most environment READMEs document anyway
  (`uv run vf-eval MyEnv`). The environment stays evaluatable; only that one CLI path doesn't.

**Migrating** to v1 fixes both, but it means changing `is_completed`, `env_response` and the turn
handling — three signatures and a return convention. That's real work and it changes scoring
behaviour, so it doesn't belong bundled into an unrelated patch.

If you're advising on someone else's published environment, pin and *report*; don't migrate their
code as a side effect of fixing something else.

## Turn accounting: you get fewer attempts than `max_turns` suggests

A v0 environment that also increments `state["turn"]` inside its own `env_response` is
**double-counting**, because the base class increments too. The v0 rollout loop is:

```
check is_completed → get model response → state["turn"] += 1 (base class)
  → check is_completed AGAIN → only if still false, call env_response
```

Two consequences that surprise people:

- **`env_response` never runs for the final model response of a rollout.** By then the base
  increment has already hit the limit. The model's last answer is generated, paid for, and never
  scored.
- With the double increment, each *tested* attempt costs two turns:
  **tested attempts = floor(max_turns / 2)**. So `max_turns=2` → 1 tested attempt, `max_turns=3` → 1
  (no gain), `max_turns=4` → 2. Odd values buy nothing.

If an environment's scores look worse than its author intended, check this before concluding the
model is bad. And if you're writing a v0-style environment: don't increment `state["turn"]`
yourself, the base class already does.

## The systemic pattern

Both failures above are the same shape: **one package hardcoding an assumption about another
package's internals across a version boundary, with nothing declaring the constraint.**

- an environment implementing a `MultiTurnEnv` contract with `verifiers>=X` and no ceiling
- `prime` importing `verifiers.cli.commands.eval` with no declared minimum

Any environment on the Hub pinning `verifiers>=X` unbounded is one release away from breaking
silently on every fresh install, with no change on its own side. When you write or review an
environment, **give the dependency an upper bound.** When you debug one, assume drift before
assuming a code bug.

## A testing blind spot this creates

Tests that call `env_response` directly with a hand-built `state` dict — the natural way to write a
fast unit test for an environment — never exercise the base class at all. They can't see the second
`is_completed` check, the double increment, or any API-contract mismatch. An environment can have a
green test suite and be completely unrunnable.

Keep at least one test that drives `Environment.evaluate(client, model, ...)` end to end. It's
slower and it costs a little, but it is the only kind of test that catches this entire category.
