# Telegram Peek — Prime Agent Skill

A Python-backed Prime Agent skill that lets any agent peek at the @prime_portal_bot Telegram conversation, logs, and health status.

## Usage

```python
await telegram_peek()                       # full conversation
await telegram_peek(latest=4)               # last 4 messages
await telegram_peek(mode="status")          # bot health check
await telegram_peek(mode="logs", lines=20)  # recent bot logs
```

Shell:
```bash
!telegram_peek
!telegram_peek --latest 4
!telegram_peek --mode status
```

## How it Works

- **conversation mode**: Reads the bot's Prime Agent session JSONL transcript at `/Users/corinakaiser/Projects/AGENTS/sessions/<user_id>/*.jsonl`
- **logs mode**: Reads the last N lines from `bridge/bridge.log`
- **status mode**: Checks for running `bot.py` processes via `pgrep`, reports session file count and sizes

No external dependencies — pure Python stdlib (json, subprocess, pathlib).

## Portability

This is a Python-backed skill (has `pyproject.toml`), which is a Prime Agent concept. The skill auto-installs into the Prime Agent kernel venv on session start.

For **other agent harnesses** (Claude Code, Codex, etc.):
- The `SKILL.md` follows the [Agent Skills standard](https://agentskills.io) and is portable
- The Python code (`src/telegram_peek/__init__.py`) is pure stdlib and can be imported directly:
  ```python
  import sys; sys.path.insert(0, "src")
  import telegram_peek
  print(await telegram_peek.run(mode="conversation", latest=4))
  ```

## Registration

This skill is registered in `~/.prime/agent/settings.json` under the `skills` array:
```json
{
  "skills": ["/Users/corinakaiser/Projects/AGENTS/telegram/peek"]
}
```

New Prime Agent sessions will auto-discover and install it.
