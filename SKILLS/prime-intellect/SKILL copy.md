---
name: prime-intellect
description: Deep reference for the Prime Intellect platform (primeintellect.ai) -- a GPU compute marketplace plus "Lab," a managed RL post-training product built on the open-source verifiers and prime-rl libraries. Covers Hosted Training, the Environments Hub, Sandboxes, Prime Inference, On-Demand/Multi-Node/Reserved GPU compute, the REST API, and the `prime` CLI. Use this skill whenever the user mentions Prime Intellect, the `prime` CLI, Lab, Hosted Training, RL environments, the Environments Hub, verifiers or prime-rl, GPU pods/clusters/disks on Prime, Prime Sandboxes, Prime Inference (api.pinference.ai / pinference), or wants to train, evaluate, deploy, provision, or debug anything on this platform -- even if they just say "let's try Prime Intellect," paste a `prime ...` command, or ask about RL environments/agentic RL without naming the platform explicitly.
---

# Prime Intellect Platform

Prime Intellect (primeintellect.ai) is two things stacked on top of each other: a **multi-provider GPU compute marketplace** (pods, multi-node clusters, reserved clusters, persistent disks), and **Lab**, a managed research platform for reinforcement-learning post-training that runs on top of that compute. Everything is driven through one CLI (`prime`), one REST API (`api.primeintellect.ai` for compute, `api.pinference.ai` for inference), and two open-source libraries (`verifiers` and `prime-rl`) that Lab wraps into a no-infra-management product.

If you're helping the user with something concrete, jump straight to the relevant reference file below rather than reading everything. If you're just orienting yourself (or the user), the rest of this file is a map.

## How the pieces fit together

1. **Compute** provisions raw GPUs/CPUs/disks -- On-Demand pods, Multi-Node clusters, Reserved clusters, persistent Storage -- via the Availability + Pods + Disks APIs.
2. **Libraries** (`verifiers` for defining tasks/environments/evals, `prime-rl` for the actual async RL trainer/orchestrator/inference stack) are the open-source engines. They can be self-hosted, or run invisibly under Lab.
3. **Lab** is the managed product: Hosted Training and Hosted Evaluations run `verifiers` + `prime-rl` on Prime-managed compute so the user never touches GPU allocation or SLURM directly. Its three parts are the **Environments Hub** (a package registry of RL/eval tasks), **Hosted Training** (LoRA RL fine-tuning), and **Hosted Evaluations**. **Sandboxes** (disposable containers) and **Prime Inference** (OpenAI-compatible serving) are both standalone products and building blocks that environments/training rely on.
4. **Resources** -- the API Reference and CLI Reference -- is the reference documentation everything above is expressed through. One `prime` binary drives all of it.

The core Lab workflow, in order, is always: **write an environment -> baseline-evaluate it -> configure a training run -> launch -> monitor -> deploy the trained LoRA adapter for inference.** Almost every guide and recipe is a variation on this loop.

## Getting started (bootstrapping a workspace)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh   # install uv
uv tool install prime                              # install the Prime CLI
prime login                                        # authenticate
prime lab setup                                    # scaffold a Lab workspace (asks which coding agent you use)
```

`prime lab setup` creates a git-friendly workspace with `AGENTS.md`, starter environments, and starter configs under `configs/rl/`. It prints a cheat-sheet of the core loop:
```
prime env init my-env
prime eval run my-env -m gpt-5-nano -n 5
prime eval tui
prime train run configs/rl/wiki-search.toml
prime gepa run my-env -m gpt-5-nano
```
Treat one Lab workspace per research project, versioned in git.

## Core vocabulary

- **Environment** -- a self-contained Python package (dataset/task + harness/tools + rubric/reward) that defines something an agent can be evaluated or trained on. Built with `verifiers`.
- **Environments Hub** -- the community registry + Python package index for environments (`prime env list/install/push`).
- **Taskset / Harness / Toolset / Trace** -- `verifiers` v1 primitives: taskset loads the work items, harness is the program the model runs in (Claude Code, Codex, a built-in tool-calling loop, etc.), toolset is the tools a taskset exposes, trace is the recorded rollout.
- **Rollout** -- one full run of an agent through a task, used for both eval scoring and RL training signal.
- **Rubric** -- the reward function(s) scoring a rollout (exact-match, code-execution pass/fail, or an LLM judge).
- **LoRA adapter** -- the output of a Hosted Training run; deploy it via `prime deployments create` to query it through Prime Inference.
- **Pod** -- a single (or multi-node) GPU instance provisioned via Compute.
- **Sandbox** -- a disposable Docker container (CPU-only today) for running agent-generated code safely and cheaply.
- **Orchestrator / Trainer / Inference** -- the three cooperating processes behind any RL run (self-hosted `prime-rl` or Prime-managed Hosted Training): Orchestrator drives rollouts and batching, Trainer updates weights, Inference serves the model with live weight updates.

## Where to look

| Need | Reference file |
|---|---|
| What Lab/Hosted Training/Environments Hub/Sandboxes/Inference are, training config schema, models & pricing, troubleshooting | `references/lab.md` |
| How the underlying `verifiers` and `prime-rl` open-source libraries work (if self-hosting, extending, or debugging below the Lab abstraction) | `references/libraries.md` |
| GPU pods, multi-node clusters, Slurm, persistent storage, reserved clusters, pricing/FAQ | `references/compute.md` |
| Full worked examples: first training run, 5 training recipes (math/code/games/tools/multi-env), a full search-agent case study, browser agent (DOM vs CUA) training | `references/guides.md` |
| REST API endpoints/payloads for Inference, Compute (pods/disks/availability/teams/images), and Sandboxes | `references/api-reference.md` |
| Every `prime` CLI command and flag (config, availability, pods, disks, teams, env/eval/secrets, sandbox/images/tunnel) | `references/cli-reference.md` |

## Command cheat-sheet

```bash
# Setup
prime login
prime config view

# Environments (RL tasks)
prime env init my-env
prime env install owner/name[@version]
prime env push [--team X] [--visibility=PRIVATE]

# Evaluate
prime eval run my-env -m openai/gpt-4.1-mini -n 20 -r 3
prime eval run my-env --hosted --follow

# Train (Hosted Training)
prime train models
prime train run configs/rl/my-config.toml
prime train logs <run-id> -f

# Deploy a trained LoRA adapter, then query it via Prime Inference
prime deployments create <adapter_id>

# GPU compute
prime availability list --gpu-type H100_80GB --regions united_states
prime pods create --id <short-id-from-availability>
prime pods ssh <pod-id>

# Sandboxes
prime sandbox create python:3.11-slim --timeout-minutes 120
prime sandbox run <id> "python script.py"
```

## Things worth remembering when advising the user

- Hosted Training today does **agentic RL with LoRA** on shared multi-tenant hardware (billed per token); full-parameter fine-tuning on a dedicated cluster exists as a closed beta (`type = "full_finetune"`). Don't assume full fine-tuning is generally available without checking `references/lab.md`.
- A good starting *baseline reward* before launching a real training run is **10-35%** -- if a quick eval scores near 0% or near 100%, the environment's difficulty needs adjusting before spending training budget.
- Secrets (API keys, credentials) should go through Prime's secret management (`prime secret` / `prime env secret`) or `env_file` in training configs, never hardcoded into environment code or TOML files.
- Compute has two separate API hosts: `api.primeintellect.ai` (compute/pods/disks/teams) and `api.pinference.ai` (inference/chat completions). Don't mix them up when writing integration code.
- GPU sandboxes are not yet supported (CPU-only); don't tell a user to request a GPU sandbox.
- When a user pastes a `prime` command or TOML config, check it against `references/cli-reference.md` / `references/lab.md` rather than guessing at flag names -- the CLI has many subcommands with similarly-named flags across `pods`, `disks`, and `sandbox`.
