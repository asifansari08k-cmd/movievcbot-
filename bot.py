import asyncio
import html
import re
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

from aiohttp import web
from pyrogram import Client, enums, filters, idle
from pyrogram.errors import MessageNotModified
from pyrogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from pytgcalls import PyTgCalls, filters as fl
from pytgcalls.types import AudioQuality, MediaStream, Update, VideoQuality

# ================= CONFIG =================
API_ID = 37314366
API_HASH = "bd4c934697e7e91942ac911a5a287b46"
BOT_TOKEN = "9217689066:AAFE4YGyro0KHjshgsv5kNtjuhibnvwbY_o"
STRING_SESSION = "BQG2RvEASOIy28i0yono4eN7mB4agk_bkVxV9MIxCKue2XJIF8JW1UlCUqE7PVktNCxVaMEpO6qPddGvCB13l-Zi1CjP_fago76vpKz1KHj5v9sRfzz6yofE0muFVmcvxRg_eOvewedpMjldz_3M84kekqpXI2SvtYFqCIQOXQjaC2oC0_xXerPusxnvIWvyXEak4ZFeLkK3V0EtxGrK75HhhvuVfdHRPeAufcGQAQ3ZybVCMLi7CcHGC4RE1O07WEKRkw4BLbiuR3R_jw8CvEWxfqXQyXd-91PiQZfKqDBAeqQ9gFrHENdwiFmkYhwrRVGXTfn4bJMSN3rcmjq65KW7uTnb8QAAAAH2H_9NAA"

STREAM_PORT = 8080
CHUNK_SIZE = 1024 * 1024  # 1 MiB Telegram chunk
MAX_CACHED_CHUNKS = 24    # ~24 MiB RAM LRU chunk cache
PREFETCH_AHEAD = 4        # 4 chunks parallel read-ahead
MAX_PARALLEL_FETCHES = 4  # FloodWait-safe parallel chunk limit
CACHE_TTL = 1800          # 30 min message cache
MAX_CACHE_ITEMS = 100

# Document MP4 (jisme resolution metadata missing ho) ke liye fallback max quality.
MAX_VIDEO_QUALITY = VideoQuality.UHD_4K
MAX_QUALITY_LABEL = "4K UHD"
AUDIO_QUALITY = AudioQuality.STUDIO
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

assistant = Client(
    "vc_movie_assistant",
    api_id=API_ID,
    api_hash=API_HASH,
    session_string=STRING_SESSION.strip(),
    in_memory=True,
)

call_py = PyTgCalls(assistant)

# Runtime state & caches
msg_cache: dict[str, tuple[Message, float]] = {}
active_streams: dict[int, dict] = {}
chat_locks: dict[int, asyncio.Lock] = defaultdict(asyncio.Lock)

chunk_cache: OrderedDict[tuple[str, int], bytes] = OrderedDict()
inflight_chunks: dict[tuple[str, int], asyncio.Task] = {}
fetch_semaphore = asyncio.Semaphore(MAX_PARALLEL_FETCHES)


# ================= HELPERS =================
def format_error(exc: Exception) -> str:
    """Empty exception message par class name return karta hai (ENTITY_BOUNDS_INVALID fix)."""
    text = str(exc).strip()
    return html.escape(text if text else exc.__class__.__name__)


def parse_tg_link(url: str):
    """Public aur private Telegram channel post links parse karta hai."""
    private = re.search(r"t\.me/c/(\d+)/(\d+)", url)
    if private:
        return int(f"-100{private.group(1)}"), int(private.group(2))

    public = re.search(r"t\.me/([a-zA-Z0-9_]+)/(\d+)", url)
    if public:
        return public.group(1), int(public.group(2))

    return None, None


def pick_video_quality(media):
    """Video ki original height ke hisaab se exact max preset pick karta hai."""
    height = getattr(media, "height", None) or 0
    if height >= 2160:
        return VideoQuality.UHD_4K, "4K UHD"
    if height >= 1440:
        return VideoQuality.QHD_2K, "2K QHD"
    if height >= 1080:
        return VideoQuality.FHD_1080p, "1080p FHD"
    if height >= 720:
        return VideoQuality.HD_720p, "720p HD"
    if height > 0:
        return VideoQuality.SD_480p, "480p SD"
    return MAX_VIDEO_QUALITY, MAX_QUALITY_LABEL


def format_size(num_bytes: int | None) -> str:
    if not num_bytes:
        return "Unknown"
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} TB"


def format_duration(seconds: int | None) -> str:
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
        return min(pos, dur)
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
                InlineKeyboardButton("▢ Stop", callback_data="vc_stop"),
                InlineKeyboardButton("✕ Close", callback_data="vc_close"),
            ],
        ]
    )


def render_now_playing(info: dict, status_text: str = "Streaming Live") -> str:
    pos_text = format_duration(get_current_position(info))
    dur_text = info["duration_str"]
    timeline = f"{pos_text} / {dur_text}" if dur_text != "Unknown" else pos_text

    return (
        f"<b>▸ ɴᴏᴡ ᴘʟᴀʏɪɴɢ ᴏɴ ᴠᴄ</b>\n"
        f"<blockquote>"
        f"<b>◈ Title :</b> <code>{info['title']}</code>\n"
        f"<b>◈ Time :</b> <code>{timeline}</code>\n"
        f"<b>◈ Size :</b> <code>{info['size']}</code>\n"
        f"<b>◈ Quality :</b> <code>{info['quality']}</code>\n"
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


# ================= PARALLEL CHUNK CACHE & WARMUP =================
async def _download_single_chunk(
    msg: Message, key: tuple[str, int], chunk_idx: int
) -> bytes:
    async with fetch_semaphore:
        async for data in bot.stream_media(msg, offset=chunk_idx, limit=1):
            chunk_cache[key] = data
            chunk_cache.move_to_end(key)
            while len(chunk_cache) > MAX_CACHED_CHUNKS:
                chunk_cache.popitem(last=False)
            return data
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
    """First + last chunks (MP4 moov atom) ko parallel RAM me preload karta hai."""
    file_size = media.file_size
    if not file_size:
        return

    file_uid = media.file_unique_id
    last_chunk = (file_size - 1) // CHUNK_SIZE
    t0 = time.monotonic()

    # Pehle chunk 0 fetch karo taaki Telegram MediaSession cleanly open ho jaye
    await get_chunk(msg, file_uid, 0)

    # Baaki header + EOF chunks parallel load karo
    extra = sorted({i for i in (1, last_chunk - 1, last_chunk) if 0 < i <= last_chunk})
    if extra:
        await asyncio.gather(*(get_chunk(msg, file_uid, i) for i in extra))

    print(
        f"[WARMUP] {file_uid}: preloaded {1 + len(extra)} chunks in {time.monotonic() - t0:.2f}s"
    )


async def seek_active_stream(chat_id: int, target_sec: int):
    info = active_streams.get(chat_id)
    if not info:
        raise ValueError("Abhi koi video play nahi ho raha.")

    dur = info.get("duration_sec")
    if dur and target_sec >= max(1, dur - 3):
        raise ValueError(f"Video sirf {info['duration_str']} lambi hai.")

    await call_py.play(
        chat_id,
        MediaStream(
            info["stream_url"],
            audio_parameters=AUDIO_QUALITY,
            video_parameters=info["video_preset"],
            ffmpeg_parameters=f"-ss {target_sec}",
        ),
    )

    info["base_offset"] = target_sec
    info["started_at"] = time.monotonic()
    info["paused"] = False
    info["paused_pos"] = target_sec
    return info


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

    print(
        f"[STREAM] {request.method} /{raw_chat}/{msg_id} Range={range_header or 'full'} -> {status}"
    )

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
    except (ConnectionResetError, BrokenPipeError, asyncio.CancelledError):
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
        "<b>▸ ᴠᴄ ᴍᴏᴠɪᴇ sᴛʀᴇᴀᴍᴇʀ</b>\n"
        "<blockquote>"
        "<b>◈ Play :</b> <code>/play &lt;channel_post_link&gt;</code>\n"
        "<b>◈ Seek :</b> <code>/seek 00:45:00</code> ya <code>/seek +30</code>\n"
        "<b>◈ Pause :</b> <code>/pause</code>\n"
        "<b>◈ Resume :</b> <code>/resume</code>\n"
        "<b>◈ Stop :</b> <code>/stop</code>"
        "</blockquote>\n"
        "<i>Channel me bot ko Admin banao aur group me Assistant join rakho.</i>"
    )


@bot.on_message(
    filters.command("play", prefixes=["/", "!"], case_sensitive=False) & filters.group
)
async def play_command(_, message: Message):
    print(f"[CMD] /play in chat {message.chat.id}: {message.text}")
    if len(message.command) < 2:
        return await message.reply(
            "<b>▸ ɪɴᴠᴀʟɪᴅ ᴜsᴀɢᴇ</b>\n"
            "<blockquote>Channel post ka link bhejo:\n"
            "<code>/play https://t.me/channel_name/297</code></blockquote>"
        )

    link = message.command[1]
    ch_id, msg_id = parse_tg_link(link)
    if not ch_id:
        return await message.reply(
            "<b>▸ ɪɴᴠᴀʟɪᴅ ʟɪɴᴋ</b>\n"
            "<blockquote>Sahi public ya private Telegram channel post link daalo.</blockquote>"
        )

    async with chat_locks[message.chat.id]:
        status_msg = await message.reply(
            "<b>▸ ᴄᴏɴɴᴇᴄᴛɪɴɢ...</b>\n"
            "<blockquote><code>Channel se video metadata fetch ho raha hai...</code></blockquote>"
        )

        try:
            target = await get_cached_message(ch_id, msg_id)
            if not target:
                return await status_msg.edit(
                    "<b>▸ ɴᴏᴛ ꜰᴏᴜɴᴅ</b>\n"
                    "<blockquote>Ye post delete ho chuki hai ya bot ko accessible nahi hai.</blockquote>"
                )

            media = target.video or target.document
            if not media:
                return await status_msg.edit(
                    "<b>▸ ɴᴏ ᴍᴇᴅɪᴀ</b>\n"
                    "<blockquote>Is link par koi playable MP4 / video file nahi mili.</blockquote>"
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
        clean_title = html.escape(raw_title[:55])
        duration_sec = getattr(media, "duration", None)
        duration_str = format_duration(duration_sec)
        size_str = format_size(media.file_size)

        selected_quality, quality_label = pick_video_quality(media)
        width = getattr(media, "width", None)
        height = getattr(media, "height", None)
        res_info = (
            f"{width}x{height} ({quality_label})"
            if width and height
            else quality_label
        )

        await status_msg.edit(
            "<b>▸ ʙᴜꜰꜰᴇʀɪɴɢ sᴛʀᴇᴀᴍ...</b>\n"
            f"<blockquote><code>{clean_title}</code>\n"
            f"<code>Header chunks preload karke VC join kar raha hoon...</code></blockquote>"
        )

        stream_url = f"http://127.0.0.1:{STREAM_PORT}/stream/{ch_id}/{msg_id}"

        try:
            await warmup_media(target, media)
            await call_py.play(
                message.chat.id,
                MediaStream(
                    stream_url,
                    audio_parameters=AUDIO_QUALITY,
                    video_parameters=selected_quality,
                ),
            )
        except Exception as e:
            traceback.print_exc()
            return await status_msg.edit(
                "<b>▸ ᴠᴄ ᴘʟᴀʏʙᴀᴄᴋ ᴇʀʀᴏʀ</b>\n"
                f"<blockquote>Check karo ki Group me VC on hai aur Assistant joined hai.\n"
                f"<code>{format_error(e)}</code></blockquote>"
            )

        requester = message.from_user.mention if message.from_user else "Admin"
        stream_info = {
            "title": clean_title,
            "duration_sec": duration_sec,
            "duration_str": duration_str,
            "size": size_str,
            "quality": res_info,
            "requester": requester,
            "stream_url": stream_url,
            "video_preset": selected_quality,
            "base_offset": 0,
            "started_at": time.monotonic(),
            "paused": False,
            "paused_pos": 0,
        }
        active_streams[message.chat.id] = stream_info

        await status_msg.edit(
            render_now_playing(stream_info, "Streaming Live"),
            reply_markup=build_controls(paused=False),
        )


@bot.on_message(
    filters.command("seek", prefixes=["/", "!"], case_sensitive=False) & filters.group
)
async def seek_command(_, message: Message):
    chat_id = message.chat.id
    info = active_streams.get(chat_id)
    if not info:
        return await message.reply(
            "<blockquote><code>Abhi VC par koi movie play nahi ho rahi.</code></blockquote>"
        )

    if len(message.command) < 2:
        return await message.reply(
            "<b>▸ sᴇᴇᴋ ᴜsᴀɢᴇ</b>\n"
            "<blockquote>"
            "<code>/seek 00:45:00</code> — exact time par jao\n"
            "<code>/seek +30</code> ya <code>/seek -30</code> — 30s aage/peeche"
            "</blockquote>"
        )

    current_pos = get_current_position(info)
    target_sec = parse_timestamp(message.command[1], current_pos=current_pos)
    if target_sec is None:
        return await message.reply(
            "<blockquote><code>Format galat hai. Example: /seek 15:30 ya /seek +60</code></blockquote>"
        )

    async with chat_locks[chat_id]:
        status_msg = await message.reply(
            f"<blockquote><code>Seeking to {format_duration(target_sec)}...</code></blockquote>"
        )
        try:
            updated = await seek_active_stream(chat_id, target_sec)
            await status_msg.edit(
                render_now_playing(updated, f"Seeked to {format_duration(target_sec)}"),
                reply_markup=build_controls(paused=False),
            )
        except Exception as e:
            traceback.print_exc()
            await status_msg.edit(
                f"<b>▸ sᴇᴇᴋ ᴇʀʀᴏʀ</b>\n<blockquote><code>{format_error(e)}</code></blockquote>"
            )


@bot.on_message(
    filters.command("pause", prefixes=["/", "!"], case_sensitive=False) & filters.group
)
async def pause_command(_, message: Message):
    chat_id = message.chat.id
    try:
        await call_py.pause(chat_id)
        if info := active_streams.get(chat_id):
            info["paused_pos"] = get_current_position(info)
            info["paused"] = True
        await message.reply("<blockquote><b>❚❚ Stream paused.</b></blockquote>")
    except Exception as e:
        await message.reply(f"<blockquote><code>{format_error(e)}</code></blockquote>")


@bot.on_message(
    filters.command("resume", prefixes=["/", "!"], case_sensitive=False) & filters.group
)
async def resume_command(_, message: Message):
    chat_id = message.chat.id
    try:
        await call_py.resume(chat_id)
        if info := active_streams.get(chat_id):
            info["base_offset"] = info["paused_pos"]
            info["started_at"] = time.monotonic()
            info["paused"] = False
        await message.reply("<blockquote><b>▷ Stream resumed.</b></blockquote>")
    except Exception as e:
        await message.reply(f"<blockquote><code>{format_error(e)}</code></blockquote>")


@bot.on_message(
    filters.command(["stop", "end"], prefixes=["/", "!"], case_sensitive=False)
    & filters.group
)
async def stop_command(_, message: Message):
    chat_id = message.chat.id
    async with chat_locks[chat_id]:
        try:
            await call_py.leave_call(chat_id)
            active_streams.pop(chat_id, None)
            await message.reply(
                "<b>▸ sᴛʀᴇᴀᴍ ᴇɴᴅᴇᴅ</b>\n"
                "<blockquote><code>Playback band kar diya aur VC se leave ho gaya.</code></blockquote>"
            )
        except Exception as e:
            await message.reply(f"<blockquote><code>{format_error(e)}</code></blockquote>")


# ================= INLINE BUTTON CONTROLS =================
@bot.on_callback_query(
    filters.regex("^vc_(pause|resume|stop|close|seek_back|seek_fwd)$")
)
async def vc_controls_handler(_, query: CallbackQuery):
    chat_id = query.message.chat.id
    action = query.data[3:]
    actor = html.escape(query.from_user.first_name if query.from_user else "User")

    if action == "close":
        with suppress(Exception):
            await query.message.delete()
        return

    async with chat_locks[chat_id]:
        info = active_streams.get(chat_id)
        try:
            if action == "pause":
                await call_py.pause(chat_id)
                if info:
                    info["paused_pos"] = get_current_position(info)
                    info["paused"] = True
                    with suppress(MessageNotModified):
                        await query.message.edit_text(
                            render_now_playing(info, f"Paused by {actor}"),
                            reply_markup=build_controls(paused=True),
                        )
                await query.answer("Stream paused")

            elif action == "resume":
                await call_py.resume(chat_id)
                if info:
                    info["base_offset"] = info["paused_pos"]
                    info["started_at"] = time.monotonic()
                    info["paused"] = False
                    with suppress(MessageNotModified):
                        await query.message.edit_text(
                            render_now_playing(info, "Streaming Live"),
                            reply_markup=build_controls(paused=False),
                        )
                await query.answer("Stream resumed")

            elif action in ("seek_back", "seek_fwd"):
                if not info:
                    return await query.answer(
                        "Koi active stream nahi hai.", show_alert=True
                    )

                delta = -30 if action == "seek_back" else 30
                target_sec = max(0, get_current_position(info) + delta)
                await query.answer(f"Jumping to {format_duration(target_sec)}...")

                updated = await seek_active_stream(chat_id, target_sec)
                with suppress(MessageNotModified):
                    await query.message.edit_text(
                        render_now_playing(updated, f"Seeked by {actor}"),
                        reply_markup=build_controls(paused=False),
                    )

            elif action == "stop":
                await call_py.leave_call(chat_id)
                active_streams.pop(chat_id, None)
                with suppress(MessageNotModified):
                    await query.message.edit_text(
                        "<b>▸ sᴛʀᴇᴀᴍ sᴛᴏᴘᴘᴇᴅ</b>\n"
                        f"<blockquote><code>Stopped by {actor} • VC disconnected.</code></blockquote>"
                    )
                await query.answer("Stream stopped")

        except Exception as e:
            err = str(e).strip() or e.__class__.__name__
            await query.answer(f"Error: {err[:120]}", show_alert=True)


# ================= AUTO LEAVE ON STREAM END =================
@call_py.on_update(fl.stream_end)
async def on_stream_end(_, update: Update):
    chat_id = update.chat_id
    active_streams.pop(chat_id, None)
    with suppress(Exception):
        await call_py.leave_call(chat_id)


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
    await bot.start()
    await call_py.start()

    me = await bot.get_me()
    ass_me = await assistant.get_me()
    print(f"Bot online: @{me.username} ({me.first_name})")
    print(f"Assistant online: @{ass_me.username or ass_me.first_name}")

    runner = await start_http_server()
    print(f"VC Movie Bot + Chunk Streamer running on 127.0.0.1:{STREAM_PORT}")

    try:
        await idle()
    finally:
        await runner.cleanup()
        with suppress(Exception):
            await bot.stop()


if __name__ == "__main__":
    try:
        loop.run_until_complete(main())
    except KeyboardInterrupt:
        pass