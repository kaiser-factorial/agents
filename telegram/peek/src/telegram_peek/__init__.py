"""
Telegram Peek — check the Prime Portal Telegram bot conversation, logs, and status.

Gives any agent cross-conversation context with the Telegram channel.
"""

import json
import os
import subprocess
from pathlib import Path

# Paths
BRIDGE_DIR = Path("/Users/corinakaiser/Projects/AGENTS/telegram/bridge")
SESSIONS_DIR = Path("/Users/corinakaiser/Projects/AGENTS/sessions")
LOG_FILE = BRIDGE_DIR / "bridge.log"


def _find_session_files() -> list[Path]:
    """Find all session JSONL files, sorted by modification time (newest last)."""
    if not SESSIONS_DIR.exists():
        return []
    files = sorted(SESSIONS_DIR.rglob("*.jsonl"), key=lambda f: f.stat().st_mtime)
    return files


def _read_conversation(latest: int | None = None) -> str:
    """Read the Telegram conversation from session JSONL files."""
    files = _find_session_files()
    if not files:
        return "No Telegram session files found. The bot may not have been used yet."

    # Read the most recent session file
    lines = files[-1].read_text(encoding="utf-8", errors="replace").splitlines()
    messages = []

    for line in lines:
        try:
            entry = json.loads(line)
        except (json.JSONDecodeError, ValueError):
            continue

        if entry.get("type") != "message":
            continue

        msg = entry.get("message", {})
        role = msg.get("role", "?")
        content = msg.get("content", [])

        text = ""
        tools = []
        if isinstance(content, list):
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "text":
                    text += block.get("text", "")
                elif block.get("type") == "toolCall":
                    tools.append(block.get("name", "?"))
        elif isinstance(content, str):
            text = content

        if tools:
            text += f"  [tools: {', '.join(tools)}]"

        if role in ("user", "assistant") and text.strip():
            messages.append((role, text))

    if latest:
        messages = messages[-latest:]

    if not messages:
        return "Session file exists but no user/assistant messages found."

    # Format the conversation
    lines_out = []
    lines_out.append("=" * 60)
    lines_out.append("📱 TELEGRAM CONVERSATION (@prime_portal_bot)")
    lines_out.append(f"   Session: {files[-1].name}")
    lines_out.append("=" * 60)

    for role, text in messages:
        icon = "🧑" if role == "user" else "🤖"
        # Truncate long messages
        display = text[:500] + ("..." if len(text) > 500 else "")
        lines_out.append("")
        lines_out.append(f"{icon} [{role}]")
        lines_out.append(display)

    lines_out.append("")
    lines_out.append(f"({len(messages)} messages total)")
    return "\n".join(lines_out)


def _read_logs(lines: int = 15) -> str:
    """Read recent bot log lines."""
    if not LOG_FILE.exists():
        return f"Log file not found: {LOG_FILE}"

    all_lines = LOG_FILE.read_text(encoding="utf-8", errors="replace").splitlines()
    recent = all_lines[-lines:] if len(all_lines) > lines else all_lines

    out = []
    out.append("=" * 60)
    out.append(f"📋 BOT LOGS (last {len(recent)} lines)")
    out.append("=" * 60)
    for l in recent:
        out.append(l)
    return "\n".join(out)


def _read_memory() -> str:
    """Read the memory.md file for the most recent user session."""
    files = _find_session_files()
    if not files:
        return "No session files found — no memory yet."

    # memory.md lives in the same directory as the session files
    user_dir = files[-1].parent
    memory_file = user_dir / "memory.md"

    if not memory_file.exists():
        return f"Memory file not found: {memory_file}\nThe bot will create it on the next session start."

    content = memory_file.read_text(encoding="utf-8").strip()
    if not content:
        return f"Memory file exists but is empty: {memory_file}"

    out = []
    out.append("=" * 60)
    out.append("🧠 TELEPORT BOT MEMORY (memory.md)")
    out.append(f"   Path: {memory_file}")
    out.append("=" * 60)
    out.append("")
    out.append(content)
    return "\n".join(out)


def _check_status() -> str:
    """Check if the bot process is running and report session info."""
    out = []
    out.append("=" * 60)
    out.append("🔍 TELEGRAM BRIDGE STATUS")
    out.append("=" * 60)

    # Check for bot process
    try:
        result = subprocess.run(
            ["pgrep", "-f", r"bot\.py"],
            capture_output=True, text=True, timeout=5
        )
        pids = result.stdout.strip().split("\n") if result.stdout.strip() else []
        pids = [p for p in pids if p]
        if pids:
            out.append(f"✅ Bot is running (PID: {', '.join(pids)})")
        else:
            out.append("❌ Bot is NOT running")
            out.append("   Start with: cd /Users/corinakaiser/Projects/AGENTS/telegram/bridge && python3 bot.py")
    except Exception as e:
        out.append(f"⚠️ Could not check process: {e}")

    # Session files
    files = _find_session_files()
    out.append("")
    out.append(f"Session files: {len(files)}")
    for f in files:
        size = f.stat().st_size
        out.append(f"  {f.parent.name}/{f.name}  ({size:,} bytes)")

    # Log file
    if LOG_FILE.exists():
        log_size = LOG_FILE.stat().st_size
        out.append("")
        out.append(f"Log file: {LOG_FILE}  ({log_size:,} bytes)")
    else:
        out.append("")
        out.append("Log file: not found")

    return "\n".join(out)


async def run(mode: str = "conversation", latest: int | None = None, lines: int = 15) -> str:
    """
    Peek at the Prime Portal Telegram bot.

    Args:
        mode: What to show — "conversation" (default), "logs", or "status".
        latest: For conversation mode, only show the last N messages. None = all.
        lines: For logs mode, number of recent log lines to show.

    Returns:
        Formatted string with the requested information.
    """
    if mode == "conversation":
        return _read_conversation(latest=latest)
    elif mode == "logs":
        return _read_logs(lines=lines)
    elif mode == "status":
        return _check_status()
    elif mode == "memory":
        return _read_memory()
    else:
        return f"Unknown mode: {mode}. Use 'conversation', 'logs', 'memory', or 'status'."
