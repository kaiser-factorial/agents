# Worked guides

Four end-to-end walkthroughs from docs.primeintellect.ai/guides. These are the best material for understanding how Compute, Libraries, and Lab fit together in practice -- lean on them when a user wants a concrete worked example rather than an abstract explanation.

## 1. Your First Model Training

**Goal**: take someone with zero RL/coding experience from a blank machine to a deployed, RL-trained model, by prompting a coding agent (Claude Code, Codex, Cursor, etc.) to do the implementation. No local GPU needed -- training is Hosted.

Steps:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uv tool install prime
prime lab setup       # interactive: pick coding agent, uv init, uv add verifiers, downloads AGENTS.md + starter configs
```
`prime lab setup` prints a cheat-sheet: `idea -> environment -> eval -> training`, with quick commands `prime env init my-env`, `prime eval run my-env -m gpt-5-nano -n 5`, `prime eval tui`, `prime train run configs/rl/wiki-search.toml`, `prime gepa run my-env -m gpt-5-nano`.

Then **prompt your coding agent** to build an environment (the guide's example is a calendar-scheduling agent). Effective prompt template elements for this kind of request:
- Use the `StatefulToolEnv` pattern with in-memory data structures.
- Programmatically generate task problems; deterministically validate a solution exists and compute the best-possible score.
- Provide fine-grained generation controls plus higher-level easy/medium/hard presets.
- Design scoring to avoid reward hacking; the agent's best strategy should be genuine constraint satisfaction, not a backdoor.
- Give the agent tools to check calendars/constraints, check a proposed score, and submit a solution.
- Include `max_turns` and show remaining turns in tool results.
- Build a standalone Rich-based terminal visualizer for inspecting a generated task.
- Maintain a `PLAN.md`, revise after milestones, run small evals throughout.

Baseline eval + training (verbatim example prompt to the agent): *"test with GPT-4.1 models, make sure we're seeing proper rollouts that succeed with non-zero scores... Once you feel good about the env, make a RL config and start a training run with bs 128, 8 rollouts per group, for the 30b instruct qwen model."*

```bash
prime train models   # list available models
```

Example training config (`configs/rl/calendar-scheduling.toml`):
```toml
model = "Qwen/Qwen3-30B-A3B-Instruct-2507"
max_steps = 100
batch_size = 128
rollouts_per_example = 8
env_file = ["../../secrets.env"]

[sampling]
max_tokens = 768

[[env]]
id = "prime/calendar-scheduling"
args = { difficulty = "medium", num_train = 512, num_eval = 128, max_turns = 18 }

[wandb]
project = "calendar-scheduling"
name = "qwen3-30b-i-calendar-scheduling-bs128-r8"
entity = "primeintellect"
```
```bash
prime train run configs/rl/calendar-scheduling.toml
```
Monitor on the dashboard (training curves, rollouts, configs, logs, checkpoints; runs are shareable via URL). **Deploy**: go to the Deployments dashboard, deploy the trained LoRA adapter with one click, get a Model Identifier to share/query.

## 2. Training Recipes

Five reusable patterns. If starting a brand-new environment, pick the archetype closest to the task.

### Math Reasoning -- `SingleTurnEnv` + `MathRubric`
Binary, cheap symbolic verification of `\boxed{}` answers -- no LLM judge needed.
```python
import verifiers as vf
from datasets import load_dataset

def load_environment(split: str = "train", num_examples: int = -1) -> vf.Environment:
    ds = load_dataset("openai/gsm8k", split=split)
    dataset = vf.Dataset.from_hf(ds, question_col="question", answer_col="answer")
    if num_examples > 0:
        dataset = dataset.select(range(num_examples))
    rubric = vf.MathRubric()
    return vf.SingleTurnEnv(
        dataset=dataset, rubric=rubric,
        system_prompt="Solve the problem step by step. Put your final answer in \\boxed{}.",
    )
```
Config: `model = "Qwen/Qwen3-4B-Instruct-2507"`, `max_steps=200`, `batch_size=256`, `rollouts_per_example=8`, `[sampling] max_tokens=1024`. Start with GSM8K (baseline 40-70%); for harder tasks (AIME etc.) use a bigger model like `Qwen/Qwen3-235B-A22B-Thinking-2507` and raise `max_tokens`.

### Code Generation with Sandboxes -- `PythonEnv` or `SandboxEnv`
Execution-based pass/fail is a concrete signal; multi-turn lets the model debug.
```python
import verifiers as vf
from datasets import Dataset

def load_environment() -> vf.Environment:
    dataset = Dataset.from_list([
        {"question": "Write a function `fibonacci(n)` that returns the nth Fibonacci number.",
         "info": '{"test_code": "assert fibonacci(0) == 0\\nassert fibonacci(1) == 1\\nassert fibonacci(10) == 55"}'},
    ])

    async def tests_pass(completion, info, state) -> float:
        try:
            exec_result = state.get("exec_result", "")
            return 1.0 if "PASSED" in exec_result else 0.0
        except Exception:
            return 0.0

    rubric = vf.Rubric(funcs=[tests_pass])
    return vf.PythonEnv(dataset=dataset, rubric=rubric, max_turns=5)
```
Config: `batch_size=256`, `rollouts_per_example=16`, `max_tokens=2048`. `PythonEnv` = persistent REPL for Python-only tasks; `SandboxEnv` for multi-language/shell access. `max_turns` 3-5 for iteration; consider partial credit over all-or-nothing.

### Multi-Turn Games and Puzzles -- custom `MultiTurnEnv` subclass
```python
import verifiers as vf
from datasets import Dataset
import random

class WordGameEnv(vf.MultiTurnEnv):
    async def setup_state(self, state, **kwargs):
        state["target"] = state["info"]["target_word"]
        state["guesses"] = []
        return await super().setup_state(state, **kwargs)

    async def env_response(self, messages, state):
        guess = messages[-1]["content"].strip().lower()
        target = state["target"]
        state["guesses"].append(guess)
        if guess == target:
            state["won"] = True
            return [{"role": "user", "content": "Correct! You found the word."}]
        hints = []
        for i, (g, t) in enumerate(zip(guess, target)):
            if g == t:
                hints.append(f"Position {i+1}: correct")
            elif g in target:
                hints.append(f"Position {i+1}: wrong position, letter is in the word")
            else:
                hints.append(f"Position {i+1}: letter not in word")
        return [{"role": "user", "content": "\n".join(hints) + "\nGuess again."}]

    @vf.stop
    async def game_won(self, state):
        return state.get("won", False)

def load_environment() -> vf.Environment:
    words = ["apple", "brain", "cloud", "dance", "eagle"]
    dataset = Dataset.from_list([
        {"question": "Guess the 5-letter word. I'll give you hints after each guess.",
         "info": f'{{"target_word": "{w}"}}'} for w in words
    ])
    async def win_reward(state) -> float:
        if state.get("won"):
            return max(0.2, 1.0 - 0.15 * len(state["guesses"]))
        return 0.0
    rubric = vf.Rubric(funcs=[win_reward])
    return WordGameEnv(dataset=dataset, rubric=rubric, max_turns=8)
```
Config: `max_steps=100`, `batch_size=128`, `rollouts_per_example=8`, `max_tokens=256`. Games validate setups quickly (fast reward improvement); shape gradient-rich (partial credit) rewards. Built-in starter env: `prime env install primeintellect/alphabet-sort`.

### Tool Use and Agentic Tasks -- `ToolEnv` or `MCPEnv`
```python
import verifiers as vf
from datasets import Dataset

async def web_search(query: str) -> str:
    """Search the web for information. Args: query. Returns: search results as text."""
    return await do_search(query)

async def calculate(expression: str) -> str:
    """Evaluate a math expression, e.g. '2 + 2 * 3'."""
    try:
        return str(eval(expression))
    except Exception as e:
        return f"Error: {e}"

def load_environment() -> vf.Environment:
    dataset = Dataset.from_list([
        {"question": "What is the population of France divided by the population of Switzerland?",
         "answer": "approximately 8.3"},
    ])
    async def answer_quality(completion, answer, judge) -> float:
        verdict = await judge(completion, answer)
        return 1.0 if "correct" in verdict.lower() else 0.0
    rubric = vf.JudgeRubric(judge_model="gpt-4.1-mini")
    rubric.add_reward_func(answer_quality)
    return vf.ToolEnv(dataset=dataset, tools=[web_search, calculate], rubric=rubric, max_turns=10)
```
Config: `batch_size=256`, `rollouts_per_example=16`, `max_tokens=1024`, plus `env_file = ["secrets.env"]` for API keys. Use `JudgeRubric` for open-ended tasks; monitor tool-call-count metrics (low counts mean the prompt needs to be clearer about available tools). Use `MCPEnv` when tools are already MCP servers.

### Multi-Environment Training
Train one model across multiple tasks for generalization (avoids overfitting to one reward surface):
```toml
model = "Qwen/Qwen3-235B-A22B-Instruct-2507"
max_steps = 500
batch_size = 512
rollouts_per_example = 16

[sampling]
max_tokens = 2048

[[env]]
id = "primeintellect/gsm8k"
args = { split = "train" }

[[env]]
id = "your-username/code-gen"

[[env]]
id = "primeintellect/alphabet-sort"
args = { min_turns = 3, max_turns = 5 }

[wandb]
project = "multi-env-training"
name = "235b-multi-task"

[eval]
interval = 100
```
Baseline-eval each environment individually first; use W&B to compare per-env reward curves.

### Recipe workflow summary
1. Build environment (dataset + harness + rubric).
2. Baseline: `prime eval run`.
3. Configure and launch: `.toml` + `prime train run`.
4. Monitor and iterate on reward curves.
5. Deploy: download the LoRA adapter or deploy it for inference.

## 3. Training Search Agents

**Goal**: build a 3-level curriculum of RL environments to train a model to search and reason over documents, using patents as the concrete example (architecture generalizes to legal filings, SEC filings, medical literature, enterprise knowledge bases).

Stack: `verifiers`, ChromaDB, BigQuery, Lab, Qwen3-4B, Llama-3.2-3B.

| Level | Name | Reward type | Agent behavior |
|---|---|---|---|
| 1 | Metadata Retrieval | Exact match | Single tool call, parse structured response |
| 2 | Multi-step Computation | Binary on deterministic answers | 2+ tool calls, arithmetic, cross-patent comparison |
| 3 | Open-ended Analysis | LLM judge, normalized | Full-text reading, synthesis, cross-patent reasoning |

Prerequisites: Google Cloud/BigQuery access (free tier: 1 TB/month queries is enough; ~1,500 patents with full text ~= 3GB); Prime account with Lab access; OpenAI API key (ground-truth generation + judge); Python 3.10+ with `verifiers`, `chromadb`, `openai`, `prime-cli`.

### Step 1 -- Get patent data
BigQuery source `patents-public-data.patents.publications`:
```sql
SELECT publication_number, title, abstract, claims, description, filing_date, grant_date,
       ARRAY_LENGTH(claims_localized) AS claim_count
FROM `patents-public-data.patents.publications`
WHERE assignee_harmonized.name IN ('QUALCOMM INCORPORATED','ERICSSON','NOKIA','SAMSUNG','HUAWEI','SONY')
  AND country_code = 'US' AND grant_date IS NOT NULL
LIMIT 1500
```
~1,500 patents is enough signal without excessive embedding cost. Format each as markdown (Abstract/Claims/Description sections) plus a metadata dict (patent_id, title, filing_date, grant_date, claim_count).

### Step 2 -- Design the curriculum (rationale)
Levels form a curriculum -- an agent that can't reliably call a metadata tool shouldn't attempt cross-patent comparison.
- **Level 1**: single-tool metadata retrieval; 6,000 deterministic Q&A pairs; binary exact-match reward; tools `search_patents`, `get_metadata`. Diagnostic role -- if reward doesn't climb toward 1.0 within 15 steps, it's a bug, not a model problem.
- **Level 2**: multi-step computation/comparison; 500 Q&A pairs; binary reward. New tool `get_abstract`. Important design point: the environment does *not* do the math -- the agent gets raw dates/counts and must compute the answer itself.
- **Level 3**: open-ended technical analysis; 500 LLM-generated Q&A pairs with ground truth; LLM-judge, normalized reward. New tools `view_sections`, `read_section`.

### Step 3 -- Generate verifiable Q&A
Levels 1/2 computed directly from structured data (e.g. days-between-filing-and-grant). For questions with multiple valid answers, precompute the full valid-answer set for reward-time checking.

Level 3 ground truth is LLM-generated with three components -- `answer`, `key_points`, `source_quotes` -- via a prompt template fed the patent text and question, at `temperature=0`, returning strict JSON. Validate before training: every referenced patent ID exists, every ground truth has >=1 key point, source quotes appear verbatim (substring match) in the patent text. Manually review a stratified sample too.

### Step 4 -- Reward design
Levels 1/2 are simple exact/set-membership matches after normalization (lowercase, strip punctuation).

Level 3 took **3 iterations**:
- Iteration 1 (failed): multi-dimensional weighted scoring (accuracy/completeness/reasoning/conciseness) -- fragile regex parsing plus a second weight-tuning problem.
- Iteration 2 (failed): per-question custom LLM-generated rubrics -- introduced contradictions (asked for content that would weaken an otherwise-correct answer).
- Iteration 3 (worked): a **universal rubric** + content-specific ground truth (the key_points/source_quotes supply the specificity):

| Criterion | Points | Catches |
|---|---|---|
| Factually accurate relative to patent | 3 | Wrong technical details |
| Free of hallucinated information | 3 | Made-up claims/features/standards |
| Covers key points from ground truth | 2 | Missing important content |
| Directly answers the question asked | 1 | Off-topic/evasive responses |
| References specific patent content | 1 | Unsupported assertions |

Judge returns structured JSON (`key_points` with `covered` bool, `hallucination`, `factual_error`, `final_score`). Final reward: `score = final_score/10`, then `*= 0.2` if hallucination, `*= 0.5` if factual_error. Design note: fully zeroing hallucinated responses creates too sharp a gradient/instability; the 0.2 multiplier still strongly penalizes while giving a small gradient signal -- chosen deliberately given the real commercial/legal stakes of patent hallucinations.

### Step 5 -- Build the tool environment
Implemented as a `ToolEnv` subclass wrapping a ChromaDB collection for semantic search plus dict lookups for structured fields. Tools are kept stateless/idempotent (calling `get_metadata()` repeatedly has no side effects). Tool surface expands by level: L1 gets `search_patents`+`get_metadata`; L2 adds `get_abstract`; L3 adds `view_sections`+`read_section`.

### Step 6 -- Parsing strategy
Deliberately avoids regex (reward-hacking risk) in favor of string slicing between markdown section headers, and a robust fallback JSON parser for judge output that scans for a `"final_score":` key if `json.loads` fails.

### Step 7 -- Train on Lab
```bash
prime env push --name basic-patent-q-and-a
prime env push --name advanced-patent-q-and-a
prime env push --name patent-technical-analysis
```
```toml
model = "meta-llama/Llama-3.2-3B-Instruct"
max_steps = 100
batch_size = 128
rollouts_per_example = 8

[sampling]
max_tokens = 1024

[[env]]
id = "primeintellect/advanced-patent-q-and-a"
```
**Calibrate difficulty before a full run** -- target a starting reward of **~0.15-0.35** (too high = nothing to learn, too low = no gradient signal). Do a short 10-step calibration run first:
```bash
prime train run config.toml --env-var OPENAI_API_KEY=sk-... --override max_steps=10
```
If starting reward > 0.7, make questions harder or use a smaller model. If < 0.1, questions are too hard or tools too opaque. Then launch the full run: `prime train run config.toml --env-var OPENAI_API_KEY=sk-...` (secrets can be passed via `--env-var` at runtime or set in environment settings -- both work). The Lab dashboard shows per-step mean reward, reward std dev, response length, tool call count; low early tool-call-count signals an unclear system prompt about available tools. The rollout viewer lets you inspect individual trajectories turn-by-turn -- the most direct way to understand reward-curve behavior.

Config parameters to tune: `max_steps` (50 for L1, 100 for L2/L3), `batch_size` (128), `rollouts_per_example` (8, increase for noisy L3 rewards), `max_tokens` (1024, L3 may need more).

### Results (Qwen3-4B-Instruct, Llama-3.2-3B-Instruct across all 3 levels)
Level 1: ~0.05 -> ~1.0 by step 15 (saturates fast, confirms pipeline correctness). Level 2: ~0.25 -> ~0.70 by step 50 (clear upward trend, high variance). Level 3: ~0.30 -> ~0.50 by step 100 (noisy -- LLM-judge subjectivity + question-difficulty variance; individual batches swing 0.15-0.9).

### Extending to other domains
Same architecture (schema-derived tools + progressive difficulty + universal rubric with content-specific ground truth) generalizes to legal case search, SEC filings, medical literature, and enterprise knowledge bases. Main new-domain work: (1) acquire full-text data, (2) define question types capturing real analytic tasks, (3) write an L3 ground-truth generation prompt with domain few-shot examples.

## 4. Browser Environments

**Goal**: build and train browser-based agent environments (`BrowserEnv` in `verifiers`) using **Browserbase** as the cloud browser provider, in two modes -- DOM-based semantic control (via **Stagehand**) and vision-based Computer Use Agent (CUA) control (via a bridging **CUA server** + Chrome DevTools Protocol driver called **Understudy**).

### Two modes

**DOM Mode** (natural language, via Stagehand): tools are `navigate(url)`, `observe(instruction)`, `act(instruction)`, `extract(instruction, schema_json)`. The agent never sees the rendered page -- no coordinates, no screenshots. Best for reliable semantic HTML; worse for visually ambiguous overlays. `proxy_model_to_stagehand=False` (default) has Stagehand use its own `stagehand_model` + `MODEL_API_KEY`; `=True` routes Stagehand's calls through the rollout model's own client instead.

**CUA Mode** (vision-based, multimodal): tools are `click(x,y,button)`, `double_click`, `type_text`, `keypress`, `scroll`, `goto`, `back`/`forward`, `wait`, `screenshot`. Each action returns text status plus a base64 PNG; `BrowserEnv` moves screenshot parts into a trailing user message. `keep_recent_screenshots` replaces older screenshots with a placeholder to control context growth. Best for unfamiliar UIs, canvas-rendered apps, or elements without semantic markup.

| Aspect | DOM Mode | CUA Mode |
|---|---|---|
| Control paradigm | Natural language via Stagehand | Vision-based screen coordinates |
| Observation space | Text (DOM abstractions) | Multimodal (screenshots + text) |
| Server requirement | None | CUA server (auto-deployed or manual) |
| Speed | Faster (direct DOM manipulation) | Slower (screenshot round-trips) |
| Best for | Structured web interactions | Visual/complex UIs |

### Getting started
```bash
uv pip install "verifiers[browser]"
export BROWSERBASE_API_KEY="your-api-key"
export BROWSERBASE_PROJECT_ID="your-project-id"
export OPENAI_API_KEY="your-openai-key"     # judge model
export MODEL_API_KEY="your-llm-api-key"     # DOM mode only, Stagehand's internal LLM

prime eval run browser-dom-example -m openai/gpt-4.1-mini
prime eval run browser-cua-example -m openai/gpt-4.1-mini    # pre-built image, fastest/recommended
```

CUA execution backends (fastest to most flexible): (1) pre-built Docker image `deepdream19/cua-server:latest` (~5-10s startup, default); (2) binary upload -- builds/uploads a custom server to a sandbox (~30-60s startup, `-a '{"use_prebuilt_image": false}'`); (3) manual/local server (`cd assets/templates/browserbase/cua && pnpm dev`, then run with `-a '{"use_sandbox": false}'`).

Screenshot params: `save_screenshots` (persist PNGs; default varies by example), `keep_recent_screenshots` (int, default 2; `None` keeps all at higher token cost).

### Example environments
- **`bb_demo.py`** (hub: `prime/bb-demo`) -- lightweight single-task CUA eval/debug env; navigate to a site, summarize the latest blog post, `JudgeRubric` scores adequacy. Demonstrates a "click marker overlay" pattern: subclass the CUA mode to draw crosshairs on *saved* screenshots (for human debugging) while keeping the model-facing screenshot clean.
- **`webvoyager_no_anti_bot.py`** (hub: `browserbase/webvoyager-no-anti-bot`) -- training-scale benchmark: the 600-task WebVoyager suite filtered to remove 43 anti-bot-blocked tasks (93.3% retained). Supports both DOM and CUA modes. Uses a custom trajectory-rendering parser feeding an LLM task-completion judge; if the agent makes zero tool calls, reward is automatically `0.0` without consulting the judge.
```bash
prime eval run webvoyager-no-anti-bot -m openai/gpt-4.1-mini                                    # all 600, DOM mode
prime eval run webvoyager-no-anti-bot -m openai/gpt-4.1-mini -a '{"mode": "cua", "web_filter": "Amazon"}'
prime eval run webvoyager-no-anti-bot -m openai/gpt-4.1-mini -a '{"num_examples": 10}'          # quick test
```

### Building your own browser environment
Standard `verifiers` contract: a module exposing `load_environment(**kwargs) -> vf.Environment`.
```python
import verifiers as vf
from verifiers.envs.integrations.browser_env import BrowserEnv
from datasets import Dataset

def load_environment(max_turns: int = 15, **kwargs) -> vf.Environment:
    dataset = Dataset.from_dict({
        "question": ["What is the title of the first blog post?"],
        "answer": ["Expected answer here"],
        "start_url": ["https://example.com/blog"],
    })
    rubric = vf.JudgeRubric(judge_model="gpt-4o-mini", judge_prompt="...")
    rubric.add_reward_func(your_judge_func, weight=1.0)
    return BrowserEnv(mode="cua", dataset=dataset, rubric=rubric, max_turns=max_turns, system_prompt="...", **kwargs)
```

### RL training with browser environments
Before training: validate with evals first (reward quality matters more than a fast large job), check the reward distribution isn't degenerate (all-0 or all-1), start small before scaling browser minutes/GPU time.

DOM training example: `model="Qwen/Qwen3-4B-Instruct-2507"`, `batch_size=64`, `rollouts_per_example=8`, `[[env]] id = "browserbase/webvoyager-no-anti-bot"`, `args = { mode = "dom", proxy_model_to_stagehand = true }`.

CUA training example: `model="Qwen/Qwen3-VL-4B-Instruct"`, `batch_size=32`, `rollouts_per_example=4`, `args = { mode = "cua", max_turns = 10, viewport_width = 800, viewport_height = 600, keep_recent_screenshots = 2, memory_gb = 6 }`.

Browserbase credentials go in env vars/training secrets, never in the TOML. Both Hosted Training and self-managed `prime-rl` share the same `BrowserEnv`-side mode/args behavior.

### Quick reference

**DOM Mode arguments**: `project_id` (required), `browserbase_api_key_var` (default `BROWSERBASE_API_KEY`), `stagehand_model` (default `openai/gpt-4o-mini`), `model_api_key_var` (default `MODEL_API_KEY`), `max_turns` (default 10), `proxy_model_to_stagehand` (default `False`).

**CUA Mode arguments**: `use_sandbox` (default `True`), `use_prebuilt_image` (default `True`), `prebuilt_image` (default `deepdream19/cua-server:latest`), `server_url` (default `http://localhost:3000`, used when `use_sandbox=False`), `viewport_width`/`viewport_height` (1024/768), `save_screenshots` (default `True`), `keep_recent_screenshots` (default 2), `max_turns` (default 15), `env` (`LOCAL`|`BROWSERBASE`), `proxies` (default `False`), `advanced_stealth` (default `False`), `cpu_cores` (default 2), `memory_gb` (default 4).
