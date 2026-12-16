import asyncio
import html
import json
import os
import re
import signal
import time
import traceback
from collections import OrderedDict, defaultdict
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
MAX_CACHE_ITEMS = 100
MAX_AUTO_RECOVER = 3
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

stop_event = asyncio.Event()

# Runtime state
global_rtmp: list[str] = [DEFAULT_RTMP_SERVER.strip(), DEFAULT_RTMP_KEY.strip()]
chat_rtmp: dict[int, tuple[str, str]] = {}
chat_quality_cap: dict[int, int] = {}  # default 1080, switchable via /quality 720

msg_cache: dict[str, tuple[Message, float]] = {}
active_streams: dict[int, dict] = {}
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


def build_start_buttons() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("◈ RTMP Status", callback_data="vc_rtmp_info"),
                InlineKeyboardButton("↻ Restart Bot", callback_data="vc_restart"),
            ]
        ]
    )


def build_controls(paused: bool = False) -> InlineKeyboardMarkup:
    toggle_btn = (
        InlineKeyboardButton("▷ Resume", callback_data="vc_resume")
        if paused
        else InlineKeyboardButton("❚❚ Pause", callback_data="vc_pause")
    )
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("« 30s", callback_data="vc_seek_back"),
                toggle_btn,
                InlineKeyboardButton("30s »", callback_data="vc_seek_fwd"),
            ],
            [
                InlineKeyboardButton("▢ Stop", callback_data="vc_stop"),
                InlineKeyboardButton("↻ Restart", callback_data="vc_restart"),
                InlineKeyboardButton("✕ Close", callback_data="vc_close"),
            ],
        ]
    )


def render_now_playing(info: dict, status_text: str = "RTMP Live") -> str:
    pos_text = format_duration(get_current_position(info))
    dur_text = info["duration_str"]
    timeline = f"{pos_text} / {dur_text}" if dur_text != "Unknown" else pos_text

    audio_line = ""
    tracks = info.get("audio_tracks", [])
    if len(tracks) > 1:
        idx = info.get("audio_index", 0)
        cur = tracks[idx] if idx < len(tracks) else tracks[0]
        audio_line = f"\n<b>◈ Audio :</b> <code>Track {idx + 1}/{len(tracks)} ({cur})</code>"

    return (
        f"<b>▸ ɴᴏᴡ ᴘʟᴀʏɪɴɢ ᴏɴ ᴠᴄ (ʀᴛᴍᴘ)</b>\n"
        f"<blockquote>"
        f"<b>◈ Title :</b> <code>{info['title']}</code>\n"
        f"<b>◈ Time :</b> <code>{timeline}</code>\n"
        f"<b>◈ Size :</b> <code>{info['size']}</code>\n"
        f"<b>◈ Quality :</b> <code>{info['quality']}</code>{audio_line}\n"
        f"<b>◈ Status :</b> <code>{status_text}</code>"
        f"</blockquote>\n"
        f"<b>❖ Requested by :</b> {info['requester']}"
    )


async def get_cached_message(chat_id: int | str, msg_id: int) -> Message | None:
    key = f"{chat_id}:{msg_id}"
    now = time.monotonic()

    cached = msg_cache.get(key)
    if cached and (now - cached[1]) < CACHE_TTL:
        return cached[0]

    if len(msg_cache) >= MAX_CACHE_ITEMS:
        expired = [k for k, (_, ts) in msg_cache.items() if (now - ts) >= CACHE_TTL]
        for k in expired:
            msg_cache.pop(k, None)
        if len(msg_cache) >= MAX_CACHE_ITEMS:
            oldest = min(msg_cache, key=lambda k: msg_cache[k][1])
            msg_cache.pop(oldest, None)

    msg = await bot.get_messages(chat_id, msg_id)
    if not msg or msg.empty:
        return None

    msg_cache[key] = (msg, now)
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
        "-re",
        "-fflags", "+genpts",
    ]
    if start_sec > 0:
        cmd += ["-ss", str(start_sec)]

    cmd += [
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
        # HEVC / 10-bit MKV -> Ultra-fast crisp H.264 (Lag Fix)
        maxrate = "2600k" if max_height <= 720 else "3200k"
        bufsize = "5200k" if max_height <= 720 else "6400k"
        cmd += [
            "-vf", f"scale=-2:'min({max_height},trunc(ih/2)*2)'",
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
            "-c:a", "aac",
            "-b:a", "160k",
            "-ar", "48000",
            "-ac", "2",
        ]

    cmd += [
        "-flvflags", "no_duration_filesize",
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
                active_streams.pop(chat_id, None)
                if info.get("status_msg"):
                    with suppress(Exception):
                        await info["status_msg"].edit(
                            "<b>▸ sᴛʀᴇᴀᴍ ꜰɪɴɪsʜᴇᴅ</b>\n"
                            f"<blockquote><code>{info['title']}</code>\n"
                            f"<code>Movie complete ho gayi.</code></blockquote>"
                        )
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


# ================= BOT COMMANDS =================
@bot.on_message(
    filters.command(["start", "help"], prefixes=["/", "!"], case_sensitive=False)
)
async def start_command(_, message: Message):
    print(f"[CMD] /start in chat {message.chat.id}")
    await message.reply(
        "<b>▸ ᴠᴄ ᴍᴏᴠɪᴇ sᴛʀᴇᴀᴍᴇʀ (ᴏʀɪɢɪɴᴀʟ ʀᴛᴍᴘ)</b>\n"
        "<blockquote>"
        "<b>◈ Set RTMP :</b> <code>/setrtmp &lt;server_url&gt; &lt;stream_key&gt;</code>\n"
        "<b>◈ Check RTMP :</b> <code>/rtmp</code>\n"
        "<b>◈ Play :</b> <code>/play &lt;channel_link_ya_direct_url&gt;</code>\n"
        "<b>◈ Seek :</b> <code>/seek 00:45:00</code> ya <code>/seek +30</code>\n"
        "<b>◈ Audio :</b> <code>/audio 1</code> / <code>/audio 2</code>\n"
        "<b>◈ Quality :</b> <code>/quality 1080</code> ya <code>/quality 720</code>\n"
        "<b>◈ Controls :</b> <code>/pause</code> | <code>/resume</code> | <code>/stop</code>\n"
        "<b>◈ Restart :</b> <code>/restart</code>"
        "</blockquote>\n"
        "<i>/play chalane ke baad Telegram me <b>Stream With... -> Start Streaming</b> tap karo.</i>",
        reply_markup=build_start_buttons(),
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
            f"Set karne ke liye bhejo:\n"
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
    if len(message.command) < 2 or message.command[1] not in ("720", "1080"):
        cur = chat_quality_cap.get(chat_id, 1080)
        return await message.reply(
            "<b>▸ ǫᴜᴀʟɪᴛʏ sᴇᴛᴛɪɴɢ</b>\n"
            f"<blockquote>"
            f"<b>◈ Current HEVC Cap :</b> <code>{cur}p</code>\n"
            f"<b>◈ H.264 Mode :</b> <code>100% Original Copy</code>\n\n"
            f"Switch: <code>/quality 1080</code> ya <code>/quality 720</code>"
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
                render_now_playing(info, f"Switched to {new_cap}p"),
                reply_markup=build_controls(paused=False),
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
    filters.command("play", prefixes=["/", "!"], case_sensitive=False)
)
async def play_command(_, message: Message):
    print(f"[CMD] /play in chat {message.chat.id}: {message.text}")
    if len(message.command) < 2:
        return await message.reply(
            "<b>▸ ɪɴᴠᴀʟɪᴅ ᴜsᴀɢᴇ</b>\n"
            "<blockquote>Channel post link ya direct video URL bhejo:\n"
            "<code>/play https://t.me/movuesh/4</code></blockquote>"
        )

    try:
        get_rtmp_target(message.chat.id)
    except ValueError as e:
        return await message.reply(
            "<b>▸ ʀᴛᴍᴘ ɴᴏᴛ sᴇᴛ</b>\n"
            f"<blockquote><code>{format_error(e)}</code></blockquote>"
        )

    link = message.command[1].strip()
    ch_id, msg_id = parse_tg_link(link)
    is_direct = ch_id is None and link.startswith(("http://", "https://"))

    if not ch_id and not is_direct:
        return await message.reply(
            "<b>▸ ɪɴᴠᴀʟɪᴅ ʟɪɴᴋ</b>\n"
            "<blockquote>Sahi Telegram channel post link ya direct HTTP video link daalo.</blockquote>"
        )

    chat_id = message.chat.id
    async with chat_locks[chat_id]:
        status_msg = await message.reply(
            "<b>▸ ᴄᴏɴɴᴇᴄᴛɪɴɢ...</b>\n"
            "<blockquote><code>Video details aur codec inspect ho raha hai...</code></blockquote>"
        )

        raw_title = "Direct Video"
        size_str = "Stream"
        duration_sec = None

        if ch_id:
            try:
                target = await get_cached_message(ch_id, msg_id)
                if not target:
                    return await status_msg.edit(
                        "<b>▸ ɴᴏᴛ ꜰᴏᴜɴᴅ</b>\n"
                        "<blockquote>Post delete ho chuki hai ya bot ko accessible nahi hai.</blockquote>"
                    )

                media = target.video or target.document
                if not media:
                    return await status_msg.edit(
                        "<b>▸ ɴᴏ ᴍᴇᴅɪᴀ</b>\n"
                        "<blockquote>Is post par koi playable MP4 / MKV file nahi mili.</blockquote>"
                    )
            except Exception as e:
                traceback.print_exc()
                return await status_msg.edit(
                    "<b>▸ ᴀᴄᴄᴇss ᴅᴇɴɪᴇᴅ</b>\n"
                    f"<blockquote>Check karo ki bot channel me <b>Admin</b> hai.\n"
                    f"<code>{format_error(e)}</code></blockquote>"
                )

            raw_title = getattr(media, "file_name", None) or (
                target.caption.splitlines()[0] if target.caption else "Channel Movie"
            )
            size_str = format_size(media.file_size)
            duration_sec = getattr(media, "duration", None)
            stream_url = f"http://127.0.0.1:{STREAM_PORT}/stream/{ch_id}/{msg_id}"

            await status_msg.edit(
                "<b>▸ ʙᴜꜰꜰᴇʀɪɴɢ ʜᴇᴀᴅᴇʀs...</b>\n"
                f"<blockquote><code>{html.escape(raw_title[:55])}</code>\n"
                f"<code>Chunks preload karke codec detect kar raha hoon...</code></blockquote>"
            )
            try:
                await warmup_media(target, media)
            except Exception as e:
                traceback.print_exc()
                return await status_msg.edit(
                    "<b>▸ ᴅᴏᴡɴʟᴏᴀᴅ ᴇʀʀᴏʀ</b>\n"
                    f"<blockquote><code>{format_error(e)}</code></blockquote>"
                )
        else:
            stream_url = normalize_direct_url(link)
            raw_title = stream_url.split("/")[-1].split("?")[0] or "Direct Video"

        probe = await probe_media(stream_url)
        v_codec = probe.get("v_codec", "")
        pix_fmt = probe.get("pix_fmt", "")
        width = probe.get("width")
        height = probe.get("height")
        if probe.get("duration_sec"):
            duration_sec = probe["duration_sec"]

        cap = chat_quality_cap.get(chat_id, 1080)
        can_copy_video = v_codec == "h264" and pix_fmt in ("yuv420p", "yuvj420p", "")
        mode_tag = "Original Copy" if can_copy_video else f"{v_codec or 'HEVC'} ➔ {cap}p H.264"
        res_info = f"{width}x{height} • {mode_tag}" if width and height else mode_tag

        clean_title = html.escape(raw_title[:55])
        requester = message.from_user.mention if message.from_user else "Admin"

        if old := active_streams.get(chat_id):
            await stop_ffmpeg_process(old)

        stream_info = {
            "title": clean_title,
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
        except Exception as e:
            active_streams.pop(chat_id, None)
            traceback.print_exc()
            return await status_msg.edit(
                "<b>▸ ʀᴛᴍᴘ ᴇʀʀᴏʀ</b>\n"
                f"<blockquote><code>{format_error(e)}</code></blockquote>"
            )

        await status_msg.edit(
            render_now_playing(stream_info, "RTMP Live (Start Streaming tap karo)"),
            reply_markup=build_controls(paused=False),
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
                render_now_playing(info, f"Seeked to {format_duration(target_sec)}"),
                reply_markup=build_controls(paused=False),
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
            render_now_playing(info, f"Audio switched to Track {pick + 1}"),
            reply_markup=build_controls(paused=False),
        )


@bot.on_message(
    filters.command("pause", prefixes=["/", "!"], case_sensitive=False)
)
async def pause_command(_, message: Message):
    chat_id = message.chat.id
    info = active_streams.get(chat_id)
    if not info:
        return await message.reply("<blockquote><code>Koi active stream nahi hai.</code></blockquote>")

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
        return await message.reply("<blockquote><code>Koi paused stream nahi hai.</code></blockquote>")

    async with chat_locks[chat_id]:
        pos = info["paused_pos"]
        info["recover_count"] = 0
        await launch_rtmp_stream(chat_id, info, start_sec=pos)
        await message.reply(
            render_now_playing(info, f"Resumed from {format_duration(pos)}"),
            reply_markup=build_controls(paused=False),
        )


@bot.on_message(
    filters.command(["stop", "end"], prefixes=["/", "!"], case_sensitive=False)
)
async def stop_command(_, message: Message):
    chat_id = message.chat.id
    async with chat_locks[chat_id]:
        info = active_streams.pop(chat_id, None)
        await stop_ffmpeg_process(info)
        await message.reply(
            "<b>▸ sᴛʀᴇᴀᴍ ᴇɴᴅᴇᴅ</b>\n"
            "<blockquote><code>RTMP broadcast band kar diya gaya hai.</code></blockquote>"
        )


# ================= INLINE BUTTON CONTROLS =================
@bot.on_callback_query(
    filters.regex("^vc_(pause|resume|stop|close|seek_back|seek_fwd|restart|rtmp_info)$")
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

    if action == "restart":
        if not is_authorized(query.from_user.id if query.from_user else None):
            return await query.answer("Sirf Bot Owner restart kar sakta hai.", show_alert=True)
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
            if action == "pause":
                if not info:
                    return await query.answer("Koi active stream nahi hai.", show_alert=True)
                info["paused_pos"] = get_current_position(info)
                info["paused"] = True
                await stop_ffmpeg_process(info)
                with suppress(MessageNotModified):
                    await query.message.edit_text(
                        render_now_playing(info, f"Paused by {actor}"),
                        reply_markup=build_controls(paused=True),
                    )
                await query.answer("Paused")

            elif action == "resume":
                if not info:
                    return await query.answer("Koi paused stream nahi hai.", show_alert=True)
                pos = info["paused_pos"]
                await query.answer(f"Resuming at {format_duration(pos)}...")
                info["recover_count"] = 0
                await launch_rtmp_stream(chat_id, info, start_sec=pos)
                with suppress(MessageNotModified):
                    await query.message.edit_text(
                        render_now_playing(info, "RTMP Live"),
                        reply_markup=build_controls(paused=False),
                    )

            elif action in ("seek_back", "seek_fwd"):
                if not info:
                    return await query.answer("Koi active stream nahi hai.", show_alert=True)
                delta = -30 if action == "seek_back" else 30
                target_sec = max(0, get_current_position(info) + delta)
                await query.answer(f"Jumping to {format_duration(target_sec)}...")
                info["recover_count"] = 0
                await launch_rtmp_stream(chat_id, info, start_sec=target_sec)
                with suppress(MessageNotModified):
                    await query.message.edit_text(
                        render_now_playing(info, f"Seeked by {actor}"),
                        reply_markup=build_controls(paused=False),
                    )

            elif action == "stop":
                info = active_streams.pop(chat_id, None)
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


async def main():
    for sig in (signal.SIGINT, signal.SIGTERM):
        with suppress(NotImplementedError):
            loop.add_signal_handler(sig, stop_event.set)

    await bot.start()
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