# Prime Agent Telegram Bridge

A lightweight Telegram bot that bridges your messages to [Prime Agent](https://github.com/PrimeIntellect-ai/prime-agent) via its RPC protocol. Each user gets their own persistent agent session with streaming responses.

## Features

- 🤖 **Real-time streaming** — responses stream back as the agent generates them
- 🔄 **Persistent sessions** — context is maintained across messages
- 🎛️ **Model switching** — switch between GLM, Kimi, GPT Luna, Claude, Gemini, and more on the fly
- 🔒 **User allowlist** — only authorized users can interact
- ⚡ **Zero heavy dependencies** — uses `httpx` for the Telegram API, no `python-telegram-bot` needed
- 🧠 **Full Prime Agent power** — tools, skills, IPython kernel, subagents, all available

## Setup

### 1. Create a Telegram Bot

1. Open Telegram and message [@BotFather](https://t.me/BotFather)
2. Send `/newbot` and follow the prompts
3. Copy the bot token

### 2. Get Your User ID

Message [@userinfobot](https://t.me/userinfobot) on Telegram — it'll reply with your numeric user ID.

### 3. Configure

```bash
cd /Users/corinakaiser/Projects/AGENTS/telegram/bridge
cp .env.example .env
# Edit .env and fill in:
#   TELEGRAM_BOT_TOKEN=your_token_from_botfather
#   ALLOWED_USER_IDS=your_numeric_user_id
```

### 4. Run

```bash
python bot.py
```

The bot will start polling and print its username. Send it a message on Telegram!

## Commands

| Command | Description |
|---------|-------------|
| `/help` | Show help |
| `/model <name>` | Switch model (e.g. `/model kimi`) |
| `/models` | List available models |
| `/new` | Start a fresh session (clears context) |
| `/abort` | Stop the current generation |
| `/status` | Show session status |

### Available Models

| Key | Model |
|-----|-------|
| `glm` | z-ai/glm-5.2 |
| `kimi` | moonshotai/kimi-k3 |
| `luna` | openai/gpt-5.6-luna |
| `sonnet` | anthropic/claude-sonnet-5 |
| `opus` | anthropic/claude-opus-5 |
| `gemini` | google/gemini-2.5-pro |
| `deepseek` | deepseek/deepseek-v3.2 |
| `grok` | x-ai/grok-4.20 |

## Architecture

```
Telegram User  ←→  Telegram Bot API  ←→  bot.py (httpx long-polling)
                                              ↓
                                         rpc_client.py
                                              ↓
                                    prime-agent --mode rpc (subprocess)
                                              ↓
                                    IPython kernel + LLM + tools
```

- **bot.py** — Telegram long-polling loop, message handling, command routing, streaming response display
- **rpc_client.py** — Manages the prime-agent RPC subprocess, sends JSON commands, parses event stream
- **config.py** — Loads configuration from `.env` file

## Running as a Background Service

### With `nohup`:
```bash
nohup python bot.py > bridge.log 2>&1 &
```

### With `screen` or `tmux`:
```bash
tmux new -s telegram-bridge
python bot.py
# Ctrl+B then D to detach
# tmux attach -t telegram-bridge to reconnect
```

### As a launchd service (macOS):

Create `~/Library/LaunchAgents/com.prime.telegram-bridge.plist`:
```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.prime.telegram-bridge</string>
    <key>ProgramArguments</key>
    <array>
        <string>python3</string>
        <string>/Users/corinakaiser/Projects/AGENTS/telegram/bridge/bot.py</string>
    </array>
    <key>WorkingDirectory</key>
    <string>/Users/corinakaiser/Projects/AGENTS/telegram/bridge</string>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>/Users/corinakaiser/Projects/AGENTS/telegram/bridge/bridge.log</string>
    <key>StandardErrorPath</key>
    <string>/Users/corinakaiser/Projects/AGENTS/telegram/bridge/bridge-error.log</string>
</dict>
</plist>
```

```bash
launchctl load ~/Library/LaunchAgents/com.prime.telegram-bridge.plist
```

## Notes

- The bot uses long-polling (no webhook server needed), so it works behind NAT/firewalls
- Sessions persist as JSONL files in `sessions/<user_id>/`
- Idle sessions are automatically killed after 30 minutes (configurable)
- The agent has full tool access (bash, file editing, web search, etc.) — be mindful of what you ask it to do
