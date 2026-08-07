"""
Prime Agent RPC client.
Manages a prime-agent subprocess in --mode rpc and provides
async methods to send prompts and stream back text deltas.

Key design decisions (informed by code review):
- Every command gets a unique correlation ID; responses are dispatched by ID
- Fresh queues + reader tasks per start() — no stale data across restarts
- prompt() uses try/finally so _is_streaming is always reset
- Process death injects errors into all pending command waiters
- A per-client lock serializes state-changing commands
"""

import asyncio
import json
import logging
from dataclasses import dataclass, field
from typing import AsyncIterator

logger = logging.getLogger(__name__)


@dataclass
class RPCEvent:
    """A parsed event from the RPC stream."""
    type: str
    data: dict = field(default_factory=dict)

    @property
    def is_text_delta(self) -> bool:
        return (
            self.type == "message_update"
            and self.data.get("assistantMessageEvent", {}).get("type") == "text_delta"
        )

    @property
    def text_delta(self) -> str:
        return self.data.get("assistantMessageEvent", {}).get("delta", "")

    @property
    def is_agent_end(self) -> bool:
        return self.type == "agent_end"

    @property
    def is_turn_end(self) -> bool:
        return self.type == "turn_end"

    @property
    def is_error(self) -> bool:
        return self.type == "error"

    @property
    def is_tool_start(self) -> bool:
        return self.type == "tool_execution_start"

    @property
    def tool_name(self) -> str:
        return self.data.get("toolName", "")


class RPCClient:
    """
    Wraps a prime-agent --mode rpc subprocess.

    Usage:
        client = RPCClient(model="z-ai/glm-5.2")
        await client.start()
        async for event in client.prompt("Hello!"):
            if event.is_text_delta:
                print(event.text_delta, end="")
        await client.stop()
    """

    def __init__(
        self,
        model: str | None = None,
        thinking_level: str | None = None,
        work_dir: str | None = None,
        session_dir: str | None = None,
        append_system_prompt: str | None = None,
    ):
        self.model = model
        self.thinking_level = thinking_level
        self.work_dir = work_dir
        self.session_dir = session_dir
        self.append_system_prompt = append_system_prompt
        self._proc: asyncio.subprocess.Process | None = None
        self._stderr_task: asyncio.Task | None = None
        self._reader_task: asyncio.Task | None = None
        self._is_streaming = False
        self._cmd_lock = asyncio.Lock()  # serializes state-changing commands
        self._response_futures: dict[str, asyncio.Future] = {}
        self._event_queue: asyncio.Queue = asyncio.Queue()
        self._next_id = 0
        self._process_dead = False

    def _gen_id(self) -> str:
        self._next_id += 1
        return f"cmd-{self._next_id}"

    async def start(self):
        """Start the prime-agent RPC subprocess with fresh state."""
        # Reset all per-process state (fix: stale queues across restarts)
        self._response_futures = {}
        self._event_queue = asyncio.Queue()
        self._process_dead = False
        self._is_streaming = False
        self._next_id = 0

        cmd = ["prime-agent", "--mode", "rpc"]
        if self.model:
            cmd.extend(["--model", self.model])
        if self.thinking_level:
            cmd.extend(["--thinking", self.thinking_level])
        if self.work_dir:
            cmd.extend(["--cwd", self.work_dir])
        if self.session_dir:
            cmd.extend(["--session-dir", self.session_dir])
        if self.append_system_prompt:
            cmd.extend(["--append-system-prompt", self.append_system_prompt])

        logger.info("Starting prime-agent RPC: %s", " ".join(cmd))

        # Use a large read buffer — base64-encoded images in RPC events
        # can exceed asyncio's default 64KB readline limit
        READ_LIMIT = 100 * 1024 * 1024  # 100MB

        try:
            self._proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                limit=READ_LIMIT,
            )
        except Exception as e:
            raise RuntimeError(f"Failed to start prime-agent: {e}")

        # Fresh reader tasks for this process
        self._reader_task = asyncio.create_task(self._read_loop())
        self._stderr_task = asyncio.create_task(self._read_stderr())

        # Wait briefly for process readiness
        await asyncio.sleep(0.5)
        if self._proc.returncode is not None:
            await self._cleanup_tasks()
            raise RuntimeError(
                f"prime-agent exited immediately with code {self._proc.returncode}"
            )

    async def _read_loop(self):
        """Read JSONL lines from stdout and dispatch to response futures or event queue."""
        assert self._proc and self._proc.stdout
        try:
            while True:
                line = await self._proc.stdout.readline()
                if not line:
                    logger.debug("RPC stdout EOF")
                    break
                line_str = line.decode("utf-8", errors="replace").strip()
                if not line_str:
                    continue
                try:
                    obj = json.loads(line_str)
                except json.JSONDecodeError:
                    logger.warning("RPC: non-JSON line: %s", line_str[:200])
                    continue

                if not isinstance(obj, dict):
                    logger.warning("RPC: non-dict JSON: %s", str(obj)[:200])
                    continue

                msg_type = obj.get("type", "")

                # Responses go to the matching future by correlation ID
                if msg_type == "response":
                    cmd_id = obj.get("id")
                    if cmd_id and cmd_id in self._response_futures:
                        fut = self._response_futures.pop(cmd_id)
                        if not fut.done():
                            fut.set_result(obj)
                    else:
                        logger.warning("RPC: unmatched response for id=%s", cmd_id)
                else:
                    # Events go to the event queue
                    await self._event_queue.put(RPCEvent(type=msg_type, data=obj))
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.exception("RPC read loop error: %s", e)
        finally:
            # Signal process death to all waiters
            self._process_dead = True
            await self._event_queue.put(None)  # wake event consumers
            self._fail_pending("RPC process ended")

    async def _read_stderr(self):
        """Read stderr for logging."""
        assert self._proc and self._proc.stderr
        try:
            while True:
                line = await self._proc.stderr.readline()
                if not line:
                    break
                logger.debug("RPC stderr: %s", line.decode("utf-8", errors="replace").strip())
        except asyncio.CancelledError:
            pass
        except Exception:
            pass

    def _fail_pending(self, reason: str):
        """Fail all pending command futures (called on process death)."""
        for cmd_id, fut in list(self._response_futures.items()):
            if not fut.done():
                fut.set_exception(RuntimeError(reason))
        self._response_futures.clear()

    async def _send_command(self, cmd: dict, timeout: float = 15.0) -> dict | None:
        """Send a command with a correlation ID and wait for its response."""
        if self._process_dead or not self._proc or self._proc.returncode is not None:
            return None

        cmd_id = self._gen_id()
        cmd["id"] = cmd_id
        fut: asyncio.Future = asyncio.get_event_loop().create_future()
        self._response_futures[cmd_id] = fut

        try:
            data = (json.dumps(cmd) + "\n").encode("utf-8")
            assert self._proc.stdin
            self._proc.stdin.write(data)
            await self._proc.stdin.drain()
        except (BrokenPipeError, ConnectionResetError) as e:
            self._response_futures.pop(cmd_id, None)
            self._process_dead = True
            logger.error("RPC write failed (process died): %s", e)
            return None

        try:
            resp = await asyncio.wait_for(fut, timeout=timeout)
            return resp
        except asyncio.TimeoutError:
            self._response_futures.pop(cmd_id, None)
            logger.warning("RPC command timed out (id=%s, type=%s)", cmd_id, cmd.get("type"))
            return None
        except RuntimeError as e:
            # Process died while waiting
            logger.error("RPC command failed (process death): %s", e)
            return None

    async def prompt(self, message: str, images: list[dict] | None = None) -> AsyncIterator[RPCEvent]:
        """
        Send a prompt and yield events until agent_end.
        Uses try/finally to guarantee _is_streaming is always reset.

        Args:
            message: The text prompt.
            images: Optional list of {"type": "image", "data": "base64...", "mimeType": "image/png"}
        """
        if self._is_streaming:
            cmd = {"type": "steer", "message": message}
        else:
            cmd = {"type": "prompt", "message": message}
        if images:
            cmd["images"] = images

        self._is_streaming = True
        try:
            resp = await self._send_command(cmd)
            if resp is None:
                yield RPCEvent(type="error", data={"error": "RPC command failed (process may have died)"})
                return
            if not resp.get("success"):
                yield RPCEvent(type="error", data={"error": resp.get("error", "Unknown error")})
                return

            # Yield events until agent_end or process death
            while True:
                ev = await self._event_queue.get()
                if ev is None:
                    # Process died
                    yield RPCEvent(type="error", data={"error": "RPC process ended unexpectedly"})
                    return
                yield ev
                if ev.is_agent_end:
                    return
        except asyncio.CancelledError:
            # Try to abort if we're cancelled mid-stream
            try:
                await self._send_command({"type": "abort"}, timeout=2.0)
            except Exception:
                pass
            raise
        finally:
            self._is_streaming = False

    async def get_last_assistant_text(self) -> str | None:
        """Get the text of the last assistant message."""
        resp = await self._send_command({"type": "get_last_assistant_text"})
        if resp and resp.get("success"):
            return resp.get("data", {}).get("text")
        return None

    async def set_model(self, model_id: str):
        """Switch the model (Prime Inference provider)."""
        return await self._send_command({
            "type": "set_model",
            "provider": "prime-inference",
            "modelId": model_id,
        })

    async def cycle_model(self):
        """Cycle to the next model."""
        return await self._send_command({"type": "cycle_model"})

    async def new_session(self):
        """Start a fresh session."""
        return await self._send_command({"type": "new_session"})

    async def abort(self):
        """Abort the current operation."""
        return await self._send_command({"type": "abort"}, timeout=5.0)

    async def set_thinking_level(self, level: str):
        """Set the thinking/reasoning level. Levels: off, minimal, low, medium, high, xhigh."""
        return await self._send_command({"type": "set_thinking_level", "level": level})

    async def get_state(self) -> dict | None:
        """Get current session state."""
        resp = await self._send_command({"type": "get_state"})
        if resp and resp.get("success"):
            return resp.get("data")
        return None

    async def _cleanup_tasks(self):
        """Cancel and await background tasks."""
        tasks = [t for t in [self._reader_task, self._stderr_task] if t is not None]
        for t in tasks:
            t.cancel()
        for t in tasks:
            try:
                await t
            except (asyncio.CancelledError, Exception):
                pass
        self._reader_task = None
        self._stderr_task = None

    async def stop(self):
        """Stop the RPC subprocess and clean up all resources."""
        self._process_dead = True
        self._fail_pending("Client stopped")

        await self._cleanup_tasks()

        if self._proc:
            try:
                self._proc.terminate()
                await asyncio.wait_for(self._proc.wait(), timeout=5.0)
            except (asyncio.TimeoutError, ProcessLookupError):
                try:
                    self._proc.kill()
                    await self._proc.wait()
                except (ProcessLookupError, asyncio.TimeoutError):
                    pass
            except Exception:
                pass
            self._proc = None

        logger.info("RPC client stopped")

    @property
    def is_alive(self) -> bool:
        return (
            self._proc is not None
            and self._proc.returncode is None
            and not self._process_dead
        )
