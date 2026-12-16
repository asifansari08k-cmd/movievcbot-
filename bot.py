import asyncio
import html
import json
import os
import re
import sys
import time
import traceback
from collections import OrderedDict, defaultdict
from contextlib import suppress

try:
    import uvloop
    uvloop.install()
except ImportError:
    pass

# Client banane se pehle ek hi shared event loop set karo
loop = asyncio.new_event_loop()
asyncio.set_event_loop(loop)

import aiohttp
from aiohttp import web
from pyrogram import Client, enums, filters, idle
from pyrogram.errors import FloodWait, MessageNotModified
from pyrogram.types import (
    CallbackQuery,
    ForceReply,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

# ================= CONFIG =================
API_ID = 37314366
API_HASH = "bd4c934697e7e91942ac911a5a287b46"
BOT_TOKEN = "9217689066:AAFE4YGyro0KHjshgsv5kNtjuhibnvwbY_o"

# Default Telegram "Stream With..." details (bot se /rtmp ya ⚙ RTMP se change kar sakte ho)
RTMP_SERVER_URL = "rtmps://dc5-1.rtmp.t.me/s/"
RTMP_STREAM_KEY = "5945022576:78EXt6purLUEhAUcU9qTjA"

RTMP_CONFIG_FILE = "rtmp_config.json"

# GitHub Restart integration
GITHUB_REPO = os.getenv("GITHUB_REPOSITORY", "")
GITHUB_TOKEN = os.getenv("GH_PAT") or os.getenv("GITHUB_TOKEN", "")
GITHUB_RUN_ID = os.getenv("GITHUB_RUN_ID", "")
GITHUB_REF_NAME = os.getenv("GITHUB_REF_NAME", "main")
RESTART_WORKFLOW_FILE = "restart.yml"

STREAM_PORT = 8080
CHUNK_SIZE = 1024 * 1024  # 1 MiB Telegram chunk

MAX_CACHED_CHUNKS = 32    # ~32 MiB RAM LRU cache
PREFETCH_AHEAD = 6        # 6 chunks read-ahead (smooth buffer)
MAX_PARALLEL_FETCHES = 2  # Stable parallel limit (no DC drops / no FloodWait stalls)

CHUNK_RETRIES = 4
CACHE_TTL = 1800
MAX_CACHE_ITEMS = 100
MAX_AUTO_RECOVER = 3
# ==========================================

bot = Client(
    "vc_movie_bot",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN.strip(),
    parse_mode=enums.ParseMode.HTML,
    max_concurrent_transmissions=MAX_PARALLEL_FETCHES,
    in_memory=True,
)

# Runtime state
rtmp_config: dict[int, tuple[str, str]] = {}
msg_cache: dict[str, tuple[Message, float]] = {}
active_streams: dict[int, dict] = {}
chat_locks: dict[int, asyncio.Lock] = defaultdict(asyncio.Lock)
custom_seek_prompts: dict[int, int] = {}
rtmp_setup_prompts: dict[int, int] = {}

chunk_cache: OrderedDict[tuple[str, int], bytes] = OrderedDict()
inflight_chunks: dict[tuple[str, int], asyncio.Task] = {}
fetch_semaphore = asyncio.Semaphore(MAX_PARALLEL_FETCHES)
http_runner: web.AppRunner | None = None


# ================= RTMP CONFIG PERSISTENCE =================
def load_rtmp_config():
    if not os.path.exists(RTMP_CONFIG_FILE):
        return
    try:
        with open(RTMP_CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        for k, v in data.items():
            if isinstance(v, list) and len(v) == 2:
                rtmp_config[int(k)] = (str(v[0]), str(v[1]))
    except Exception as e:
        print(f"[RTMP CONFIG] Load error: {e}")


def save_rtmp_config():
    try:
        data = {str(k): [v[0], v[1]] for k, v in rtmp_config.items()}
        with open(RTMP_CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[RTMP CONFIG] Save error: {e}")


def parse_rtmp_input(raw: str, chat_id: int) -> tuple[str, str] | None:
    text = raw.strip()
    if not text:
        return None

    if text.startswith(("rtmp://", "rtmps://")):
        if "/" not in text.split("://", 1)[1]:
            return None
        server, key = text.rsplit("/", 1)
        server = server.strip().rstrip("/")
        key = key.strip().lstrip("/")
        if server and key:
            return server, key
        return None

    parts = text.split()
    if len(parts) >= 2 and (
        parts[0].startswith("rtmp://") or parts[0].startswith("rtmps://")
    ):
        server = parts[0].strip().rstrip("/")
        key = parts[1].strip().lstrip("/")
        if server and key:
            return server, key
        return None

    if len(parts) == 1 and ":" in parts[0] and not parts[0].startswith("http"):
        cur_server, _ = rtmp_config.get(
            chat_id, (RTMP_SERVER_URL, RTMP_STREAM_KEY)
        )
        return cur_server.strip().rstrip("/"), parts[0].strip().lstrip("/")

    return None


load_rtmp_config()


# ================= HELPERS =================
def format_error(exc: Exception) -> str:
    text = str(exc).strip()
    return html.escape(text if text else exc.__class__.__name__)


def get_rtmp_target(chat_id: int) -> str:
    server, key = rtmp_config.get(chat_id, (RTMP_SERVER_URL, RTMP_STREAM_KEY))
    server = server.strip().rstrip("/")
    key = key.strip().lstrip("/")
    return f"{server}/{key}"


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


def parse_time_input(
    raw: str, current_pos: int = 0, default_relative: bool = False
) -> int | None:
    raw = raw.strip().lower()
    if not raw:
        return None

    sign = 1
    is_relative = default_relative
    if raw[0] in ("+", "-"):
        sign = 1 if raw[0] == "+" else -1
        is_relative = True
        raw = raw[1:].strip()
        if not raw:
            return None

    total: float | None = None

    unit_re = re.compile(
        r"^(?:(?P<h>\d+(?:\.\d+)?)\s*h(?:rs?|ours?)?)?\s*"
        r"(?:(?P<m>\d+(?:\.\d+)?)\s*m(?:ins?|inutes?)?)?\s*"
        r"(?:(?P<s>\d+(?:\.\d+)?)\s*s(?:ecs?|econds?)?)?$"
    )
    m = unit_re.match(raw)
    if m and any(m.group(g) is not None for g in ("h", "m", "s")):
        h = float(m.group("h") or 0)
        mi = float(m.group("m") or 0)
        se = float(m.group("s") or 0)
        total = h * 3600 + mi * 60 + se
    else:
        parts = raw.split(":")
        if 1 <= len(parts) <= 3 and all(p.isdigit() for p in parts):
            nums = [int(p) for p in parts]
            if len(nums) == 1:
                total = nums[0]
            elif len(nums) == 2:
                total = nums[0] * 60 + nums[1]
            else:
                total = nums[0] * 3600 + nums[1] * 60 + nums[2]
        else:
            return None

    if total is None:
        return None
    total_int = int(round(total))
    if is_relative:
        return max(0, current_pos + sign * total_int)
    return max(0, total_int)


def get_current_position(info: dict) -> int:
    if info["paused"]:
        pos = info["paused_pos"]
    else:
        pos = info["base_offset"] + int(time.monotonic() - info["started_at"])
    dur = info.get("duration_sec")
    if dur:
        return min(pos, int(dur))
    return max(0, pos)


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
                InlineKeyboardButton("⏪ -5m", callback_data="vc_seek_m5"),
                InlineKeyboardButton("⏱ Custom", callback_data="vc_custom_seek"),
                InlineKeyboardButton("+5m ⏩", callback_data="vc_seek_p5"),
            ],
            [
                InlineKeyboardButton("▢ Stop", callback_data="vc_stop"),
                InlineKeyboardButton("⚙ RTMP", callback_data="vc_rtmp_setup"),
                InlineKeyboardButton("🔄 Restart", callback_data="vc_restart"),
            ],
            [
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


# ================= GITHUB RESTART =================
async def trigger_github_restart(chat_id: int, reason: str = "bot_restart") -> tuple[bool, str]:
    if not GITHUB_REPO or not GITHUB_TOKEN:
        return False, "GITHUB_REPO ya GITHUB_TOKEN environment me nahi mila."

    url = (
        f"https://api.github.com/repos/{GITHUB_REPO}/actions/workflows/"
        f"{RESTART_WORKFLOW_FILE}/dispatches"
    )
    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    payload = {
        "ref": GITHUB_REF_NAME or "main",
        "inputs": {
            "old_run_id": str(GITHUB_RUN_ID or ""),
            "chat_id": str(chat_id),
            "reason": reason,
        },
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=payload) as resp:
                text = await resp.text()
                if resp.status in (200, 201, 204):
                    return True, "restart.yml dispatched"
                return False, f"GitHub API {resp.status}: {text[:200]}"
    except Exception as e:
        return False, str(e)


async def graceful_shutdown_and_exit():
    print("[RESTART] Shutting down current bot instance...")
    for info in list(active_streams.values()):
        await stop_ffmpeg_process(info)
    active_streams.clear()
    if http_runner:
        with suppress(Exception):
            await http_runner.cleanup()
    with suppress(Exception):
        await bot.stop()
    os._exit(0)


async def restart_bot_flow(chat_id: int, reply_to: Message | None, reason: str = "manual"):
    msg = None
    if reply_to:
        msg = await reply_to.reply(
            "<b>▸ ʀᴇsᴛᴀʀᴛɪɴɢ...</b>\n"
            "<blockquote><code>Purana action cancel karke naya action start kiya ja raha hai...</code></blockquote>"
        )
    ok, info = await trigger_github_restart(chat_id, reason)
    if not ok:
        if msg:
            await msg.edit(
                "<b>▸ ʀᴇsᴛᴀʀᴛ ꜰᴀɪʟᴇᴅ</b>\n"
                f"<blockquote><code>{html.escape(info)}</code></blockquote>"
            )
        return

    if msg:
        with suppress(Exception):
            await msg.edit(
                "<b>▸ ʀᴇsᴛᴀʀᴛ ᴛʀɪɢɢᴇʀᴇᴅ</b>\n"
                "<blockquote>"
                "<code>Old action band ho raha hai, restart.yml naya action ON kar dega.</code>\n"
                "<code>10–20 second me bot wapas online ho jayega.</code>"
                "</blockquote>"
            )
    await asyncio.sleep(1.5)
    await graceful_shutdown_and_exit()


# ================= RESILIENT CHUNK CACHE (AUTO-RETRY) =================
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
            wait_sec = min(int(fw.value) + 1, 60)
            print(f"[CHUNK] FloodWait {wait_sec}s on chunk {chunk_idx}")
            await asyncio.sleep(wait_sec)
            last_exc = fw
        except (ConnectionError, TimeoutError, OSError) as exc:
            last_exc = exc
            delay = min(0.6 * attempt, 3.0)
            print(f"[CHUNK] Retry {attempt}/{CHUNK_RETRIES} for chunk {chunk_idx}: {exc}")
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
        "-reconnect", "1",
        "-reconnect_streamed", "1",
        "-reconnect_delay_max", "5",
        "-i", stream_url,
        "-map", "0:v:0",
    ]

    if has_audio:
        cmd += ["-map", f"0:a:{audio_index}?"]

    if can_copy_video:
        cmd += ["-c:v", "copy"]
    else:
        cmd += [
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-profile:v", "high",
            "-pix_fmt", "yuv420p",
            "-crf", "19",
            "-maxrate", "4800k",
            "-bufsize", "9600k",
            "-g", "48",
        ]

    if has_audio:
        cmd += [
            "-c:a", "aac",
            "-b:a", "192k",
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
    cmd = build_ffmpeg_cmd(
        stream_url=info["stream_url"],
        rtmp_target=rtmp_target,
        start_sec=start_sec,
        can_copy_video=info["can_copy_video"],
        audio_index=info.get("audio_index", 0),
        has_audio=bool(info.get("audio_tracks", ["default"])),
    )

    mode_str = "DIRECT COPY (Original)" if info["can_copy_video"] else "HQ H.264 (4.8Mbps)"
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
            err_tail = html.escape(stderr_lines[-1][:180]) if stderr_lines else f"Exit code {code}"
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
            "FFmpeg RTMP connect nahi kar paya. Check karo Server URL / Stream Key sahi hai."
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


# ================= SHARED SEEK HELPER =================
async def perform_seek(
    chat_id: int, target_sec: int, status_msg: Message | None = None
) -> bool:
    info = active_streams.get(chat_id)
    if not info:
        if status_msg:
            await status_msg.edit(
                "<blockquote><code>Abhi koi RTMP movie play nahi ho rahi.</code></blockquote>"
            )
        return False

    dur = info.get("duration_sec")
    if dur and target_sec >= max(1, int(dur) - 3):
        if status_msg:
            await status_msg.edit(
                f"<blockquote><code>Video sirf {info['duration_str']} lambi hai.</code></blockquote>"
            )
        return False

    async with chat_locks[chat_id]:
        info["recover_count"] = 0
        await launch_rtmp_stream(chat_id, info, start_sec=target_sec)
        if status_msg:
            info["status_msg"] = status_msg
            await status_msg.edit(
                render_now_playing(info, f"Seeked to {format_duration(target_sec)}"),
                reply_markup=build_controls(paused=False),
            )
    return True


# ================= BOT COMMANDS =================
@bot.on_message(
    filters.command(["start", "help"], prefixes=["/", "!"], case_sensitive=False)
)
async def start_command(_, message: Message):
    chat_id = message.chat.id
    server, key = rtmp_config.get(chat_id, (RTMP_SERVER_URL, RTMP_STREAM_KEY))
    await message.reply(
        "<b>▸ ᴠᴄ ᴍᴏᴠɪᴇ sᴛʀᴇᴀᴍᴇʀ (ᴏʀɪɢɪɴᴀʟ ʀᴛᴍᴘ)</b>\n"
        "<blockquote>"
        "<b>◈ Play :</b> <code>/play &lt;channel_link_ya_direct_url&gt;</code>\n"
        "<b>◈ Forward :</b> <code>/fw 1:30</code> | <code>/fw 10m</code> | <code>/fw 1h30m</code>\n"
        "<b>◈ Backward :</b> <code>/bw 1:30</code> | <code>/bw 10m</code>\n"
        "<b>◈ Seek :</b> <code>/seek 01:30:00</code> | <code>/seek +1:30</code> | <code>/seek -10m</code>\n"
        "<b>◈ Audio :</b> <code>/audio 1</code> | <code>/audio 2</code>\n"
        "<b>◈ Pause / Resume :</b> <code>/pause</code> | <code>/resume</code>\n"
        "<b>◈ Stop :</b> <code>/stop</code>\n"
        "<b>◈ RTMP Set :</b> <code>/rtmp</code>\n"
        "<b>◈ Restart Bot :</b> <code>/restart</code>"
        "</blockquote>\n"
        f"<b>◈ Current RTMP Server :</b> <code>{html.escape(server)}</code>\n"
        f"<b>◈ Current Key :</b> <code>{html.escape(key[:10])}...</code>",
        reply_markup=InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(
                        "⚙ Set / Change RTMP", callback_data="vc_rtmp_setup"
                    ),
                    InlineKeyboardButton(
                        "🔄 Restart Bot", callback_data="vc_restart"
                    ),
                ]
            ]
        ),
    )


@bot.on_message(
    filters.command(["restart"], prefixes=["/", "!"], case_sensitive=False)
)
async def restart_command(_, message: Message):
    await restart_bot_flow(
        message.chat.id,
        reply_to=message,
        reason=f"command_by_{message.from_user.id if message.from_user else 'admin'}",
    )


async def send_rtmp_prompt(chat_id: int, reply_to: Message | None = None):
    server, key = rtmp_config.get(chat_id, (RTMP_SERVER_URL, RTMP_STREAM_KEY))
    text = (
        "<b>▸ ʀᴛᴍᴘ sᴇᴛᴜᴘ</b>\n"
        "<blockquote>"
        f"<b>◈ Current Server :</b> <code>{html.escape(server)}</code>\n"
        f"<b>◈ Current Key :</b> <code>{html.escape(key[:10])}...</code>\n\n"
        "<b>Naya RTMP bhejne ke liye is message par reply karo:</b>\n"
        "• <b>Full URL:</b> <code>rtmps://dc5-1.rtmp.t.me/s/5945022576:xxxx</code>\n"
        "• <b>Server + Key:</b> <code>rtmps://dc5-1.rtmp.t.me/s/ YOUR_KEY</code>\n"
        "• <b>Sirf Key:</b> <code>5945022576:xxxx</code>"
        "</blockquote>"
    )
    if reply_to:
        prompt = await reply_to.reply_text(
            text,
            reply_markup=ForceReply(
                selective=True, placeholder="Paste full RTMP URL or Key here"
            ),
        )
    else:
        prompt = await bot.send_message(
            chat_id,
            text,
            reply_markup=ForceReply(
                selective=True, placeholder="Paste full RTMP URL or Key here"
            ),
        )
    rtmp_setup_prompts[chat_id] = prompt.id


@bot.on_message(
    filters.command(["rtmp", "setrtmp"], prefixes=["/", "!"], case_sensitive=False)
)
async def rtmp_command(_, message: Message):
    if len(message.command) >= 3:
        server = message.command[1].strip().rstrip("/")
        key = message.command[2].strip().lstrip("/")
        rtmp_config[message.chat.id] = (server, key)
        save_rtmp_config()
        return await message.reply(
            "<b>▸ ʀᴛᴍᴘ ᴜᴘᴅᴀᴛᴇᴅ</b>\n"
            f"<blockquote><b>◈ Server :</b> <code>{html.escape(server)}</code>\n"
            f"<b>◈ Key :</b> <code>{html.escape(key[:12])}...</code></blockquote>"
        )

    if len(message.command) == 2:
        parsed = parse_rtmp_input(message.command[1], message.chat.id)
        if not parsed:
            return await message.reply(
                "<blockquote><code>Format galat hai. Example:\n"
                "/rtmp rtmps://dc5-1.rtmp.t.me/s/YOUR_KEY\n"
                "ya sirf /rtmp bhejo aur prompt par reply karo.</code></blockquote>"
            )
        server, key = parsed
        rtmp_config[message.chat.id] = (server, key)
        save_rtmp_config()
        return await message.reply(
            "<b>▸ ʀᴛᴍᴘ ᴜᴘᴅᴀᴛᴇᴅ</b>\n"
            f"<blockquote><b>◈ Server :</b> <code>{html.escape(server)}</code>\n"
            f"<b>◈ Key :</b> <code>{html.escape(key[:12])}...</code></blockquote>"
        )

    await send_rtmp_prompt(message.chat.id, reply_to=message)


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

        can_copy_video = (v_codec == "h264" and pix_fmt in ("yuv420p", "yuvj420p", ""))
        mode_tag = "Original Copy" if can_copy_video else f"{v_codec or 'HQ'} ➔ H.264"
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
            "<blockquote>"
            "<code>/seek 01:30:00</code> = 1 ghanta 30 min par jump\n"
            "<code>/seek +1:30</code> = 1 min 30 sec aage\n"
            "<code>/seek -10m</code> = 10 min peeche\n"
            "<code>/seek 90m</code> = 90 min par jump"
            "</blockquote>"
        )

    raw = message.command[1].strip()
    current_pos = get_current_position(info)
    target_sec = parse_time_input(raw, current_pos=current_pos, default_relative=False)
    if target_sec is None:
        return await message.reply(
            "<blockquote><code>Format galat hai. Example: /seek 01:30:00 | /seek +1:30 | /seek -10m</code></blockquote>"
        )

    status_msg = await message.reply(
        f"<blockquote><code>Seeking to {format_duration(target_sec)}...</code></blockquote>"
    )
    try:
        await perform_seek(chat_id, target_sec, status_msg)
    except Exception as e:
        await status_msg.edit(
            f"<b>▸ sᴇᴇᴋ ᴇʀʀᴏʀ</b>\n<blockquote><code>{format_error(e)}</code></blockquote>"
        )


async def _relative_seek_command(message: Message, forward: bool):
    chat_id = message.chat.id
    info = active_streams.get(chat_id)
    if not info:
        return await message.reply(
            "<blockquote><code>Abhi koi RTMP movie play nahi ho rahi.</code></blockquote>"
        )

    if len(message.command) < 2:
        direction = "aage" if forward else "peeche"
        cmd = "fw" if forward else "bw"
        return await message.reply(
            f"<b>▸ {cmd.upper()} ᴜsᴀɢᴇ</b>\n"
            f"<blockquote><code>/{cmd} 1:30</code> = 1 min 30 sec {direction}\n"
            f"<code>/{cmd} 10m</code> = 10 min {direction}\n"
            f"<code>/{cmd} 1h30m</code> = 1 ghanta 30 min {direction}</blockquote>"
        )

    raw = message.command[1].strip()
    signed = raw if raw[0] in ("+", "-") else (("+" if forward else "-") + raw)

    current_pos = get_current_position(info)
    target_sec = parse_time_input(signed, current_pos=current_pos, default_relative=True)
    if target_sec is None:
        return await message.reply(
            "<blockquote><code>Format galat hai. Example: 1:30 | 10m | 1h30m</code></blockquote>"
        )

    status_msg = await message.reply(
        f"<blockquote><code>Seeking to {format_duration(target_sec)}...</code></blockquote>"
    )
    try:
        await perform_seek(chat_id, target_sec, status_msg)
    except Exception as e:
        await status_msg.edit(
            f"<b>▸ sᴇᴇᴋ ᴇʀʀᴏʀ</b>\n<blockquote><code>{format_error(e)}</code></blockquote>"
        )


@bot.on_message(
    filters.command(["forward", "fwd", "fw"], prefixes=["/", "!"], case_sensitive=False)
)
async def forward_command(_, message: Message):
    await _relative_seek_command(message, forward=True)


@bot.on_message(
    filters.command(
        ["backward", "bwd", "bw", "rew"], prefixes=["/", "!"], case_sensitive=False
    )
)
async def backward_command(_, message: Message):
    await _relative_seek_command(message, forward=False)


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


# ================= INTERACTIVE REPLIES (CUSTOM SEEK + RTMP SETUP) =================
@bot.on_message(filters.text)
async def text_reply_handler(_, message: Message):
    chat_id = message.chat.id

    rtmp_prompt_id = rtmp_setup_prompts.get(chat_id)
    if (
        rtmp_prompt_id
        and message.reply_to_message
        and message.reply_to_message.id == rtmp_prompt_id
    ):
        raw = (message.text or "").strip()
        parsed = parse_rtmp_input(raw, chat_id)
        if not parsed:
            return await message.reply(
                "<blockquote><code>Format samajh nahi aaya.\n"
                "Full URL: rtmps://dc5-1.rtmp.t.me/s/KEY\n"
                "ya Server + Key space se, ya sirf Key bhejo.</code></blockquote>"
            )
        server, key = parsed
        rtmp_config[chat_id] = (server, key)
        save_rtmp_config()
        rtmp_setup_prompts.pop(chat_id, None)
        return await message.reply(
            "<b>▸ ʀᴛᴍᴘ sᴀᴠᴇᴅ</b>\n"
            f"<blockquote><b>◈ Server :</b> <code>{html.escape(server)}</code>\n"
            f"<b>◈ Key :</b> <code>{html.escape(key[:12])}...</code>\n\n"
            "<i>Ab agla /play isi key par stream karega.</i></blockquote>"
        )

    prompt_id = custom_seek_prompts.get(chat_id)
    if prompt_id and message.reply_to_message and message.reply_to_message.id == prompt_id:
        info = active_streams.get(chat_id)
        if not info:
            return await message.reply(
                "<blockquote><code>Koi active stream nahi hai.</code></blockquote>"
            )

        raw = (message.text or "").strip()
        if not raw:
            return

        current_pos = get_current_position(info)
        target_sec = parse_time_input(raw, current_pos=current_pos, default_relative=False)
        if target_sec is None:
            return await message.reply(
                "<blockquote><code>Format galat hai. Example: +1:30 | -10m | +1:30:00 | 45:00 | 90m</code></blockquote>"
            )

        custom_seek_prompts.pop(chat_id, None)
        status_msg = await message.reply(
            f"<blockquote><code>Seeking to {format_duration(target_sec)}...</code></blockquote>"
        )
        try:
            await perform_seek(chat_id, target_sec, status_msg)
        except Exception as e:
            await status_msg.edit(
                f"<b>▸ sᴇᴇᴋ ᴇʀʀᴏʀ</b>\n<blockquote><code>{format_error(e)}</code></blockquote>"
            )


# ================= INLINE BUTTON CONTROLS =================
@bot.on_callback_query(
    filters.regex(
        "^vc_(pause|resume|stop|close|seek_back|seek_fwd|seek_m5|seek_p5|custom_seek|rtmp_setup|restart)$"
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

    if action == "restart":
        await query.answer("Restarting bot...")
        await restart_bot_flow(
            chat_id, reply_to=query.message, reason=f"button_by_{actor}"
        )
        return

    if action == "rtmp_setup":
        await query.answer("RTMP setup prompt bheja...")
        await send_rtmp_prompt(chat_id, reply_to=query.message)
        return

    if action == "custom_seek":
        info = active_streams.get(chat_id)
        if not info:
            return await query.answer("Koi active stream nahi hai.", show_alert=True)
        prompt = await query.message.reply_text(
            "<b>▸ ᴄᴜsᴛᴏᴍ sᴇᴇᴋ</b>\n"
            "<blockquote>Reply karke time bhejo:\n"
            "• <code>+1:30</code> = 1 min 30 sec aage\n"
            "• <code>-10m</code> = 10 min peeche\n"
            "• <code>+1:30:00</code> = 1 ghanta 30 min aage\n"
            "• <code>45:00</code> = seedha 45 min par jump\n"
            "• <code>90m</code> / <code>1h30m</code> = 90 min</blockquote>",
            reply_markup=ForceReply(
                selective=True, placeholder="+1:30 or -10m or 45:00"
            ),
        )
        custom_seek_prompts[chat_id] = prompt.id
        await query.answer("Time bhejo...")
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

            elif action in ("seek_back", "seek_fwd", "seek_m5", "seek_p5"):
                if not info:
                    return await query.answer("Koi active stream nahi hai.", show_alert=True)
                deltas = {
                    "seek_back": -30,
                    "seek_fwd": 30,
                    "seek_m5": -300,
                    "seek_p5": 300,
                }
                target_sec = max(0, get_current_position(info) + deltas[action])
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
    global http_runner
    await bot.start()
    me = await bot.get_me()
    print(f"Bot online: @{me.username} ({me.first_name})")

    http_runner = await start_http_server()
    print(f"RTMP Movie Bot + Chunk Streamer running on 127.0.0.1:{STREAM_PORT}")

    try:
        await idle()
    finally:
        for info in list(active_streams.values()):
            await stop_ffmpeg_process(info)
        if http_runner:
            await http_runner.cleanup()
        with suppress(Exception):
            await bot.stop()


if __name__ == "__main__":
    try:
        loop.run_until_complete(main())
    except KeyboardInterrupt:
        pass