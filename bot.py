import asyncio
import html
import json
import os
import re
import signal
import time
import traceback
from collections import OrderedDict, defaultdict, deque
from contextlib import suppress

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

# Streaming & Lag-Fix Tuning (4-vCPU Runner Optimized)
STREAM_PORT = 8080
CHUNK_SIZE = 1024 * 1024  # 1 MiB Telegram chunk
MAX_CACHED_CHUNKS = 32    # 32 MiB RAM LRU cache
PREFETCH_AHEAD = 6        # 6 chunks parallel read-ahead
MAX_PARALLEL_FETCHES = 4  # Fast parallel Telegram fetch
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

msg_cache: dict[str, tuple[Message, float]] = {}
active_streams: dict[int, dict] = {}
chat_queues: dict[int, deque] = defaultdict(deque)
chat_locks: dict[int, asyncio.Lock] = defaultdict(asyncio.Lock)

chunk_cache: OrderedDict[tuple[str, int], bytes] = OrderedDict()
inflight_chunks: dict[tuple[str, int], asyncio.Task] = {}
fetch_semaphore = asyncio.Semaphore(MAX_PARALLEL_FETCHES)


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

    q_len = len(chat_queues[chat_id])
    queue_line = f"\n<b>◈ Queue :</b> <code>{q_len} movie(s) waiting</code>" if q_len else ""

    return (
        f"<b>▸ ɴᴏᴡ ᴘʟᴀʏɪɴɢ ᴏɴ ᴠᴄ (ʀᴛᴍᴘ)</b>\n"
        f"<blockquote>"
        f"<b>◈ Title :</b> <code>{info['title']}</code>\n"
        f"<b>◈ Progress :</b> <code>{timeline}</code>\n"
        f"<b>◈ Size :</b> <code>{info['size']}</code>\n"
        f"<b>◈ Quality :</b> <code>{info['quality']}</code>{audio_line}{queue_line}\n"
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


# ================= RESILIENT CHUNK CACHE =================
async def _download_single_chunk(
    msg: Message, key: tuple[str, int], chunk_idx: int
) -> bytes:
    last_exc = None
    for attempt in range(1, CHUNK_RETRIES + 1):
        try:
            async with fetch_semaphore:
                async for data in bot.stream_media(msg, offset=chunk_idx, limit=1):
                    chunk_cache[key] = data
                    chunk_cache.move_to_end(key)
                    while len(chunk_cache) > MAX_CACHED_CHUNKS:
                        chunk_cache.popitem(last=False)
                    return data
                return b""
        except FloodWait as fw:
            wait_sec = min(int(fw.value) + 1, 15)
            print(f"[CHUNK] FloodWait {wait_sec}s on chunk {chunk_idx}")
            await asyncio.sleep(wait_sec)
            last_exc = fw
        except (ConnectionError, TimeoutError, OSError) as exc:
            last_exc = exc
            delay = min(0.6 * attempt, 3.0)
            print(f"[CHUNK] Retry {attempt}/{CHUNK_RETRIES} chunk {chunk_idx}: {exc}")
            await asyncio.sleep(delay)
        except asyncio.CancelledError:
            raise
    if last_exc:
        raise last_exc
    return b""


def _start_chunk_task(msg: Message, file_uid: str, chunk_idx: int) -> asyncio.Task:
    key = (file_uid, chunk_idx)
    task = inflight_chunks.get(key)
    if task is None:
        task = asyncio.create_task(_download_single_chunk(msg, key, chunk_idx))
        inflight_chunks[key] = task

        def _cleanup(t: asyncio.Task, k=key):
            inflight_chunks.pop(k, None)
            if not t.cancelled():
                with suppress(Exception):
                    t.exception()

        task.add_done_callback(_cleanup)
    return task


async def get_chunk(msg: Message, file_uid: str, chunk_idx: int) -> bytes:
    key = (file_uid, chunk_idx)
    if key in chunk_cache:
        chunk_cache.move_to_end(key)
        return chunk_cache[key]

    task = _start_chunk_task(msg, file_uid, chunk_idx)
    return await asyncio.shield(task)


def schedule_prefetch(
    msg: Message, file_uid: str, chunk_indices: list[int], max_chunk: int
):
    for idx in chunk_indices:
        if 0 <= idx <= max_chunk:
            key = (file_uid, idx)
            if key not in chunk_cache and key not in inflight_chunks:
                _start_chunk_task(msg, file_uid, idx)


async def warmup_media(msg: Message, media):
    file_size = media.file_size
    if not file_size:
        return

    file_uid = media.file_unique_id
    last_chunk = (file_size - 1) // CHUNK_SIZE
    t0 = time.monotonic()

    await get_chunk(msg, file_uid, 0)
    extra = sorted({i for i in (1, last_chunk - 1, last_chunk) if 0 < i <= last_chunk})
    if extra:
        await asyncio.gather(*(get_chunk(msg, file_uid, i) for i in extra))

    print(
        f"[WARMUP] {file_uid}: preloaded {1 + len(extra)} chunks in {time.monotonic() - t0:.2f}s"
    )


# ================= FFPROBE + FFMPEG RTMP ENGINE =================
async def probe_media(url: str) -> dict:
    proc = await asyncio.create_subprocess_exec(
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_streams",
        "-show_format",
        url,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=25)
    except asyncio.TimeoutError:
        with suppress(ProcessLookupError):
            proc.kill()
        return {}

    if proc.returncode != 0 or not stdout:
        return {}

    try:
        data = json.loads(stdout.decode("utf-8", errors="ignore"))
    except json.JSONDecodeError:
        return {}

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
    can_copy_video: bool,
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
        if can_copy_video:
            # Copy mode me audio aur video same keyframe par lock honge (no seek desync)
            cmd += ["-noaccurate_seek"]
        cmd += ["-ss", str(start_sec)]

    cmd += [
        "-re",
        "-thread_queue_size", "1024",
        "-reconnect", "1",
        "-reconnect_streamed", "1",
        "-reconnect_delay_max", "5",
        "-i", stream_url,
        "-map", "0:v:0",
    ]

    if has_audio:
        cmd += ["-map", f"0:a:{audio_index}?"]

    if can_copy_video:
        # 100% Same-to-Same Original Channel Quality (Zero CPU / Zero Lag)
        cmd += ["-c:v", "copy"]
    else:
        if max_height <= 480:
            maxrate, bufsize = "1500k", "3000k"
        elif max_height <= 720:
            maxrate, bufsize = "2600k", "5200k"
        else:
            maxrate, bufsize = "3200k", "6400k"

        cmd += [
            "-vf", f"scale=-2:'min({max_height},trunc(ih/2)*2)'",
            "-fps_mode", "cfr",
            "-c:v", "libx264",
            "-preset", "ultrafast",
            "-tune", "zerolatency",
            "-pix_fmt", "yuv420p",
            "-crf", "23",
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
        "-max_muxing_queue_size", "2048",
        "-flvflags", "no_duration_filesize",
        "-rtmp_live", "live",
        "-f", "flv",
        rtmp_target,
    ]
    return cmd


async def stop_ffmpeg_process(info: dict | None):
    if not info:
        return
    info["stopping"] = True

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
            await asyncio.wait_for(proc.wait(), timeout=3)
        except asyncio.TimeoutError:
            with suppress(ProcessLookupError):
                proc.kill()
            with suppress(Exception):
                await proc.wait()

    info["proc"] = None
    info["monitor_task"] = None


async def prepare_and_play_item(chat_id: int, item: dict, status_msg: Message):
    """Queue item ya fresh request ko warmup + probe karke RTMP par start karta hai."""
    stream_url = item["stream_url"]
    raw_title = item["raw_title"]
    size_str = item["size_str"]
    duration_sec = item["duration_sec"]
    requester = item["requester"]

    if item.get("tg_msg") and item.get("tg_media"):
        with suppress(Exception):
            await status_msg.edit(
                "<b>▸ ʙᴜꜰꜰᴇʀɪɴɢ ʜᴇᴀᴅᴇʀs...</b>\n"
                f"<blockquote><code>{html.escape(raw_title[:55])}</code>\n"
                f"<code>Chunks preload karke codec detect kar raha hoon...</code></blockquote>"
            )
        await warmup_media(item["tg_msg"], item["tg_media"])

    probe = await probe_media(stream_url)
    v_codec = probe.get("v_codec", "")
    pix_fmt = probe.get("pix_fmt", "")
    width = probe.get("width")
    height = probe.get("height")
    if probe.get("duration_sec"):
        duration_sec = probe["duration_sec"]

    cap = chat_quality_cap.get(chat_id, 1080)
    can_copy_video = v_codec == "h264" and pix_fmt in ("yuv420p", "yuvj420p", "")
    mode_tag = (
        "Original Copy" if can_copy_video else f"{v_codec or 'HEVC'} ➔ {cap}p H.264"
    )
    res_info = f"{width}x{height} • {mode_tag}" if width and height else mode_tag

    if old := active_streams.get(chat_id):
        await stop_ffmpeg_process(old)

    stream_info = {
        "title": html.escape(raw_title[:55]),
        "duration_sec": duration_sec,
        "duration_str": format_duration(duration_sec),
        "size": size_str,
        "quality": res_info,
        "requester": requester,
        "stream_url": stream_url,
        "can_copy_video": can_copy_video,
        "audio_tracks": probe.get("audio_tracks", []),
        "audio_index": 0,
        "base_offset": 0,
        "started_at": time.monotonic(),
        "paused": False,
        "paused_pos": 0,
        "recover_count": 0,
        "status_msg": status_msg,
        "proc": None,
        "monitor_task": None,
        "stopping": False,
    }
    active_streams[chat_id] = stream_info

    try:
        await launch_rtmp_stream(chat_id, stream_info, start_sec=0)
    except Exception:
        active_streams.pop(chat_id, None)
        raise

    await status_msg.edit(
        render_now_playing(chat_id, stream_info, "RTMP Live (Start Streaming tap karo)"),
        reply_markup=build_controls(paused=False, has_queue=bool(chat_queues[chat_id])),
    )


async def handle_stream_finished(chat_id: int, finished_info: dict):
    async with chat_locks[chat_id]:
        if active_streams.get(chat_id) is not finished_info:
            return
        active_streams.pop(chat_id, None)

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
    await stop_ffmpeg_process(info)

    rtmp_target = get_rtmp_target(chat_id)
    max_height = chat_quality_cap.get(chat_id, 1080)
    cmd = build_ffmpeg_cmd(
        stream_url=info["stream_url"],
        rtmp_target=rtmp_target,
        start_sec=start_sec,
        can_copy_video=info["can_copy_video"],
        max_height=max_height,
        audio_index=info.get("audio_index", 0),
        has_audio=bool(info.get("audio_tracks", ["default"])),
    )

    mode_str = "DIRECT COPY" if info["can_copy_video"] else f"ULTRAFAST {max_height}p"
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

    await asyncio.sleep(1.5)
    if proc.returncode is not None and proc.returncode != 0:
        raise RuntimeError(
            "FFmpeg RTMP connect nahi kar paya. /setrtmp se Server URL aur Stream Key verify karo."
        )


# ================= LOCAL HTTP CHUNK STREAMER =================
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

    try:
        for idx in range(first_chunk, last_chunk + 1):
            ahead = [
                idx + step
                for step in range(1, PREFETCH_AHEAD + 1)
                if idx + step <= last_chunk
            ]
            schedule_prefetch(msg, file_uid, ahead, max_chunk)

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
    except (ConnectionError, BrokenPipeError, asyncio.CancelledError):
        pass
    except Exception as exc:
        print(f"[STREAM ERROR] {exc.__class__.__name__}: {exc}")

    return response


# ================= MEDIA RESOLVER =================
async def resolve_play_request(message: Message) -> dict:
    requester = message.from_user.mention if message.from_user else "Admin"

    # Case 1: Reply to a video/document directly in chat
    if len(message.command) < 2:
        reply = message.reply_to_message
        if reply and (reply.video or reply.document):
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
                "requester": requester,
                "tg_msg": reply,
                "tg_media": media,
            }
        raise ValueError(
            "Link bhejo ya kisi video par reply karke /play likho:\n/play https://t.me/channel/123"
        )

    link = message.command[1].strip()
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
            "requester": requester,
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
            "requester": requester,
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
        "<b>▸ ᴠᴄ ᴍᴏᴠɪᴇ sᴛʀᴇᴀᴍᴇʀ (ᴏʀɪɢɪɴᴀʟ ʀᴛᴍᴘ)</b>\n"
        "<blockquote>"
        "<b>◈ Play / Queue :</b> <code>/play &lt;link ya video reply&gt;</code>\n"
        "<b>◈ Force Play :</b> <code>/fplay &lt;link ya video reply&gt;</code>\n"
        "<b>◈ Queue / Skip :</b> <code>/queue</code> | <code>/skip</code> | <code>/clear</code>\n"
        "<b>◈ Live Player :</b> <code>/np</code> | <code>/seek 00:45:00</code> | <code>/seek +30</code>\n"
        "<b>◈ Audio / Quality :</b> <code>/audio 2</code> | <code>/quality 1080|720|480</code>\n"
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
    await message.reply(
        "<b>▸ sʏsᴛᴇᴍ sᴛᴀᴛᴜs</b>\n"
        f"<blockquote>"
        f"<b>◈ Uptime :</b> <code>{uptime}</code>\n"
        f"<b>◈ RAM Used :</b> <code>{get_process_ram_mb()}</code>\n"
        f"<b>◈ Chunk Cache :</b> <code>{len(chunk_cache)} / {MAX_CACHED_CHUNKS} MiB</code>\n"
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
        return await message.reply(
            "<b>▸ ʀᴛᴍᴘ ᴄᴏɴꜰɪɢ</b>\n"
            f"<blockquote>"
            f"<b>◈ Server :</b> <code>{html.escape(server or 'Not Set')}</code>\n"
            f"<b>◈ Key :</b> <code>{html.escape(mask_key(key))}</code>\n"
            f"<b>◈ HEVC Cap :</b> <code>{cap}p (H.264 = Original Copy)</code>\n\n"
            f"Update karne ke liye (single ya multi-line):\n"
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
    filters.command("quality", prefixes=["/", "!"], case_sensitive=False)
)
async def quality_command(_, message: Message):
    chat_id = message.chat.id
    if len(message.command) < 2 or message.command[1] not in ("480", "720", "1080"):
        cur = chat_quality_cap.get(chat_id, 1080)
        return await message.reply(
            "<b>▸ ǫᴜᴀʟɪᴛʏ sᴇᴛᴛɪɴɢ</b>\n"
            f"<blockquote>"
            f"<b>◈ Current HEVC Cap :</b> <code>{cur}p</code>\n"
            f"<b>◈ H.264 Mode :</b> <code>100% Original Copy</code>\n\n"
            f"Switch: <code>/quality 1080</code> | <code>/quality 720</code> | <code>/quality 480</code>"
            f"</blockquote>"
        )

    new_cap = int(message.command[1])
    chat_quality_cap[chat_id] = new_cap
    info = active_streams.get(chat_id)

    if info and not info["can_copy_video"]:
        async with chat_locks[chat_id]:
            pos = get_current_position(info)
            info["quality"] = f"HEVC ➔ {new_cap}p H.264"
            info["recover_count"] = 0
            await launch_rtmp_stream(chat_id, info, start_sec=pos)
            return await message.reply(
                render_now_playing(chat_id, info, f"Switched to {new_cap}p"),
                reply_markup=build_controls(
                    paused=False, has_queue=bool(chat_queues[chat_id])
                ),
            )

    await message.reply(
        f"<blockquote><code>HEVC fallback quality {new_cap}p set ho gayi. (H.264 movies hamesha Original Copy me chalengi.)</code></blockquote>"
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
            "<blockquote><code>/seek 00:45:00</code> ya <code>/seek +30</code> / <code>/seek -30</code></blockquote>"
        )

    current_pos = get_current_position(info)
    target_sec = parse_timestamp(message.command[1], current_pos=current_pos)
    if target_sec is None:
        return await message.reply(
            "<blockquote><code>Format galat hai. Example: /seek 15:30 ya /seek +60</code></blockquote>"
        )

    dur = info.get("duration_sec")
    if dur and target_sec >= max(1, int(dur) - 3):
        return await message.reply(
            f"<blockquote><code>Video sirf {info['duration_str']} lambi hai.</code></blockquote>"
        )

    async with chat_locks[chat_id]:
        status_msg = await message.reply(
            f"<blockquote><code>Seeking to {format_duration(target_sec)}...</code></blockquote>"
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
        await stop_ffmpeg_process(info)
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
        await stop_ffmpeg_process(info)
        await message.reply(
            "<b>▸ sᴛʀᴇᴀᴍ ᴇɴᴅᴇᴅ</b>\n"
            "<blockquote><code>RTMP broadcast band aur queue clear kar diya gaya hai.</code></blockquote>"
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
        return await query.answer(
            f"Uptime: {uptime}\nRAM: {get_process_ram_mb()}\nCache: {len(chunk_cache)}/{MAX_CACHED_CHUNKS} MiB\nActive: {len(active_streams)}",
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
                await query.answer("Progress synced")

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
                await stop_ffmpeg_process(info)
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
                await stop_ffmpeg_process(info)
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
        BotCommand("play", "Channel link, direct URL ya video reply se play/queue karein"),
        BotCommand("fplay", "Queue bypass karke turant play karein"),
        BotCommand("np", "Live progress bar aur player card dekhein"),
        BotCommand("seek", "Time jump karein (00:45:00 ya +30)"),
        BotCommand("audio", "Dual-audio movie ka track badlein"),
        BotCommand("quality", "HEVC quality cap badlein (1080/720/480)"),
        BotCommand("queue", "Waiting movies ki list dekhein"),
        BotCommand("skip", "Next queued movie par skip karein"),
        BotCommand("clear", "Queue clear karein"),
        BotCommand("pause", "Stream pause karein"),
        BotCommand("resume", "Paused stream wapas chalayein"),
        BotCommand("stop", "Stream band aur queue clear karein"),
        BotCommand("setrtmp", "RTMP Server URL aur Stream Key set karein"),
        BotCommand("rtmp", "Current RTMP config dekhein"),
        BotCommand("status", "Bot uptime, RAM aur cache stats dekhein"),
        BotCommand("restart", "GitHub Actions se bot restart karein"),
    ]
    with suppress(Exception):
        await bot.set_bot_commands(commands)


async def main():
    for sig in (signal.SIGINT, signal.SIGTERM):
        with suppress(NotImplementedError):
            loop.add_signal_handler(sig, stop_event.set)

    await bot.start()
    await register_bot_commands()
    me = await bot.get_me()
    print(f"Bot online: @{me.username} ({me.first_name})")

    runner = await start_http_server()
    print(f"RTMP Movie Bot + Chunk Streamer running on 127.0.0.1:{STREAM_PORT}")

    try:
        await stop_event.wait()
    finally:
        print("Shutting down cleanly...")
        for info in list(active_streams.values()):
            await stop_ffmpeg_process(info)
        await runner.cleanup()
        with suppress(Exception):
            await bot.stop()


if __name__ == "__main__":
    try:
        loop.run_until_complete(main())
    except KeyboardInterrupt:
        pass