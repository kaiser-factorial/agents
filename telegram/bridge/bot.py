"""
Prime Agent Telegram Bridge — main bot.

A lightweight Telegram bot that bridges messages to a Prime Agent
RPC subprocess. Each allowed user gets their own persistent agent
session with streaming responses.

Usage:
    python bot.py

Requires:
    - TELEGRAM_BOT_TOKEN env var (get from @BotFather)
    - ALLOWED_USER_IDS env var (comma-separated Telegram user IDs)
    - httpx (already available in the prime-agent kernel venv)
"""

import asyncio
import logging
import signal
import time
from pathlib import Path

import httpx

from config import Config
from rpc_client import RPCClient

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("telegram-bridge")

# Telegram Bot API base
TG_API = "https://api.telegram.org/bot{token}/{method}"

# Available models for /model command
MODELS = {
    "glm": "z-ai/glm-5.2",
    "kimi": "moonshotai/kimi-k3",
    "luna": "openai/gpt-5.6-luna",
    "sonnet": "anthropic/claude-sonnet-5",
    "opus": "anthropic/claude-opus-5",
    "gemini": "google/gemini-2.5-pro",
    "deepseek": "deepseek/deepseek-v3.2",
    "grok": "x-ai/grok-4.20",
}


def _build_system_prompt(user_id: int) -> str:
    """Build the system prompt addendum for the Telegram bot agent."""
    return f"""You are running as @prime_portal_bot on Telegram, bridging messages between the user and Prime Agent. Key context:

- You are on Telegram. Messages are short and conversational. Keep responses concise and friendly — no need for lengthy headers or heavy formatting unless asked.
- The user is Corina Kaiser (Telegram user ID: {user_id}).
- Your working directory is /Users/corinakaiser/Projects/AGENTS
- Your session transcripts are saved at /Users/corinakaiser/Projects/AGENTS/sessions/{user_id}/

## Memory

You have a persistent memory file at /Users/corinakaiser/Projects/AGENTS/sessions/{user_id}/memory.md. This file survives across sessions — it is your long-term memory.

- At the start of each session, your previous memory is provided to you as context.
- Update it when you learn something worth remembering: user preferences, ongoing projects, decisions made, context from previous conversations.
- Keep it concise — key facts and bullets, not full transcripts. Think of it as your notebook.
- Use your file editing tools (or write a quick script) to update memory.md when something important happens.

## Style

- Be conversational and warm — this is a chat, not a terminal session.
- Use emoji sparingly but naturally.
- If you need to run tools (search, file ops, etc.), just do it — the user sees your text response, not your tool output.
- Sign off naturally — no need for formal signatures."""


class UserSession:
    """Per-user agent session: one RPC client + metadata."""

    def __init__(self, config: Config, user_id: int):
        self.config = config
        self.user_id = user_id
        self.rpc: RPCClient | None = None
        self.current_model: str = config.default_model
        self._lock = asyncio.Lock()
        self._last_active: float = time.time()
        self._idle_task: asyncio.Task | None = None
        self._session_dir: str = ""
        self._memory_injected: bool = False
        self.current_thinking: str = config.thinking_level
        self._msg_queue: asyncio.Queue = asyncio.Queue()
        self._queue_worker: asyncio.Task | None = None

    @property
    def memory_path(self) -> Path:
        return Path(self._session_dir) / "memory.md" if self._session_dir else None

    def load_memory(self) -> str | None:
        """Load the user's memory file if it exists."""
        if not self.memory_path or not self.memory_path.exists():
            return None
        content = self.memory_path.read_text(encoding="utf-8").strip()
        return content if content else None

    async def ensure_started(self):
        """Start the RPC client if not running."""
        if self.rpc and self.rpc.is_alive:
            self._last_active = time.time()
            return

        session_dir = self.config.session_dir or str(
            Path(self.config.work_dir) / "sessions" / str(self.user_id)
        )
        Path(session_dir).mkdir(parents=True, exist_ok=True)
        self._session_dir = session_dir

        # Build Telegram-specific system prompt
        system_prompt = _build_system_prompt(self.user_id)

        self.rpc = RPCClient(
            model=self.current_model,
            thinking_level=self.current_thinking,
            work_dir=self.config.work_dir,
            session_dir=session_dir,
            append_system_prompt=system_prompt,
        )
        await self.rpc.start()
        logger.info("Started RPC session for user %d (model=%s)", self.user_id, self.current_model)

        # Inject memory as first message if available
        if not self._memory_injected:
            memory = self.load_memory()
            if memory:
                # Send memory as a silent context priming prompt
                await self.rpc._send_command({
                    "type": "prompt",
                    "message": f"[Session context — this is your memory from previous conversations. Don't respond to this; just absorb it for context:]\n\n{memory}",
                })
                # Wait for the agent to process it (agent_end event)
                while True:
                    ev = await self.rpc._event_queue.get()
                    if ev is None or ev.is_agent_end:
                        break
                logger.info("Injected memory for user %d (%d chars)", self.user_id, len(memory))
            else:
                # First-ever session — create initial memory file
                self.memory_path.write_text(
                    f"# Prime Portal Memory — User {self.user_id}\n\n"
                    f"*Persistent notes across Telegram sessions. Updated by the agent.*\n\n"
                    f"## User\n"
                    f"- Corina Kaiser\n\n"
                    f"## Session History\n"
                    f"- First session: {time.strftime('%Y-%m-%d')}\n",
                    encoding="utf-8",
                )
                logger.info("Created initial memory file for user %d", self.user_id)
            self._memory_injected = True

        # Start idle watcher if configured
        if self.config.idle_timeout_minutes > 0 and self._idle_task is None:
            self._idle_task = asyncio.create_task(self._idle_watcher())

    async def _idle_watcher(self):
        """Kill the RPC process after idle timeout."""
        while True:
            await asyncio.sleep(60)
            rpc = self.rpc
            if not rpc or not rpc.is_alive:
                continue
            elapsed = time.time() - self._last_active
            if elapsed > self.config.idle_timeout_minutes * 60:
                async with self._lock:
                    # Re-check after acquiring — user may have just sent a message
                    elapsed = time.time() - self._last_active
                    if elapsed <= self.config.idle_timeout_minutes * 60:
                        continue
                    # Verify the rpc hasn't been replaced
                    if self.rpc is not rpc:
                        continue
                    logger.info(
                        "Idle timeout for user %d (%d min), stopping session",
                        self.user_id,
                        self.config.idle_timeout_minutes,
                    )
                    await rpc.stop()
                    self.rpc = None
                    self._memory_injected = False
                return

    async def stop(self):
        # Cancel the queue worker
        if self._queue_worker and not self._queue_worker.done():
            self._queue_worker.cancel()
            try:
                await self._queue_worker
            except (asyncio.CancelledError, Exception):
                pass
            self._queue_worker = None
        # Drain any pending messages
        while not self._msg_queue.empty():
            try:
                self._msg_queue.get_nowait()
                self._msg_queue.task_done()
            except asyncio.QueueEmpty:
                break
        if self._idle_task:
            self._idle_task.cancel()
            try:
                await self._idle_task
            except (asyncio.CancelledError, Exception):
                pass
            self._idle_task = None
        async with self._lock:
            if self.rpc:
                await self.rpc.stop()
                self.rpc = None
            self._memory_injected = False  # Re-inject memory on next start


def _markdown_to_telegram_html(text: str) -> str:
    """
    Convert common Markdown to Telegram's HTML subset.
    Telegram supports: <b>, <i>, <code>, <pre>, <a href="...">, <s>, <u>, <blockquote>.
    This is a lightweight converter — not a full markdown parser.
    """
    import re

    # First, escape HTML special characters in the raw text
    # We'll handle code blocks specially to avoid double-escaping
    lines = text.split("\n")
    result = []
    in_code_block = False
    code_lang = ""
    code_lines = []

    for line in lines:
        # Detect code fence
        fence_match = re.match(r'^```(\w*)$', line.strip())
        if fence_match:
            if in_code_block:
                # End of code block
                code_content = "\n".join(code_lines)
                # Escape HTML in code content
                code_content = code_content.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                if code_lang:
                    result.append(f'<pre><code class="language-{code_lang}">{code_content}</code></pre>')
                else:
                    result.append(f"<pre><code>{code_content}</code></pre>")
                in_code_block = False
                code_lang = ""
                code_lines = []
            else:
                # Start of code block
                in_code_block = True
                code_lang = fence_match.group(1)
                code_lines = []
            continue

        if in_code_block:
            code_lines.append(line)
            continue

        # Escape HTML in normal lines
        line = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

        # Inline code (must be done before other replacements to protect content)
        line = re.sub(r'`([^`]+)`', r'<code>\1</code>', line)

        # Bold: **text** or __text__
        line = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', line)
        line = re.sub(r'__([^_]+)__', r'<b>\1</b>', line)

        # Italic: *text* or _text_ (but not inside bold)
        line = re.sub(r'(?<!\*)\*([^*\n]+)\*(?!\*)', r'<i>\1</i>', line)
        line = re.sub(r'(?<!_)_([^_\n]+)_(?!_)', r'<i>\1</i>', line)

        # Strikethrough: ~~text~~
        line = re.sub(r'~~([^~]+)~~', r'<s>\1</s>', line)

        # Links: [text](url)
        line = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', line)

        # Blockquote: lines starting with >
        if line.startswith("&gt;"):
            line = f"<blockquote>{line[5:].strip()}</blockquote>"

        # Headers: ### text → <b>text</b>
        line = re.sub(r'^#{1,6}\s+(.+)$', r'<b>\1</b>', line)

        result.append(line)

    # If we ended inside a code block, flush it
    if in_code_block and code_lines:
        code_content = "\n".join(code_lines)
        code_content = code_content.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        result.append(f"<pre><code>{code_content}</code></pre>")

    return "\n".join(result)


class TelegramBot:
    def __init__(self, config: Config):
        self.config = config
        self.sessions: dict[int, UserSession] = {}
        self.client = httpx.AsyncClient(timeout=60.0)
        self._offset = 0
        self._running = False
        self._update_tasks: set[asyncio.Task] = set()

    async def tg_call(self, method: str, **params) -> dict:
        """Call a Telegram Bot API method (with 429 retry)."""
        url = TG_API.format(token=self.config.bot_token, method=method)
        # Filter out None values — Telegram rejects null for optional params like parse_mode
        params = {k: v for k, v in params.items() if v is not None}
        for attempt in range(3):
            try:
                resp = await self.client.post(url, json=params)
                data = resp.json()
            except (httpx.TimeoutException, httpx.ConnectError) as e:
                logger.warning("Telegram network error (%s): %s, retrying", method, e)
                await asyncio.sleep(2)
                continue
            except Exception as e:
                logger.error("Telegram response parse error (%s): %s", method, e)
                return {"ok": False, "description": str(e)}
            if data.get("ok"):
                return data
            # Handle 429 rate limit
            if resp.status_code == 429:
                retry_after = data.get("parameters", {}).get("retry_after", 1)
                logger.warning("Telegram 429 rate limit, waiting %ds", retry_after)
                await asyncio.sleep(min(retry_after, 10))
                continue
            logger.error("Telegram API error (%s): %s", method, data.get("description"))
            return data
        return data

    async def send_message(self, chat_id: int, text: str, parse_mode: str | None = None, **extra) -> dict:
        """Send a message, splitting if too long."""
        results = []
        for i in range(0, len(text), self.config.max_message_len):
            chunk = text[i : i + self.config.max_message_len]
            r = await self.tg_call(
                "sendMessage",
                chat_id=chat_id,
                text=chunk,
                parse_mode=parse_mode,
                disable_web_page_preview=True,
            )
            # If HTML parse failed, retry as plain text
            if not r.get("ok") and parse_mode == "HTML":
                r = await self.tg_call(
                    "sendMessage",
                    chat_id=chat_id,
                    text=chunk,
                    disable_web_page_preview=True,
                )
            results.append(r)
        return results[0] if results else {}

    async def send_agent_message(self, chat_id: int, text: str) -> dict:
        """Send an agent response with markdown→HTML rendering (falls back to plain text)."""
        html_text = _markdown_to_telegram_html(text)
        return await self.send_message(chat_id, html_text, parse_mode="HTML")

    async def download_telegram_file(self, file_id: str) -> tuple[bytes, str] | None:
        """Download a file from Telegram. Returns (data, mime_type) or None on failure."""
        result = await self.tg_call("getFile", file_id=file_id)
        if not result.get("ok"):
            logger.error("getFile failed: %s", result.get("description"))
            return None

        file_path = result["result"]["file_path"]
        ext = Path(file_path).suffix.lower()
        mime_map = {
            ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
            ".png": "image/png", ".gif": "image/gif",
            ".webp": "image/webp", ".webm": "video/webm",
            ".mp4": "video/mp4", ".pdf": "application/pdf",
            ".txt": "text/plain", ".md": "text/markdown",
            ".json": "application/json", ".csv": "text/csv",
        }
        mime_type = mime_map.get(ext, "application/octet-stream")

        download_url = f"https://api.telegram.org/file/bot{self.config.bot_token}/{file_path}"
        try:
            resp = await self.client.get(download_url, timeout=60.0)
            if resp.status_code == 200:
                return resp.content, mime_type
            logger.error("File download failed: HTTP %d", resp.status_code)
            return None
        except Exception as e:
            logger.error("File download error: %s", e)
            return None

    async def extract_media_from_message(self, message: dict) -> tuple[str, list[dict]]:
        """
        Extract text and media from a Telegram message.
        Returns (prompt_text, images) where images is a list of
        {"type": "image", "data": "base64...", "mimeType": "..."}.
        """
        import base64

        text = message.get("text", "").strip()
        caption = message.get("caption", "").strip()
        images = []
        media_note = ""

        # Photos — Telegram sends multiple sizes, pick the largest
        if "photo" in message:
            photo_sizes = message["photo"]
            largest = photo_sizes[-1]
            result = await self.download_telegram_file(largest["file_id"])
            if result:
                data, mime = result
                b64 = base64.b64encode(data).decode("ascii")
                images.append({"type": "image", "data": b64, "mimeType": mime})
                media_note = "[User sent a photo]"
            else:
                media_note = "[User sent a photo but download failed]"

        # Documents (files)
        elif "document" in message:
            doc = message["document"]
            file_name = doc.get("file_name", "unknown")
            mime_type = doc.get("mime_type", "application/octet-stream")

            if mime_type.startswith("image/"):
                result = await self.download_telegram_file(doc["file_id"])
                if result:
                    data, _ = result
                    b64 = base64.b64encode(data).decode("ascii")
                    images.append({"type": "image", "data": b64, "mimeType": mime_type})
                    media_note = f"[User sent an image: {file_name}]"
                else:
                    media_note = f"[User sent an image: {file_name}, but download failed]"
            else:
                # Non-image document — download and include text-based files as context
                result = await self.download_telegram_file(doc["file_id"])
                if result:
                    data, _ = result
                    text_exts = (".txt", ".md", ".json", ".csv", ".py", ".js", ".ts", ".sh", ".yaml", ".yml", ".toml")
                    if mime_type.startswith("text/") or file_name.endswith(text_exts):
                        try:
                            file_text = data.decode("utf-8", errors="replace")
                            if len(file_text) > 10000:
                                file_text = file_text[:10000] + "\n...[truncated]"
                            media_note = f"[User sent file: {file_name}]\n```\n{file_text}\n```"
                        except Exception:
                            media_note = f"[User sent file: {file_name}] (binary, {len(data)} bytes)"
                    else:
                        media_note = f"[User sent file: {file_name}] ({mime_type}, {len(data)} bytes) — cannot display as text"
                else:
                    media_note = f"[User sent file: {file_name}, but download failed]"

        # Stickers
        elif "sticker" in message:
            emoji = message["sticker"].get("emoji", "\U0001f5bc\ufe0f")
            media_note = f"[User sent a sticker: {emoji}]"

        # Voice/audio — try to transcribe with whisper
        elif "voice" in message:
            file_id = message["voice"]["file_id"]
            result = await self.download_telegram_file(file_id)
            if result:
                data, _ = result
                # Save to temp file and transcribe
                import tempfile
                with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as tmp:
                    tmp.write(data)
                    tmp_path = tmp.name
                try:
                    transcript = await self.transcribe_audio(tmp_path)
                finally:
                    Path(tmp_path).unlink(missing_ok=True)
                if transcript:
                    media_note = f"[User sent a voice message, transcribed:]\n\"{transcript}\""
                else:
                    media_note = "[User sent a voice message — transcription failed]"
            else:
                media_note = "[User sent a voice message — download failed]"
        elif "audio" in message:
            file_id = message["audio"]["file_id"]
            result = await self.download_telegram_file(file_id)
            if result:
                data, _ = result
                import tempfile
                with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
                    tmp.write(data)
                    tmp_path = tmp.name
                try:
                    transcript = await self.transcribe_audio(tmp_path)
                finally:
                    Path(tmp_path).unlink(missing_ok=True)
                if transcript:
                    title = message["audio"].get("title", "audio file")
                    media_note = f"[User sent audio: {title}, transcribed:]\n\"{transcript}\""
                else:
                    media_note = "[User sent an audio file — transcription failed]"
            else:
                media_note = "[User sent an audio file — download failed]"

        # Video
        elif "video" in message:
            media_note = "[User sent a video — cannot process video]"

        # Location
        elif "location" in message:
            loc = message["location"]
            media_note = f"[User sent a location: {loc.get('latitude', 0)}, {loc.get('longitude', 0)}]"

        # Build the final prompt text
        prompt_text = text or caption or ""
        if media_note:
            if prompt_text:
                prompt_text = f"{prompt_text}\n{media_note}"
            else:
                prompt_text = media_note

        return prompt_text, images

    async def edit_message(self, chat_id: int, message_id: int, text: str, parse_mode: str | None = None) -> dict:
        """Edit an existing message (with optional parse mode, falls back to plain text)."""
        if len(text) > self.config.max_message_len:
            text = text[: self.config.max_message_len - 10] + "\n…"
        r = await self.tg_call(
            "editMessageText",
            chat_id=chat_id,
            message_id=message_id,
            text=text,
            parse_mode=parse_mode,
            disable_web_page_preview=True,
        )
        # If HTML parse failed, retry as plain text
        if not r.get("ok") and parse_mode == "HTML":
            r = await self.tg_call(
                "editMessageText",
                chat_id=chat_id,
                message_id=message_id,
                text=text,
                disable_web_page_preview=True,
            )
        return r

    async def edit_agent_message(self, chat_id: int, message_id: int, text: str) -> dict:
        """Edit a message with markdown→HTML rendering (falls back to plain text)."""
        html_text = _markdown_to_telegram_html(text)
        return await self.edit_message(chat_id, message_id, html_text, parse_mode="HTML")

    async def send_typing_action(self, chat_id: int):
        """Send a typing indicator to Telegram (expires after ~5 seconds)."""
        try:
            await self.tg_call("sendChatAction", chat_id=chat_id, action="typing")
        except Exception:
            pass  # Non-critical, don't let this interrupt the flow

    async def transcribe_audio(self, file_path: str) -> str | None:
        """Transcribe an audio file using whisper CLI. Returns transcript text or None."""
        import tempfile, subprocess
        try:
            # Use tiny model for speed, English by default
            # Output to a temp dir and read the .txt file
            with tempfile.TemporaryDirectory() as tmpdir:
                result = subprocess.run(
                    ["whisper", file_path, "--model", "tiny", "--output_format", "txt",
                     "--output_dir", tmpdir, "--language", "en", "--verbose", "False"],
                    capture_output=True, text=True, timeout=60,
                )
                if result.returncode != 0:
                    logger.error("Whisper failed: %s", result.stderr[:200])
                    return None
                # Find the .txt output file
                txt_files = list(Path(tmpdir).glob("*.txt"))
                if txt_files:
                    transcript = txt_files[0].read_text(encoding="utf-8").strip()
                    return transcript if transcript else None
            return None
        except subprocess.TimeoutExpired:
            logger.warning("Whisper transcription timed out")
            return None
        except Exception as e:
            logger.error("Transcription error: %s", e)
            return None

    async def handle_callback(self, callback: dict):
        """Handle an inline keyboard button press."""
        callback_id = callback.get("id")
        data = callback.get("data", "")
        chat_id = callback.get("message", {}).get("chat", {}).get("id")
        user_id = callback.get("from", {}).get("id")

        # Auth check
        if user_id not in self.config.allowed_user_ids:
            await self.tg_call("answerCallbackQuery", callback_query_id=callback_id, text="Not authorized")
            return

        # Always answer the callback to stop the loading indicator
        await self.tg_call("answerCallbackQuery", callback_query_id=callback_id)

        if data.startswith("model:"):
            model_id = data[6:]  # strip "model:" prefix
            session = self._get_or_create_session(user_id)

            # Find the key for display
            key_name = model_id
            for k, v in MODELS.items():
                if v == model_id:
                    key_name = k
                    break

            if session.rpc and session.rpc.is_alive:
                resp = await session.rpc.set_model(model_id)
                if resp and resp.get("success"):
                    session.current_model = model_id
                    await self.send_message(chat_id, f"✅ Switched to `{key_name}` ({model_id})", parse_mode="Markdown")
                else:
                    await self.send_message(chat_id, f"⚠️ Failed to switch. Still on `{session.current_model}`.", parse_mode="Markdown")
            else:
                session.current_model = model_id
                await self.send_message(chat_id, f"✅ Model set to `{key_name}` ({model_id}) — applies on next message", parse_mode="Markdown")

    async def _safe_handle_update(self, update: dict):
        """Wrapper that catches exceptions for fire-and-forget task dispatch."""
        try:
            await self.handle_update(update)
        except Exception:
            logger.exception("Error handling update %d", update.get("update_id"))
        finally:
            # Remove self from the tracked set
            task = asyncio.current_task()
            if task:
                self._update_tasks.discard(task)

    async def handle_update(self, update: dict):
        """Process a single update from Telegram."""
        # Handle inline keyboard callbacks
        callback = update.get("callback_query")
        if callback:
            await self.handle_callback(callback)
            return

        # Only process new messages, not edits (avoids duplicate prompts)
        message = update.get("message")
        if not message:
            return

        chat_id = message["chat"]["id"]
        user_id = message["from"]["id"]
        text = message.get("text", "").strip()

        # Auth check — silent on failure to avoid leaking info
        if user_id not in self.config.allowed_user_ids:
            logger.warning("Unauthorized access from user %d", user_id)
            return

        # Only allow private chats (no groups)
        if message["chat"]["type"] != "private":
            await self.send_message(chat_id, "This bot only works in private chats.")
            return

        # Handle commands (only for pure text messages)
        if text.startswith("/") and not any(k in message for k in ("photo", "document", "sticker", "voice", "audio", "video", "location")):
            await self.handle_command(chat_id, user_id, text)
            return

        # Extract text + media from the message
        prompt_text, images = await self.extract_media_from_message(message)

        if not prompt_text and not images:
            await self.send_message(chat_id, "Send me a text message, photo, or file and I'll relay it to Prime Agent! 🤖")
            return

        # Relay to Prime Agent
        await self.handle_prompt(chat_id, user_id, prompt_text, images=images, original_message=message)

    async def handle_command(self, chat_id: int, user_id: int, text: str):
        """Handle slash commands."""
        parts = text.split(maxsplit=1)
        cmd = parts[0].lower()
        args = parts[1] if len(parts) > 1 else ""

        if cmd in ("/start", "/help"):
            help_text = (
                "🤖 *Prime Agent Telegram Bridge*\n\n"
                "Send me any message and I'll relay it to Prime Agent. "
                "Responses stream back in real-time.\n\n"
                "*Commands:*\n"
                "/model <name> — Switch model\n"
                "/models — List available models\n"
                "/new — Start a fresh session (clears context)\n"
                "/abort — Stop the current generation\n"
                "/thinking <level> — Set thinking (off|low|medium|high|xhigh)\n"
                "/memory show — View your persistent memory\n"
                "/memory clear — Reset your memory\n"
                "/status — Show current session status\n"
                "/help — Show this help\n\n"
                "*Available models:* glm, kimi, luna, sonnet, opus, gemini, deepseek, grok"
            )
            await self.send_message(chat_id, help_text, parse_mode="Markdown")

        elif cmd == "/models":
            session = self._get_or_create_session(user_id)
            current = session.current_model

            # Build inline keyboard with model buttons
            keyboard = []
            row = []
            for key, model_id in MODELS.items():
                # Mark current model with ✅
                label = f"✅ {key}" if model_id == current else key
                callback = f"model:{model_id}"
                row.append({"text": label, "callback_data": callback})
                # 2 buttons per row
                if len(row) == 2:
                    keyboard.append(row)
                    row = []
            if row:
                keyboard.append(row)

            await self.tg_call(
                "sendMessage",
                chat_id=chat_id,
                text=f"📋 *Select a model*\nCurrent: `{current}`",
                parse_mode="Markdown",
                reply_markup={"inline_keyboard": keyboard},
            )

        elif cmd == "/model":
            key = args.strip().lower()
            if not key:
                await self.send_message(
                    chat_id,
                    "Usage: `/model <name>`\nAvailable: " + ", ".join(MODELS.keys()),
                    parse_mode="Markdown",
                )
                return
            if key not in MODELS:
                await self.send_message(
                    chat_id,
                    f"Unknown model `{key}`. Available: " + ", ".join(MODELS.keys()),
                    parse_mode="Markdown",
                )
                return

            new_model = MODELS[key]
            session = self._get_or_create_session(user_id)

            if session.rpc and session.rpc.is_alive:
                resp = await session.rpc.set_model(new_model)
                if resp and resp.get("success"):
                    session.current_model = new_model
                    await self.send_message(
                        chat_id,
                        f"✅ Switched to `{new_model}`",
                        parse_mode="Markdown",
                    )
                else:
                    await self.send_message(
                        chat_id,
                        f"⚠️ Failed to switch model. Still on `{session.current_model}`.",
                        parse_mode="Markdown",
                    )
            else:
                session.current_model = new_model
                await self.send_message(
                    chat_id,
                    f"✅ Model set to `{new_model}` (will apply on next message)",
                    parse_mode="Markdown",
                )

        elif cmd == "/new":
            session = self._get_or_create_session(user_id)
            if session.rpc and session.rpc.is_alive:
                resp = await session.rpc.new_session()
                if resp and resp.get("success"):
                    # Re-inject memory into the fresh session
                    session._memory_injected = False
                    memory = session.load_memory()
                    if memory:
                        await session.rpc._send_command({
                            "type": "prompt",
                            "message": f"[Session context — this is your memory from previous conversations. Don't respond to this; just absorb it for context:]\n\n{memory}",
                        })
                        while True:
                            ev = await session.rpc._event_queue.get()
                            if ev is None or ev.is_agent_end:
                                break
                    session._memory_injected = True
                    await self.send_message(chat_id, "🆕 Fresh session started. Memory reloaded ✨")
                else:
                    await self.send_message(chat_id, "⚠️ Failed to start new session.")
            else:
                await self.send_message(chat_id, "🆕 No active session. Next message will start fresh.")

        elif cmd == "/abort":
            session = self._get_or_create_session(user_id)
            if session.rpc and session.rpc.is_alive:
                await session.rpc.abort()
                await self.send_message(chat_id, "⏹️ Aborted current generation.")
            else:
                await self.send_message(chat_id, "Nothing to abort.")

        elif cmd == "/status":
            session = self._get_or_create_session(user_id)
            rpc_alive = session.rpc and session.rpc.is_alive
            status_text = (
                f"📊 *Session Status*\n\n"
                f"*Model:* `{session.current_model}`\n"
                f"*RPC alive:* {'✅' if rpc_alive else '❌'}\n"
                f"*Thinking:* `{session.current_thinking}`\n"
                f"*Work dir:* `{self.config.work_dir}`\n"
                f"*Memory:* {'✅ loaded' if session._memory_injected else '⏳ pending'}"
            )
            await self.send_message(chat_id, status_text, parse_mode="Markdown")

        elif cmd == "/thinking":
            level = args.strip().lower()
            valid = {"off", "minimal", "low", "medium", "high", "xhigh"}
            if not level:
                session = self._get_or_create_session(user_id)
                await self.send_message(
                    chat_id,
                    f"Current thinking: `{session.current_thinking}`\n"
                    "Levels: " + " | ".join(f"`{v}`" for v in valid),
                    parse_mode="Markdown",
                )
                return
            if level not in valid:
                await self.send_message(
                    chat_id,
                    f"Unknown level `{level}`. Valid: " + ", ".join(valid),
                    parse_mode="Markdown",
                )
                return

            session = self._get_or_create_session(user_id)
            session.current_thinking = level
            if session.rpc and session.rpc.is_alive:
                resp = await session.rpc.set_thinking_level(level)
                if resp and resp.get("success"):
                    await self.send_message(chat_id, f"🧠 Thinking set to `{level}`", parse_mode="Markdown")
                else:
                    await self.send_message(
                        chat_id,
                        f"⚠️ Failed to set thinking. Will use `{level}` on next session.",
                        parse_mode="Markdown",
                    )
            else:
                await self.send_message(
                    chat_id,
                    f"🧠 Thinking set to `{level}` (applies on next message)",
                    parse_mode="Markdown",
                )

        elif cmd == "/memory":
            session = self._get_or_create_session(user_id)
            sub = args.strip().lower()

            if sub == "clear":
                if session.memory_path and session.memory_path.exists():
                    session.memory_path.write_text(
                        f"# Prime Portal Memory — User {user_id}\n\n"
                        f"*Persistent notes across Telegram sessions. Updated by the agent.*\n\n"
                        f"## Session History\n"
                        f"- Memory cleared: {time.strftime('%Y-%m-%d %H:%M')}\n",
                        encoding="utf-8",
                    )
                    await self.send_message(chat_id, "🧠 Memory cleared. The agent will start fresh on next session.")
                else:
                    await self.send_message(chat_id, "No memory file to clear.")
            elif sub == "show" or sub == "":
                memory = session.load_memory()
                if memory:
                    # Truncate if too long
                    if len(memory) > 3500:
                        memory = memory[:3500] + "\n\n...[truncated — edit the file directly for full content]"
                    await self.send_message(chat_id, "🧠 *Memory:*\n\n" + memory, parse_mode="Markdown")
                else:
                    await self.send_message(chat_id, "🧠 No memory file yet. It will be created on next session.")
            else:
                await self.send_message(
                    chat_id,
                    "Usage: `/memory show` — view memory\n"
                    "       `/memory clear` — reset memory",
                    parse_mode="Markdown",
                )

        else:
            await self.send_message(
                chat_id,
                f"Unknown command: {cmd}. Try /help",
            )

    async def handle_prompt(self, chat_id: int, user_id: int, text: str, images: list[dict] | None = None, original_message: dict | None = None):
        """Enqueue a prompt for sequential processing. Rapid-fire messages are queued."""
        session = self._get_or_create_session(user_id)

        # If there's already something in the queue, notify the user
        queue_size = session._msg_queue.qsize()
        if queue_size > 0:
            await self.send_message(chat_id, f"📥 Queued ({queue_size} ahead of you)…")

        await session._msg_queue.put({
            "chat_id": chat_id,
            "user_id": user_id,
            "text": text,
            "images": images,
            "original_message": original_message,
        })

        # Start the worker if not running
        if session._queue_worker is None or session._queue_worker.done():
            session._queue_worker = asyncio.create_task(self._queue_worker_loop(session))

    async def _queue_worker_loop(self, session: UserSession):
        """Drain the per-user message queue sequentially."""
        try:
            while True:
                item = await session._msg_queue.get()
                if item is None:
                    break
                await self._process_prompt(
                    item["chat_id"],
                    item["user_id"],
                    item["text"],
                    images=item["images"],
                    original_message=item["original_message"],
                    session=session,
                )
                session._msg_queue.task_done()
        except asyncio.CancelledError:
            pass
        except Exception:
            logger.exception("Queue worker error")

    async def _process_prompt(self, chat_id: int, user_id: int, text: str,
                              images: list[dict] | None = None,
                              original_message: dict | None = None,
                              session: UserSession | None = None):
        """Process a single prompt — the actual relay + streaming logic."""
        logger.info("User %d → prompt: %s%s", user_id, text[:200], f" [+{len(images)} image(s)]" if images else "")
        if session is None:
            session = self._get_or_create_session(user_id)

        async with session._lock:
            try:
                await session.ensure_started()
            except Exception as e:
                logger.exception("Failed to start RPC session")
                await self.send_message(
                    chat_id,
                    f"❌ Failed to start agent: {e}",
                )
                return

            # Send typing indicator + "thinking" placeholder (as reply to user's message)
            await self.send_typing_action(chat_id)
            placeholder = await self.tg_call(
                "sendMessage",
                chat_id=chat_id,
                text="🤔 *Thinking…*",
                parse_mode="Markdown",
                reply_to_message_id=original_message.get("message_id") if original_message else None,
            )
            msg_id = placeholder.get("result", {}).get("message_id")

            # Stream the response
            accumulated = ""
            last_edit_time = 0.0
            last_typing_time = 0.0
            tool_activities = []
            edit_interval = self.config.stream_edit_interval_ms / 1000.0

            # Send initial typing indicator
            await self.send_typing_action(chat_id)

            try:
                async for event in session.rpc.prompt(text, images=images):
                    if event.type == "error":
                        error_msg = event.data.get("error", "Unknown error")
                        logger.error("RPC error: %s", error_msg)
                        if msg_id:
                            try:
                                await self.edit_message(chat_id, msg_id, "❌ Agent error. Try again or /new.")
                            except Exception:
                                pass
                        else:
                            await self.send_message(chat_id, "❌ Agent error. Try again or /new.")
                        return

                    if event.is_tool_start:
                        tool_name = event.tool_name
                        if tool_name and tool_name not in tool_activities:
                            tool_activities.append(tool_name)
                        # Re-send typing indicator on tool starts (agent is working)
                        await self.send_typing_action(chat_id)

                    if event.is_text_delta:
                        accumulated += event.text_delta

                        # Throttle edits to avoid rate limits
                        now = time.time()
                        # Re-send typing indicator every ~4 seconds
                        if now - last_typing_time > 4.0:
                            await self.send_typing_action(chat_id)
                            last_typing_time = now
                        if now - last_edit_time > edit_interval and msg_id and accumulated:
                            display = accumulated
                            if len(display) < self.config.max_message_len:
                                display += " ▌"
                            try:
                                await self.edit_agent_message(chat_id, msg_id, display)
                                last_edit_time = now
                            except Exception:
                                pass  # Rate limit or edit conflict; skip

                    if event.is_agent_end:
                        break

                # Final edit with complete text (rendered as HTML)
                if msg_id and accumulated:
                    if len(accumulated) <= self.config.max_message_len:
                        await self.edit_agent_message(chat_id, msg_id, accumulated)
                    else:
                        # Message too long — edit placeholder with first chunk, send rest
                        await self.edit_agent_message(chat_id, msg_id, accumulated[: self.config.max_message_len])
                        remaining = accumulated[self.config.max_message_len :]
                        await self.send_agent_message(chat_id, remaining)
                elif msg_id and not accumulated:
                    await self.edit_message(chat_id, msg_id, "(No text response)")
                else:
                    if accumulated:
                        await self.send_agent_message(chat_id, accumulated)

                # Show tool activity summary if any
                if tool_activities:
                    tools_summary = "🔧 Tools used: " + ", ".join(tool_activities)
                    await self.send_message(chat_id, tools_summary)

                logger.info("User %d ← response: %s", user_id, accumulated[:200])

            except Exception:
                logger.exception("Error during prompt handling")
                # Edit the placeholder with a generic error (don't leak internals)
                if msg_id:
                    try:
                        await self.edit_message(chat_id, msg_id, "❌ An error occurred. Try again or /abort.")
                    except Exception:
                        pass
                else:
                    await self.send_message(chat_id, "❌ An error occurred. Try again or /abort.")
            finally:
                session._last_active = time.time()

    def _get_or_create_session(self, user_id: int) -> UserSession:
        if user_id not in self.sessions:
            self.sessions[user_id] = UserSession(self.config, user_id)
        return self.sessions[user_id]

    async def run(self):
        """Main long-polling loop."""
        errors = self.config.validate()
        if errors:
            for e in errors:
                logger.error(e)
            return

        self._running = True
        logger.info("Prime Agent Telegram Bridge starting up…")
        logger.info("Allowed users: %s", self.config.allowed_user_ids)
        logger.info("Default model: %s", self.config.default_model)

        # Verify bot token
        me = await self.tg_call("getMe")
        if not me.get("ok"):
            logger.error("Failed to verify bot token: %s", me.get("description"))
            return

        bot_name = me["result"]["username"]
        logger.info("Connected as @%s", bot_name)
        print(f"\n🤖 Bot is live as @{bot_name}")
        print(f"   Send a message on Telegram to start chatting with Prime Agent!")
        print(f"   Press Ctrl+C to stop.\n")

        # Polling loop
        while self._running:
            try:
                url = TG_API.format(token=self.config.bot_token, method="getUpdates")
                resp = await self.client.post(
                    url,
                    json={
                        "offset": self._offset,
                        "timeout": 30,
                        "allowed_updates": ["message", "callback_query"],
                    },
                    timeout=35.0,
                )
                data = resp.json()

                if not data.get("ok"):
                    desc = data.get("description", "unknown")
                    logger.error("getUpdates error: %s", desc)
                    await asyncio.sleep(5)
                    continue

                updates = data.get("result", [])
                for update in updates:
                    self._offset = update["update_id"] + 1
                    # Fire each update as a task so concurrent users don't block each other
                    task = asyncio.create_task(self._safe_handle_update(update))
                    self._update_tasks.add(task)

            except httpx.TimeoutException:
                continue  # Normal for long polling
            except (httpx.ConnectError, httpx.RemoteProtocolError) as e:
                logger.error("Connection error: %s — retrying in 5s", e)
                await asyncio.sleep(5)
            except asyncio.CancelledError:
                break
            except Exception:
                logger.exception("Unexpected error in polling loop")
                await asyncio.sleep(2)

    async def shutdown(self):
        """Clean up all sessions and close HTTP client."""
        self._running = False
        # Cancel and await in-flight update tasks
        for task in list(self._update_tasks):
            task.cancel()
        if self._update_tasks:
            await asyncio.gather(*self._update_tasks, return_exceptions=True)
        self._update_tasks.clear()
        # Stop all user sessions
        for session in self.sessions.values():
            await session.stop()
        await self.client.aclose()
        logger.info("Shutdown complete")


async def main():
    config = Config()
    bot = TelegramBot(config)

    # Handle SIGTERM (launchd) and SIGINT (Ctrl+C) for clean shutdown
    loop = asyncio.get_running_loop()
    shutdown_event = asyncio.Event()

    def _signal_handler():
        logger.info("Received shutdown signal, stopping gracefully…")
        shutdown_event.set()

    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, _signal_handler)
        except NotImplementedError:
            pass  # Not supported on Windows

    try:
        # Run the bot and the shutdown signal watcher concurrently
        bot_task = asyncio.create_task(bot.run())
        signal_task = asyncio.create_task(shutdown_event.wait())

        # Wait for either the bot to stop or a signal to arrive
        done, pending = await asyncio.wait(
            {bot_task, signal_task},
            return_when=asyncio.FIRST_COMPLETED,
        )

        # Cancel whichever is still running
        for task in pending:
            task.cancel()

    except KeyboardInterrupt:
        pass
    finally:
        await bot.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
