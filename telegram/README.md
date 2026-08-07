# Telegram Gateway — Prime Portal

**@prime_portal_bot** — a Telegram bot that bridges messages to Prime Agent via its RPC protocol, with real-time streaming, model switching, and persistent per-user sessions.

## Contents

| Path | What |
|------|------|
| [`bridge/`](bridge/) | The bot itself — `bot.py`, `rpc_client.py`, `config.py` |
| [`peek/`](peek/) | `telegram-peek` — a Python-backed Prime Agent skill for inspecting the conversation |

## Architecture

```
Telegram User ←→ Telegram Bot API ←→ bridge/bot.py (httpx long-polling)
                                        ↓
                                   bridge/rpc_client.py
                                        ↓
                                 prime-agent --mode rpc (subprocess)
                                        ↓
                                 IPython kernel + LLM + tools
```

## Quick Start

### 1. Configure

```bash
cd bridge
cp .env.example .env
# Edit .env:
#   TELEGRAM_BOT_TOKEN=...   (from @BotFather)
#   ALLOWED_USER_IDS=...     (from @userinfobot)
```

### 2. Run

```bash
python3 bot.py
```

Or as a background process:

```bash
nohup python3 bot.py > bridge.log 2>&1 &
```

### 3. Peek (from any Prime Agent session)

```python
await telegram_peek()                       # full conversation
await telegram_peek(latest=4)               # last 4 messages
await telegram_peek(mode="status")          # bot health check
await telegram_peek(mode="logs", lines=20)  # recent logs
```

## Commands (in Telegram)

| Command | Description |
|---------|-------------|
| `/help` | Show help |
| `/model <name>` | Switch model (`glm`, `kimi`, `luna`, `sonnet`, `opus`, `gemini`, `deepseek`, `grok`) |
| `/models` | List available models |
| `/new` | Start a fresh session (clears context) |
| `/abort` | Stop the current generation |
| `/status` | Show session status |

## Features

- 📡 **Long-polling** — no webhook server, works behind NAT/firewalls
- 🌊 **Streaming responses** — text updates in real-time as the agent generates
- 🔄 **Persistent sessions** — context maintained across messages
- 🖼️ **Media support** — send photos, images, and text files; they're forwarded to the agent as image attachments or inline text
- 🧠 **Memory harness** — per-user `memory.md` persists context across sessions
- 🎛️ **Model switching** — switch between GLM, Kimi, Luna, Claude, Gemini, and more
- 🔒 **User allowlist** — only authorized users can interact
- 🏠 **Private chats only** — group chats are rejected
- ⏰ **Auto idle-shutdown** — sessions killed after 30 min of inactivity
- 🧠 **Full Prime Agent power** — tools, IPython, web search, skills, subagents

## Agent Docs

- [`AGENTS.md`](AGENTS.md) — architecture overview and security notes
- [`bridge/AGENTS.md`](bridge/AGENTS.md) — bot development notes and restart procedure
- [`peek/AGENTS.md`](peek/AGENTS.md) — skill usage, portability, and registration

## Security

- `.env` contains the bot token — gitignored, never commit
- Only authorized user IDs can use the bot
- Error messages to Telegram are generic (no paths/credentials leaked)
- The bot has **full tool access** (bash, files, web) — keep the allowlist tight
