import asyncio
import html
import json
import os
import re
import shutil
import signal
import time
import traceback
from collections import OrderedDict, defaultdict, deque
from contextlib import suppress
from dataclasses import dataclass, field
from pathlib import Path

try:
    import uvloop
    uvloop.install()
except ImportError:
    pass

# Pyrogram client init se pehle single shared event loop
loop = asyncio.new_event_loop()
asyncio.set_event_loop(loop)

import aiohttp
from aiohttp import web
from pyrogram import Client, enums, filters
from pyrogram.errors import FloodWait, MessageNotModified
from pyrogram.types import (
    BotCommand,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

# ================= CONFIG =================
API_ID = 37314366
API_HASH = "bd4c934697e7e91942ac911a5a287b46"
BOT_TOKEN = "9217689066:AAFE4YGyro0KHjshgsv5kNtjuhibnvwbY_o"

# Bot Owner ID (/setrtmp, /setbackup & /restart sirf is ID par chalega)
OWNER_ID = 9199947957

# Primary Telegram RTMP ("Stream With...") — /setrtmp se live badal sakte ho
DEFAULT_RTMP_SERVER = "rtmps://dc5-1.rtmp.t.me/s/"
DEFAULT_RTMP_KEY = "5945022576:78EXt6purLUEhAUcU9qTjA"

# Optional Backup RTMP (primary fail hone par auto-failover; /setbackup se bhi set hoga)
BACKUP_RTMP_SERVER = ""
BACKUP_RTMP_KEY = ""

# GitHub Actions auto-injected vars
GH_TOKEN = (os.environ.get("GH_PAT") or os.environ.get("GITHUB_TOKEN") or "").strip()
GH_REPO = os.environ.get("GITHUB_REPOSITORY", "").strip()
GH_RUN_ID = os.environ.get("GITHUB_RUN_ID", "").strip()
GH_REF = os.environ.get("GITHUB_REF_NAME", "main").strip()

# Zero-Lag, Full 0->100% SSD Cache & Auto-Backup Tuning
STREAM_PORT = 8080
CHUNK_SIZE = 1024 * 1024        # 1 MiB Telegram chunk
MAX_RAM_CHUNKS = 48             # 48 MiB hot RAM LRU cache
MAX_PINNED_CHUNKS = 12          # Header + EOF (moov/Cues) RAM me pinned
MIN_FREE_DISK_MB = 500          # SSD 500 MB se kam bache toh auto RAM-only backup
DISK_CACHE_DIR = Path("/tmp/vc_disk_cache")
MAX_PARALLEL_FETCHES = 4
CHUNK_RETRIES = 5
CHUNK_TIMEOUT = 15.0            # Per-chunk hard timeout (kabhi latkega nahi)
STARTUP_GRACE_SEC = 30.0        # Initial handshake / seek grace window
STALL_TIMEOUT_SEC = 18.0        # 18s freeze par watchdog auto-heal
LAG_SPEED_THRESHOLD = 0.88      # speed < 0.88x lagatar 15s -> auto quality downgrade
LAG_TRIGGER_TICKS = 5           # 5 x 3s = 15s continuous lag
RESTORE_SPEED_MIN = 0.98        # speed >= 0.98x lagatar 2 min -> auto restore original
RESTORE_HEALTHY_TICKS = 40      # 40 x 3s = 120s (2 min) continuous healthy run
RESTORE_MIN_BUFFER_MB = 25      # Restore se pehle kam se kam 25 MB ahead ready ho
MAX_RESTORE_ATTEMPTS = 2        # Anti-flicker limit per movie
DTS_ERROR_THRESHOLD = 8         # Repeated DTS errors -> auto copy->smooth switch
MAX_COPY_BITRATE = 6_500_000    # 6.5 Mbps se upar H.264 auto-smooth mode
CACHE_TTL = 1500                # 25 min cache (Telegram file_ref expiry se pehle)
MAX_CACHE_ITEMS = 120
MAX_AUTO_RECOVER = 5
MAX_QUEUE_SIZE = 15
# ==========================================

bot = Client(
    "vc_movie_bot",
    api_id=API_ID,
    api_hash=API_HASH.strip(),
    bot_token=BOT_TOKEN.strip(),
    parse_mode=enums.ParseMode.HTML,
    max_concurrent_transmissions=MAX_PARALLEL_FETCHES,
    in_memory=True,
)

BOOT_TIME = time.monotonic()
stop_event = asyncio.Event()


# ================= DATA MODEL =================
@dataclass
class StreamSession:
    title: str
    duration_sec: int | None
    duration_str: str
    size: str
    v_codec: str
    v_bitrate: int
    width: int | None
    height: int | None
    quality: str
    requester: str
    stream_url: str
    file_uid: str | None
    source_ref: tuple[int | str, int] | None
    can_copy_video: bool
    audio_tracks: list[str]
    has_audio: bool
    status_msg: Message | None
    audio_index: int = 0
    audio_offset: float = 0.0
    base_offset: int = 0
    started_at: float = field(default_factory=time.monotonic)
    first_out_sec: float | None = None
    encoded_sec: float = 0.0
    last_progress_at: float = field(default_factory=time.monotonic)
    speed: str = "1.0x"
    speed_val: float = 1.0
    slow_ticks: int = 0
    healthy_ticks: int = 0
    restore_attempts: int = 0
    block_copy_restore: bool = False
    dts_errors: int = 0
    override_mode: str | None = None
    override_height: int | None = None
    use_backup_rtmp: bool = False
    safe_seek_fallback: bool = False
    active_use_copy: bool = False
    active_height: int = 1080
    fallback_note: str = ""
    paused: bool = False
    paused_pos: int = 0
    recover_count: int = 0
    stopping: bool = False
    proc: asyncio.subprocess.Process | None = None
    stdout_task: asyncio.Task | None = None
    stderr_task: asyncio.Task | None = None
    watchdog_task: asyncio.Task | None = None
    last_stderr: str = ""

    def current_position(self) -> int:
        if self.paused:
            pos = self.paused_pos
        elif self.first_out_sec is not None:
            pos = self.base_offset + int(self.encoded_sec)
        else:
            pos = self.base_offset + int(time.monotonic() - self.started_at)
        if self.duration_sec:
            return min(pos, int(self.duration_sec))
        return max(0, pos)


# ================= GLOBAL STATE =================
global_rtmp: list[str] = [DEFAULT_RTMP_SERVER.strip(), DEFAULT_RTMP_KEY.strip()]
backup_rtmp: list[str] = [BACKUP_RTMP_SERVER.strip(), BACKUP_RTMP_KEY.strip()]
chat_rtmp: dict[int, tuple[str, str]] = {}
chat_quality_cap: dict[int, int] = {}  # default 1080 (1080 | 720 | 480)
chat_video_mode: dict[int, str] = {}   # "auto" | "smooth" | "copy"

msg_cache: dict[str, tuple[Message, float]] = {}
active_streams: dict[int, StreamSession] = {}
chat_queues: dict[int, deque] = defaultdict(deque)
chat_locks: dict[int, asyncio.Lock] = defaultdict(asyncio.Lock)


# ================= MESSAGE CACHE WITH AUTO FILE-REF REFRESH =================
def put_cached_message(chat_id: int | str, msg_id: int, msg: Message):
    key = f"{chat_id}:{msg_id}"
    now = time.monotonic()
    if len(msg_cache) >= MAX_CACHE_ITEMS:
        for k in [k for k, (_, ts) in msg_cache.items() if (now - ts) >= CACHE_TTL]:
            msg_cache.pop(k, None)
        if len(msg_cache) >= MAX_CACHE_ITEMS:
            msg_cache.pop(min(msg_cache, key=lambda k: msg_cache[k][1]), None)
    msg_cache[key] = (msg, now)


async def get_cached_message(
    chat_id: int | str, msg_id: int, *, force_refresh: bool = False
) -> Message | None:
    key = f"{chat_id}:{msg_id}"
    now = time.monotonic()
    if not force_refresh:
        cached = msg_cache.get(key)
        if cached and (now - cached[1]) < CACHE_TTL:
            return cached[0]

    msg = await asyncio.wait_for(bot.get_messages(chat_id, msg_id), timeout=15.0)
    if not msg or msg.empty:
        return None
    put_cached_message(chat_id, msg_id, msg)
    return msg


def is_file_ref_error(exc: Exception) -> bool:
    txt = str(exc).upper()
    return "FILE_REFERENCE" in txt or "FILE_REF" in txt


# ================= FULL 0% -> 100% HYBRID RAM + NVME SSD CHUNK STORE =================
class ChunkStore:
    def __init__(self, cache_dir: Path):
        self.cache_dir = cache_dir
        self.pinned: OrderedDict[tuple[str, int], bytes] = OrderedDict()
        self.ram: OrderedDict[tuple[str, int], bytes] = OrderedDict()
        self.disk_indices: dict[str, set[int]] = defaultdict(set)
        self.file_total_chunks: dict[str, int] = {}
        self.play_heads: dict[str, int] = {}
        self.inflight: dict[tuple[str, int], asyncio.Task] = {}
        self.turbo_workers: dict[str, dict] = {}
        self.semaphore = asyncio.Semaphore(MAX_PARALLEL_FETCHES)
        self.demand_waiters = 0
        self.disk_enabled = True
        self._disk_check_counter = 0

    def reset_dir(self):
        shutil.rmtree(self.cache_dir, ignore_errors=True)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.disk_enabled = True

    def _uid_dir(self, file_uid: str) -> Path:
        return self.cache_dir / re.sub(r"[^a-zA-Z0-9_-]", "_", file_uid)

    def _has_enough_disk_sync(self) -> bool:
        try:
            free_mb = shutil.disk_usage(self.cache_dir).free / (1024 * 1024)
            return free_mb >= MIN_FREE_DISK_MB
        except Exception:
            return False

    def free_disk_gb(self) -> str:
        try:
            free_gb = shutil.disk_usage(self.cache_dir).free / (1024 * 1024 * 1024)
            return f"{free_gb:.1f} GB"
        except Exception:
            return "N/A"

    def _write_disk_sync(self, file_uid: str, idx: int, data: bytes) -> bool:
        if not self.disk_enabled:
            return False
        self._disk_check_counter += 1
        if self._disk_check_counter % 20 == 0 and not self._has_enough_disk_sync():
            print("[DISK BACKUP] Low disk space (<500MB) -> switching to RAM-only cache")
            self.disk_enabled = False
            return False
        try:
            folder = self._uid_dir(file_uid)
            folder.mkdir(parents=True, exist_ok=True)
            tmp = folder / f"{idx}.tmp"
            final = folder / f"{idx}.chk"
            tmp.write_bytes(data)
            os.replace(tmp, final)
            return True
        except OSError as exc:
            print(f"[DISK BACKUP] Disk write failed ({exc}) -> RAM-only fallback active")
            self.disk_enabled = False
            return False

    def _read_disk_sync(self, file_uid: str, idx: int) -> bytes | None:
        try:
            return (self._uid_dir(file_uid) / f"{idx}.chk").read_bytes()
        except OSError:
            return None

    def _clear_disk_sync(self, file_uid: str):
        self.disk_indices.pop(file_uid, None)
        self.file_total_chunks.pop(file_uid, None)
        self.play_heads.pop(file_uid, None)
        shutil.rmtree(self._uid_dir(file_uid), ignore_errors=True)
        if not self.disk_enabled and self._has_enough_disk_sync():
            self.disk_enabled = True

    def _store_ram(self, key: tuple[str, int], data: bytes, pin: bool = False):
        target = self.pinned if pin else self.ram
        limit = MAX_PINNED_CHUNKS if pin else MAX_RAM_CHUNKS
        target[key] = data
        target.move_to_end(key)
        while len(target) > limit:
            target.popitem(last=False)

    def has_chunk(self, file_uid: str, idx: int) -> bool:
        key = (file_uid, idx)
        return (
            key in self.pinned
            or key in self.ram
            or idx in self.disk_indices.get(file_uid, set())
        )

    def is_fully_cached(self, file_uid: str) -> bool:
        total = self.file_total_chunks.get(file_uid, 0)
        if total <= 0:
            return False
        return len(self.disk_indices.get(file_uid, set())) >= total

    def download_progress(self, file_uid: str | None) -> tuple[int, int, float]:
        if not file_uid:
            return 0, 0, 0.0
        total = self.file_total_chunks.get(file_uid, 0)
        if total <= 0:
            return 0, 0, 0.0

        if self.disk_enabled:
            cached = len(self.disk_indices.get(file_uid, set()))
        else:
            indices = set(self.disk_indices.get(file_uid, set()))
            for uid, idx in self.ram.keys():
                if uid == file_uid:
                    indices.add(idx)
            for uid, idx in self.pinned.keys():
                if uid == file_uid:
                    indices.add(idx)
            cached = len(indices)

        cached = min(cached, total)
        pct = (cached / total) * 100.0
        return cached, total, pct

    def buffer_ahead_mb(self, file_uid: str | None) -> int:
        if not file_uid:
            return 0
        total = self.file_total_chunks.get(file_uid, 0)
        if total <= 0:
            return 0
        head = self.play_heads.get(file_uid, 0)
        max_idx = total - 1
        disk_set = self.disk_indices.get(file_uid, set())
        count = 0
        for idx in range(head + 1, min(max_idx + 1, head + 256)):
            if (
                idx in disk_set
                or (file_uid, idx) in self.ram
                or (file_uid, idx) in self.pinned
            ):
                count += 1
            else:
                break
        return count

    def total_disk_mb(self) -> int:
        return sum(len(s) for s in self.disk_indices.values())

    def _find_first_missing_disk(self, file_uid: str, max_chunk: int) -> int | None:
        disk_set = self.disk_indices.get(file_uid, set())
        for idx in range(0, max_chunk + 1):
            if idx not in disk_set:
                return idx
        return None

    async def stop_turbo(self, file_uid: str | None, *, clear_disk: bool = False):
        if not file_uid:
            return
        state = self.turbo_workers.pop(file_uid, None)
        if state:
            task = state.get("task")
            if task and not task.done():
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task
        if clear_disk:
            in_use = any(s.file_uid == file_uid for s in active_streams.values())
            if not in_use:
                await asyncio.to_thread(self._clear_disk_sync, file_uid)

    async def stop_all_turbo(self):
        for uid in list(self.turbo_workers.keys()):
            await self.stop_turbo(uid, clear_disk=True)

    def ensure_turbo(
        self,
        msg: Message,
        file_uid: str,
        play_idx: int,
        max_chunk: int,
        source_ref: tuple[int | str, int] | None = None,
    ):
        """
        Full 0% -> 100% NVMe SSD Background Downloader.
        Pehle current play position se EOF tak download karta hai, phir wrap-around karke 00:00 se baaki gaps 100% bhar deta hai.
        """
        self.file_total_chunks[file_uid] = max_chunk + 1
        self.play_heads[file_uid] = play_idx

        if self.disk_enabled and self.is_fully_cached(file_uid):
            return

        state = self.turbo_workers.get(file_uid)
        if state and not state["task"].done():
            state["play_head"] = play_idx
            next_needed = play_idx + 1
            # Agar aage ka chunk already cached hai ya worker wahin paas me hai -> chalta rehne do
            if (
                next_needed > max_chunk
                or self.has_chunk(file_uid, next_needed)
                or abs(state["cursor"] - next_needed) <= 8
            ):
                return
            # User uncached jagah par /seek kar gaya -> worker ko naye timestamp par jump karao
            state["task"].cancel()

        start_cur = play_idx + 1 if play_idx < max_chunk else 0
        new_state = {"play_head": play_idx, "cursor": start_cur, "task": None}

        async def _turbo_loop():
            active_msg = msg
            cur = start_cur
            try:
                while True:
                    # Disk-full emergency backup: sirf RAM-window buffer maintain karo
                    if not self.disk_enabled:
                        ram_cap = MAX_RAM_CHUNKS - 8
                        while cur <= max_chunk and (cur - new_state["play_head"]) >= ram_cap:
                            await asyncio.sleep(1.0)
                        if cur > max_chunk:
                            break
                        while cur <= max_chunk and self.has_chunk(file_uid, cur):
                            cur += 1
                        if cur > max_chunk:
                            break
                    else:
                        # Normal Full 0% -> 100% SSD Mode
                        while cur <= max_chunk and cur in self.disk_indices.get(file_uid, set()):
                            cur += 1

                        if cur > max_chunk:
                            missing = self._find_first_missing_disk(file_uid, max_chunk)
                            if missing is None:
                                print(
                                    f"[TURBO] {file_uid}: 100% movie cached on SSD ({max_chunk + 1} MiB)!"
                                )
                                break
                            print(
                                f"[TURBO] {file_uid}: EOF reached -> wrapping back to chunk {missing} for 100% cache"
                            )
                            cur = missing

                    new_state["cursor"] = cur

                    if self.demand_waiters > 0:
                        await asyncio.sleep(0.15)
                        continue

                    gen = bot.stream_media(active_msg, offset=cur)
                    ait = gen.__aiter__()
                    try:
                        while cur <= max_chunk:
                            try:
                                data = await asyncio.wait_for(
                                    ait.__anext__(), timeout=CHUNK_TIMEOUT
                                )
                            except StopAsyncIteration:
                                break

                            if not data:
                                break

                            wrote = await asyncio.to_thread(
                                self._write_disk_sync, file_uid, cur, data
                            )
                            if wrote:
                                self.disk_indices[file_uid].add(cur)

                            # Current playback ke paas wale chunks RAM me bhi rakho (0 ms latency)
                            if not wrote or (0 <= cur - new_state["play_head"] <= 16):
                                self._store_ram((file_uid, cur), data)

                            cur += 1
                            new_state["cursor"] = cur

                            if not self.disk_enabled and (
                                cur - new_state["play_head"] >= MAX_RAM_CHUNKS - 8
                            ):
                                break
                            if self.disk_enabled and cur <= max_chunk and cur in self.disk_indices.get(file_uid, set()):
                                break
                            if self.demand_waiters > 0:
                                await asyncio.sleep(0.05)
                    except FloodWait as fw:
                        wait_sec = min(int(fw.value) + 1, 15)
                        print(f"[TURBO] FloodWait {wait_sec}s at chunk {cur}")
                        await asyncio.sleep(wait_sec)
                    except asyncio.CancelledError:
                        raise
                    except Exception as exc:
                        if is_file_ref_error(exc) and source_ref:
                            print("[TURBO] FileReference expired -> auto-refreshing msg...")
                            fresh = await get_cached_message(
                                source_ref[0], source_ref[1], force_refresh=True
                            )
                            if fresh:
                                active_msg = fresh
                                continue
                        print(
                            f"[TURBO] Reconnecting at chunk {cur}: {exc.__class__.__name__}"
                        )
                        await asyncio.sleep(1.2)
                    finally:
                        with suppress(Exception):
                            await ait.aclose()
            except asyncio.CancelledError:
                pass

        new_state["task"] = asyncio.create_task(_turbo_loop())
        self.turbo_workers[file_uid] = new_state

    async def _download_one(
        self,
        msg: Message,
        key: tuple[str, int],
        chunk_idx: int,
        *,
        pin: bool = False,
        source_ref: tuple[int | str, int] | None = None,
    ) -> bytes:
        file_uid = key[0]
        active_msg = msg
        last_exc: Exception | None = None
        for attempt in range(1, CHUNK_RETRIES + 1):
            ait = None
            try:
                async with self.semaphore:
                    gen = bot.stream_media(active_msg, offset=chunk_idx, limit=1)
                    ait = gen.__aiter__()
                    try:
                        data = await asyncio.wait_for(
                            ait.__anext__(), timeout=CHUNK_TIMEOUT
                        )
                    except StopAsyncIteration:
                        return b""
                    self._store_ram(key, data, pin=pin)
                    wrote = await asyncio.to_thread(
                        self._write_disk_sync, file_uid, chunk_idx, data
                    )
                    if wrote:
                        self.disk_indices[file_uid].add(chunk_idx)
                    return data
            except FloodWait as fw:
                wait_sec = min(int(fw.value) + 1, 15)
                print(f"[CHUNK] FloodWait {wait_sec}s chunk {chunk_idx}")
                await asyncio.sleep(wait_sec)
                last_exc = fw
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                last_exc = exc
                if is_file_ref_error(exc) and source_ref:
                    print(
                        f"[CHUNK] FileReference expired on chunk {chunk_idx} -> refreshing..."
                    )
                    fresh = await get_cached_message(
                        source_ref[0], source_ref[1], force_refresh=True
                    )
                    if fresh:
                        active_msg = fresh
                        continue
                print(
                    f"[CHUNK] Retry {attempt}/{CHUNK_RETRIES} chunk {chunk_idx}: {exc.__class__.__name__}"
                )
                await asyncio.sleep(min(0.5 * attempt, 2.5))
            finally:
                if ait is not None:
                    with suppress(Exception):
                        await ait.aclose()
        if last_exc:
            raise last_exc
        return b""

    async def get_chunk(
        self,
        msg: Message,
        file_uid: str,
        chunk_idx: int,
        *,
        pin: bool = False,
        source_ref: tuple[int | str, int] | None = None,
    ) -> bytes:
        key = (file_uid, chunk_idx)

        if key in self.pinned:
            self.pinned.move_to_end(key)
            return self.pinned[key]

        if key in self.ram:
            self.ram.move_to_end(key)
            data = self.ram[key]
            if pin:
                self._store_ram(key, data, pin=True)
            return data

        if chunk_idx in self.disk_indices.get(file_uid, set()):
            disk_data = await asyncio.to_thread(
                self._read_disk_sync, file_uid, chunk_idx
            )
            if disk_data is not None:
                self._store_ram(key, disk_data, pin=pin)
                return disk_data
            self.disk_indices[file_uid].discard(chunk_idx)

        self.demand_waiters += 1
        try:
            task = self.inflight.get(key)
            if task is None:
                task = asyncio.create_task(
                    self._download_one(
                        msg, key, chunk_idx, pin=pin, source_ref=source_ref
                    )
                )
                self.inflight[key] = task

                def _cleanup(t: asyncio.Task, k=key):
                    if self.inflight.get(k) is t:
                        self.inflight.pop(k, None)
                    if not t.cancelled():
                        with suppress(Exception):
                            t.exception()

                task.add_done_callback(_cleanup)
            return await asyncio.shield(task)
        finally:
            self.demand_waiters -= 1

    async def warmup(
        self,
        msg: Message,
        media,
        *,
        source_ref: tuple[int | str, int] | None = None,
        start_sec: int = 0,
    ):
        file_size = media.file_size
        if not file_size:
            return
        file_uid = media.file_unique_id
        last_chunk = (file_size - 1) // CHUNK_SIZE
        self.file_total_chunks[file_uid] = last_chunk + 1
        t0 = time.monotonic()

        async def _do_warmup():
            await self.get_chunk(msg, file_uid, 0, pin=True, source_ref=source_ref)
            extra = sorted(
                {i for i in (1, last_chunk - 1, last_chunk) if 0 < i <= last_chunk}
            )
            if extra:
                await asyncio.gather(
                    *(
                        self.get_chunk(msg, file_uid, i, pin=True, source_ref=source_ref)
                        for i in extra
                    )
                )
            return 1 + len(extra)

        count = await asyncio.wait_for(_do_warmup(), timeout=30.0)
        if start_sec == 0 and last_chunk >= 2:
            self.ensure_turbo(msg, file_uid, 1, last_chunk, source_ref=source_ref)
        print(
            f"[WARMUP] {file_uid}: pinned {count} index chunks in {time.monotonic() - t0:.2f}s"
        )


store = ChunkStore(DISK_CACHE_DIR)


# ================= HELPERS =================
def format_error(exc: Exception) -> str:
    text = str(exc).strip()
    return html.escape(text if text else exc.__class__.__name__)


def is_authorized(user_id: int | None) -> bool:
    return OWNER_ID is None or user_id == OWNER_ID


def get_rtmp_pair(chat_id: int, *, use_backup: bool = False) -> tuple[str, str]:
    if use_backup and backup_rtmp[0] and backup_rtmp[1]:
        return backup_rtmp[0], backup_rtmp[1]
    return chat_rtmp.get(chat_id, (global_rtmp[0], global_rtmp[1]))


def has_backup_rtmp() -> bool:
    return bool(backup_rtmp[0] and backup_rtmp[1])


def get_rtmp_target(chat_id: int, *, use_backup: bool = False) -> str:
    server, key = get_rtmp_pair(chat_id, use_backup=use_backup)
    if not server or not key:
        raise ValueError(
            "RTMP Server/Key set nahi hai. Pehle chalao:\n/setrtmp rtmps://dc5-1.rtmp.t.me/s/ YOUR_STREAM_KEY"
        )
    return f"{server.strip().rstrip('/')}/{key.strip().lstrip('/')}"


def mask_key(key: str) -> str:
    if not key:
        return "Not Set"
    return "***" if len(key) <= 10 else f"{key[:6]}...{key[-4:]}"


def parse_tg_link(url: str):
    private = re.search(r"t\.me/c/(\d+)/(\d+)", url)
    if private:
        return int(f"-100{private.group(1)}"), int(private.group(2))
    public = re.search(r"t\.me/([a-zA-Z0-9_]+)/(\d+)", url)
    if public:
        return public.group(1), int(public.group(2))
    return None, None


def normalize_direct_url(url: str) -> str:
    pd = re.match(r"https?://(?:www\.)?pixeldrain\.com/u/([a-zA-Z0-9]+)", url)
    return f"https://pixeldrain.com/api/file/{pd.group(1)}" if pd else url


def format_size(num_bytes: int | None) -> str:
    if not num_bytes:
        return "Unknown"
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} TB"


def format_duration(seconds: int | float | None) -> str:
    if seconds is None or seconds < 0:
        return "Unknown"
    hrs, rem = divmod(int(seconds), 3600)
    mins, secs = divmod(rem, 60)
    return f"{hrs:02d}:{mins:02d}:{secs:02d}" if hrs else f"{mins:02d}:{secs:02d}"


def get_process_ram_mb() -> str:
    try:
        with open("/proc/self/status", "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("VmRSS:"):
                    return f"{int(line.split()[1]) / 1024:.1f} MB"
    except Exception:
        pass
    return "N/A"


def parse_timestamp(raw: str, current_pos: int = 0) -> int | None:
    raw = raw.strip()
    if not raw:
        return None
    sign = 0
    if raw[0] in ("+", "-"):
        sign = 1 if raw[0] == "+" else -1
        raw = raw[1:]
    parts = raw.split(":")
    if not all(p.isdigit() for p in parts) or len(parts) > 3:
        return None
    nums = [int(p) for p in parts]
    if len(nums) == 1:
        total = nums[0]
    elif len(nums) == 2:
        total = nums[0] * 60 + nums[1]
    else:
        total = nums[0] * 3600 + nums[1] * 60 + nums[2]
    return max(0, current_pos + (sign * total)) if sign != 0 else max(0, total)


def parse_float_offset(raw: str) -> float | None:
    try:
        val = float(raw.strip())
        return max(-10.0, min(10.0, val))
    except ValueError:
        return None


def render_progress_bar(pos: int, dur: int | None, length: int = 12) -> str:
    if not dur or dur <= 0:
        return "━━●─────────"
    ratio = max(0.0, min(1.0, pos / dur))
    filled = min(length - 1, int(ratio * length))
    return "━" * filled + "●" + "─" * (length - filled - 1)


def render_help_text() -> str:
    return (
        "<b>▸ ᴄᴏᴍᴍᴀɴᴅ ɢᴜɪᴅᴇ (/help)</b>\n\n"
        "<b>1. ᴘʟᴀʏʙᴀᴄᴋ &amp; ǫᴜᴇᴜᴇ</b>\n"
        "<blockquote>"
        "<code>/play &lt;link&gt; [45:00]</code> — Channel link, Pixeldrain/direct URL, ya video reply se turant play/queue karo (background me 0%→100% SSD par save hota rahega)\n"
        "<code>/fplay &lt;link&gt; [45:00]</code> — Queue bypass karke turant play karo\n"
        "<code>/queue</code> ya <code>/q</code> — Waiting movies ki list dekho\n"
        "<code>/skip</code> ya <code>/next</code> — Current movie skip karke next chalao\n"
        "<code>/clear</code> — Poori queue clear karo"
        "</blockquote>\n"
        "<b>2. ᴘʟᴀʏᴇʀ ᴄᴏɴᴛʀᴏʟs &amp; sᴇᴇᴋ</b>\n"
        "<blockquote>"
        "<code>/np</code> ya <code>/now</code> — Live progress bar, speed aur SSD download % dekho\n"
        "<code>/seek 45:00</code> — Exact timestamp par jump karo\n"
        "<code>/seek +30</code> / <code>/seek -30</code> — 30 second aage ya peeche jao\n"
        "<code>/pause</code> — Stream pause karo (background SSD download chalta rahega)\n"
        "<code>/resume</code> — Paused time se wapas start karo\n"
        "<code>/stop</code> ya <code>/end</code> — Broadcast band aur SSD cache/queue clear karo"
        "</blockquote>\n"
        "<b>3. ǫᴜᴀʟɪᴛʏ, ᴀᴜᴅɪᴏ &amp; sʏɴᴄ</b>\n"
        "<blockquote>"
        "<code>/audio</code> / <code>/audio 2</code> — Dual-audio movie ke tracks dekho aur badlo\n"
        "<code>/avsync +0.5</code> / <code>-0.5</code> / <code>0</code> — Aawaj aage-peeche ho toh live sync adjust karo\n"
        "<code>/mode auto|smooth|copy</code> — <code>auto</code> (Original Copy + Auto-Backup/Restore), <code>smooth</code> (anti-stutter), <code>copy</code> (force original)\n"
        "<code>/quality 1080|720|480</code> — Encode quality cap set karo"
        "</blockquote>\n"
        "<b>4. ʀᴛᴍᴘ &amp; sʏsᴛᴇᴍ (ᴏᴡɴᴇʀ)</b>\n"
        "<blockquote>"
        "<code>/setrtmp &lt;url&gt; &lt;key&gt;</code> — Primary RTMP Server aur Stream Key set karo\n"
        "<code>/setbackup &lt;url&gt; &lt;key&gt;</code> — Backup RTMP Server aur Key set karo (auto-failover ke liye)\n"
        "<code>/rtmp</code> — Current Primary + Backup RTMP config dekho\n"
        "<code>/status</code> — Uptime, RAM, SSD cache aur free space dekho\n"
        "<code>/restart</code> — GitHub Actions se bot restart karo\n"
        "<code>/help</code> — Ye poori command list dekho"
        "</blockquote>\n"
        "<i>Tip: 0% se turant play hota hai aur background me 100% SSD par save hote hi poori movie zero-buffering + instant seek ho jati hai.</i>"
    )


def build_start_buttons() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("📖 Help & Commands", callback_data="vc_help")],
            [
                InlineKeyboardButton("◈ RTMP Status", callback_data="vc_rtmp_info"),
                InlineKeyboardButton("◈ System", callback_data="vc_sys_info"),
            ],
            [InlineKeyboardButton("↻ Restart Bot", callback_data="vc_restart")],
        ]
    )


def build_controls(paused: bool = False, has_queue: bool = False) -> InlineKeyboardMarkup:
    toggle_btn = (
        InlineKeyboardButton("▷ Resume", callback_data="vc_resume")
        if paused
        else InlineKeyboardButton("❚❚ Pause", callback_data="vc_pause")
    )
    mid_row = [InlineKeyboardButton("↻ Sync", callback_data="vc_sync")]
    if has_queue:
        mid_row.append(InlineKeyboardButton("⏭ Skip", callback_data="vc_skip"))
    mid_row.append(InlineKeyboardButton("▢ Stop", callback_data="vc_stop"))

    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("« 30s", callback_data="vc_seek_back"),
                toggle_btn,
                InlineKeyboardButton("30s »", callback_data="vc_seek_fwd"),
            ],
            mid_row,
            [
                InlineKeyboardButton("↻ Restart", callback_data="vc_restart"),
                InlineKeyboardButton("✕ Close", callback_data="vc_close"),
            ],
        ]
    )


def render_now_playing(
    chat_id: int, info: StreamSession, status_text: str = "RTMP Live"
) -> str:
    pos = info.current_position()
    pos_text = format_duration(pos)
    dur_text = info.duration_str
    bar = render_progress_bar(pos, info.duration_sec)
    timeline = (
        f"{pos_text}  {bar}  {dur_text}"
        if dur_text != "Unknown"
        else f"{pos_text}  {bar}"
    )

    audio_line = ""
    if len(info.audio_tracks) > 1 or info.audio_offset != 0.0:
        track_part = (
            f"Track {info.audio_index + 1}/{len(info.audio_tracks)} ({info.audio_tracks[info.audio_index]})"
            if info.audio_index < len(info.audio_tracks)
            else "Default"
        )
        sync_part = (
            f" • Sync {info.audio_offset:+.2f}s" if info.audio_offset != 0.0 else ""
        )
        audio_line = f"\n<b>◈ Audio :</b> <code>{track_part}{sync_part}</code>"

    cached_mb, total_mb, pct = store.download_progress(info.file_uid)
    cache_mode = "SSD" if store.disk_enabled else "RAM"
    if info.file_uid and total_mb > 0:
        if pct >= 100.0:
            buf_line = (
                f"\n<b>◈ {cache_mode} Cache :</b> <code>100% Ready ({total_mb} MB) • {info.speed}</code>"
            )
        else:
            buf_line = (
                f"\n<b>◈ {cache_mode} Cache :</b> <code>{pct:.1f}% ({cached_mb}/{total_mb} MB) • {info.speed}</code>"
            )
    else:
        buf_line = f"\n<b>◈ Speed :</b> <code>{info.speed}</code>"

    fb_line = (
        f"\n<b>◈ Failover :</b> <code>{info.fallback_note}</code>"
        if info.fallback_note
        else ""
    )
    q_len = len(chat_queues[chat_id])
    queue_line = f"\n<b>◈ Queue :</b> <code>{q_len} movie(s) waiting</code>" if q_len else ""

    return (
        f"<b>▸ ɴᴏᴡ ᴘʟᴀʏɪɴɢ ᴏɴ ᴠᴄ (ʀᴛᴍᴘ)</b>\n"
        f"<blockquote>"
        f"<b>◈ Title :</b> <code>{info.title}</code>\n"
        f"<b>◈ Progress :</b> <code>{timeline}</code>\n"
        f"<b>◈ Size :</b> <code>{info.size}</code>\n"
        f"<b>◈ Quality :</b> <code>{info.quality}</code>{audio_line}{buf_line}{fb_line}{queue_line}\n"
        f"<b>◈ Status :</b> <code>{status_text}</code>"
        f"</blockquote>\n"
        f"<b>❖ Requested by :</b> {info.requester}"
    )


# ================= GITHUB ACTIONS RESTART =================
async def dispatch_github_restart(reason: str = "manual_bot") -> None:
    if not GH_TOKEN or not GH_REPO:
        raise RuntimeError("GitHub env missing (GH_PAT / GITHUB_REPOSITORY).")

    url = f"https://api.github.com/repos/{GH_REPO}/actions/workflows/restart.yml/dispatches"
    headers = {
        "Authorization": f"Bearer {GH_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    payload = {
        "ref": GH_REF or "main",
        "inputs": {
            "reason": reason,
            "old_run_id": GH_RUN_ID,
            "ref": GH_REF or "main",
        },
    }

    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as session:
        async with session.post(url, headers=headers, json=payload) as resp:
            if resp.status != 204:
                body = await resp.text()
                raise RuntimeError(f"GitHub API {resp.status}: {body[:160]}")


async def schedule_clean_exit(delay: float = 1.5):
    await asyncio.sleep(delay)
    stop_event.set()


# ================= FFPROBE + FFMPEG FAIL-SAFE ENGINE =================
async def probe_media(url: str) -> dict:
    proc = await asyncio.create_subprocess_exec(
        "ffprobe",
        "-v", "quiet",
        "-probesize", "3M",
        "-analyzeduration", "3000000",
        "-print_format", "json",
        "-show_streams",
        "-show_format",
        url,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=20.0)
    except asyncio.TimeoutError:
        with suppress(ProcessLookupError):
            proc.kill()
        return {"probed": False}

    if proc.returncode != 0 or not stdout:
        return {"probed": False}

    try:
        data = json.loads(stdout.decode("utf-8", errors="ignore"))
    except json.JSONDecodeError:
        return {"probed": False}

    v_stream = next(
        (s for s in data.get("streams", []) if s.get("codec_type") == "video"), None
    )
    a_streams = [
        s for s in data.get("streams", []) if s.get("codec_type") == "audio"
    ]
    fmt = data.get("format", {})

    duration_sec = None
    if fmt.get("duration"):
        with suppress(ValueError):
            duration_sec = int(float(fmt["duration"]))

    v_bitrate = 0
    for raw_br in ((v_stream or {}).get("bit_rate"), fmt.get("bit_rate")):
        if raw_br:
            with suppress(ValueError):
                v_bitrate = int(raw_br)
                break

    audio_labels = []
    for idx, s in enumerate(a_streams):
        tags = s.get("tags") or {}
        lang = tags.get("language") or tags.get("title") or f"Audio {idx + 1}"
        codec = s.get("codec_name") or ""
        audio_labels.append(f"{lang} {codec}".strip())

    return {
        "probed": True,
        "v_codec": (v_stream or {}).get("codec_name", ""),
        "pix_fmt": (v_stream or {}).get("pix_fmt", ""),
        "v_bitrate": v_bitrate,
        "width": (v_stream or {}).get("width"),
        "height": (v_stream or {}).get("height"),
        "duration_sec": duration_sec,
        "audio_tracks": audio_labels,
    }


def resolve_video_strategy(chat_id: int, info: StreamSession) -> tuple[bool, int, str]:
    mode = info.override_mode or chat_video_mode.get(chat_id, "auto")
    cap = info.override_height or chat_quality_cap.get(chat_id, 1080)
    high_bitrate = info.v_bitrate > MAX_COPY_BITRATE

    if mode == "copy" and info.can_copy_video:
        use_copy = True
        tag = "Original Copy (Forced)"
    elif mode == "smooth":
        use_copy = False
        tag = f"Auto-Safe {cap}p" if info.override_mode else f"Smooth {cap}p"
    else:
        use_copy = info.can_copy_video and not high_bitrate
        if use_copy:
            tag = "Original Copy"
        elif high_bitrate and info.can_copy_video:
            tag = f"Auto-Smooth {cap}p"
        else:
            tag = f"{info.v_codec or 'HEVC'} ➔ {cap}p"

    label = f"{info.width}x{info.height} • {tag}" if info.width and info.height else tag
    return use_copy, cap, label


def can_restore_original(chat_id: int, info: StreamSession) -> bool:
    if info.restore_attempts >= MAX_RESTORE_ATTEMPTS:
        return False
    if info.block_copy_restore:
        target_h = chat_quality_cap.get(chat_id, 1080)
        return info.override_height is not None and info.override_height < target_h
    return info.override_mode is not None or info.override_height is not None


def build_ffmpeg_cmd(
    stream_url: str,
    rtmp_target: str,
    start_sec: int,
    use_video_copy: bool,
    max_height: int = 1080,
    audio_index: int = 0,
    has_audio: bool = True,
    audio_offset: float = 0.0,
    safe_seek_fallback: bool = False,
) -> list[str]:
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "warning",
        "-nostats",
        "-progress", "pipe:1",
    ]
    if start_sec > 0:
        if not safe_seek_fallback:
            cmd += ["-noaccurate_seek"]
        cmd += ["-ss", str(start_sec)]

    cmd += [
        "-re",
        "-probesize", "5M" if safe_seek_fallback else "3M",
        "-analyzeduration", "5000000" if safe_seek_fallback else "3000000",
        "-multiple_requests", "1",
        "-seekable", "1",
        "-thread_queue_size", "2048",
        "-reconnect", "1",
        "-reconnect_streamed", "1",
        "-reconnect_delay_max", "5",
        "-i", stream_url,
    ]

    if not has_audio:
        cmd += ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"]

    cmd += ["-map", "0:v:0"]
    if has_audio:
        cmd += ["-map", f"0:a:{audio_index}?"]
    else:
        cmd += ["-map", "1:a:0", "-shortest"]

    if use_video_copy:
        cmd += ["-c:v", "copy"]
    else:
        if max_height <= 480:
            preset, crf, maxrate, bufsize = "superfast", "23", "1300k", "2600k"
        elif max_height <= 720:
            preset, crf, maxrate, bufsize = "superfast", "21", "2100k", "4200k"
        else:
            preset, crf, maxrate, bufsize = "ultrafast", "22", "2800k", "5600k"

        cmd += [
            "-vf", f"scale=-2:'min({max_height},trunc(ih/2)*2)'",
            "-fps_mode", "cfr",
            "-c:v", "libx264",
            "-preset", preset,
            "-pix_fmt", "yuv420p",
            "-crf", crf,
            "-maxrate", maxrate,
            "-bufsize", bufsize,
            "-g", "48",
            "-threads", "4",
        ]

    af_parts = []
    if has_audio and audio_offset > 0.01:
        delay_ms = int(round(audio_offset * 1000))
        af_parts.append(f"adelay={delay_ms}:all=1")
    elif has_audio and audio_offset < -0.01:
        af_parts.append(f"atrim=start={abs(audio_offset):.3f},asetpts=PTS-STARTPTS")
    af_parts.append("aresample=async=1:min_hard_comp=0.100")

    cmd += [
        "-af", ",".join(af_parts),
        "-c:a", "aac",
        "-b:a", "160k",
        "-ar", "48000",
        "-ac", "2",
        "-avoid_negative_ts", "make_zero",
        "-max_muxing_queue_size", "4096",
        "-flvflags", "no_duration_filesize",
        "-rtmp_live", "live",
        "-f", "flv",
        rtmp_target,
    ]
    return cmd


async def stop_ffmpeg_process(
    info: StreamSession | None,
    *,
    clear_disk: bool = False,
    stop_turbo_worker: bool = True,
):
    if not info:
        return
    info.stopping = True

    if stop_turbo_worker or clear_disk:
        await store.stop_turbo(info.file_uid, clear_disk=clear_disk)

    me = asyncio.current_task()
    for task in (info.watchdog_task, info.stdout_task, info.stderr_task):
        if task and not task.done() and task is not me:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task

    proc = info.proc
    if proc and proc.returncode is None:
        with suppress(ProcessLookupError):
            proc.terminate()
        try:
            await asyncio.wait_for(proc.wait(), timeout=2.0)
        except asyncio.TimeoutError:
            with suppress(ProcessLookupError):
                proc.kill()
            with suppress(Exception):
                await proc.wait()

    info.proc = None
    info.stdout_task = None
    info.stderr_task = None
    info.watchdog_task = None


async def downgrade_on_lag_or_dts(chat_id: int, info: StreamSession, trigger: str):
    """Backup #1: Live lag (<0.88x) ya DTS desync detect hone par auto quality/mode fallback."""
    async with chat_locks[chat_id]:
        if info.stopping or active_streams.get(chat_id) is not info:
            return

        if trigger == "Sync Guard":
            info.block_copy_restore = True

        if info.active_use_copy:
            info.override_mode = "smooth"
            info.override_height = 720
            note = f"{trigger} ➔ Auto-Smooth 720p"
        elif info.active_height > 720:
            info.override_mode = "smooth"
            info.override_height = 720
            note = f"{trigger} ➔ Auto-720p"
        elif info.active_height > 480:
            info.override_mode = "smooth"
            info.override_height = 480
            note = f"{trigger} ➔ Auto-480p"
        else:
            info.slow_ticks = 0
            return

        pos = info.current_position()
        info.healthy_ticks = 0
        info.fallback_note = note
        print(f"[AUTO-BACKUP] chat={chat_id} {note} at {pos}s")
        try:
            await launch_rtmp_stream(chat_id, info, start_sec=pos)
            if info.status_msg:
                with suppress(MessageNotModified, Exception):
                    await info.status_msg.edit(
                        render_now_playing(chat_id, info, f"Auto-Backup: {note}"),
                        reply_markup=build_controls(
                            paused=False, has_queue=bool(chat_queues[chat_id])
                        ),
                    )
        except Exception as exc:
            print(f"[AUTO-BACKUP ERROR] chat={chat_id}: {exc}")


async def restore_original_quality(chat_id: int, info: StreamSession):
    """Auto-Restore: 2 min healthy chalne + SSD buffer ready hone par wapas Original Quality."""
    async with chat_locks[chat_id]:
        if info.stopping or active_streams.get(chat_id) is not info:
            return
        if not can_restore_original(chat_id, info):
            return

        info.restore_attempts += 1
        pos = info.current_position()
        info.healthy_ticks = 0
        info.slow_ticks = 0
        info.dts_errors = 0
        info.safe_seek_fallback = False

        if info.block_copy_restore:
            info.override_mode = "smooth"
            info.override_height = None
            note = f"Auto-Restored Full Smooth ({info.restore_attempts}/{MAX_RESTORE_ATTEMPTS})"
        else:
            info.override_mode = None
            info.override_height = None
            note = f"Auto-Restored Original ({info.restore_attempts}/{MAX_RESTORE_ATTEMPTS})"

        info.fallback_note = note
        print(f"[AUTO-RESTORE] chat={chat_id} {note} at {pos}s")
        try:
            await launch_rtmp_stream(chat_id, info, start_sec=pos)
            if info.status_msg:
                with suppress(MessageNotModified, Exception):
                    await info.status_msg.edit(
                        render_now_playing(chat_id, info, "Restored to Original Quality"),
                        reply_markup=build_controls(
                            paused=False, has_queue=bool(chat_queues[chat_id])
                        ),
                    )
        except Exception as exc:
            print(f"[AUTO-RESTORE ERROR] chat={chat_id}: {exc}")


async def recover_stream(chat_id: int, info: StreamSession, reason: str):
    """Backup #2: 5-Step Escalating Recovery Ladder."""
    async with chat_locks[chat_id]:
        if info.stopping or active_streams.get(chat_id) is not info:
            return

        if time.monotonic() - info.started_at > 60.0:
            info.recover_count = 0

        if info.recover_count < MAX_AUTO_RECOVER:
            info.recover_count += 1
            step = info.recover_count
            resume_at = info.current_position()

            if step == 1:
                info.fallback_note = f"Auto-Heal #{step}"
            elif step == 2:
                if info.source_ref:
                    with suppress(Exception):
                        await get_cached_message(
                            info.source_ref[0], info.source_ref[1], force_refresh=True
                        )
                resume_at += 2
                info.safe_seek_fallback = True
                info.fallback_note = f"Refreshed + Skip 2s (#{step})"
            elif step == 3:
                info.override_mode = "smooth"
                info.override_height = 720
                info.audio_index = 0
                resume_at += 3
                info.fallback_note = f"Safe Smooth 720p (#{step})"
            elif step == 4:
                info.override_mode = "smooth"
                info.override_height = 480
                resume_at += 4
                info.fallback_note = f"Safe Smooth 480p (#{step})"
            else:
                if has_backup_rtmp() and not info.use_backup_rtmp:
                    info.use_backup_rtmp = True
                    info.fallback_note = "Backup RTMP Active"
                else:
                    info.fallback_note = f"Final Retry (#{step})"

            if info.duration_sec:
                resume_at = min(resume_at, max(0, int(info.duration_sec) - 5))

            print(
                f"[HEAL] chat={chat_id} reason={reason} -> Step {step}/{MAX_AUTO_RECOVER} "
                f"({info.fallback_note}) at {resume_at}s"
            )
            await stop_ffmpeg_process(info, clear_disk=False, stop_turbo_worker=True)
            await asyncio.sleep(1.5)
            if active_streams.get(chat_id) is info:
                try:
                    await launch_rtmp_stream(chat_id, info, start_sec=resume_at)
                    if info.status_msg:
                        with suppress(MessageNotModified, Exception):
                            await info.status_msg.edit(
                                render_now_playing(
                                    chat_id, info, f"Recovered ({info.fallback_note})"
                                ),
                                reply_markup=build_controls(
                                    paused=False, has_queue=bool(chat_queues[chat_id])
                                ),
                            )
                except Exception as exc:
                    print(f"[HEAL ERROR] chat={chat_id}: {exc}")
            return

        active_streams.pop(chat_id, None)
        await stop_ffmpeg_process(info, clear_disk=True)
        err_tail = html.escape((info.last_stderr or reason)[:180])
        if info.status_msg:
            with suppress(Exception):
                await info.status_msg.edit(
                    "<b>▸ ʀᴛᴍᴘ sᴛʀᴇᴀᴍ sᴛᴏᴘᴘᴇᴅ</b>\n"
                    f"<blockquote><code>All {MAX_AUTO_RECOVER} auto-backups failed:\n{err_tail}</code></blockquote>"
                )


async def handle_stream_finished(chat_id: int, finished_info: StreamSession):
    async with chat_locks[chat_id]:
        if active_streams.get(chat_id) is not finished_info:
            return
        active_streams.pop(chat_id, None)
        await store.stop_turbo(finished_info.file_uid, clear_disk=True)

        if chat_queues[chat_id]:
            next_item = chat_queues[chat_id].popleft()
            status_msg = await bot.send_message(
                chat_id,
                "<b>▸ ᴘʟᴀʏɪɴɢ ɴᴇxᴛ ɪɴ ǫᴜᴇᴜᴇ...</b>\n"
                f"<blockquote><code>{html.escape(next_item['raw_title'][:55])}</code></blockquote>",
            )
            try:
                await prepare_and_play_item(chat_id, next_item, status_msg)
            except Exception as e:
                traceback.print_exc()
                await status_msg.edit(
                    "<b>▸ ǫᴜᴇᴜᴇ ᴘʟᴀʏ ᴇʀʀᴏʀ</b>\n"
                    f"<blockquote><code>{format_error(e)}</code></blockquote>"
                )
        elif finished_info.status_msg:
            with suppress(Exception):
                await finished_info.status_msg.edit(
                    "<b>▸ sᴛʀᴇᴀᴍ ꜰɪɴɪsʜᴇᴅ</b>\n"
                    f"<blockquote><code>{finished_info.title}</code>\n"
                    f"<code>Movie complete ho gayi • Queue empty.</code></blockquote>"
                )


async def launch_rtmp_stream(chat_id: int, info: StreamSession, start_sec: int = 0):
    await stop_ffmpeg_process(info, clear_disk=False, stop_turbo_worker=True)

    rtmp_target = get_rtmp_target(chat_id, use_backup=info.use_backup_rtmp)
    use_copy, max_height, quality_label = resolve_video_strategy(chat_id, info)
    info.quality = quality_label
    info.active_use_copy = use_copy
    info.active_height = max_height

    cmd = build_ffmpeg_cmd(
        stream_url=info.stream_url,
        rtmp_target=rtmp_target,
        start_sec=start_sec,
        use_video_copy=use_copy,
        max_height=max_height,
        audio_index=info.audio_index,
        has_audio=info.has_audio,
        audio_offset=info.audio_offset,
        safe_seek_fallback=info.safe_seek_fallback,
    )

    mode_str = "DIRECT COPY" if use_copy else f"SMOOTH {max_height}p"
    srv_tag = "BACKUP" if info.use_backup_rtmp else "PRIMARY"
    print(f"[RTMP] Starting chat={chat_id} ss={start_sec}s mode={mode_str} rtmp={srv_tag}")

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )

    now = time.monotonic()
    info.proc = proc
    info.stopping = False
    info.base_offset = start_sec
    info.started_at = now
    info.first_out_sec = None
    info.encoded_sec = 0.0
    info.last_progress_at = now
    info.speed = "starting..."
    info.speed_val = 1.0
    info.slow_ticks = 0
    info.healthy_ticks = 0
    info.dts_errors = 0
    info.paused = False
    info.paused_pos = start_sec
    info.last_stderr = ""

    async def read_progress_stdout():
        assert proc.stdout is not None
        last_us = -1
        try:
            while True:
                line = await proc.stdout.readline()
                if not line:
                    break
                text = line.decode("utf-8", errors="ignore").strip()
                if text.startswith("out_time_us="):
                    raw_val = text.split("=", 1)[1].strip()
                    if raw_val.lstrip("-").isdigit():
                        us = int(raw_val)
                        if us >= 0 and us != last_us:
                            last_us = us
                            sec = us / 1_000_000.0
                            if info.first_out_sec is None:
                                info.first_out_sec = sec
                            info.encoded_sec = max(0.0, sec - info.first_out_sec)
                            info.last_progress_at = time.monotonic()
                elif text.startswith("speed="):
                    spd = text.split("=", 1)[1].strip()
                    if spd and spd != "N/A":
                        info.speed = spd
                        with suppress(ValueError):
                            info.speed_val = float(spd.rstrip("x"))
        except asyncio.CancelledError:
            pass

    async def read_stderr():
        assert proc.stderr is not None
        try:
            while True:
                line = await proc.stderr.readline()
                if not line:
                    break
                text = line.decode("utf-8", errors="ignore").strip()
                if text:
                    print(f"[FFMPEG {chat_id}] {text}")
                    info.last_stderr = text
                    low = text.lower()
                    if info.active_use_copy and (
                        "non-monotonic dts" in low
                        or "invalid, clipping" in low
                        or "resumed reading at pts" in low
                    ):
                        info.dts_errors += 1
        except asyncio.CancelledError:
            pass

    async def watchdog_loop():
        try:
            while True:
                if proc.returncode is not None:
                    break
                await asyncio.sleep(3.0)
                if info.stopping or active_streams.get(chat_id) is not info:
                    return
                if proc.returncode is not None:
                    break

                now_t = time.monotonic()
                elapsed_since_progress = now_t - info.last_progress_at
                limit = (
                    STARTUP_GRACE_SEC
                    if info.first_out_sec is None
                    else STALL_TIMEOUT_SEC
                )

                # Check 1: Silent Freeze / Hang Watchdog
                if elapsed_since_progress > limit:
                    print(
                        f"[WATCHDOG] chat={chat_id} frozen {elapsed_since_progress:.1f}s -> healing!"
                    )
                    with suppress(ProcessLookupError):
                        proc.kill()
                    asyncio.create_task(
                        recover_stream(
                            chat_id, info, f"Stalled {elapsed_since_progress:.0f}s"
                        )
                    )
                    return

                # Check 2: Copy-Mode DTS / Desync Error Watchdog
                if info.active_use_copy and info.dts_errors >= DTS_ERROR_THRESHOLD:
                    print(
                        f"[WATCHDOG] chat={chat_id} {info.dts_errors} DTS/sync errors -> switching to Smooth"
                    )
                    asyncio.create_task(
                        downgrade_on_lag_or_dts(chat_id, info, "Sync Guard")
                    )
                    return

                # Check 3: Real-Time Speed / Lag Watchdog (auto 1080p -> 720p -> 480p)
                if info.first_out_sec is not None and (now_t - info.started_at) > 15.0:
                    if 0.0 < info.speed_val < LAG_SPEED_THRESHOLD:
                        info.slow_ticks += 1
                        info.healthy_ticks = 0
                        if info.slow_ticks >= LAG_TRIGGER_TICKS:
                            info.slow_ticks = 0
                            asyncio.create_task(
                                downgrade_on_lag_or_dts(
                                    chat_id, info, f"Lag ({info.speed})"
                                )
                            )
                            return
                    else:
                        info.slow_ticks = max(0, info.slow_ticks - 1)

                # Check 4: Auto-Restore back to Original Quality (2 min smooth + SSD ready)
                if info.first_out_sec is not None and can_restore_original(chat_id, info):
                    buf_ok = (
                        info.file_uid is None
                        or store.is_fully_cached(info.file_uid)
                        or store.buffer_ahead_mb(info.file_uid) >= RESTORE_MIN_BUFFER_MB
                    )
                    if info.speed_val >= RESTORE_SPEED_MIN and buf_ok:
                        info.healthy_ticks += 1
                        if info.healthy_ticks >= RESTORE_HEALTHY_TICKS:
                            info.healthy_ticks = 0
                            asyncio.create_task(restore_original_quality(chat_id, info))
                            return
                    else:
                        info.healthy_ticks = max(0, info.healthy_ticks - 2)

            code = await proc.wait()
            print(f"[RTMP] Process exited chat={chat_id} code={code}")
            if info.stopping or active_streams.get(chat_id) is not info:
                return

            if code == 0:
                asyncio.create_task(handle_stream_finished(chat_id, info))
            else:
                asyncio.create_task(recover_stream(chat_id, info, f"Exit code {code}"))
        except asyncio.CancelledError:
            pass

    info.stdout_task = asyncio.create_task(read_progress_stdout())
    info.stderr_task = asyncio.create_task(read_stderr())
    info.watchdog_task = asyncio.create_task(watchdog_loop())

    await asyncio.sleep(1.0)
    if proc.returncode is not None and proc.returncode != 0:
        raise RuntimeError(
            "FFmpeg RTMP connect nahi kar paya. /setrtmp se Server URL aur Stream Key verify karo."
        )


async def prepare_and_play_item(chat_id: int, item: dict, status_msg: Message):
    stream_url = item["stream_url"]
    raw_title = item["raw_title"]
    size_str = item["size_str"]
    duration_sec = item["duration_sec"]
    requester = item["requester"]
    start_sec = item.get("start_sec", 0)
    file_uid = item.get("file_uid")
    source_ref = item.get("source_ref")

    if item.get("tg_msg") and item.get("tg_media"):
        with suppress(Exception):
            await status_msg.edit(
                "<b>▸ ʙᴜꜰꜰᴇʀɪɴɢ ʜᴇᴀᴅᴇʀs...</b>\n"
                f"<blockquote><code>{html.escape(raw_title[:55])}</code>\n"
                f"<code>Index chunks pin aur full SSD download start kar raha hoon...</code></blockquote>"
            )
        await store.warmup(
            item["tg_msg"], item["tg_media"], source_ref=source_ref, start_sec=start_sec
        )

    probe = await probe_media(stream_url)
    v_codec = probe.get("v_codec", "")
    pix_fmt = probe.get("pix_fmt", "")
    v_bitrate = probe.get("v_bitrate", 0)
    width = probe.get("width")
    height = probe.get("height")
    if probe.get("duration_sec"):
        duration_sec = probe["duration_sec"]

    if duration_sec and start_sec >= max(1, int(duration_sec) - 3):
        raise ValueError(
            f"Start time ({format_duration(start_sec)}) movie length ({format_duration(duration_sec)}) se zyada hai."
        )

    can_copy_video = v_codec == "h264" and pix_fmt in ("yuv420p", "yuvj420p", "")
    probed = probe.get("probed", False)
    audio_tracks = probe.get("audio_tracks", [])
    has_audio = bool(audio_tracks) if probed else True

    if old := active_streams.get(chat_id):
        await stop_ffmpeg_process(old, clear_disk=(old.file_uid != file_uid))

    session = StreamSession(
        title=html.escape(raw_title[:55]),
        duration_sec=duration_sec,
        duration_str=format_duration(duration_sec),
        size=size_str,
        v_codec=v_codec,
        v_bitrate=v_bitrate,
        width=width,
        height=height,
        quality="",
        requester=requester,
        stream_url=stream_url,
        file_uid=file_uid,
        source_ref=source_ref,
        can_copy_video=can_copy_video,
        audio_tracks=audio_tracks,
        has_audio=has_audio,
        status_msg=status_msg,
        base_offset=start_sec,
        paused_pos=start_sec,
    )
    _, _, session.quality = resolve_video_strategy(chat_id, session)
    active_streams[chat_id] = session

    try:
        await launch_rtmp_stream(chat_id, session, start_sec=start_sec)
    except Exception:
        if has_backup_rtmp() and not session.use_backup_rtmp:
            print("[RTMP BACKUP] Primary failed on start -> trying Backup RTMP...")
            session.use_backup_rtmp = True
            session.fallback_note = "Backup RTMP Active"
            try:
                await launch_rtmp_stream(chat_id, session, start_sec=start_sec)
            except Exception:
                active_streams.pop(chat_id, None)
                raise
        else:
            active_streams.pop(chat_id, None)
            raise

    live_label = (
        f"RTMP Live (from {format_duration(start_sec)})"
        if start_sec > 0
        else "RTMP Live (Start Streaming tap karo)"
    )
    await status_msg.edit(
        render_now_playing(chat_id, session, live_label),
        reply_markup=build_controls(paused=False, has_queue=bool(chat_queues[chat_id])),
    )


# ================= LOCAL HTTP CHUNK STREAMER =================
async def stream_handler(request: web.Request):
    raw_chat = request.match_info["chat_id"]
    msg_id = int(request.match_info["msg_id"])
    chat_id = int(raw_chat) if raw_chat.lstrip("-").isdigit() else raw_chat
    source_ref = (chat_id, msg_id)

    try:
        msg = await get_cached_message(chat_id, msg_id)
    except Exception:
        return web.Response(status=504, text="Telegram fetch timeout")

    if not msg:
        return web.Response(status=404, text="Message not found")

    media = msg.video or msg.document
    if not media:
        return web.Response(status=404, text="No playable media")

    file_size = media.file_size
    file_uid = media.file_unique_id
    mime_type = getattr(media, "mime_type", None) or "video/mp4"

    range_header = request.headers.get("Range")
    start, end = 0, file_size - 1
    status = 200

    if range_header:
        match = re.match(r"bytes=(\d+)-(\d*)", range_header)
        if match:
            start = int(match.group(1))
            if match.group(2):
                end = min(int(match.group(2)), file_size - 1)
            if start >= file_size or start > end:
                return web.Response(
                    status=416, headers={"Content-Range": f"bytes */{file_size}"}
                )
            status = 206

    content_length = end - start + 1
    headers = {
        "Content-Type": mime_type,
        "Accept-Ranges": "bytes",
        "Content-Length": str(content_length),
        "Cache-Control": "no-store",
    }
    if status == 206:
        headers["Content-Range"] = f"bytes {start}-{end}/{file_size}"

    if request.method == "HEAD":
        return web.Response(status=status, headers=headers)

    response = web.StreamResponse(status=status, headers=headers)
    await response.prepare(request)

    first_chunk = start // CHUNK_SIZE
    first_cut = start % CHUNK_SIZE
    last_chunk = end // CHUNK_SIZE
    last_cut = (end % CHUNK_SIZE) + 1
    max_chunk = (file_size - 1) // CHUNK_SIZE
    store.file_total_chunks[file_uid] = max_chunk + 1

    chunks_served = 0
    try:
        for idx in range(first_chunk, last_chunk + 1):
            store.play_heads[file_uid] = idx
            # 1st chunk ke baad sequential playback confirm -> Full 0->100% SSD Downloader ON
            if chunks_served >= 1:
                store.ensure_turbo(msg, file_uid, idx, max_chunk, source_ref=source_ref)

            chunk = await store.get_chunk(msg, file_uid, idx, source_ref=source_ref)
            if not chunk:
                break

            if first_chunk == last_chunk:
                data = chunk[first_cut:last_cut]
            elif idx == first_chunk:
                data = chunk[first_cut:]
            elif idx == last_chunk:
                data = chunk[:last_cut]
            else:
                data = chunk

            if data:
                await asyncio.wait_for(response.write(data), timeout=15.0)
            chunks_served += 1
    except (
        asyncio.TimeoutError,
        ConnectionError,
        BrokenPipeError,
        asyncio.CancelledError,
    ):
        pass
    except Exception as exc:
        print(f"[STREAM ERROR] {exc.__class__.__name__}: {exc}")

    return response


# ================= MEDIA RESOLVER =================
async def resolve_play_request(message: Message) -> dict:
    requester = message.from_user.mention if message.from_user else "Admin"
    args = message.command[1:]

    reply = message.reply_to_message
    if reply and (reply.video or reply.document) and (
        not args or (len(args) == 1 and parse_timestamp(args[0]) is not None)
    ):
        start_sec = parse_timestamp(args[0]) if args else 0
        media = reply.video or reply.document
        put_cached_message(reply.chat.id, reply.id, reply)
        raw_title = getattr(media, "file_name", None) or (
            reply.caption.splitlines()[0] if reply.caption else "Forwarded Movie"
        )
        return {
            "stream_url": f"http://127.0.0.1:{STREAM_PORT}/stream/{reply.chat.id}/{reply.id}",
            "raw_title": raw_title,
            "size_str": format_size(media.file_size),
            "duration_sec": getattr(media, "duration", None),
            "start_sec": start_sec or 0,
            "requester": requester,
            "file_uid": media.file_unique_id,
            "source_ref": (reply.chat.id, reply.id),
            "tg_msg": reply,
            "tg_media": media,
        }

    if not args:
        raise ValueError(
            "Link bhejo ya kisi video par reply karke /play likho:\n/play https://t.me/channel/123 [45:00]"
        )

    link = args[0].strip()
    start_sec = parse_timestamp(args[1]) if len(args) >= 2 else 0
    start_sec = start_sec or 0

    ch_id, msg_id = parse_tg_link(link)
    if ch_id:
        target = await get_cached_message(ch_id, msg_id)
        if not target:
            raise ValueError("Post delete ho chuki hai ya bot us channel me Admin nahi hai.")
        media = target.video or target.document
        if not media:
            raise ValueError("Is post par koi playable MP4 / MKV video nahi mili.")
        raw_title = getattr(media, "file_name", None) or (
            target.caption.splitlines()[0] if target.caption else "Channel Movie"
        )
        return {
            "stream_url": f"http://127.0.0.1:{STREAM_PORT}/stream/{ch_id}/{msg_id}",
            "raw_title": raw_title,
            "size_str": format_size(media.file_size),
            "duration_sec": getattr(media, "duration", None),
            "start_sec": start_sec,
            "requester": requester,
            "file_uid": media.file_unique_id,
            "source_ref": (ch_id, msg_id),
            "tg_msg": target,
            "tg_media": media,
        }

    if link.startswith(("http://", "https://")):
        stream_url = normalize_direct_url(link)
        raw_title = stream_url.split("/")[-1].split("?")[0] or "Direct Video"
        return {
            "stream_url": stream_url,
            "raw_title": raw_title,
            "size_str": "Direct Stream",
            "duration_sec": None,
            "start_sec": start_sec,
            "requester": requester,
            "file_uid": None,
            "source_ref": None,
            "tg_msg": None,
            "tg_media": None,
        }

    raise ValueError("Sahi Telegram channel link, direct HTTP URL, ya video reply do.")


# ================= BOT COMMANDS =================
@bot.on_message(
    filters.command("start", prefixes=["/", "!"], case_sensitive=False)
)
async def start_command(_, message: Message):
    await message.reply(
        "<b>▸ ᴠᴄ ᴍᴏᴠɪᴇ sᴛʀᴇᴀᴍᴇʀ (ꜰᴀɪʟ-sᴀꜰᴇ ʀᴛᴍᴘ)</b>\n"
        "<blockquote>"
        "<b>◈ Quick Play :</b> <code>/play &lt;link&gt; [45:00]</code> ya video reply\n"
        "<b>◈ Full Guide :</b> <code>/help</code> (sabhi commands aur unka use)\n"
        "<b>◈ Auto-Guard :</b> <code>0→100% Full SSD Cache • Lag Backup • Auto-Restore Original</code>"
        "</blockquote>\n"
        "<i>/play chalane ke baad Telegram me <b>Stream With... -> Start Streaming</b> tap karo.</i>",
        reply_markup=build_start_buttons(),
    )


@bot.on_message(
    filters.command("help", prefixes=["/", "!"], case_sensitive=False)
)
async def help_command(_, message: Message):
    await message.reply(
        render_help_text(),
        reply_markup=InlineKeyboardMarkup(
            [[InlineKeyboardButton("✕ Close", callback_data="vc_close")]]
        ),
    )


@bot.on_message(
    filters.command("status", prefixes=["/", "!"], case_sensitive=False)
)
async def status_command(_, message: Message):
    uptime = format_duration(int(time.monotonic() - BOOT_TIME))
    total_queued = sum(len(q) for q in chat_queues.values())
    disk_state = "Active" if store.disk_enabled else "RAM-Only Fallback"

    cur_dl = ""
    if info := active_streams.get(message.chat.id):
        if info.file_uid:
            c_mb, t_mb, pct = store.download_progress(info.file_uid)
            if t_mb > 0:
                cur_dl = f"\n<b>◈ This Movie :</b> <code>{pct:.1f}% ({c_mb}/{t_mb} MB on SSD)</code>"

    await message.reply(
        "<b>▸ sʏsᴛᴇᴍ sᴛᴀᴛᴜs</b>\n"
        f"<blockquote>"
        f"<b>◈ Uptime :</b> <code>{uptime}</code>\n"
        f"<b>◈ RAM Used :</b> <code>{get_process_ram_mb()}</code>\n"
        f"<b>◈ RAM Cache :</b> <code>{len(store.ram)}/{MAX_RAM_CHUNKS} MiB (Pinned: {len(store.pinned)})</code>\n"
        f"<b>◈ SSD Cache :</b> <code>{store.total_disk_mb()} MiB ({disk_state} • Free: {store.free_disk_gb()})</code>{cur_dl}\n"
        f"<b>◈ Backup RTMP :</b> <code>{'Configured' if has_backup_rtmp() else 'Not Set'}</code>\n"
        f"<b>◈ Active Streams :</b> <code>{len(active_streams)}</code>\n"
        f"<b>◈ Queued Movies :</b> <code>{total_queued}</code>\n"
        f"<b>◈ GH Run ID :</b> <code>{GH_RUN_ID or 'Local'}</code>"
        f"</blockquote>"
    )


@bot.on_message(
    filters.command(["setrtmp", "setbackup", "rtmp"], prefixes=["/", "!"], case_sensitive=False)
)
async def setrtmp_command(_, message: Message):
    cmd = message.command[0].lower()
    parts = (message.text or "").split()

    if cmd == "rtmp" or len(parts) < 3:
        server, key = get_rtmp_pair(message.chat.id)
        b_srv, b_key = backup_rtmp[0], backup_rtmp[1]
        cap = chat_quality_cap.get(message.chat.id, 1080)
        mode = chat_video_mode.get(message.chat.id, "auto")
        return await message.reply(
            "<b>▸ ʀᴛᴍᴘ ᴄᴏɴꜰɪɢ</b>\n"
            f"<blockquote>"
            f"<b>◈ Primary :</b> <code>{html.escape(server or 'Not Set')}</code> ({html.escape(mask_key(key))})\n"
            f"<b>◈ Backup :</b> <code>{html.escape(b_srv or 'Not Set')}</code> ({html.escape(mask_key(b_key))})\n"
            f"<b>◈ Mode :</b> <code>{mode} ({cap}p cap)</code>\n\n"
            f"Set Primary: <code>/setrtmp rtmps://... KEY</code>\n"
            f"Set Backup: <code>/setbackup rtmps://... KEY</code>"
            f"</blockquote>"
        )

    if not is_authorized(message.from_user.id if message.from_user else None):
        return await message.reply(
            "<blockquote><code>Sirf Bot Owner RTMP settings change kar sakta hai.</code></blockquote>"
        )

    server, key = parts[1].strip(), parts[2].strip()
    if not server.startswith(("rtmp://", "rtmps://")):
        return await message.reply(
            "<blockquote><code>Server URL rtmp:// ya rtmps:// se start hona chahiye.</code></blockquote>"
        )

    with suppress(Exception):
        await message.delete()

    if cmd == "setbackup":
        backup_rtmp[0], backup_rtmp[1] = server, key
        label = "ʙᴀᴄᴋᴜᴘ ʀᴛᴍᴘ sᴀᴠᴇᴅ"
    else:
        chat_rtmp[message.chat.id] = (server, key)
        global_rtmp[0], global_rtmp[1] = server, key
        label = "ᴘʀɪᴍᴀʀʏ ʀᴛᴍᴘ sᴀᴠᴇᴅ"

    await bot.send_message(
        message.chat.id,
        f"<b>▸ {label}</b>\n"
        f"<blockquote>"
        f"<b>◈ Server :</b> <code>{html.escape(server)}</code>\n"
        f"<b>◈ Key :</b> <code>{html.escape(mask_key(key))}</code>"
        f"</blockquote>",
    )


@bot.on_message(
    filters.command("avsync", prefixes=["/", "!"], case_sensitive=False)
)
async def avsync_command(_, message: Message):
    chat_id = message.chat.id
    info = active_streams.get(chat_id)
    if not info:
        return await message.reply(
            "<blockquote><code>Abhi koi movie play nahi ho rahi.</code></blockquote>"
        )

    if len(message.command) < 2:
        return await message.reply(
            "<b>▸ ᴀᴜᴅɪᴏ-ᴠɪᴅᴇᴏ sʏɴᴄ</b>\n"
            f"<blockquote>"
            f"<b>◈ Current Offset :</b> <code>{info.audio_offset:+.2f}s</code>\n\n"
            f"Aawaj jaldi aa rahi ho (delay audio): <code>/avsync +0.5</code>\n"
            f"Aawaj late aa rahi ho (advance audio): <code>/avsync -0.5</code>\n"
            f"Reset karne ke liye: <code>/avsync 0</code>"
            f"</blockquote>"
        )

    offset = parse_float_offset(message.command[1])
    if offset is None:
        return await message.reply(
            "<blockquote><code>Seconds me number do (jaise +0.5, -0.5, ya 0).</code></blockquote>"
        )

    async with chat_locks[chat_id]:
        pos = info.current_position()
        info.audio_offset = offset
        info.recover_count = 0
        await launch_rtmp_stream(chat_id, info, start_sec=pos)
        await message.reply(
            render_now_playing(chat_id, info, f"Audio Sync {offset:+.2f}s"),
            reply_markup=build_controls(
                paused=False, has_queue=bool(chat_queues[chat_id])
            ),
        )


@bot.on_message(
    filters.command("mode", prefixes=["/", "!"], case_sensitive=False)
)
async def mode_command(_, message: Message):
    chat_id = message.chat.id
    if len(message.command) < 2 or message.command[1].lower() not in ("auto", "smooth", "copy"):
        cur = chat_video_mode.get(chat_id, "auto")
        return await message.reply(
            "<b>▸ sᴛʀᴇᴀᴍ ᴍᴏᴅᴇ</b>\n"
            f"<blockquote>"
            f"<b>◈ Current :</b> <code>{cur}</code>\n"
            f"<b>◈ auto :</b> <code>H.264 &lt;=6.5Mbps Copy + Auto-Lag Backup/Restore</code>\n"
            f"<b>◈ smooth :</b> <code>Har movie par zero-stutter capped encode</code>\n"
            f"<b>◈ copy :</b> <code>Force 100% Original Copy (H.264)</code>\n\n"
            f"Switch: <code>/mode auto</code> | <code>/mode smooth</code> | <code>/mode copy</code>"
            f"</blockquote>"
        )

    new_mode = message.command[1].lower()
    chat_video_mode[chat_id] = new_mode
    info = active_streams.get(chat_id)

    if info:
        async with chat_locks[chat_id]:
            pos = info.current_position()
            info.override_mode = None
            info.override_height = None
            info.block_copy_restore = False
            info.restore_attempts = 0
            info.fallback_note = ""
            info.recover_count = 0
            await launch_rtmp_stream(chat_id, info, start_sec=pos)
            return await message.reply(
                render_now_playing(chat_id, info, f"Mode switched to {new_mode}"),
                reply_markup=build_controls(
                    paused=False, has_queue=bool(chat_queues[chat_id])
                ),
            )

    await message.reply(f"<blockquote><code>Stream mode '{new_mode}' set ho gaya.</code></blockquote>")


@bot.on_message(
    filters.command("quality", prefixes=["/", "!"], case_sensitive=False)
)
async def quality_command(_, message: Message):
    chat_id = message.chat.id
    if len(message.command) < 2 or message.command[1] not in ("480", "720", "1080"):
        cur = chat_quality_cap.get(chat_id, 1080)
        return await message.reply(
            "<b>▸ ǫᴜᴀʟɪᴛʏ sᴇᴛᴛɪɴɢ</b>\n"
            f"<blockquote>"
            f"<b>◈ Current Encode Cap :</b> <code>{cur}p</code>\n"
            f"<b>◈ Switch :</b> <code>/quality 1080</code> | <code>/quality 720</code> | <code>/quality 480</code>"
            f"</blockquote>"
        )

    new_cap = int(message.command[1])
    chat_quality_cap[chat_id] = new_cap
    info = active_streams.get(chat_id)

    if info:
        async with chat_locks[chat_id]:
            info.override_height = None
            info.restore_attempts = 0
            use_copy, _, _ = resolve_video_strategy(chat_id, info)
            if not use_copy:
                pos = info.current_position()
                info.fallback_note = ""
                info.recover_count = 0
                await launch_rtmp_stream(chat_id, info, start_sec=pos)
                return await message.reply(
                    render_now_playing(chat_id, info, f"Switched to {new_cap}p"),
                    reply_markup=build_controls(
                        paused=False, has_queue=bool(chat_queues[chat_id])
                    ),
                )

    await message.reply(
        f"<blockquote><code>Encode quality cap {new_cap}p set ho gaya.</code></blockquote>"
    )


@bot.on_message(
    filters.command("restart", prefixes=["/", "!"], case_sensitive=False)
)
async def restart_command(_, message: Message):
    if not is_authorized(message.from_user.id if message.from_user else None):
        return await message.reply(
            "<blockquote><code>Sirf Bot Owner /restart use kar sakta hai.</code></blockquote>"
        )

    status_msg = await message.reply(
        "<b>▸ ʀᴇsᴛᴀʀᴛɪɴɢ ʙᴏᴛ...</b>\n"
        "<blockquote><code>GitHub Actions restart.yml dispatch kar raha hoon...</code></blockquote>"
    )
    try:
        await dispatch_github_restart(reason="cmd_restart")
        await status_msg.edit(
            "<b>▸ ʀᴇsᴛᴀʀᴛ ᴛʀɪɢɢᴇʀᴇᴅ</b>\n"
            "<blockquote><code>Purana runner cancel karke naya bot 20-30s me online aa jayega.</code></blockquote>"
        )
        asyncio.create_task(schedule_clean_exit(1.5))
    except Exception as e:
        if GH_RUN_ID and (time.monotonic() - BOOT_TIME) > 35.0:
            await status_msg.edit(
                "<b>▸ ʙᴀᴄᴋᴜᴘ ʀᴇsᴛᴀʀᴛ ᴀᴄᴛɪᴠᴇ</b>\n"
                "<blockquote><code>API dispatch fail hua -> clean exit kar raha hoon, auto-restarter 15-30s me naya bot chala dega.</code></blockquote>"
            )
            asyncio.create_task(schedule_clean_exit(1.5))
        else:
            await status_msg.edit(
                "<b>▸ ʀᴇsᴛᴀʀᴛ ꜰᴀɪʟᴇᴅ</b>\n"
                f"<blockquote><code>{format_error(e)}</code></blockquote>"
            )


@bot.on_message(
    filters.command(["play", "fplay"], prefixes=["/", "!"], case_sensitive=False)
)
async def play_command(_, message: Message):
    force = message.command[0].lower() == "fplay"
    chat_id = message.chat.id
    print(f"[CMD] /{message.command[0]} in chat {chat_id}")

    try:
        get_rtmp_target(chat_id)
    except ValueError as e:
        return await message.reply(
            "<b>▸ ʀᴛᴍᴘ ɴᴏᴛ sᴇᴛ</b>\n"
            f"<blockquote><code>{format_error(e)}</code></blockquote>"
        )

    status_msg = await message.reply(
        "<b>▸ ᴄᴏɴɴᴇᴄᴛɪɴɢ...</b>\n"
        "<blockquote><code>Video metadata fetch ho raha hai...</code></blockquote>"
    )

    try:
        item = await resolve_play_request(message)
    except Exception as e:
        return await status_msg.edit(
            "<b>▸ ᴘʟᴀʏ ᴇʀʀᴏʀ</b>\n"
            f"<blockquote><code>{format_error(e)}</code></blockquote>"
        )

    async with chat_locks[chat_id]:
        if not force and chat_id in active_streams:
            if len(chat_queues[chat_id]) >= MAX_QUEUE_SIZE:
                return await status_msg.edit(
                    f"<blockquote><code>Queue full hai (max {MAX_QUEUE_SIZE}). Pehle /clear ya /fplay use karo.</code></blockquote>"
                )
            chat_queues[chat_id].append(item)
            return await status_msg.edit(
                "<b>▸ ᴀᴅᴅᴇᴅ ᴛᴏ ǫᴜᴇᴜᴇ</b>\n"
                f"<blockquote>"
                f"<b>◈ Position :</b> <code>#{len(chat_queues[chat_id])}</code>\n"
                f"<b>◈ Title :</b> <code>{html.escape(item['raw_title'][:55])}</code>\n"
                f"<b>◈ Size :</b> <code>{item['size_str']}</code>"
                f"</blockquote>\n"
                f"<i>Turant chalane ke liye /skip ya /fplay use karo.</i>"
            )

        try:
            await prepare_and_play_item(chat_id, item, status_msg)
        except Exception as e:
            traceback.print_exc()
            await status_msg.edit(
                "<b>▸ ʀᴛᴍᴘ ᴇʀʀᴏʀ</b>\n"
                f"<blockquote><code>{format_error(e)}</code></blockquote>"
            )


@bot.on_message(
    filters.command(["np", "now"], prefixes=["/", "!"], case_sensitive=False)
)
async def now_playing_command(_, message: Message):
    chat_id = message.chat.id
    info = active_streams.get(chat_id)
    if not info:
        return await message.reply(
            "<blockquote><code>Abhi koi movie play nahi ho rahi.</code></blockquote>"
        )
    status_text = "Paused" if info.paused else "RTMP Live"
    msg = await message.reply(
        render_now_playing(chat_id, info, status_text),
        reply_markup=build_controls(
            paused=info.paused, has_queue=bool(chat_queues[chat_id])
        ),
    )
    info.status_msg = msg


@bot.on_message(
    filters.command(["queue", "q"], prefixes=["/", "!"], case_sensitive=False)
)
async def queue_command(_, message: Message):
    chat_id = message.chat.id
    info = active_streams.get(chat_id)
    q = chat_queues[chat_id]

    if not info and not q:
        return await message.reply(
            "<blockquote><code>Queue khaali hai aur koi stream active nahi hai.</code></blockquote>"
        )

    lines = []
    if info:
        lines.append(
            f"<b>▶ Now :</b> <code>{info.title}</code> ({format_duration(info.current_position())})"
        )
    if q:
        lines.append("")
        for idx, item in enumerate(q, 1):
            lines.append(
                f"<b>{idx}.</b> <code>{html.escape(item['raw_title'][:45])}</code> ({item['size_str']})"
            )
    else:
        lines.append("\n<i>Queue me koi next movie nahi hai.</i>")

    await message.reply(
        "<b>▸ ᴍᴏᴠɪᴇ ǫᴜᴇᴜᴇ</b>\n<blockquote>" + "\n".join(lines) + "</blockquote>"
    )


@bot.on_message(
    filters.command(["skip", "next"], prefixes=["/", "!"], case_sensitive=False)
)
async def skip_command(_, message: Message):
    chat_id = message.chat.id
    async with chat_locks[chat_id]:
        if not chat_queues[chat_id]:
            return await message.reply(
                "<blockquote><code>Queue me aage koi movie nahi hai. Band karne ke liye /stop use karo.</code></blockquote>"
            )
        next_item = chat_queues[chat_id].popleft()
        status_msg = await message.reply(
            "<b>▸ sᴋɪᴘᴘɪɴɢ ᴛᴏ ɴᴇxᴛ...</b>\n"
            f"<blockquote><code>{html.escape(next_item['raw_title'][:55])}</code></blockquote>"
        )
        try:
            await prepare_and_play_item(chat_id, next_item, status_msg)
        except Exception as e:
            traceback.print_exc()
            await status_msg.edit(
                "<b>▸ sᴋɪᴘ ᴇʀʀᴏʀ</b>\n"
                f"<blockquote><code>{format_error(e)}</code></blockquote>"
            )


@bot.on_message(
    filters.command("clear", prefixes=["/", "!"], case_sensitive=False)
)
async def clear_command(_, message: Message):
    chat_id = message.chat.id
    count = len(chat_queues[chat_id])
    chat_queues[chat_id].clear()
    await message.reply(
        f"<blockquote><code>Queue clear kar diya ({count} movie(s) removed).</code></blockquote>"
    )


@bot.on_message(
    filters.command("seek", prefixes=["/", "!"], case_sensitive=False)
)
async def seek_command(_, message: Message):
    chat_id = message.chat.id
    info = active_streams.get(chat_id)
    if not info:
        return await message.reply(
            "<blockquote><code>Abhi koi RTMP movie play nahi ho rahi.</code></blockquote>"
        )

    if len(message.command) < 2:
        return await message.reply(
            "<b>▸ sᴇᴇᴋ ᴜsᴀɢᴇ</b>\n"
            "<blockquote><code>/seek 45:00</code> ya <code>/seek +30</code> / <code>/seek -30</code></blockquote>"
        )

    target_sec = parse_timestamp(message.command[1], current_pos=info.current_position())
    if target_sec is None:
        return await message.reply(
            "<blockquote><code>Format galat hai. Example: /seek 45:00 ya /seek +60</code></blockquote>"
        )

    if info.duration_sec and target_sec >= max(1, int(info.duration_sec) - 3):
        return await message.reply(
            f"<blockquote><code>Video sirf {info.duration_str} lambi hai.</code></blockquote>"
        )

    async with chat_locks[chat_id]:
        status_msg = await message.reply(
            f"<blockquote><code>Jumping to {format_duration(target_sec)}...</code></blockquote>"
        )
        try:
            info.recover_count = 0
            info.safe_seek_fallback = False
            await launch_rtmp_stream(chat_id, info, start_sec=target_sec)
            info.status_msg = status_msg
            await status_msg.edit(
                render_now_playing(
                    chat_id, info, f"Seeked to {format_duration(target_sec)}"
                ),
                reply_markup=build_controls(
                    paused=False, has_queue=bool(chat_queues[chat_id])
                ),
            )
        except Exception as e:
            await status_msg.edit(
                f"<b>▸ sᴇᴇᴋ ᴇʀʀᴏʀ</b>\n<blockquote><code>{format_error(e)}</code></blockquote>"
            )


@bot.on_message(
    filters.command("audio", prefixes=["/", "!"], case_sensitive=False)
)
async def audio_command(_, message: Message):
    chat_id = message.chat.id
    info = active_streams.get(chat_id)
    if not info:
        return await message.reply(
            "<blockquote><code>Abhi koi movie play nahi ho rahi.</code></blockquote>"
        )

    if len(info.audio_tracks) <= 1:
        return await message.reply(
            "<blockquote><code>Is movie me sirf 1 audio track hai.</code></blockquote>"
        )

    if len(message.command) < 2 or not message.command[1].isdigit():
        lines = "\n".join(
            f"<b>{i + 1}.</b> <code>{html.escape(t)}</code>"
            for i, t in enumerate(info.audio_tracks)
        )
        return await message.reply(
            f"<b>▸ ᴀᴜᴅɪᴏ ᴛʀᴀᴄᴋs</b>\n<blockquote>{lines}\n\n"
            f"Switch karne ke liye: <code>/audio 2</code></blockquote>"
        )

    pick = int(message.command[1]) - 1
    if pick < 0 or pick >= len(info.audio_tracks):
        return await message.reply(
            f"<blockquote><code>1 se {len(info.audio_tracks)} ke beech number do.</code></blockquote>"
        )

    async with chat_locks[chat_id]:
        pos = info.current_position()
        info.audio_index = pick
        info.recover_count = 0
        await launch_rtmp_stream(chat_id, info, start_sec=pos)
        await message.reply(
            render_now_playing(chat_id, info, f"Audio switched to Track {pick + 1}"),
            reply_markup=build_controls(
                paused=False, has_queue=bool(chat_queues[chat_id])
            ),
        )


@bot.on_message(
    filters.command("pause", prefixes=["/", "!"], case_sensitive=False)
)
async def pause_command(_, message: Message):
    chat_id = message.chat.id
    info = active_streams.get(chat_id)
    if not info:
        return await message.reply(
            "<blockquote><code>Koi active stream nahi hai.</code></blockquote>"
        )

    async with chat_locks[chat_id]:
        info.paused_pos = info.current_position()
        info.paused = True
        # Pause ke dauran background SSD download chalta rahega (stop_turbo_worker=False)
        await stop_ffmpeg_process(info, clear_disk=False, stop_turbo_worker=False)
        await message.reply(
            f"<blockquote><b>❚❚ Paused at {format_duration(info.paused_pos)}.</b>\n"
            f"<code>Background SSD download chalu hai • /resume se yahin se start hoga.</code></blockquote>"
        )


@bot.on_message(
    filters.command("resume", prefixes=["/", "!"], case_sensitive=False)
)
async def resume_command(_, message: Message):
    chat_id = message.chat.id
    info = active_streams.get(chat_id)
    if not info:
        return await message.reply(
            "<blockquote><code>Koi paused stream nahi hai.</code></blockquote>"
        )

    async with chat_locks[chat_id]:
        pos = info.paused_pos
        info.recover_count = 0
        await launch_rtmp_stream(chat_id, info, start_sec=pos)
        await message.reply(
            render_now_playing(chat_id, info, f"Resumed from {format_duration(pos)}"),
            reply_markup=build_controls(
                paused=False, has_queue=bool(chat_queues[chat_id])
            ),
        )


@bot.on_message(
    filters.command(["stop", "end"], prefixes=["/", "!"], case_sensitive=False)
)
async def stop_command(_, message: Message):
    chat_id = message.chat.id
    async with chat_locks[chat_id]:
        info = active_streams.pop(chat_id, None)
        chat_queues[chat_id].clear()
        await stop_ffmpeg_process(info, clear_disk=True)
        await message.reply(
            "<b>▸ sᴛʀᴇᴀᴍ ᴇɴᴅᴇᴅ</b>\n"
            "<blockquote><code>RTMP broadcast band aur SSD cache clear kar diya gaya hai.</code></blockquote>"
        )


# ================= INLINE BUTTON CONTROLS =================
@bot.on_callback_query(
    filters.regex(
        "^vc_(pause|resume|stop|close|seek_back|seek_fwd|restart|rtmp_info|sys_info|sync|skip|help)$"
    )
)
async def vc_controls_handler(_, query: CallbackQuery):
    chat_id = query.message.chat.id
    action = query.data[3:]
    actor = html.escape(query.from_user.first_name if query.from_user else "User")

    if action == "close":
        with suppress(Exception):
            await query.message.delete()
        return

    if action == "help":
        await query.answer()
        with suppress(MessageNotModified):
            await query.message.edit_text(
                render_help_text(),
                reply_markup=InlineKeyboardMarkup(
                    [[InlineKeyboardButton("✕ Close", callback_data="vc_close")]]
                ),
            )
        return

    if action == "rtmp_info":
        server, key = get_rtmp_pair(chat_id)
        b_status = "Ready" if has_backup_rtmp() else "Not Set"
        return await query.answer(
            f"Primary: {server or 'Not Set'}\nKey: {mask_key(key)}\nBackup RTMP: {b_status}",
            show_alert=True,
        )

    if action == "sys_info":
        uptime = format_duration(int(time.monotonic() - BOOT_TIME))
        disk_mode = "SSD" if store.disk_enabled else "RAM-Backup"
        return await query.answer(
            f"Uptime: {uptime}\nRAM: {get_process_ram_mb()}\nSSD Cache: {store.total_disk_mb()} MiB ({disk_mode})\nFree SSD: {store.free_disk_gb()}\nActive: {len(active_streams)}",
            show_alert=True,
        )

    if action == "restart":
        if not is_authorized(query.from_user.id if query.from_user else None):
            return await query.answer(
                "Sirf Bot Owner restart kar sakta hai.", show_alert=True
            )
        await query.answer("Restarting via GitHub Actions...")
        try:
            await dispatch_github_restart(reason=f"button_{actor}")
            with suppress(MessageNotModified):
                await query.message.edit_text(
                    "<b>▸ ʀᴇsᴛᴀʀᴛ ᴛʀɪɢɢᴇʀᴇᴅ</b>\n"
                    f"<blockquote><code>Triggered by {actor} • Naya bot 20-30s me online aa jayega.</code></blockquote>"
                )
            asyncio.create_task(schedule_clean_exit(1.5))
        except Exception as e:
            if GH_RUN_ID and (time.monotonic() - BOOT_TIME) > 35.0:
                with suppress(MessageNotModified):
                    await query.message.edit_text(
                        "<b>▸ ʙᴀᴄᴋᴜᴘ ʀᴇsᴛᴀʀᴛ ᴀᴄᴛɪᴠᴇ</b>\n"
                        "<blockquote><code>Auto-restarter 15-30s me naya bot start kar dega.</code></blockquote>"
                    )
                asyncio.create_task(schedule_clean_exit(1.5))
            else:
                err = str(e).strip() or e.__class__.__name__
                await query.answer(f"Restart failed: {err[:120]}", show_alert=True)
        return

    async with chat_locks[chat_id]:
        info = active_streams.get(chat_id)
        try:
            if action == "sync":
                if not info:
                    return await query.answer(
                        "Koi active stream nahi hai.", show_alert=True
                    )
                status_text = "Paused" if info.paused else "RTMP Live"
                with suppress(MessageNotModified):
                    await query.message.edit_text(
                        render_now_playing(chat_id, info, status_text),
                        reply_markup=build_controls(
                            paused=info.paused, has_queue=bool(chat_queues[chat_id])
                        ),
                    )
                await query.answer("Progress & SSD % synced")

            elif action == "skip":
                if not chat_queues[chat_id]:
                    return await query.answer("Queue khaali hai.", show_alert=True)
                next_item = chat_queues[chat_id].popleft()
                await query.answer("Skipping to next movie...")
                await prepare_and_play_item(chat_id, next_item, query.message)

            elif action == "pause":
                if not info:
                    return await query.answer(
                        "Koi active stream nahi hai.", show_alert=True
                    )
                info.paused_pos = info.current_position()
                info.paused = True
                await stop_ffmpeg_process(info, clear_disk=False, stop_turbo_worker=False)
                with suppress(MessageNotModified):
                    await query.message.edit_text(
                        render_now_playing(chat_id, info, f"Paused by {actor}"),
                        reply_markup=build_controls(
                            paused=True, has_queue=bool(chat_queues[chat_id])
                        ),
                    )
                await query.answer("Paused (SSD download still running)")

            elif action == "resume":
                if not info:
                    return await query.answer(
                        "Koi paused stream nahi hai.", show_alert=True
                    )
                pos = info.paused_pos
                await query.answer(f"Resuming at {format_duration(pos)}...")
                info.recover_count = 0
                await launch_rtmp_stream(chat_id, info, start_sec=pos)
                with suppress(MessageNotModified):
                    await query.message.edit_text(
                        render_now_playing(chat_id, info, "RTMP Live"),
                        reply_markup=build_controls(
                            paused=False, has_queue=bool(chat_queues[chat_id])
                        ),
                    )

            elif action in ("seek_back", "seek_fwd"):
                if not info:
                    return await query.answer(
                        "Koi active stream nahi hai.", show_alert=True
                    )
                delta = -30 if action == "seek_back" else 30
                target_sec = max(0, info.current_position() + delta)
                await query.answer(f"Jumping to {format_duration(target_sec)}...")
                info.recover_count = 0
                info.safe_seek_fallback = False
                await launch_rtmp_stream(chat_id, info, start_sec=target_sec)
                with suppress(MessageNotModified):
                    await query.message.edit_text(
                        render_now_playing(chat_id, info, f"Seeked by {actor}"),
                        reply_markup=build_controls(
                            paused=False, has_queue=bool(chat_queues[chat_id])
                        ),
                    )

            elif action == "stop":
                info = active_streams.pop(chat_id, None)
                chat_queues[chat_id].clear()
                await stop_ffmpeg_process(info, clear_disk=True)
                with suppress(MessageNotModified):
                    await query.message.edit_text(
                        "<b>▸ sᴛʀᴇᴀᴍ sᴛᴏᴘᴘᴇᴅ</b>\n"
                        f"<blockquote><code>Stopped by {actor} • RTMP ended &amp; SSD cleared.</code></blockquote>"
                    )
                await query.answer("Stream stopped")

        except Exception as e:
            err = str(e).strip() or e.__class__.__name__
            await query.answer(f"Error: {err[:120]}", show_alert=True)


# ================= SERVER & STARTUP =================
async def start_http_server() -> web.AppRunner:
    app = web.Application()
    app.router.add_get("/stream/{chat_id}/{msg_id}", stream_handler)
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", STREAM_PORT)
    await site.start()
    return runner


async def register_bot_commands():
    commands = [
        BotCommand("help", "Sabhi commands aur unka exact use dekhein"),
        BotCommand("play", "Play/queue karein: /play <link> [45:00] ya video reply"),
        BotCommand("fplay", "Queue bypass karke turant play karein"),
        BotCommand("np", "Live progress bar, speed aur SSD % dekhein"),
        BotCommand("seek", "Time jump karein (45:00 ya +30)"),
        BotCommand("audio", "Dual-audio movie ka track badlein"),
        BotCommand("avsync", "Audio-video sync offset (+0.5 / -0.5 / 0)"),
        BotCommand("mode", "auto | smooth | copy stream mode"),
        BotCommand("quality", "Encode quality cap badlein (1080/720/480)"),
        BotCommand("queue", "Waiting movies ki list dekhein"),
        BotCommand("skip", "Next queued movie par skip karein"),
        BotCommand("clear", "Queue clear karein"),
        BotCommand("pause", "Stream pause karein (SSD download chalta rahega)"),
        BotCommand("resume", "Paused stream wapas chalayein"),
        BotCommand("stop", "Stream band aur SSD cache clear karein"),
        BotCommand("setrtmp", "Primary RTMP Server URL aur Stream Key set karein"),
        BotCommand("setbackup", "Backup RTMP Server URL aur Stream Key set karein"),
        BotCommand("rtmp", "Primary + Backup RTMP config dekhein"),
        BotCommand("status", "Bot uptime, RAM aur SSD cache stats dekhein"),
        BotCommand("restart", "GitHub Actions se bot restart karein"),
    ]
    with suppress(Exception):
        await bot.set_bot_commands(commands)


async def notify_owner_boot(me):
    if not OWNER_ID:
        return
    with suppress(Exception):
        await bot.send_message(
            OWNER_ID,
            "<b>▸ ʙᴏᴛ ᴏɴʟɪɴᴇ (ꜰᴀɪʟ-sᴀꜰᴇ ʀᴇᴀᴅʏ)</b>\n"
            f"<blockquote>"
            f"<b>◈ Bot :</b> <code>@{me.username}</code>\n"
            f"<b>◈ Run ID :</b> <code>{GH_RUN_ID or 'Local'}</code>\n"
            f"<b>◈ Engine :</b> <code>Full 0→100% SSD • Auto-Backup • Auto-Restore</code>"
            f"</blockquote>",
        )


async def main():
    store.reset_dir()

    for sig in (signal.SIGINT, signal.SIGTERM):
        with suppress(NotImplementedError):
            loop.add_signal_handler(sig, stop_event.set)

    await bot.start()
    await register_bot_commands()
    me = await bot.get_me()
    print(f"Bot online: @{me.username} ({me.first_name})")

    runner = await start_http_server()
    print(
        f"Fail-Safe RTMP Bot running on 127.0.0.1:{STREAM_PORT} "
        f"(Full 0->100% SSD Cache + Auto-Backup + Auto-Restore)"
    )
    await notify_owner_boot(me)

    try:
        await stop_event.wait()
    finally:
        print("Shutting down cleanly...")
        for info in list(active_streams.values()):
            await stop_ffmpeg_process(info, clear_disk=True)
        await store.stop_all_turbo()
        shutil.rmtree(DISK_CACHE_DIR, ignore_errors=True)
        await runner.cleanup()
        with suppress(Exception):
            await bot.stop()


if __name__ == "__main__":
    try:
        loop.run_until_complete(main())
    except KeyboardInterrupt:
        pass