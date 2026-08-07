# AGENTS Workspace

This is a workspace for agent-built tools and integrations. The main project here is the **Prime Portal** Telegram bridge.

## Prime Portal (@prime_portal_bot)

A Telegram bot that bridges messages to Prime Agent. You are likely running as this bot right now.

- **Bot code:** `telegram/bridge/` — `bot.py` (Telegram polling), `rpc_client.py` (Prime Agent RPC wrapper), `config.py`
- **Peek skill:** `telegram/peek/` — a Prime Agent skill that lets any agent inspect the Telegram conversation
- **Your sessions:** `sessions/<user_id>/` — JSONL transcripts and `memory.md`

## Your Memory

You have a `memory.md` file in the user's session directory. This is your persistent notebook across sessions. Read it at the start of each session and update it when you learn something worth remembering.

## Workspace Layout

```
AGENTS/
├── telegram/
│   ├── bridge/     # The bot code
│   └── peek/       # telegram-peek skill
├── SKILLS/         # Reference skills
└── sessions/       # Session transcripts + memory (gitignored)
```

## Notes

- `sessions/` is gitignored — it contains conversation data and memory
- `.env` files are gitignored — they contain the bot token
- The `mem` CLI (Unified Memory Hub) is available if you need cross-project knowledge lookup
- Keep things concise — you're on Telegram, not writing documentation
