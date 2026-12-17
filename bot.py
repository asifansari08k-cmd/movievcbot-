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
from pathlib import Path

try:
    import uvloop
    uvloop.install()
except ImportError:
    pass

# Client init se pehle ek hi shared event loop set karo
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

# Bot Owner ID (/setrtmp & /restart sirf is ID par chalega)
OWNER_ID = 9199947957

# Default Telegram RTMP ("Stream With...") — bot me /setrtmp se bhi badal sakte ho
DEFAULT_RTMP_SERVER = "rtmps://dc5-1.rtmp.t.me/s/"
DEFAULT_RTMP_KEY = "5945022576:78EXt6purLUEhAUcU9qTjA"

# GitHub Actions auto-injected vars (inko touch mat karna)
GH_TOKEN = (os.environ.get("GH_PAT") or os.environ.get("GITHUB_TOKEN") or "").strip()
GH_REPO = os.environ.get("GITHUB_REPOSITORY", "").strip()
GH_RUN_ID = os.environ.get("GITHUB_RUN_ID", "").strip()
GH_REF = os.environ.get("GITHUB_REF_NAME", "main").strip()

# Zero-Lag Streaming & Turbo NVMe SSD Buffer Tuning
STREAM_PORT = 8080
CHUNK_SIZE = 1024 * 1024  # 1 MiB Telegram chunk
MAX_RAM_CHUNKS = 48       # 48 MiB hot RAM LRU cache
MAX_PINNED_CHUNKS = 12    # Header + EOF (moov/Cues) RAM me pinned
TURBO_BUFFER_CHUNKS = 250 # 250 MiB (~15-30 min) rolling SSD buffer ahead of playback
KEEP_BEHIND_CHUNKS = 20   # 20 MiB peeche tak cached rakho (instant -30s seek ke liye)
DISK_CACHE_DIR = Path("/tmp/vc_disk_cache")
MAX_PARALLEL_FETCHES = 4
CHUNK_RETRIES = 4
CACHE_TTL = 1800
MAX_CACHE_ITEMS = 120
MAX_AUTO_RECOVER = 3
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

# Runtime state
global_rtmp: list[str] = [DEFAULT_RTMP_SERVER.strip(), DEFAULT_RTMP_KEY.strip()]
chat_rtmp: dict[int, tuple[str, str]] = {}
chat_quality_cap: dict[int, int] = {}  # default 1080, switchable via /quality 1080|720|480
chat_video_mode: dict[int, str] = {}   # "auto" (H.264 copy) ya "smooth" (capped H.264)

msg_cache: dict[str, tuple[Message, float]] = {}
active_streams: dict[int, dict] = {}
chat_queues: dict[int, deque] = defaultdict(deque)
chat_locks: dict[int, asyncio.Lock] = defaultdict(asyncio.Lock)

# Hybrid RAM + NVMe SSD Chunk Cache
pinned_chunks: OrderedDict[tuple[str, int], bytes] = OrderedDict()
chunk_cache: OrderedDict[tuple[str, int], bytes] = OrderedDict()
disk_cached_indices: dict[str, set[int]] = defaultdict(set)
inflight_chunks: dict[tuple[str, int], asyncio.Task] = {}
fetch_semaphore = asyncio.Semaphore(MAX_PARALLEL_FETCHES)

# Continuous Turbo Pre-Downloader state per file_uid
turbo_workers: dict[str, dict] = {}
demand_waiters = 0


# ================= HELPERS =================
def format_error(exc: Exception) -> str:
    text = str(exc).strip()
    return html.escape(text if text else exc.__class__.__name__)


def is_authorized(user_id: int | None) -> bool:
    if OWNER_ID is None:
        return True
    return user_id == OWNER_ID


def get_rtmp_pair(chat_id: int) -> tuple[str, str]:
    if chat_id in chat_rtmp:
        return chat_rtmp[chat_id]
    return global_rtmp[0], global_rtmp[1]


def get_rtmp_target(chat_id: int) -> str:
    server, key = get_rtmp_pair(chat_id)
    if not server or not key:
        raise ValueError(
            "RTMP Server/Key set nahi hai. Pehle chalao:\n/setrtmp rtmps://dc5-1.rtmp.t.me/s/ YOUR_STREAM_KEY"
        )
    return f"{server.strip().rstrip('/')}/{key.strip().lstrip('/')}"


def mask_key(key: str) -> str:
    if not key:
        return "Not Set"
    if len(key) <= 10:
        return "***"
    return f"{key[:6]}...{key[-4:]}"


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
    if pd:
        return f"https://pixeldrain.com/api/file/{pd.group(1)}"
    return url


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
                    kb = int(line.split()[1])
                    return f"{kb / 1024:.1f} MB"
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

    if sign != 0:
        return max(0, current_pos + (sign * total))
    return max(0, total)


def get_current_position(info: dict) -> int:
    if info["paused"]:
        pos = info["paused_pos"]
    else:
        pos = info["base_offset"] + int(time.monotonic() - info["started_at"])
    dur = info.get("duration_sec")
    if dur:
        return min(pos, int(dur))
    return max(0, pos)


def render_progress_bar(pos: int, dur: int | None, length: int = 12) -> str:
    if not dur or dur <= 0:
        return "━━●─────────"
    ratio = max(0.0, min(1.0, pos / dur))
    filled = min(length - 1, int(ratio * length))
    return "━" * filled + "●" + "─" * (length - filled - 1)


def get_buffer_ahead_mb(file_uid: str | None) -> int:
    if not file_uid:
        return 0
    state = turbo_workers.get(file_uid)
    if not state:
        return 0
    head = state.get("play_head", 0)
    cached_set = disk_cached_indices.get(file_uid, set())
    count = 0
    for idx in range(head + 1, head + TURBO_BUFFER_CHUNKS + 1):
        if (
            idx in cached_set
            or (file_uid, idx) in chunk_cache
            or (file_uid, idx) in pinned_chunks
        ):
            count += 1
        else:
            break
    return count


def build_start_buttons() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("◈ RTMP Status", callback_data="vc_rtmp_info"),
                InlineKeyboardButton("◈ System", callback_data="vc_sys_info"),
            ],
            [
                InlineKeyboardButton("↻ Restart Bot", callback_data="vc_restart"),
            ],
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
    chat_id: int, info: dict, status_text: str = "RTMP Live"
) -> str:
    pos = get_current_position(info)
    dur_sec = info.get("duration_sec")
    pos_text = format_duration(pos)
    dur_text = info["duration_str"]
    bar = render_progress_bar(pos, dur_sec)
    timeline = (
        f"{pos_text}  {bar}  {dur_text}"
        if dur_text != "Unknown"
        else f"{pos_text}  {bar}"
    )

    audio_line = ""
    tracks = info.get("audio_tracks", [])
    if len(tracks) > 1:
        idx = info.get("audio_index", 0)
        cur = tracks[idx] if idx < len(tracks) else tracks[0]
        audio_line = (
            f"\n<b>◈ Audio :</b> <code>Track {idx + 1}/{len(tracks)} ({cur})</code>"
        )

    buf_mb = get_buffer_ahead_mb(info.get("file_uid"))
    buf_line = f"\n<b>◈ SSD Buffer :</b> <code>{buf_mb} MB ahead</code>" if info.get("file_uid") else ""

    q_len = len(chat_queues[chat_id])
    queue_line = f"\n<b>◈ Queue :</b> <code>{q_len} movie(s) waiting</code>" if q_len else ""

    return (
        f"<b>▸ ɴᴏᴡ ᴘʟᴀʏɪɴɢ ᴏɴ ᴠᴄ (ʀᴛᴍᴘ)</b>\n"
        f"<blockquote>"
        f"<b>◈ Title :</b> <code>{info['title']}</code>\n"
        f"<b>◈ Progress :</b> <code>{timeline}</code>\n"
        f"<b>◈ Size :</b> <code>{info['size']}</code>\n"
        f"<b>◈ Quality :</b> <code>{info['quality']}</code>{audio_line}{buf_line}{queue_line}\n"
        f"<b>◈ Status :</b> <code>{status_text}</code>"
        f"</blockquote>\n"
        f"<b>❖ Requested by :</b> {info['requester']}"
    )


def put_cached_message(chat_id: int | str, msg_id: int, msg: Message):
    key = f"{chat_id}:{msg_id}"
    now = time.monotonic()
    if len(msg_cache) >= MAX_CACHE_ITEMS:
        expired = [k for k, (_, ts) in msg_cache.items() if (now - ts) >= CACHE_TTL]
        for k in expired:
            msg_cache.pop(k, None)
        if len(msg_cache) >= MAX_CACHE_ITEMS:
            oldest = min(msg_cache, key=lambda k: msg_cache[k][1])
            msg_cache.pop(oldest, None)
    msg_cache[key] = (msg, now)


async def get_cached_message(chat_id: int | str, msg_id: int) -> Message | None:
    key = f"{chat_id}:{msg_id}"
    now = time.monotonic()

    cached = msg_cache.get(key)
    if cached and (now - cached[1]) < CACHE_TTL:
        return cached[0]

    msg = await bot.get_messages(chat_id, msg_id)
    if not msg or msg.empty:
        return None

    put_cached_message(chat_id, msg_id, msg)
    return msg


# ================= GITHUB ACTIONS MANUAL RESTART =================
async def dispatch_github_restart(reason: str = "manual_bot") -> None:
    if not GH_TOKEN or not GH_REPO:
        raise RuntimeError(
            "GitHub env missing (GH_PAT / GITHUB_REPOSITORY). Workflow run ke andar hi /restart chalega."
        )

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

    timeout = aiohttp.ClientTimeout(total=15)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post(url, headers=headers, json=payload) as resp:
            if resp.status != 204:
                body = await resp.text()
                raise RuntimeError(f"GitHub API {resp.status}: {body[:160]}")


async def schedule_clean_exit(delay: float = 1.5):
    await asyncio.sleep(delay)
    stop_event.set()


# ================= HYBRID RAM + NVME SSD TURBO BUFFER =================
def _safe_uid_dir(file_uid: str) -> Path:
    safe = re.sub(r"[^a-zA-Z0-9_-]", "_", file_uid)
    return DISK_CACHE_DIR / safe


def _write_chunk_disk_sync(file_uid: str, idx: int, data: bytes):
    folder = _safe_uid_dir(file_uid)
    folder.mkdir(parents=True, exist_ok=True)
    tmp_path = folder / f"{idx}.tmp"
    final_path = folder / f"{idx}.chk"
    tmp_path.write_bytes(data)
    os.replace(tmp_path, final_path)


def _read_chunk_disk_sync(file_uid: str, idx: int) -> bytes | None:
    path = _safe_uid_dir(file_uid) / f"{idx}.chk"
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def _prune_old_disk_chunks_sync(file_uid: str, min_keep_idx: int, protected: set[int]):
    cached = disk_cached_indices.get(file_uid)
    if not cached:
        return
    folder = _safe_uid_dir(file_uid)
    to_remove = [i for i in list(cached) if i < min_keep_idx and i not in protected]
    for i in to_remove:
        cached.discard(i)
        with suppress(FileNotFoundError, OSError):
            (folder / f"{i}.chk").unlink()


def _cleanup_file_disk_cache_sync(file_uid: str):
    disk_cached_indices.pop(file_uid, None)
    shutil.rmtree(_safe_uid_dir(file_uid), ignore_errors=True)


def _store_ram_chunk(key: tuple[str, int], data: bytes, pin: bool = False):
    if pin:
        pinned_chunks[key] = data
        pinned_chunks.move_to_end(key)
        while len(pinned_chunks) > MAX_PINNED_CHUNKS:
            pinned_chunks.popitem(last=False)
        return

    chunk_cache[key] = data
    chunk_cache.move_to_end(key)
    while len(chunk_cache) > MAX_RAM_CHUNKS:
        chunk_cache.popitem(last=False)


def has_chunk_anywhere(file_uid: str, idx: int) -> bool:
    key = (file_uid, idx)
    return (
        key in pinned_chunks
        or key in chunk_cache
        or idx in disk_cached_indices.get(file_uid, set())
    )


async def stop_turbo_worker(file_uid: str | None, *, clear_disk: bool = False):
    if not file_uid:
        return
    state = turbo_workers.pop(file_uid, None)
    if state:
        task = state.get("task")
        if task and not task.done():
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
    if clear_disk:
        # Kisi aur chat me same file play nahi ho rahi ho tabhi disk clear karo
        in_use = any(s.get("file_uid") == file_uid for s in active_streams.values())
        if not in_use:
            await asyncio.to_thread(_cleanup_file_disk_cache_sync, file_uid)


def ensure_turbo_worker(msg: Message, file_uid: str, play_idx: int, max_chunk: int):
    """
    Continuous single-stream Telegram pre-downloader.
    Playback confirm hone par agle 250 MB (~20 min) NVMe SSD par full speed me buffer karta hai.
    """
    state = turbo_workers.get(file_uid)
    if state and not state["task"].done():
        state["play_head"] = play_idx
        cur = state["cursor"]
        # Agar worker already playback window ke andar hai toh chalu rehne do
        if play_idx <= cur <= play_idx + TURBO_BUFFER_CHUNKS + 4:
            return
        state["task"].cancel()

    protected = {0, 1, max(0, max_chunk - 1), max_chunk}
    new_state = {
        "play_head": play_idx,
        "cursor": play_idx + 1,
        "task": None,
    }

    async def _turbo_loop():
        cur = play_idx + 1
        try:
            while cur <= max_chunk:
                new_state["cursor"] = cur

                # Rolling 250 MB limit: aage full ho gaya ho toh wait + purane chunks clean karo
                while cur - new_state["play_head"] >= TURBO_BUFFER_CHUNKS:
                    min_keep = max(0, new_state["play_head"] - KEEP_BEHIND_CHUNKS)
                    await asyncio.to_thread(
                        _prune_old_disk_chunks_sync, file_uid, min_keep, protected
                    )
                    await asyncio.sleep(1.0)

                # Already cached chunks skip karo
                while cur <= max_chunk and has_chunk_anywhere(file_uid, cur):
                    cur += 1
                    new_state["cursor"] = cur

                if cur > max_chunk:
                    print(f"[TURBO] {file_uid}: buffer complete till EOF!")
                    break

                # Agar seek/on-demand fetch chal raha ho toh thoda yield karo
                if demand_waiters > 0:
                    await asyncio.sleep(0.2)
                    continue

                try:
                    # Single continuous stream -> 10-20 MB/s full MTProto speed!
                    async for data in bot.stream_media(msg, offset=cur):
                        if not data:
                            break

                        await asyncio.to_thread(_write_chunk_disk_sync, file_uid, cur, data)
                        disk_cached_indices[file_uid].add(cur)

                        # Playback ke paas wale chunks RAM me bhi rakho (0 ms latency)
                        if cur - new_state["play_head"] <= 16:
                            _store_ram_chunk((file_uid, cur), data)

                        cur += 1
                        new_state["cursor"] = cur

                        if cur % 15 == 0:
                            min_keep = max(0, new_state["play_head"] - KEEP_BEHIND_CHUNKS)
                            await asyncio.to_thread(
                                _prune_old_disk_chunks_sync, file_uid, min_keep, protected
                            )

                        # 250 MB cushion bhar gaya ya playback jump ho gaya toh stream pause karo
                        if cur - new_state["play_head"] >= TURBO_BUFFER_CHUNKS:
                            break
                        if cur <= max_chunk and has_chunk_anywhere(file_uid, cur):
                            break
                        if demand_waiters > 0:
                            await asyncio.sleep(0.05)

                except FloodWait as fw:
                    wait_sec = min(int(fw.value) + 1, 15)
                    print(f"[TURBO] FloodWait {wait_sec}s at chunk {cur}")
                    await asyncio.sleep(wait_sec)
                except (ConnectionError, TimeoutError, OSError) as exc:
                    print(f"[TURBO] Reconnecting at chunk {cur}: {exc}")
                    await asyncio.sleep(1.0)
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    print(f"[TURBO] Error at chunk {cur}: {exc}")
                    await asyncio.sleep(1.5)
        except asyncio.CancelledError:
            pass

    new_state["task"] = asyncio.create_task(_turbo_loop())
    turbo_workers[file_uid] = new_state


async def _download_single_chunk(
    msg: Message, key: tuple[str, int], chunk_idx: int, *, pin: bool = False
) -> bytes:
    file_uid = key[0]
    last_exc = None
    for attempt in range(1, CHUNK_RETRIES + 1):
        try:
            async with fetch_semaphore:
                async for data in bot.stream_media(msg, offset=chunk_idx, limit=1):
                    _store_ram_chunk(key, data, pin=pin)
                    await asyncio.to_thread(_write_chunk_disk_sync, file_uid, chunk_idx, data)
                    disk_cached_indices[file_uid].add(chunk_idx)
                    return data
                return b""
        except FloodWait as fw:
            wait_sec = min(int(fw.value) + 1, 15)
            print(f"[CHUNK] FloodWait {wait_sec}s on chunk {chunk_idx}")
            await asyncio.sleep(wait_sec)
            last_exc = fw
        except (ConnectionError, TimeoutError, OSError) as exc:
            last_exc = exc
            delay = min(0.5 * attempt, 2.5)
            print(f"[CHUNK] Retry {attempt}/{CHUNK_RETRIES} chunk {chunk_idx}: {exc}")
            await asyncio.sleep(delay)
        except asyncio.CancelledError:
            raise
    if last_exc:
        raise last_exc
    return b""


async def get_chunk(
    msg: Message, file_uid: str, chunk_idx: int, *, pin: bool = False
) -> bytes:
    global demand_waiters
    key = (file_uid, chunk_idx)

    # 1. Pinned RAM (0 ms)
    if key in pinned_chunks:
        pinned_chunks.move_to_end(key)
        return pinned_chunks[key]

    # 2. Hot RAM LRU (0 ms)
    if key in chunk_cache:
        chunk_cache.move_to_end(key)
        data = chunk_cache[key]
        if pin:
            _store_ram_chunk(key, data, pin=True)
        return data

    # 3. NVMe SSD Turbo Buffer (<1 ms)
    if chunk_idx in disk_cached_indices.get(file_uid, set()):
        disk_data = await asyncio.to_thread(_read_chunk_disk_sync, file_uid, chunk_idx)
        if disk_data is not None:
            _store_ram_chunk(key, disk_data, pin=pin)
            return disk_data
        disk_cached_indices[file_uid].discard(chunk_idx)

    # 4. On-Demand Telegram Fetch (with dedup)
    demand_waiters += 1
    try:
        task = inflight_chunks.get(key)
        if task is None:
            task = asyncio.create_task(
                _download_single_chunk(msg, key, chunk_idx, pin=pin)
            )
            inflight_chunks[key] = task

            def _cleanup(t: asyncio.Task, k=key):
                if inflight_chunks.get(k) is t:
                    inflight_chunks.pop(k, None)
                if not t.cancelled():
                    with suppress(Exception):
                        t.exception()

            task.add_done_callback(_cleanup)
        return await asyncio.shield(task)
    finally:
        demand_waiters -= 1


async def warmup_media(msg: Message, media):
    """Header + EOF (MP4 moov / MKV Cues) ko RAM me pin karta hai taaki har seek instant ho."""
    file_size = media.file_size
    if not file_size:
        return

    file_uid = media.file_unique_id
    last_chunk = (file_size - 1) // CHUNK_SIZE
    t0 = time.monotonic()

    await get_chunk(msg, file_uid, 0, pin=True)
    extra = sorted({i for i in (1, last_chunk - 1, last_chunk) if 0 < i <= last_chunk})
    if extra:
        await asyncio.gather(*(get_chunk(msg, file_uid, i, pin=True) for i in extra))

    print(
        f"[WARMUP] {file_uid}: pinned {1 + len(extra)} index chunks in {time.monotonic() - t0:.2f}s"
    )


# ================= FFPROBE + FFMPEG RTMP ENGINE =================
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
        stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=20)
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

    duration_sec = None
    raw_dur = data.get("format", {}).get("duration")
    if raw_dur:
        with suppress(ValueError):
            duration_sec = int(float(raw_dur))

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
        "width": (v_stream or {}).get("width"),
        "height": (v_stream or {}).get("height"),
        "duration_sec": duration_sec,
        "audio_tracks": audio_labels,
    }


def build_ffmpeg_cmd(
    stream_url: str,
    rtmp_target: str,
    start_sec: int,
    use_video_copy: bool,
    max_height: int = 1080,
    audio_index: int = 0,
    has_audio: bool = True,
) -> list[str]:
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "warning",
    ]
    if start_sec > 0:
        # H.264 aur HEVC dono par nearest keyframe par instant jump (no decode waste, no desync)
        cmd += ["-noaccurate_seek", "-ss", str(start_sec)]

    cmd += [
        "-re",
        "-probesize", "3M",
        "-analyzeduration", "3000000",
        "-multiple_requests", "1",
        "-seekable", "1",
        "-thread_queue_size", "2048",
        "-reconnect", "1",
        "-reconnect_streamed", "1",
        "-reconnect_delay_max", "5",
        "-i", stream_url,
        "-map", "0:v:0",
    ]

    if has_audio:
        cmd += ["-map", f"0:a:{audio_index}?"]

    if use_video_copy:
        # 100% Same-to-Same Original Channel Quality (Zero CPU)
        cmd += ["-c:v", "copy"]
    else:
        # Smooth VBV-paced H.264 (US -> DC5 RTMP par zero stutter, bina zerolatency quality loss ke)
        if max_height <= 480:
            preset, crf, maxrate, bufsize = "superfast", "22", "1400k", "2800k"
        elif max_height <= 720:
            preset, crf, maxrate, bufsize = "superfast", "21", "2200k", "4400k"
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

    if has_audio:
        cmd += [
            "-af", "aresample=async=1:min_hard_comp=0.100",
            "-c:a", "aac",
            "-b:a", "160k",
            "-ar", "48000",
            "-ac", "2",
        ]

    cmd += [
        "-avoid_negative_ts", "make_zero",
        "-max_muxing_queue_size", "4096",
        "-flvflags", "no_duration_filesize",
        "-rtmp_live", "live",
        "-f", "flv",
        rtmp_target,
    ]
    return cmd


async def stop_ffmpeg_process(info: dict | None, *, clear_disk: bool = False):
    if not info:
        return
    info["stopping"] = True

    await stop_turbo_worker(info.get("file_uid"), clear_disk=clear_disk)

    monitor = info.get("monitor_task")
    if monitor and not monitor.done() and monitor is not asyncio.current_task():
        monitor.cancel()
        with suppress(asyncio.CancelledError):
            await monitor

    proc = info.get("proc")
    if proc and proc.returncode is None:
        with suppress(ProcessLookupError):
            proc.terminate()
        try:
            await asyncio.wait_for(proc.wait(), timeout=2)
        except asyncio.TimeoutError:
            with suppress(ProcessLookupError):
                proc.kill()
            with suppress(Exception):
                await proc.wait()

    info["proc"] = None
    info["monitor_task"] = None


def compute_quality_label(chat_id: int, info: dict) -> tuple[bool, str]:
    mode = chat_video_mode.get(chat_id, "auto")
    cap = chat_quality_cap.get(chat_id, 1080)
    use_copy = info["can_copy_video"] and mode != "smooth"
    w, h = info.get("width"), info.get("height")

    if use_copy:
        tag = "Original Copy"
    elif mode == "smooth" and info["can_copy_video"]:
        tag = f"Smooth {cap}p"
    else:
        tag = f"{info.get('v_codec') or 'HEVC'} ➔ {cap}p"

    label = f"{w}x{h} • {tag}" if w and h else tag
    return use_copy, label


async def prepare_and_play_item(chat_id: int, item: dict, status_msg: Message):
    stream_url = item["stream_url"]
    raw_title = item["raw_title"]
    size_str = item["size_str"]
    duration_sec = item["duration_sec"]
    requester = item["requester"]
    start_sec = item.get("start_sec", 0)
    file_uid = item.get("file_uid")

    if item.get("tg_msg") and item.get("tg_media"):
        with suppress(Exception):
            await status_msg.edit(
                "<b>▸ ʙᴜꜰꜰᴇʀɪɴɢ ʜᴇᴀᴅᴇʀs...</b>\n"
                f"<blockquote><code>{html.escape(raw_title[:55])}</code>\n"
                f"<code>Index chunks pin karke codec detect kar raha hoon...</code></blockquote>"
            )
        await warmup_media(item["tg_msg"], item["tg_media"])

    probe = await probe_media(stream_url)
    v_codec = probe.get("v_codec", "")
    pix_fmt = probe.get("pix_fmt", "")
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
        same_file = old.get("file_uid") == file_uid
        await stop_ffmpeg_process(old, clear_disk=not same_file)

    stream_info = {
        "title": html.escape(raw_title[:55]),
        "duration_sec": duration_sec,
        "duration_str": format_duration(duration_sec),
        "size": size_str,
        "v_codec": v_codec,
        "width": width,
        "height": height,
        "quality": "",
        "requester": requester,
        "stream_url": stream_url,
        "file_uid": file_uid,
        "can_copy_video": can_copy_video,
        "audio_tracks": audio_tracks,
        "has_audio": has_audio,
        "audio_index": 0,
        "base_offset": start_sec,
        "started_at": time.monotonic(),
        "paused": False,
        "paused_pos": start_sec,
        "recover_count": 0,
        "status_msg": status_msg,
        "proc": None,
        "monitor_task": None,
        "stopping": False,
    }
    _, stream_info["quality"] = compute_quality_label(chat_id, stream_info)
    active_streams[chat_id] = stream_info

    try:
        await launch_rtmp_stream(chat_id, stream_info, start_sec=start_sec)
    except Exception:
        active_streams.pop(chat_id, None)
        raise

    live_label = (
        f"RTMP Live (from {format_duration(start_sec)})"
        if start_sec > 0
        else "RTMP Live (Start Streaming tap karo)"
    )
    await status_msg.edit(
        render_now_playing(chat_id, stream_info, live_label),
        reply_markup=build_controls(paused=False, has_queue=bool(chat_queues[chat_id])),
    )


async def handle_stream_finished(chat_id: int, finished_info: dict):
    async with chat_locks[chat_id]:
        if active_streams.get(chat_id) is not finished_info:
            return
        active_streams.pop(chat_id, None)
        await stop_turbo_worker(finished_info.get("file_uid"), clear_disk=True)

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
        else:
            if finished_info.get("status_msg"):
                with suppress(Exception):
                    await finished_info["status_msg"].edit(
                        "<b>▸ sᴛʀᴇᴀᴍ ꜰɪɴɪsʜᴇᴅ</b>\n"
                        f"<blockquote><code>{finished_info['title']}</code>\n"
                        f"<code>Movie complete ho gayi • Queue empty.</code></blockquote>"
                    )


async def launch_rtmp_stream(chat_id: int, info: dict, start_sec: int = 0):
    await stop_ffmpeg_process(info, clear_disk=False)

    rtmp_target = get_rtmp_target(chat_id)
    max_height = chat_quality_cap.get(chat_id, 1080)
    use_copy, quality_label = compute_quality_label(chat_id, info)
    info["quality"] = quality_label

    cmd = build_ffmpeg_cmd(
        stream_url=info["stream_url"],
        rtmp_target=rtmp_target,
        start_sec=start_sec,
        use_video_copy=use_copy,
        max_height=max_height,
        audio_index=info.get("audio_index", 0),
        has_audio=info.get("has_audio", True),
    )

    mode_str = "DIRECT COPY" if use_copy else f"SMOOTH {max_height}p"
    print(f"[RTMP] Starting chat={chat_id} ss={start_sec}s mode={mode_str}")

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.PIPE,
    )

    info["proc"] = proc
    info["stopping"] = False
    info["base_offset"] = start_sec
    info["started_at"] = time.monotonic()
    info["paused"] = False
    info["paused_pos"] = start_sec

    async def monitor_proc():
        stderr_lines: list[str] = []
        assert proc.stderr is not None
        try:
            while True:
                line = await proc.stderr.readline()
                if not line:
                    break
                text = line.decode("utf-8", errors="ignore").strip()
                if text:
                    print(f"[FFMPEG {chat_id}] {text}")
                    stderr_lines.append(text)
                    if len(stderr_lines) > 10:
                        stderr_lines.pop(0)

            code = await proc.wait()
            print(f"[RTMP] Process exited chat={chat_id} code={code}")

            if info.get("stopping") or active_streams.get(chat_id) is not info:
                return

            if code == 0:
                asyncio.create_task(handle_stream_finished(chat_id, info))
                return

            recover_count = info.get("recover_count", 0)
            if recover_count < MAX_AUTO_RECOVER:
                info["recover_count"] = recover_count + 1
                resume_at = get_current_position(info)
                print(
                    f"[RTMP] Auto-recovering chat={chat_id} ({recover_count + 1}/{MAX_AUTO_RECOVER}) at {resume_at}s"
                )
                await asyncio.sleep(2)
                if not info.get("stopping") and active_streams.get(chat_id) is info:
                    await launch_rtmp_stream(chat_id, info, start_sec=resume_at)
                return

            active_streams.pop(chat_id, None)
            await stop_turbo_worker(info.get("file_uid"), clear_disk=True)
            err_tail = (
                html.escape(stderr_lines[-1][:180])
                if stderr_lines
                else f"Exit code {code}"
            )
            if info.get("status_msg"):
                with suppress(Exception):
                    await info["status_msg"].edit(
                        "<b>▸ ʀᴛᴍᴘ sᴛʀᴇᴀᴍ sᴛᴏᴘᴘᴇᴅ</b>\n"
                        f"<blockquote><code>{err_tail}</code></blockquote>"
                    )
        except asyncio.CancelledError:
            pass

    info["monitor_task"] = asyncio.create_task(monitor_proc())

    await asyncio.sleep(1.0)
    if proc.returncode is not None and proc.returncode != 0:
        raise RuntimeError(
            "FFmpeg RTMP connect nahi kar paya. /setrtmp se Server URL aur Stream Key verify karo."
        )


# ================= LOCAL HTTP CHUNK STREAMER (TURBO SSD BACKED) =================
async def stream_handler(request: web.Request):
    raw_chat = request.match_info["chat_id"]
    msg_id = int(request.match_info["msg_id"])
    chat_id = int(raw_chat) if raw_chat.lstrip("-").isdigit() else raw_chat

    msg = await get_cached_message(chat_id, msg_id)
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
                    status=416,
                    headers={"Content-Range": f"bytes */{file_size}"},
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

    chunks_served = 0
    try:
        for idx in range(first_chunk, last_chunk + 1):
            # 2 consecutive chunks serve hote hi real playback confirmed -> 250 MB Turbo SSD Buffer ON
            if chunks_served >= 2:
                ensure_turbo_worker(msg, file_uid, idx, max_chunk)

            chunk = await get_chunk(msg, file_uid, idx)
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
                await response.write(data)
            chunks_served += 1
    except (ConnectionError, BrokenPipeError, asyncio.CancelledError):
        pass
    except Exception as exc:
        print(f"[STREAM ERROR] {exc.__class__.__name__}: {exc}")

    return response


# ================= MEDIA RESOLVER =================
async def resolve_play_request(message: Message) -> dict:
    requester = message.from_user.mention if message.from_user else "Admin"
    args = message.command[1:]

    # Case 1: Reply to a video/document (supports `/play` or `/play 45:00`)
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
            "tg_msg": reply,
            "tg_media": media,
        }

    if not args:
        raise ValueError(
            "Link bhejo ya kisi video par reply karke /play likho:\n/play https://t.me/channel/123 [45:00]"
        )

    link = args[0].strip()
    start_sec = 0
    if len(args) >= 2:
        parsed = parse_timestamp(args[1])
        if parsed is not None:
            start_sec = parsed

    ch_id, msg_id = parse_tg_link(link)

    # Case 2: Telegram channel post link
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
            "tg_msg": target,
            "tg_media": media,
        }

    # Case 3: Direct HTTP/HTTPS URL (Pixeldrain, R2, direct MP4/MKV)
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
            "tg_msg": None,
            "tg_media": None,
        }

    raise ValueError("Sahi Telegram channel link, direct HTTP URL, ya video reply do.")


# ================= BOT COMMANDS =================
@bot.on_message(
    filters.command(["start", "help"], prefixes=["/", "!"], case_sensitive=False)
)
async def start_command(_, message: Message):
    await message.reply(
        "<b>▸ ᴠᴄ ᴍᴏᴠɪᴇ sᴛʀᴇᴀᴍᴇʀ (ᴛᴜʀʙᴏ ʀᴛᴍᴘ)</b>\n"
        "<blockquote>"
        "<b>◈ Play / Jump :</b> <code>/play &lt;link&gt; [45:00]</code> ya video reply\n"
        "<b>◈ Force Play :</b> <code>/fplay &lt;link&gt; [45:00]</code>\n"
        "<b>◈ Queue / Skip :</b> <code>/queue</code> | <code>/skip</code> | <code>/clear</code>\n"
        "<b>◈ Live Player :</b> <code>/np</code> | <code>/seek 45:00</code> | <code>/seek +30</code>\n"
        "<b>◈ Audio / Mode :</b> <code>/audio 2</code> | <code>/mode auto|smooth</code>\n"
        "<b>◈ Quality :</b> <code>/quality 1080|720|480</code>\n"
        "<b>◈ Controls :</b> <code>/pause</code> | <code>/resume</code> | <code>/stop</code>\n"
        "<b>◈ RTMP Setup :</b> <code>/setrtmp &lt;url&gt; &lt;key&gt;</code> | <code>/rtmp</code>\n"
        "<b>◈ System :</b> <code>/status</code> | <code>/restart</code>"
        "</blockquote>\n"
        "<i>/play ke baad Telegram me <b>Stream With... -> Start Streaming</b> tap karo.</i>",
        reply_markup=build_start_buttons(),
    )


@bot.on_message(
    filters.command("status", prefixes=["/", "!"], case_sensitive=False)
)
async def status_command(_, message: Message):
    uptime = format_duration(int(time.monotonic() - BOOT_TIME))
    total_queued = sum(len(q) for q in chat_queues.values())
    total_disk_chunks = sum(len(s) for s in disk_cached_indices.values())
    await message.reply(
        "<b>▸ sʏsᴛᴇᴍ sᴛᴀᴛᴜs</b>\n"
        f"<blockquote>"
        f"<b>◈ Uptime :</b> <code>{uptime}</code>\n"
        f"<b>◈ RAM Used :</b> <code>{get_process_ram_mb()}</code>\n"
        f"<b>◈ RAM Cache :</b> <code>{len(chunk_cache)}/{MAX_RAM_CHUNKS} MiB (Pinned: {len(pinned_chunks)})</code>\n"
        f"<b>◈ SSD Buffer :</b> <code>{total_disk_chunks} MiB cached</code>\n"
        f"<b>◈ Active Streams :</b> <code>{len(active_streams)}</code>\n"
        f"<b>◈ Queued Movies :</b> <code>{total_queued}</code>\n"
        f"<b>◈ GH Run ID :</b> <code>{GH_RUN_ID or 'Local'}</code>"
        f"</blockquote>"
    )


@bot.on_message(
    filters.command(["setrtmp", "rtmp"], prefixes=["/", "!"], case_sensitive=False)
)
async def setrtmp_command(_, message: Message):
    cmd = message.command[0].lower()
    parts = (message.text or "").split()

    if cmd == "rtmp" or len(parts) < 3:
        server, key = get_rtmp_pair(message.chat.id)
        cap = chat_quality_cap.get(message.chat.id, 1080)
        mode = chat_video_mode.get(message.chat.id, "auto")
        return await message.reply(
            "<b>▸ ʀᴛᴍᴘ ᴄᴏɴꜰɪɢ</b>\n"
            f"<blockquote>"
            f"<b>◈ Server :</b> <code>{html.escape(server or 'Not Set')}</code>\n"
            f"<b>◈ Key :</b> <code>{html.escape(mask_key(key))}</code>\n"
            f"<b>◈ Mode :</b> <code>{mode} ({cap}p cap)</code>\n\n"
            f"Update karne ke liye:\n"
            f"<code>/setrtmp rtmps://dc5-1.rtmp.t.me/s/ STREAM_KEY</code>"
            f"</blockquote>"
        )

    if not is_authorized(message.from_user.id if message.from_user else None):
        return await message.reply(
            "<blockquote><code>Sirf Bot Owner RTMP settings change kar sakta hai.</code></blockquote>"
        )

    server = parts[1].strip()
    key = parts[2].strip()
    if not server.startswith(("rtmp://", "rtmps://")):
        return await message.reply(
            "<blockquote><code>Server URL rtmp:// ya rtmps:// se start hona chahiye.</code></blockquote>"
        )

    chat_rtmp[message.chat.id] = (server, key)
    global_rtmp[0], global_rtmp[1] = server, key

    with suppress(Exception):
        await message.delete()

    await bot.send_message(
        message.chat.id,
        "<b>▸ ʀᴛᴍᴘ sᴀᴠᴇᴅ</b>\n"
        f"<blockquote>"
        f"<b>◈ Server :</b> <code>{html.escape(server)}</code>\n"
        f"<b>◈ Key :</b> <code>{html.escape(mask_key(key))}</code>\n"
        f"<b>◈ Scope :</b> <code>Active Chat + Global Default</code>"
        f"</blockquote>",
    )


@bot.on_message(
    filters.command("mode", prefixes=["/", "!"], case_sensitive=False)
)
async def mode_command(_, message: Message):
    chat_id = message.chat.id
    if len(message.command) < 2 or message.command[1].lower() not in ("auto", "smooth"):
        cur = chat_video_mode.get(chat_id, "auto")
        return await message.reply(
            "<b>▸ sᴛʀᴇᴀᴍ ᴍᴏᴅᴇ</b>\n"
            f"<blockquote>"
            f"<b>◈ Current :</b> <code>{cur}</code>\n"
            f"<b>◈ auto :</b> <code>H.264 = Original Copy, HEVC = Smooth Encode</code>\n"
            f"<b>◈ smooth :</b> <code>Heavy bitrate H.264 par bhi zero-stutter capped encode</code>\n\n"
            f"Switch: <code>/mode auto</code> ya <code>/mode smooth</code>"
            f"</blockquote>"
        )

    new_mode = message.command[1].lower()
    chat_video_mode[chat_id] = new_mode
    info = active_streams.get(chat_id)

    if info:
        async with chat_locks[chat_id]:
            pos = get_current_position(info)
            info["recover_count"] = 0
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
            f"<b>◈ H.264 Auto Mode :</b> <code>100% Original Copy</code>\n\n"
            f"Switch: <code>/quality 1080</code> | <code>/quality 720</code> | <code>/quality 480</code>"
            f"</blockquote>"
        )

    new_cap = int(message.command[1])
    chat_quality_cap[chat_id] = new_cap
    info = active_streams.get(chat_id)

    if info:
        use_copy, _ = compute_quality_label(chat_id, info)
        if not use_copy:
            async with chat_locks[chat_id]:
                pos = get_current_position(info)
                info["recover_count"] = 0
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
            pos_num = len(chat_queues[chat_id])
            return await status_msg.edit(
                "<b>▸ ᴀᴅᴅᴇᴅ ᴛᴏ ǫᴜᴇᴜᴇ</b>\n"
                f"<blockquote>"
                f"<b>◈ Position :</b> <code>#{pos_num}</code>\n"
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
    status_text = "Paused" if info["paused"] else "RTMP Live"
    msg = await message.reply(
        render_now_playing(chat_id, info, status_text),
        reply_markup=build_controls(
            paused=info["paused"], has_queue=bool(chat_queues[chat_id])
        ),
    )
    info["status_msg"] = msg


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
            f"<b>▶ Now :</b> <code>{info['title']}</code> ({format_duration(get_current_position(info))})"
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

    current_pos = get_current_position(info)
    target_sec = parse_timestamp(message.command[1], current_pos=current_pos)
    if target_sec is None:
        return await message.reply(
            "<blockquote><code>Format galat hai. Example: /seek 45:00 ya /seek +60</code></blockquote>"
        )

    dur = info.get("duration_sec")
    if dur and target_sec >= max(1, int(dur) - 3):
        return await message.reply(
            f"<blockquote><code>Video sirf {info['duration_str']} lambi hai.</code></blockquote>"
        )

    async with chat_locks[chat_id]:
        status_msg = await message.reply(
            f"<blockquote><code>Jumping to {format_duration(target_sec)}...</code></blockquote>"
        )
        try:
            info["recover_count"] = 0
            await launch_rtmp_stream(chat_id, info, start_sec=target_sec)
            info["status_msg"] = status_msg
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

    tracks = info.get("audio_tracks", [])
    if len(tracks) <= 1:
        return await message.reply(
            "<blockquote><code>Is movie me sirf 1 audio track hai.</code></blockquote>"
        )

    if len(message.command) < 2 or not message.command[1].isdigit():
        lines = "\n".join(
            f"<b>{i + 1}.</b> <code>{html.escape(t)}</code>"
            for i, t in enumerate(tracks)
        )
        return await message.reply(
            f"<b>▸ ᴀᴜᴅɪᴏ ᴛʀᴀᴄᴋs</b>\n<blockquote>{lines}\n\n"
            f"Switch karne ke liye: <code>/audio 2</code></blockquote>"
        )

    pick = int(message.command[1]) - 1
    if pick < 0 or pick >= len(tracks):
        return await message.reply(
            f"<blockquote><code>1 se {len(tracks)} ke beech number do.</code></blockquote>"
        )

    async with chat_locks[chat_id]:
        pos = get_current_position(info)
        info["audio_index"] = pick
        info["recover_count"] = 0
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
        info["paused_pos"] = get_current_position(info)
        info["paused"] = True
        await stop_ffmpeg_process(info, clear_disk=False)
        await message.reply(
            f"<blockquote><b>❚❚ Paused at {format_duration(info['paused_pos'])}.</b>\n"
            f"<code>/resume se yahin se chalu hoga.</code></blockquote>"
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
        pos = info["paused_pos"]
        info["recover_count"] = 0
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
            "<blockquote><code>RTMP broadcast band aur buffer clear kar diya gaya hai.</code></blockquote>"
        )


# ================= INLINE BUTTON CONTROLS =================
@bot.on_callback_query(
    filters.regex(
        "^vc_(pause|resume|stop|close|seek_back|seek_fwd|restart|rtmp_info|sys_info|sync|skip)$"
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

    if action == "rtmp_info":
        server, key = get_rtmp_pair(chat_id)
        return await query.answer(
            f"Server: {server or 'Not Set'}\nKey: {mask_key(key)}",
            show_alert=True,
        )

    if action == "sys_info":
        uptime = format_duration(int(time.monotonic() - BOOT_TIME))
        total_disk = sum(len(s) for s in disk_cached_indices.values())
        return await query.answer(
            f"Uptime: {uptime}\nRAM: {get_process_ram_mb()}\nSSD Buffer: {total_disk} MiB\nActive: {len(active_streams)}",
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
                status_text = "Paused" if info["paused"] else "RTMP Live"
                with suppress(MessageNotModified):
                    await query.message.edit_text(
                        render_now_playing(chat_id, info, status_text),
                        reply_markup=build_controls(
                            paused=info["paused"], has_queue=bool(chat_queues[chat_id])
                        ),
                    )
                await query.answer("Progress & buffer synced")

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
                info["paused_pos"] = get_current_position(info)
                info["paused"] = True
                await stop_ffmpeg_process(info, clear_disk=False)
                with suppress(MessageNotModified):
                    await query.message.edit_text(
                        render_now_playing(chat_id, info, f"Paused by {actor}"),
                        reply_markup=build_controls(
                            paused=True, has_queue=bool(chat_queues[chat_id])
                        ),
                    )
                await query.answer("Paused")

            elif action == "resume":
                if not info:
                    return await query.answer(
                        "Koi paused stream nahi hai.", show_alert=True
                    )
                pos = info["paused_pos"]
                await query.answer(f"Resuming at {format_duration(pos)}...")
                info["recover_count"] = 0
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
                target_sec = max(0, get_current_position(info) + delta)
                await query.answer(f"Jumping to {format_duration(target_sec)}...")
                info["recover_count"] = 0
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
                        f"<blockquote><code>Stopped by {actor} • RTMP ended.</code></blockquote>"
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
        BotCommand("play", "Play/queue karein: /play <link> [45:00] ya video reply"),
        BotCommand("fplay", "Queue bypass karke turant play karein"),
        BotCommand("np", "Live progress bar aur SSD buffer dekhein"),
        BotCommand("seek", "Time jump karein (45:00 ya +30)"),
        BotCommand("audio", "Dual-audio movie ka track badlein"),
        BotCommand("mode", "auto (original copy) ya smooth (anti-stutter)"),
        BotCommand("quality", "Encode quality cap badlein (1080/720/480)"),
        BotCommand("queue", "Waiting movies ki list dekhein"),
        BotCommand("skip", "Next queued movie par skip karein"),
        BotCommand("clear", "Queue clear karein"),
        BotCommand("pause", "Stream pause karein"),
        BotCommand("resume", "Paused stream wapas chalayein"),
        BotCommand("stop", "Stream band aur buffer clear karein"),
        BotCommand("setrtmp", "RTMP Server URL aur Stream Key set karein"),
        BotCommand("rtmp", "Current RTMP config dekhein"),
        BotCommand("status", "Bot uptime, RAM aur SSD buffer stats dekhein"),
        BotCommand("restart", "GitHub Actions se bot restart karein"),
    ]
    with suppress(Exception):
        await bot.set_bot_commands(commands)


async def main():
    shutil.rmtree(DISK_CACHE_DIR, ignore_errors=True)
    DISK_CACHE_DIR.mkdir(parents=True, exist_ok=True)

    for sig in (signal.SIGINT, signal.SIGTERM):
        with suppress(NotImplementedError):
            loop.add_signal_handler(sig, stop_event.set)

    await bot.start()
    await register_bot_commands()
    me = await bot.get_me()
    print(f"Bot online: @{me.username} ({me.first_name})")

    runner = await start_http_server()
    print(f"Turbo RTMP Movie Bot running on 127.0.0.1:{STREAM_PORT} (250 MiB SSD Buffer)")

    try:
        await stop_event.wait()
    finally:
        print("Shutting down cleanly...")
        for info in list(active_streams.values()):
            await stop_ffmpeg_process(info, clear_disk=True)
        for uid in list(turbo_workers.keys()):
            await stop_turbo_worker(uid, clear_disk=True)
        shutil.rmtree(DISK_CACHE_DIR, ignore_errors=True)
        await runner.cleanup()
        with suppress(Exception):
            await bot.stop()


if __name__ == "__main__":
    try:
        loop.run_until_complete(main())
    except KeyboardInterrupt:
        pass