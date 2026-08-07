# Telegram Gateway — Prime Portal

This directory contains everything related to the **@prime_portal_bot** Telegram bridge — a lightweight bot that bridges Telegram messages to Prime Agent via its RPC protocol.

## Contents

| Path | What |
|------|------|
| `bridge/` | The Telegram bot itself — `bot.py`, `rpc_client.py`, `config.py`, `.env` |
| `peek/` | A Python-backed Prime Agent skill for peeking at the conversation from any agent session |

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

Any agent on this machine can inspect the live Telegram conversation using the `telegram-peek` skill:

```python
await telegram_peek()                    # full conversation
await telegram_peek(latest=4)            # last 4 messages
await telegram_peek(mode="status")       # bot health check
await telegram_peek(mode="logs", lines=20)  # recent logs
```

## Running the Bot

```bash
cd /Users/corinakaiser/Projects/AGENTS/telegram/bridge
python3 bot.py
```

Or as a background process:

```bash
nohup python3 bot.py > bridge.log 2>&1 &
```

To stop: `pkill -f bot.py`

## Important Notes

- **`.env` contains the bot token** — never commit it, never paste it into journals or shared memory
- The bot uses **long-polling** (no webhook server needed) — works behind NAT/firewalls
- Each authorized user gets their own **persistent Prime Agent session** (context survives across messages)
- Sessions are stored at `/Users/corinakaiser/Projects/AGENTS/sessions/<user_id>/`
- The bot has **full tool access** (bash, files, web search) — keep the allowlist tight
- Only **private chats** are supported (groups are rejected)
- Idle sessions auto-shutdown after 30 minutes
