"""
Configuration for the Prime Agent Telegram Bridge.
Loads from a .env file in the project directory.
"""

import os
from pathlib import Path
from dataclasses import dataclass, field

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / ".env")
except ImportError:
    pass  # dotenv is optional; env vars may be set directly


def _parse_int_list(s: str) -> list[int]:
    return [int(x.strip()) for x in s.split(",") if x.strip()]


@dataclass
class Config:
    # Telegram bot token from @BotFather
    bot_token: str = field(default_factory=lambda: os.environ.get("TELEGRAM_BOT_TOKEN", ""))

    # Comma-separated list of allowed Telegram user IDs (numeric).
    # Get your user ID by messaging @userinfobot on Telegram.
    allowed_user_ids: list[int] = field(
        default_factory=lambda: _parse_int_list(os.environ.get("ALLOWED_USER_IDS", ""))
    )

    # Prime Agent model to use (provider/model-id format for Prime Inference)
    default_model: str = field(default_factory=lambda: os.environ.get("PRIME_MODEL", "z-ai/glm-5.2"))

    # Prime Agent thinking level
    thinking_level: str = field(default_factory=lambda: os.environ.get("PRIME_THINKING", "high"))

    # Working directory for prime-agent sessions
    work_dir: str = field(default_factory=lambda: os.environ.get("PRIME_WORK_DIR", str(Path.cwd())))

    # Session directory for prime-agent (default: ./sessions inside work_dir)
    session_dir: str = field(default_factory=lambda: os.environ.get("PRIME_SESSION_DIR", ""))

    # Max message length for Telegram (4096 is the API limit)
    max_message_len: int = 4096

    # How often to update the streaming message (ms) — avoid Telegram rate limits
    stream_edit_interval_ms: int = 1500

    # Idle timeout in minutes before killing the RPC process (0 = never)
    idle_timeout_minutes: int = int(os.environ.get("IDLE_TIMEOUT_MINUTES", "30"))

    @property
    def is_valid(self) -> bool:
        return bool(self.bot_token) and bool(self.allowed_user_ids)

    def validate(self) -> list[str]:
        """Return a list of error messages; empty list means valid."""
        errors = []
        if not self.bot_token:
            errors.append("TELEGRAM_BOT_TOKEN is not set. Get one from @BotFather on Telegram.")
        if not self.allowed_user_ids:
            errors.append(
                "ALLOWED_USER_IDS is not set. "
                "Message @userinfobot on Telegram to get your user ID."
            )
        return errors
