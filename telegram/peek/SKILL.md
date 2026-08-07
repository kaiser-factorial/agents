---
name: telegram-peek
description: Peek at the Prime Portal Telegram bot conversation, logs, and status. Use to check what messages were exchanged on Telegram, see recent bot activity, or monitor the bridge health. Works for any agent that needs cross-conversation context with the Telegram channel.
---

# Telegram Peek

Peek at the @prime_portal_bot Telegram bridge conversation, logs, and health from inside the IPython kernel. This gives you cross-conversation context — you can see what was said on Telegram without leaving your session.

## Quick Start

```python
# See the full conversation (user + assistant messages)
await telegram_peek()

# Last 4 messages only
await telegram_peek(latest=4)

# Just the bot logs
await telegram_peek(mode="logs", lines=20)

# Status check — is the bot running?
await telegram_peek(mode="status")

# See the bot's persistent memory
await telegram_peek(mode="memory")
```

Or from a shell cell:

```bash
!telegram_peek
!telegram_peek --latest 4
!telegram_peek --mode status
!telegram_peek --mode logs --lines 20
```

## What it shows

- **conversation** (default): User and assistant messages from the Telegram bot's Prime Agent session, with tool call summaries. Reads from the session JSONL transcript.
- **logs**: Recent lines from the bot's `bridge.log`, including HTTP calls, errors, and prompt/response logging.
- **status**: Whether the bot process is alive, how many sessions exist, and the session file sizes.
- **memory**: The bot's persistent `memory.md` file — key facts and notes that survive across sessions.

## Notes

- The Telegram bridge lives at `/Users/corinakaiser/Projects/AGENTS/telegram/bridge/`
- Session transcripts are at `/Users/corinakaiser/Projects/AGENTS/sessions/<user_id>/`
- The bot must be running for live logs; session transcripts persist regardless
- Only authorized user IDs have sessions (currently: 1766932833)
