# Open-source libraries: verifiers and prime-rl

These two libraries are "open source tooling for environments, evaluations, and large-scale RL training." They power Lab under the hood and can also be self-hosted/run independently of the Prime Intellect platform. Read this file when the user wants to self-host training, extend an environment beyond what Lab's abstractions expose, or debug something at the framework level rather than the Lab-product level (`lab.md`).

## verifiers

GitHub: `PrimeIntellect-ai/verifiers`. "A framework for defining tasks, running agents and harnesses, scoring them on set tasks, and using those for evaluations and reinforcement learning." Current version is **v1** (`verifiers.v1`); a legacy **v0** API (`import verifiers as vf`) still exists but is being removed.

Install: `curl -LsSf https://astral.sh/uv/install.sh | sh && git clone .../verifiers && cd verifiers && uv sync`; then `uv run eval <taskset-id>` or `uv run init <name>`.

### Core concepts (v1)
- **Environment Hub** -- same installable-taskset registry as Lab's Environments Hub.
- **Taskset** -- loader for work-to-evaluate; combines `TaskData` (a serializable row: prompt, files, references, resource requirements) with task-class behavior (hooks, tools, metrics, rewards). Typed as `Taskset[TaskT, ConfigT]`.
- **Harness** -- the program the model runs in: Claude Code, Codex, mini-swe-agent, the built-in `default` (tool-enabled), or `null` (no tools).
- **Toolset** -- tools defined by a taskset, installed as MCP servers into MCP-supporting harnesses.
- **Trace** -- records the message graph, rewards, metrics, and errors; adds tokens/logprobs when training via `prime-rl`, built incrementally via the `renderers` package.

### Architecture
A server-backed orchestrator spawns worker processes per rollout distribution; each worker loads a taskset + harness and owns an interception pool. A **rollout** = one task + harness + tools, with independent trace/runtime state. Three runtimes: `subprocess` (local debug), `docker` (local containers), and sandbox runtimes `prime`/`modal` (production/training-scale, remote). The harness talks to an **interception server**, not the provider API directly -- this lets verifiers build live traces, inject sampling params into harnesses that don't natively expose them, and intercept/rewrite tool responses or web-search results to block reward hacks.

### Tasksets
`uv run init addition-v1` scaffolds `taskset.py` + `__init__.py` (flags: `-p/--path`, `-T/--add-tool`, `-U/--add-user`, `-H/--add-harness`). Components: **Taskset** (loads Tasks via `load()`), **Task** (scoring/stop conditions/setup, decorated with `@vf.reward`), **TaskData** (immutable dataset row). `load()` can be a generator for lazy/infinite tasksets (`INFINITE = True`; requires `num_tasks`/`-n`; disables `shuffle`). Custom tools use `vf.Toolset` (`@vf.tool` decorator, `TOOL_PREFIX`). LLM judges use a `vf.Judge[T]` subclass with a `prompt` template and a `parse()` method, wired into a task's `@vf.reward` function.

### Evaluation
```bash
uv run eval primeintellect/terminal-bench-2
uv run eval @ config.toml [--dry-run]
```
TOML sections: `model`, `[sampling]`, `[env.taskset]` (`id`), `[env.agent.harness]` (`id`, `version`, `runtime.type`). CLI dotted overrides (`--sampling.temperature 0.5`). Common knobs: `num_tasks`, `num_rollouts`, `max_concurrent`, `verbose`, `shuffle`. `--resume <output-dir>` re-runs only missing/errored rollouts. Disable specific tools with `disabled_tools = [...]`. Skills support via `skills = ["path/to/skill"]` for Claude Code/Codex-style harnesses. Docker runtime network policy uses `allow`/`block` URL lists, deny-by-default, with framework/MCP routes always reachable.

### Harnesses
Built-ins: Claude Code, Codex, tool-enabled `default`, tool-less `null`. A custom harness subclasses `Harness[MyHarnessConfig]` with flags `APPENDS_SYSTEM_PROMPT`, `SUPPORTS_MCP`, `SUPPORTS_USER_SIM`, implementing `setup(runtime)` and `launch(ctx, trace, runtime, endpoint, secret, mcp_urls)`.

### Env
An `Env` defines control flow between agents (default: `SingleAgentEnv`, one agent solves one task). Advanced patterns: grader-solver or proposer-solver multi-agent chains. Core method `Env.run` builds an `Episode` holding all agents' `Trace`s from one invocation. Built-ins: `single-agent` (default), `best-of-n` (rejection sampling/pass@k), `agentic-judge` (solver + code-executing judge).

### Agent
`Agent` = harness + model + runtime, built from `AgentConfig`: `vf.make_agent(AgentConfig(model=...))`, `.run(Task)` -> `Trace`. Supports held-open multi-turn sessions via `agent.interaction(task)` / `interaction.turn(...)` -> `Segment`. Resources (interception server, model client, runtime "box") can be borrowed/shared across agents for scale, avoiding per-run overhead in large evals/training.

### Harbor integration
`HarborTaskset`/`HarborTask` wrap the Harbor task-benchmark framework (e.g. `terminal-bench/terminal-bench-2`). Config: `ignore_dockerfile`, `ignore_timeouts` (default true -- Harbor's own timeouts assume Harbor's runtime speed), `timeout_multiplier`, `resource_multiplier`. Network policy modes `public`/`no-network`/`allowlist` map onto Docker allow/block lists. Known gaps vs Harbor: no verifier-phase network policy switching, no shared/separate verifiers, no multi-step tasks yet.

### GEPA
Built-in support for GEPA (system-prompt optimization via a teacher-LLM reflection loop, no gradient training): `uv run gepa <taskset-id>` or `uv run gepa @ config.toml`. Config knobs: `model`/`-m`, `reflection_model`/`reflection_client`, `num_train`/`num_val` (100/50 default), `max_total_rollouts` (500 default), `max_concurrent`/`-c` (128 default). Limitation: requires the taskset to expose `Task.system_prompt` (not all do, e.g. `gsm8k-v1`).

## prime-rl

GitHub: `PrimeIntellect-ai/prime-rl`. "A framework for large-scale, asynchronous reinforcement learning of large language models," designed to scale from 1-GPU debugging up to 1T+-param MoE on 1000+ GPU clusters. This is the backend Hosted Training runs on, and it can also be self-hosted directly.

Install: `curl -sSL https://raw.githubusercontent.com/PrimeIntellect-ai/prime-rl/main/scripts/install.sh | bash`. Quick run (2 GPUs): `uv run rl @ examples/basic/reverse-text/rl.toml`.

### Architecture
Three cooperating processes:
- **Inference** -- vLLM-backed server(s), token-in via the `renderers` package; also exposes an OpenAI-compatible chat/completions endpoint.
- **Orchestrator** -- CPU process owning the data plane across many `verifiers` train/eval environments (isolated subprocess per env, variable-size worker pool). Drives multi-turn rollouts, computes advantages, packs training batches, relays weights trainer<->inference.
- **Trainer** -- FSDP2 process group. Custom modeling code unlocks expert parallelism (EP, DeepEP kernels) and context parallelism (CP), plus selective activation checkpointing, FP8 (Hopper+), LoRA, and multi-tenant training.
- Default transport: trainer<->orchestrator via local filesystem; weight broadcast via NCCL (falls back to filesystem for LoRA / no inference server); ZMQ available for multi-host without shared storage.

### Configuration
Built on `pydantic-config`. Precedence: Pydantic defaults < TOML (`@` files, left-to-right, deep-merged) < CLI flags (dotted kebab-case, e.g. `--trainer.optim.lr 1e-5`). `--dry-run` writes resolved per-process configs without launching. CLI booleans use `--flag`/`--no-flag`; TOML `"None"` string represents null; discriminated unions selected via a `type` field; environments are `[[orchestrator.train.env]]` arrays of tables with `id`, `name`, `args`, `ratio`.

### Training
Entrypoints: `uv run rl` (trainer+orchestrator+inference, local or SLURM), `uv run sft`, `uv run inference` (always prefer over raw `vllm serve` -- adds `/update_weights`, `/load_lora_adapter`, `/init_broadcaster`), `uv run trainer`, `uv run orchestrator` (standalone). Key knobs: `orchestrator.batch_size`, `orchestrator.group_size`, `orchestrator.max_off_policy_steps` (default 8), `orchestrator.training_mode` = `rl`|`opd`|`sft`. On-policy distillation (OPD): trainer minimizes KL to a teacher's logprobs (teacher must be vLLM, exposing `prompt_logprobs`); hard-distill SFT mode has the teacher generate rollouts and the student train on them. Checkpointing is off by default (`--ckpt`, `--ckpt.interval`, `--ckpt.keep-last`, `--ckpt.resume-step`). W&B via `--wandb`. Rules of thumb: batch size >=64 (128-512 typical, 1024+ for production), group size >=8 (16-32 common -- needed so within-group advantage doesn't collapse to zero).

### Inference (self-hosted)
Three deployment shapes: **single-node** (default), **multi-node** (multi-replica or wide-EP for 200B+ models), **disaggregated** (P/D -- separate prefill/decode node groups, best for latency-sensitive long-agentic workloads; P:D ratio 3:1 for agentic/SWE workloads, 1:2 for math/chat). Router options: `vllm-router` (default, policy `consistent_hash`|`round_robin`) or `llm-d`. KV cache offload (`native` or `mooncake`/RDMA-based) to CPU/disk tiers.

### Algorithms
Async/off-policy by default (inference is always one step behind the trainer). Default loss = DPPO policy-gradient + KL regularizer, with knobs `dppo_mask_low/high` (0.2/0.2), `adv_tau` (1.0), `kl_tau` (1e-3); custom loss/advantage functions are pluggable via Python + `import_path` in TOML. Filters: `gibberish`, `repetition`, `zero_advantage` (composable). Difficulty pools (`easy_threshold`/`hard_threshold`) retire solved/unsolvable problems; Online Difficulty Filtering drops collapsed-advantage groups pre-buffer.

### Scaling
Single-node GPU placement via `--deployment.num-infer-gpus`/`num-train-gpus`; multi-node via SLURM (`[slurm]` + `[deployment] type="multi_node"`). Parallelism knobs: FSDP2 (`dp_replicate`, `reshard_after_forward`, `fsdp_cpu_offload`, `optim_cpu_offload`), Expert Parallelism (`trainer.model.ep`, `ep_comm_backend` = `torch`|`deepep`), Context Parallelism (`cp`, `cp_style` = `ulysses`|`ring`). `--bench` flag on every entrypoint for throughput/MFU benchmarking.

### Advanced
Custom optimized modeling for GLM-5/5.2, Qwen3/3.5 MoE, Laguna, MiniMax M2, Nemotron H, and GPT-OSS. Multimodal (VLM) training for Qwen3-VL families (`[model.vlm]`, bfloat16 mandatory, vision encoder frozen by default). LoRA training via `[model.lora]` (`rank`, `alpha`, `dropout`, `target_modules`) -- note NCCL weight broadcast isn't supported with LoRA (falls back to filesystem transport). Multi-tenant training (`trainer.max_concurrent_runs > 1`) is literally the topology behind Hosted Training on the platform.

### Development
Test tiers: `tests/unit` (fast), `tests/integration` (full-stack tiny-model runs), `tests/nightly` (all `examples/` configs). Adding a new model requires implementing modeling code under `src/prime_rl/trainer/models/<arch>/`, a mini preset for smoke testing (~0.5B scale), and (for merging) a KL-mismatch table (<0.015 over 20 steps) proving trainer/inference parity.

## Cross-link

`verifiers` environments are the unit of work that both `prime-rl`'s orchestrator and Lab's Hosted Training/Evaluations consume. `prime-rl` is the actual compute-executing framework behind Lab's Trainer/Inference/Orchestrator description in `lab.md`.
