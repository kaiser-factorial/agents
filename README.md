# AGENTS — Prime Agent Workspace

A workspace for agent-built tools, skills, and integrations on this machine.

## Contents

| Path | What |
|------|------|
| [`telegram/`](telegram/) | **Prime Portal** — Telegram bot bridging messages to Prime Agent, plus a `telegram-peek` skill for cross-conversation context |
| [`SKILLS/`](SKILLS/) | Reference skills and notes (Prime Intellect, MATLAB, etc.) |

## Telegram Gateway

The headline project: **@prime_portal_bot** — a lightweight Telegram bot that bridges your messages to Prime Agent via its RPC protocol.

- **Bot code:** [`telegram/bridge/`](telegram/bridge/) — `bot.py`, `rpc_client.py`, `config.py`
- **Peek skill:** [`telegram/peek/`](telegram/peek/) — Python-backed Prime Agent skill to inspect the conversation from any agent session
- **Architecture & usage:** [`telegram/AGENTS.md`](telegram/AGENTS.md)

### Quick start

```bash
# Start the bot
cd telegram/bridge
cp .env.example .env   # fill in token + user ID
python3 bot.py

# Peek at the conversation (from any Prime Agent session)
await telegram_peek()
await telegram_peek(mode="status")
```

## Agent Instructions

Each subdirectory has its own `AGENTS.md` with context for agents working there:

- [`telegram/AGENTS.md`](telegram/AGENTS.md) — umbrella overview for the Telegram gateway
- [`telegram/bridge/AGENTS.md`](telegram/bridge/AGENTS.md) — bot development notes
- [`telegram/peek/AGENTS.md`](telegram/peek/AGENTS.md) — skill usage and portability notes

## Layout

```
AGENTS/
├── .gitignore
├── README.md            ← you are here
├── SKILLS/              ← reference skills
└── telegram/
    ├── AGENTS.md
    ├── bridge/          ← the bot (bot.py, rpc_client.py, config.py)
    └── peek/            ← telegram-peek skill (Python-backed Prime Agent skill)
```

## Notes

- `.env` files are gitignored — never commit secrets
- `sessions/` (Prime Agent session transcripts) is gitignored — contains conversation data
- Log files (`*.log`) are gitignored
- The `telegram-peek` skill is registered globally in `~/.prime/agent/settings.json` so all Prime Agent sessions auto-discover it
