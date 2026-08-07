# Lab: Hosted Training, Environments Hub, Sandboxes, Inference

Lab is Prime Intellect's "open research platform for post-training." It unifies three products -- the **Environments Hub**, **Hosted Training**, and **Hosted Evaluations** -- so users can do RL research without managing GPU clusters or low-level RL algorithm details. Under the hood it runs the open-source **prime-rl** training framework and **verifiers** environment/eval library (see `libraries.md`).

Get access: `uv tool install prime` -> `prime login` -> `prime lab setup` (scaffolds a workspace with `AGENTS.md`, example environments, and starter configs under `configs/rl/`).

## Architecture

Every RL run -- self-hosted or Hosted Training -- has three cooperating components:
- **Trainer** -- applies LoRA weight updates.
- **Inference** -- OpenAI-compatible serving with live weight updates.
- **Orchestrator** -- owns environment logic, rollout scheduling, and training-loop coordination.

For Hosted Training, each run gets a dedicated Orchestrator, while Prime manages multi-tenant LoRA deployments for Trainer/Inference -- this is what lets many users share hardware and get per-token pricing instead of paying for a whole GPU.

## 1. Hosted Training

### Getting started
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uv tool install -U prime
prime login
prime lab setup
prime train run configs/rl/alphabet-sort.toml
prime train logs <run-id> -f
```

### The environment model (the training loop)
```
Orchestrator samples prompts -> Inference generates rollout (multi-turn) ->
Environment scores via rubric -> Orchestrator packs batch + advantages ->
Trainer updates weights (GRPO) -> Orchestrator broadcasts new weights -> repeat
```
It's fully async -- rollout generation at step N overlaps training at step N-1. You only write the environment; everything else is managed infrastructure.

Type hierarchy: `Environment` (abstract base) -> `MultiTurnEnv` (finalizes `rollout()`) -> `SingleTurnEnv` (`max_turns=1`), `ToolEnv` (native tool/function calling -- tools must be stateless/idempotent), `StatefulToolEnv` (adds `setup_state()` / `update_tool_args()` for per-rollout state, e.g. a sandbox handle).

Config shapes: legacy v0 (`[[env]] id = "owner/name"`, optional `args = {...}`, calls `load_environment(**args)`) and v1 taskset/harness (`[[env]] taskset = { id = "..." }`, `harness = { id = "...", runtime = {...} }`) are both supported.

### Advanced training config (`.toml`) schema
Core (required): `model`, `max_steps`, `batch_size`, `rollouts_per_example`.

Training hyperparameters: `learning_rate` (default `1e-4`), `lora_alpha` (default `16`), `oversampling_factor` (default `2.0`), `trajectory_strategy` (`"interleaved"` | `"branching"`), `env_file` (paths to secrets files).

`[sampling]`: `max_tokens` (required), `enable_thinking`, `reasoning_effort` (`"low"|"medium"|"high"`, mutually exclusive with `enable_thinking`).

`[[env]]` (repeatable): `id`/`taskset`, `args`, `name`, `harness`, `ratio` (sampling weight across multiple envs), `group_size`, `pool`, `timeout`, `retries`, `sampling`, `max_turns`, token limits, `multiplex`.

`[wandb]`: `project`, `name`, `entity`.

`[eval]`: `interval`, `num_examples` (`-1` = all), `rollouts_per_example`, `skip_first_step`; `[eval.sampling]` overrides; `[[eval.env]]` per-env overrides.

`[val]`: `num_examples`, `rollouts_per_example`, `interval`.

`[[pre_batch_filters]]` / `[[post_batch_filters]]`: types `gibberish` | `repetition` | `zero_advantage`, each with `enforce` (bool).

`checkpoint_id` (warm-start from a checkpoint), `[checkpoints]` (`interval`, `keep_cloud`), `[adapters]` (`interval`, `keep_last`).

`[infrastructure]`: `compute_size` = `"S"|"M"(default)|"L"` -- CPU allocation for environment containers only (not trainer/inference).

`[tailscale]` (**enterprise-only**): `enabled`, `auth_key` (prefer `TAILSCALE_AUTH_KEY` env var), `hostname_prefix` -- lets env-servers join a private tailnet for internal API/MCP/VPN access.

**Secrets**: prefer environment-linked secrets (auto-injected); fallback is `env_file = ["secrets.env"]`; CLI: `prime secret list`, `prime env secret list my-env`; in code, `vf.ensure_keys([...])`.

### End-to-end training run
1. `prime env install <owner>/<env>`
2. Baseline eval: `prime eval run <env> -m <model> -n 20 -r 1` (target baseline reward **10-80%**, ideally 10-35% -- see note below)
3. `prime train models` -- list available models/pricing
4. Write a minimal `.toml`, `prime train run configs/lab/x.toml`
5. `prime train logs <run-id> -f`; dashboard at `https://app.primeintellect.ai/dashboard/training/<run-id>`

### Full fine-tuning (beta, closed access)
Dedicated full-parameter RL on a *reserved* cluster (not shared LoRA). Set `type = "full_finetune"`. Size with `[deployment]`: `num_train_gpus`/`num_infer_gpus` (single-node) or `num_train_nodes`/`num_infer_nodes` (multi-node). Uses the native `prime-rl` schema (`[model]`, `[trainer.optim]`, `[orchestrator]`, `[[orchestrator.train.env]]`, `[inference]`, `[inference.parallel] tp=8` for tensor parallel). Same CLI: `prime train run configs/full-ft.toml`. Monitor per-component: `prime train logs <run-id> -c trainer|inference|orchestrator [--env <name>]`; list components: `prime train components <run-id>`. Pin an image: `--image-tag v0.5.1`.

### Models & pricing (illustrative -- always check live pricing)
Priced per 1M tokens (input / output / train):

| Model | Input | Output | Train |
|---|---|---|---|
| Qwen/Qwen3.5-0.8B | $0.02 | $0.06 | $0.06 |
| Qwen/Qwen3.5-35B-A3B | $0.25 | $0.75 | $1.00 |
| nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-BF16 | $0.30 | $0.90 | $1.20 |
| openai/gpt-oss-120b | $0.25 | $0.75 | $1.00 |
| poolside/Laguna-XS.2, sprints/Llama-3.2-1B-Instruct | free ($0) | | |

Always check the current list/pricing with `prime train models` (`--output json`). Qwen3.5/Nemotron support "thinking mode" via `[sampling].enable_thinking`.

### Troubleshooting
Common issues: `ModuleNotFoundError: verifiers`, `load_environment not found`, `MissingKeyError` (missing secret), reward stuck at 0.0/1.0/flat (try increasing `rollouts_per_example` to 16-32, raising the learning rate, or increasing `batch_size`), Pydantic config validation errors, CLI auth issues (`prime login`; verify `prime --version >= 0.5.15`), eval rate limiting (use `-c/--max-concurrent`), `ThinkParser` failures with Qwen3/DeepSeek-R1 (switch to `MaybeThinkParser`).

## 2. Environments Hub

A hybrid community registry + Python package index. Environments are Python wheels adhering to the `verifiers` spec, addressing the fragmentation across eval frameworks like lm_eval/lighteval/HELM -- the platform's framing is that "RL environments and agent evals are basically the same thing."

Core workflow:
```bash
prime env list                        # browse
prime env info owner/name             # details + install instructions
prime env install owner/name          # install
prime env init my-new-environment     # scaffold (README.md, pyproject.toml, load_environment() stub)
```

Create & publish:
```bash
prime env init <name>
uv run vf-eval my-environment          # test locally
prime env push [--team <name>] [--visibility=PRIVATE] [--auto-bump]
```
Important: URL/git dependencies must go in `[project].dependencies` using PEP 508 syntax, **not** `[tool.uv.sources]` -- the latter is uv-local metadata that gets silently dropped when the environment is packaged as a wheel for the Hub.

Install & use:
```bash
prime env install <owner>/<name>[@version]
prime env pull owner/name              # download source
```
```python
from verifiers import load_environment
env = load_environment("will/wordle")
```

Evaluating (`prime eval` / `prime eval run`) -- see `cli-reference.md` for the full flag list; key flags: `-m/--model`, `-n/--num-examples`, `-r/--rollouts-per-example`, `-c/--max-concurrent`, `-a/--env-args` (JSON), `--hosted` (run on Prime-managed infra), `--allow-sandbox-access`/`--allow-instances-access`/`--allow-tunnel-access` (grant a hosted eval permission to touch those subsystems).

Every `prime env push` triggers an "Environment Action": builds in a fresh container, installs the package, and runs its tests (visible under the environment's Actions tab on the Hub).

**Environment Variables vs Secrets**: Variables (`prime env var list/create/update/delete owner/my-env`) are plain-text config. Secrets are encrypted, either direct (per-environment, `prime env secret ...`) or linked-global (`prime secret ...` + `prime env secret link/unlink`). Precedence on a name collision: environment variable < linked global secret < direct environment secret. Names must be `UPPER_SNAKE_CASE`.

Collaborators: read-only sharing today via Settings -> Collaborators tab on an environment (write access "coming soon").

## 3. Sandboxes (concept)

Disposable Docker environments for AI-assisted coding/benchmarking, usable standalone (`prime sandbox ...`) or from inside Hosted Evaluations via `--allow-sandbox-access`. GPU sandboxes are **not** supported yet (CPU-only). Full CLI flags are in `cli-reference.md`; full SDK/API surface (`prime_sandboxes` Python package, pricing, limits, typed exceptions) is in `api-reference.md`.

Quick pricing/limits reminder: CPU $0.05/core/hr, Memory $0.01/GB/hr, Disk $0.001/GB/hr. Per-sandbox: 0.1-16 cores, 0.1-64GB memory, 0.1-1000GB disk, 1-1440 min timeout.

## 4. Inference (concept)

OpenAI-compatible API at `https://api.pinference.ai/api/v1` -- used both for direct app integration and as the serving backend for evals/training. Generate an API key with the **Inference** permission, then either use the `openai` SDK pointed at that `base_url`, or `prime inference models` from the CLI. Team billing requires an explicit `X-Prime-Team-ID` header on direct API calls (the CLI's `prime config set-team-id` does *not* propagate to direct API/OpenAI-client calls).

**Adapter deployments**: once Hosted Training produces a LoRA adapter, deploy it for querying:
```bash
prime deployments list
prime deployments create <adapter_id>     # NOT_DEPLOYED -> DEPLOYING -> DEPLOYED
prime deployments delete <adapter_id>     # -> UNLOADING
```
Query it with model string `"<base_model>:<adapter_id>"`. Full endpoint/payload details are in `api-reference.md`.

## 5. Guides

Four practical walkthroughs live in `guides.md`: **Your First Model Training** (zero-to-deployed-model using a coding agent), **Training Recipes** (five reusable environment archetypes), **Training Search Agents** (a full production case study with a 3-level difficulty curriculum), and **Browser Environments** (DOM vs vision/CUA-based web-agent RL via Browserbase).

## Cross-links

Environments Hub packages feed both Hosted Training (`[[env]] id=...`) and Hosted Evaluations. Sandboxes back `SandboxEnv`/tool execution inside environments and are usable directly or via hosted-eval permission flags. Inference is both a standalone product and what Hosted Training deploys trained LoRA adapters to. Guides tie all of the above into end-to-end workflows.
