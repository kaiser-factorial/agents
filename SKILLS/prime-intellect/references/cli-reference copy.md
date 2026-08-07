# CLI Reference (`prime`)

PyPI package **`prime`**, repo `PrimeIntellect-ai/prime-cli`. Unified control surface for Compute, the Environments Hub, Sandboxes, and account/team management.

## Install & setup
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh   # recommended installer
uv tool install prime                              # or: pip install prime

prime login                        # authenticate (browser/device flow)
prime config set-ssh-key-path      # configure SSH key for pod access
prime config view                  # verify configuration
```
Alternative to `prime login`: `prime config set-api-key` (manual). Generate SSH keys at `app.primeintellect.ai/dashboard/profile`.

## `prime config`

| Command | Description | Default |
|---|---|---|
| `prime config view` | Show current config (API key masked, Team ID, Base URL, SSH key path) | -- |
| `prime config set-api-key` | Set API key | -- |
| `prime config set-team-id` | Set team ID for team-based access | -- |
| `prime config remove-team-id` | Switch back to personal account | -- |
| `prime config set-base-url` | Set API endpoint | `https://api.primeintellect.ai` |
| `prime config set-ssh-key-path` | Set SSH private key path | `~/.ssh/id_rsa` |
| `prime config set-share-resources-with-team true\|false` | Auto-share new instances with team | `false` |
| `prime config reset` | Reset all settings (also removes API key) | -- |

All config commands prompt interactively if a value isn't passed as a flag.

## `prime availability`

**`prime availability list`** -- GPU configs/pricing across providers/regions.
Flags: `--gpu-type <STRING>`, `--gpu-count <INT>`, `--regions <STRING>` (repeatable), `--socket <PCIe|SXM2|SXM3|SXM4|SXM5>`, `--disks <disk-id>` (repeatable), `--group-similar`/`--no-group-similar` (default true), `--provider <STRING>`.
```bash
prime availability list --gpu-type H100_80GB --regions united_states --socket PCIe --no-group-similar
```
Output columns: ID, GPU Type, GPUs, Socket, Provider, Location, Stock, Price/Hr, Memory (GB), Security, vCPUs, RAM (GB).

**`prime availability disks`** -- disk storage options. Flags: `--regions`, `--data-center-id`, `--cloud-id`.
```bash
prime availability disks --regions united_states --data-center-id US-1
```
Output columns: ID, Provider, Location, Stock, Price/Hr/GB, Max Size (GB), Is Multinode.

## `prime pods`

**`prime pods create`** -- interactive if no flags given (GPU selection -> config -> resources -> image -> team).
Flags: `--id <STRING>` (short ID from availability), `--cloud-id`, `--gpu-type`, `--gpu-count`, `--name` (alphanumeric+dashes), `--disk-size`, `--vcpus`, `--memory`, `--image`, `--custom-template-id` (with `--image custom_template`), `--team-id`, `--env KEY=value` (repeatable), `--disks <disk-id>` (repeatable, attach existing), `--share-with-team`, `--add-members` (interactive team-member picker).
```bash
prime pods create                                   # fully interactive
prime pods create --image custom_template --custom-template-id "template_id"
prime pods create --id 346663 --disks disk-id-1 --disks disk-id-2
prime pods create --share-with-team
```
**`prime pods status <pod-id>`** -- monitor status. **`prime pods ssh <pod-id>`** -- SSH in (requires SSH key path configured; `chmod 400` the private key first). **`prime pods terminate <pod-id>`** -- terminate (prompts for confirmation). **`prime pods list`** -- list your pods (basic invocation; no documented flag table beyond this).

## `prime disks`

Requires an API key with `Disks -> Read and write`.
```bash
prime disks create --id c008ad --size 500
prime disks create --id 7d2232 --size 500 --name ml-training-data
```
Flags: `--id` (required, short ID from `prime availability disks`), `--size` (required, GB), `--name` (optional), `--team-id` (optional), `--yes` (skip confirmation).
```bash
prime disks list [--output json] [--limit 50] [--offset 0]
prime disks get <disk-id> [--output json]
prime disks update <disk-id> --name <new-name>     # only name is mutable
prime disks terminate <disk-id> [--yes]            # irreversible
```
Disk status values: `PROVISIONING, PENDING, ACTIVE, STOPPED, ERROR, DELETING, TERMINATED, UNKNOWN`. Attach a disk at pod-creation time via `prime pods create --disks <disk-id>`.

## `prime teams`

```bash
prime teams list [--limit 100] [--offset 0] [--output table|json]
prime teams members [--team-id <STRING>] [--output table|json]
```
`prime teams list` output: ID, Name, Slug, Role, Created. `prime teams members` output: User ID, Name, Email, Role, Joined. Tip: `prime config set-team-id` avoids repeating `--team-id`.

## `prime env` (Environments Hub / RL environments)

Prerequisite: `prime login`, and a **username** set on your app.primeintellect.ai profile.

```bash
prime env list [--owner primeintellect]
prime env info owner/environment-name

prime env init <your-env-name>          # scaffold README.md, pyproject.toml, load_environment() stub
uv pip install -e .                     # install locally for dev
uv run vf-eval my-environment           # test locally

prime env push                          # publish under your account (run inside environments/<name>/)
prime env push --team <team-username>
prime env push --auto-bump              # auto-increment version instead of manual pyproject.toml edit

prime env pull owner/environment-name   # download source of latest version

prime env install <owner>/<environment-name>
prime env install will/wordle@0.1.3     # specific version
prime env uninstall gsm8k
```
Direct-install alternatives shown by `prime env info`: `pip install <wheel-url>`, `uv pip install <wheel-url>`, `uv add <name>@<wheel-url>`.

Notes: default visibility is public unless `--visibility=PRIVATE`. Every `prime env push` triggers a build+install+test "Environment Action" (Hub -> Actions tab). Git/URL dependencies must use PEP 508 syntax in `dependencies = [...]`, not `[tool.uv.sources]` (silently dropped when packaged for the Hub).

### `prime env var` (plain-text config)
```bash
prime env var list owner/my-env
prime env var create owner/my-env --name MY_VAR --value hello
prime env var update <var-id> owner/my-env --value new-value
prime env var delete <var-id> owner/my-env
```
Naming: must start with an uppercase letter, then uppercase letters/digits/underscores only.

### `prime secret` (global) / `prime env secret` (per-environment)
```bash
prime secret list
prime secret create --name MY_KEY --value sk-...
prime secret update <secret-id> --value sk-new
prime secret delete <secret-id>

prime env secret list owner/my-env
prime env secret create owner/my-env --name MY_KEY --value sk-...
prime env secret link <global-secret-id> owner/my-env
prime env secret unlink <global-secret-id> owner/my-env
```
Precedence (highest wins): direct environment secret > linked global secret > environment variable.

## `prime eval` (evaluation)

Prerequisites: Python 3.10-3.13, `prime login`, environment installed via `prime env install`.

Base syntax: `prime eval ENVIRONMENT [OPTIONS]` (shorthand for `prime eval run ENVIRONMENT`).

```bash
prime eval gsm8k                       # default model openai/gpt-4.1-mini, 5 examples, 3 rollouts
prime inference models                 # list models available for eval
```

Core: `ENVIRONMENT` (positional -- full slug, short name, or TOML path), `-m/--model` (default `openai/gpt-4.1-mini`), `-n/--num-examples` (default 5), `-r/--rollouts-per-example` (default 3).

Advanced: `-c/--max-concurrent` (default 32), `--max-retries`, `-t/--max-tokens`, `-T/--temperature` (0-2), `-S/--sampling-args <JSON>`, `-a/--env-args <JSON>`.

Output/storage: `-v/--verbose`, `-s/--save-results` (default true), `-f/--save-every` (default 1), `-H/--save-to-hf-hub`, `-D/--hf-hub-dataset-name`, `--skip-upload` (local runs auto-upload by default).

Hosted-run flags (require `--hosted`): `--hosted`, `--follow`, `--poll-interval <SECONDS>`, `--timeout-minutes` (default 1440, min 120, max 1440), `--allow-sandbox-access`, `--allow-instances-access`, `--allow-tunnel-access`, `--custom-secrets <JSON>`, `--eval-name <STRING>`, `--api-base-url <URL>` + `--api-key-var <ENV_VAR_NAME>` (custom OpenAI-compatible endpoint, works local or hosted).

```bash
prime eval gsm8k -m openai/gpt-4.1-mini -n 20 -r 2
prime eval run primeintellect/gsm8k --hosted --follow
prime eval run primeintellect/gsm8k --hosted -m openai/gpt-4.1-mini \
  --api-base-url https://api.openai.com/v1 --api-key-var OPENAI_API_KEY \
  --custom-secrets '{"OPENAI_API_KEY":"..."}'
prime eval run my-team/browser-agent --hosted -m anthropic/claude-sonnet-4.5 \
  -a '{"task":"checkout"}' --custom-secrets '{"SHOP_API_KEY":"..."}' \
  --allow-sandbox-access --timeout-minutes 45
prime eval run configs/eval/my-benchmark.toml
```
TOML config format:
```toml
model = "openai/gpt-4.1-mini"
num_examples = 20

[[eval]]
env_id = "primeintellect/gsm8k"
rollouts_per_example = 2

[[eval]]
env_id = "primeintellect/alphabet-sort"
rollouts_per_example = 2
```
Per-`[[eval]]` settings override file-level defaults.

Managing hosted runs: `prime eval logs <eval-id> -f`, `prime eval stop <eval-id>`.

Managing results:
```bash
prime eval list [--env gsm8k] [--output json] [--num 20] [--page 2]
prime eval get <eval-id> [--output pretty]
prime eval samples <eval-id> [--page 2] [--num 50]
prime eval push                                   # auto-discover & push outputs/evals/
prime eval push outputs/evals/gsm8k--gpt-4/abc123
prime eval push --env gsm8k
```
`prime eval list` shows a Type column: `HOSTED` vs `LOCAL`. Self-hosted vLLM eval: `prime eval gsm8k -m Qwen/Qwen3-4B-Instruct-2507 --api-base-url http://localhost:8000/v1 --api-key-var CUSTOM_API_KEY`.

## `prime sandbox`

Prerequisite: `prime login`. Billed while running: CPU $0.05/core/hr, Memory $0.01/GB/hr, Disk $0.001/GB/hr.

**`prime sandbox create <image> [OPTIONS]`**
```bash
prime sandbox create python:3.11-slim \
  --name analytics-lab --cpu-cores 2 --memory-gb 4 --disk-size-gb 20 \
  --timeout-minutes 240 --env PROFILE=production --secret DB_PASSWORD=hunter2
```
Flags: `--name`, `--cpu-cores`, `--memory-gb`, `--disk-size-gb`, `--timeout-minutes`, `--idle-timeout-minutes` (must satisfy `1 <= idle <= timeout <= 1440`; not with `--vm`), `--env KEY=VALUE` (repeatable), `--secret KEY=VALUE` (repeatable), `--start-command` (overrides default `tail -f /dev/null`), `--network-access`/`--no-network-access` (default enabled), `--label` (repeatable), `--team-id`, `--registry-credentials-id`, `--gpu-count` (errors if >0 -- GPU sandboxes not supported), `--vm` (VM-backed; no idle timeout), `--yes`.

Image resolution order for `<image>`: (1) fully-qualified registry ref (`docker.io/...`, `ghcr.io/...`, `quay.io/...`); (2) `prime/...` refs -> Prime Images; (3) anything else with no registry host -> Docker Hub.

```bash
prime sandbox list [--status RUNNING] [--label x] [--all] [--all-users]
prime sandbox get <id> [--output json]
prime sandbox run <id> [--working-dir /workspace] [--user agent] "python --version"
prime sandbox logs <id> > logs.txt
prime sandbox upload <id> local/path /workspace/path      # 200MB/file limit
prime sandbox download <id> /workspace/path local/path
prime sandbox expose <id> <port> --name X [--protocol TCP]     # ports 22-9000, excl. 8080/2222/8081
prime sandbox list-ports <id>
prime sandbox unexpose <id> <exposure-id> --yes
prime sandbox ssh <id> [--shell zsh] [-- -L 3000:localhost:3000]
prime sandbox delete <id> [<id2> ...] | --label X [--label Y] | --all [--all-users] --yes
prime sandbox reset-cache     # refresh gateway token after API key rotation
```
Labels: `prime sandbox list --label x --label y` matches ALL given labels (AND).

## `prime images` (custom Docker images, shared by pods & sandboxes)

Builds happen in the cloud -- no local Docker needed. Refs always start with `prime/`.
```bash
prime images push myapp:v1.0.0 [--public] [--dockerfile custom.Dockerfile] [--context ./app]
prime images push --source-image ubuntu:22.04            # copy a public image, no build
prime images list                                          # Ready | Building | Pending | Failed
prime images publish myapp:v1.0.0
prime images unpublish myapp:v1.0.0
prime images delete myapp:v1.0.0 [--yes]
```
Reference form: `prime/<username-or-team-slug>/name:tag` (falls back to `prime/<userId>/...` or `prime/team-<teamId>/...`).
```bash
prime sandbox create prime/<your-username>/myapp:v1.0.0 --cpu-cores 2 --memory-gb 4
```
Related: `prime registry list` (saved private-registry credentials), `prime registry check-image` (verify accessibility).

## `prime tunnel`

```bash
prime tunnel start --port 8000 [--auth alice]     # --auth auto-generates a Basic Auth password, shown once
prime tunnel list
prime tunnel stop t-0-abc123def456
```
Prints a URL like `https://t-0-abc123def456.tunnel.pinfra.io`. Rate limits (per-user, 60s window): POST 600/60s, GET (list) 300/60s, GET (single) 300/60s, DELETE 100/60s. Hosted evals: launch with `--allow-tunnel-access` on `prime eval run ... --hosted`, then create the tunnel from inside the hosted sandbox.

## `prime train` (Hosted Training)

```bash
prime train models [--output json]
prime train run configs/rl/my-config.toml
prime train logs <run-id> -f
prime train logs <run-id> -c trainer|inference|orchestrator [--env <name>]     # full fine-tuning, per-component
prime train components <run-id>
prime train run configs/full-ft.toml --image-tag v0.5.1
```
See `lab.md` for the full `.toml` config schema.

## `prime deployments` (LoRA adapter serving)
```bash
prime deployments list
prime deployments create <adapter_id>
prime deployments delete <adapter_id>
```

## `prime gepa`, `prime lab`
```bash
prime lab setup                                    # scaffold a Lab workspace
prime gepa run my-env -m gpt-5-nano                # GEPA prompt optimization
```

## Environment variables the CLI reads

- `PRIME_API_KEY` -- SDK auth; if `UnauthorizedError` fires, check this var or re-run `prime login`.
- `--api-key-var <NAME>` (on `prime eval`) -- names an env var holding a third-party provider key (e.g. `OPENAI_API_KEY`) when using `--api-base-url`.
- Config itself is managed entirely through `prime config` subcommands -- no documented raw config file path.

## Output format conventions

Most list/get commands support `--output table` (default) or `--output json` (`prime eval get` also supports `pretty`). Pagination flags vary by command group: `--limit`/`--offset` (teams, disks) vs `--num`/`--page` (`prime eval list`/`samples`).

## Known gaps in the official docs

`prime pods list` has no published flag table (only a one-line mention). `/cli-reference/environments` is a stub pointing to the tutorial docs -- all `prime env`/`prime eval`/`prime secret` detail above is sourced from those tutorial pages, not a dedicated CLI reference page. Full flag lists for `prime env init/list/info/uninstall` beyond the example invocations above are not published.
