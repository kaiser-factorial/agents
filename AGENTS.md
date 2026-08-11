# AGENTS Workspace

This is a workspace for agent-built tools, reusable skills, and integrations. The main project here is the **Prime Portal** Telegram bridge.

Read the nearest nested `AGENTS.md` before changing a subproject. More specific instructions override this workspace overview.

## Prime Portal (@prime_portal_bot)

A Telegram bot that bridges messages to Prime Agent.

- **Bot code:** `telegram/bridge/` — `bot.py` (Telegram polling), `rpc_client.py` (Prime Agent RPC wrapper), `config.py`
- **Peek skill:** `telegram/peek/` — a Prime Agent skill that lets any agent inspect the Telegram conversation
- **Your sessions:** `sessions/<user_id>/` — JSONL transcripts and `memory.md`

## Prime Portal Session Memory

Prime Portal sessions have a `memory.md` file in the user's session directory. Agents running through that bridge should follow the Telegram-specific memory instructions in `telegram/AGENTS.md`. Do not assume this session store applies to Codex or to agents working elsewhere in the workspace.

## Workspace Layout

```
AGENTS/
├── AGENTS.md        # Workspace-wide guidance
├── README.md        # Human-facing overview
├── telegram/
│   ├── AGENTS.md    # Telegram gateway guidance
│   ├── bridge/     # The bot code
│   └── peek/       # telegram-peek skill
├── SKILLS/         # Reusable skills and skill-development notes
└── sessions/       # Session transcripts + memory (gitignored)
```

## Notes

- `sessions/` is gitignored — it contains conversation data and memory
- `.env` files are gitignored — they contain the bot token
- The `mem` CLI (Unified Memory Hub) is available if you need cross-project knowledge lookup
- Keep Telegram responses concise when operating through Prime Portal; do not apply that constraint to unrelated documentation work
