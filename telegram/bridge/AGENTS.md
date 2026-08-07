# Prime Portal Bot — Bridge

The Telegram bot that bridges messages to Prime Agent. See `../AGENTS.md` for the full architecture overview.

## Files

| File | Purpose |
|------|---------|
| `bot.py` | Main bot — Telegram long-polling, command handling, streaming responses |
| `rpc_client.py` | Prime Agent RPC subprocess wrapper (correlation IDs, lifecycle management) |
| `config.py` | Loads configuration from `.env` |
| `.env` | Secrets — bot token + allowed user IDs (**never commit**) |
| `.env.example` | Template for `.env` |
| `requirements.txt` | Python dependencies (httpx, python-dotenv) |
| `README.md` | Full setup guide with launchd service template |

## Commands (in Telegram)

| Command | Description |
|---------|-------------|
| `/help` | Show help |
| `/model <name>` | Switch model (`glm`, `kimi`, `luna`, `sonnet`, `opus`, `gemini`, `deepseek`, `grok`) |
| `/models` | List available models |
| `/new` | Start a fresh session (clears context) |
| `/abort` | Stop the current generation |
| `/status` | Show session status |

## Development Notes

- The RPC client uses **correlation IDs** for all commands — responses are dispatched by ID, not by queue order
- `prompt()` uses `try/finally` to guarantee `_is_streaming` is always reset
- Process death fails all pending command futures immediately
- Concurrent users are handled via `asyncio.create_task` per update
- Group chats are rejected; auth failures are silent (no user ID leakage)
- Error messages to Telegram are generic (no paths/credentials leaked)
- The idle watcher acquires the session lock before stopping to avoid races

## Restart After Changes

```bash
pkill -f bot.py
sleep 5  # wait for Telegram long-poll to expire (avoids 409 Conflict)
cd /Users/corinakaiser/Projects/AGENTS/telegram/bridge
nohup python3 bot.py > bridge.log 2>&1 &
```
