import asyncio
import html
import json
import os
import re
import secrets
import shutil
import signal
import threading
import time
from collections import OrderedDict, defaultdict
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

from aiohttp import web
from pyrogram import Client, enums, filters
from pyrogram.errors import FloodWait
from pyrogram.types import (
    BotCommand,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

# ================= CONFIG =================
API_ID = 37314366
API_HASH = "bd4c934697e7e91942ac911a5a287b46"
BOT_TOKEN = "9217689066:AAFE4YGyro0KHjshgsv5kNtjuhibnvwbY_o"

# Bot Owner ID (/restart & /clearrooms sirf is ID par chalega)
OWNER_ID = 9199947957

# Optional custom domain (VPS/Render par deploy karo toh env me daal sakte ho; GitHub Actions par cloudflared auto link banayega)
STATIC_PUBLIC_URL = os.environ.get("PUBLIC_URL", "").strip().rstrip("/")
GH_RUN_ID = os.environ.get("GITHUB_RUN_ID", "").strip()

SERVER_PORT = int(os.environ.get("PORT", "8080"))
CHUNK_SIZE = 1024 * 1024        # 1 MiB Telegram chunk
MAX_RAM_CHUNKS = 64             # 64 MiB shared RAM LRU (dono dosto ko instant serve)
MAX_PINNED_CHUNKS = 12          # Header + EOF pinned for fast browser seek
DISK_CACHE_DIR = Path("/tmp/wp_cache")
MAX_ROOMS = 8
MAX_PARALLEL_FETCHES = 4
CHUNK_RETRIES = 4
CHUNK_TIMEOUT = 15.0
CACHE_TTL = 1500                # 25 min message cache (file_ref expiry se pehle)
# ==========================================

bot = Client(
    "watch_party_bot",
    api_id=API_ID,
    api_hash=API_HASH.strip(),
    bot_token=BOT_TOKEN.strip(),
    parse_mode=enums.ParseMode.HTML,
    max_concurrent_transmissions=MAX_PARALLEL_FETCHES,
    in_memory=True,
)

BOOT_TIME = time.monotonic()
stop_event = asyncio.Event()
public_url: str = STATIC_PUBLIC_URL
tunnel_proc: asyncio.subprocess.Process | None = None
tunnel_task: asyncio.Task | None = None


# ================= ROOM DATA MODEL =================
@dataclass
class WatchRoom:
    room_id: str
    title: str
    size_str: str
    source_type: str                 # "tg" | "http"
    video_src: str                   # "/video/<room_id>" ya direct URL
    file_uid: str | None = None
    file_size: int = 0
    mime_type: str = "video/mp4"
    source_ref: tuple[int | str, int] | None = None
    created_at: float = field(default_factory=time.monotonic)
    # Shared Sync State
    playing: bool = False
    position: float = 0.0
    updated_at: float = field(default_factory=time.monotonic)
    rate: float = 1.0
    seq: int = 0
    clients: dict[web.WebSocketResponse, dict] = field(default_factory=dict)

    def live_position(self) -> float:
        if self.playing:
            return max(0.0, self.position + (time.monotonic() - self.updated_at) * self.rate)
        return max(0.0, self.position)

    def viewer_names(self) -> list[str]:
        return [info["name"] for info in self.clients.values()]


rooms: OrderedDict[str, WatchRoom] = OrderedDict()
msg_cache: dict[str, tuple[Message, float]] = {}


# ================= MESSAGE CACHE + AUTO FILE_REF REFRESH =================
def put_cached_message(chat_id: int | str, msg_id: int, msg: Message):
    key = f"{chat_id}:{msg_id}"
    msg_cache[key] = (msg, time.monotonic())
    if len(msg_cache) > 100:
        oldest = min(msg_cache, key=lambda k: msg_cache[k][1])
        msg_cache.pop(oldest, None)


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


# ================= SHARED CHUNK CACHE (EK BAAR FETCH -> DONO KO INSTANT) =================
class SharedChunkCache:
    def __init__(self, cache_dir: Path):
        self.cache_dir = cache_dir
        self.pinned: OrderedDict[tuple[str, int], bytes] = OrderedDict()
        self.ram: OrderedDict[tuple[str, int], bytes] = OrderedDict()
        self.disk_indices: dict[str, set[int]] = defaultdict(set)
        self.inflight: dict[tuple[str, int], asyncio.Task] = {}
        self.semaphore = asyncio.Semaphore(MAX_PARALLEL_FETCHES)

    def reset_dir(self):
        shutil.rmtree(self.cache_dir, ignore_errors=True)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _uid_dir(self, file_uid: str) -> Path:
        return self.cache_dir / re.sub(r"[^a-zA-Z0-9_-]", "_", file_uid)

    def _write_disk_sync(self, file_uid: str, idx: int, data: bytes) -> bool:
        try:
            if shutil.disk_usage(self.cache_dir).free < 400 * 1024 * 1024:
                return False
            folder = self._uid_dir(file_uid)
            folder.mkdir(parents=True, exist_ok=True)
            tmp = folder / f"{idx}.tmp"
            final = folder / f"{idx}.chk"
            tmp.write_bytes(data)
            os.replace(tmp, final)
            return True
        except OSError:
            return False

    def _read_disk_sync(self, file_uid: str, idx: int) -> bytes | None:
        try:
            return (self._uid_dir(file_uid) / f"{idx}.chk").read_bytes()
        except OSError:
            return None

    def clear_file(self, file_uid: str | None):
        if not file_uid:
            return
        self.disk_indices.pop(file_uid, None)
        shutil.rmtree(self._uid_dir(file_uid), ignore_errors=True)
        for store in (self.ram, self.pinned):
            for k in [k for k in list(store.keys()) if k[0] == file_uid]:
                store.pop(k, None)

    def _store_ram(self, key: tuple[str, int], data: bytes, pin: bool = False):
        target = self.pinned if pin else self.ram
        limit = MAX_PINNED_CHUNKS if pin else MAX_RAM_CHUNKS
        target[key] = data
        target.move_to_end(key)
        while len(target) > limit:
            target.popitem(last=False)

    async def _fetch_one(
        self,
        msg: Message,
        key: tuple[str, int],
        idx: int,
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
                    gen = bot.stream_media(active_msg, offset=idx, limit=1)
                    ait = gen.__aiter__()
                    try:
                        data = await asyncio.wait_for(ait.__anext__(), timeout=CHUNK_TIMEOUT)
                    except StopAsyncIteration:
                        return b""
                    if data:
                        self._store_ram(key, data, pin=pin)
                        wrote = await asyncio.to_thread(
                            self._write_disk_sync, file_uid, idx, data
                        )
                        if wrote:
                            self.disk_indices[file_uid].add(idx)
                    return data
            except FloodWait as fw:
                await asyncio.sleep(min(int(fw.value) + 1, 15))
                last_exc = fw
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                last_exc = exc
                if is_file_ref_error(exc) and source_ref:
                    fresh = await get_cached_message(
                        source_ref[0], source_ref[1], force_refresh=True
                    )
                    if fresh:
                        active_msg = fresh
                        continue
                await asyncio.sleep(min(0.4 * attempt, 2.0))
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
        idx: int,
        *,
        pin: bool = False,
        source_ref: tuple[int | str, int] | None = None,
    ) -> bytes:
        key = (file_uid, idx)
        if key in self.pinned:
            self.pinned.move_to_end(key)
            return self.pinned[key]
        if key in self.ram:
            self.ram.move_to_end(key)
            data = self.ram[key]
            if pin:
                self._store_ram(key, data, pin=True)
            return data
        if idx in self.disk_indices.get(file_uid, set()):
            disk_data = await asyncio.to_thread(self._read_disk_sync, file_uid, idx)
            if disk_data is not None:
                self._store_ram(key, disk_data, pin=pin)
                return disk_data
            self.disk_indices[file_uid].discard(idx)

        task = self.inflight.get(key)
        if task is None:
            task = asyncio.create_task(
                self._fetch_one(msg, key, idx, pin=pin, source_ref=source_ref)
            )
            self.inflight[key] = task

            def _done(t: asyncio.Task, k=key):
                if self.inflight.get(k) is t:
                    self.inflight.pop(k, None)
                if not t.cancelled():
                    with suppress(Exception):
                        t.exception()

            task.add_done_callback(_done)
        return await asyncio.shield(task)

    def prefetch_ahead(
        self,
        msg: Message,
        file_uid: str,
        idx: int,
        max_chunk: int,
        source_ref: tuple[int | str, int] | None = None,
    ):
        for step in (1, 2, 3):
            nxt = idx + step
            if nxt > max_chunk:
                break
            key = (file_uid, nxt)
            if (
                key not in self.pinned
                and key not in self.ram
                and nxt not in self.disk_indices.get(file_uid, set())
                and key not in self.inflight
            ):
                task = asyncio.create_task(
                    self._fetch_one(msg, key, nxt, pin=False, source_ref=source_ref)
                )
                self.inflight[key] = task

                def _done(t: asyncio.Task, k=key):
                    if self.inflight.get(k) is t:
                        self.inflight.pop(k, None)
                    if not t.cancelled():
                        with suppress(Exception):
                            t.exception()

                task.add_done_callback(_done)

    async def warmup(
        self, msg: Message, media, source_ref: tuple[int | str, int] | None = None
    ):
        """Start + End chunks pin karta hai taaki browser me video 1 sec me open & seek ho."""
        file_size = media.file_size
        if not file_size:
            return
        uid = media.file_unique_id
        last = (file_size - 1) // CHUNK_SIZE
        indices = sorted({i for i in (0, 1, last - 1, last) if 0 <= i <= last})
        await asyncio.wait_for(
            asyncio.gather(
                *(self.get_chunk(msg, uid, i, pin=True, source_ref=source_ref) for i in indices)
            ),
            timeout=25.0,
        )


cache = SharedChunkCache(DISK_CACHE_DIR)


# ================= HELPERS =================
def is_owner(user_id: int | None) -> bool:
    return OWNER_ID is None or user_id == OWNER_ID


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
        return "Stream"
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} TB"


def format_uptime(seconds: int) -> str:
    hrs, rem = divmod(seconds, 3600)
    mins, secs = divmod(rem, 60)
    return f"{hrs:02d}:{mins:02d}:{secs:02d}"


def browser_friendly_mime(filename: str | None, raw_mime: str | None) -> str:
    # Chrome/Android MKV ko video/mp4 MIME par smooth play karta hai
    low_name = (filename or "").lower()
    low_mime = (raw_mime or "").lower()
    if low_name.endswith(".webm") or "webm" in low_mime:
        return "video/webm"
    return "video/mp4"


def register_room(room: WatchRoom):
    rooms[room.room_id] = room
    while len(rooms) > MAX_ROOMS:
        old_id, old_room = rooms.popitem(last=False)
        if old_room.file_uid and not any(
            r.file_uid == old_room.file_uid for r in rooms.values()
        ):
            cache.clear_file(old_room.file_uid)


async def trigger_action_stop(delay: float = 1.2):
    await asyncio.sleep(delay)
    guard = threading.Timer(10.0, os._exit, args=(0,))
    guard.daemon = True
    guard.start()
    stop_event.set()


# ================= CLOUDFLARE QUICK TUNNEL (AUTO PUBLIC HTTPS) =================
async def start_tunnel_manager():
    global public_url, tunnel_proc
    if STATIC_PUBLIC_URL:
        public_url = STATIC_PUBLIC_URL
        print(f"[TUNNEL] Using static PUBLIC_URL: {public_url}")
        return

    if not shutil.which("cloudflared"):
        print("[TUNNEL] cloudflared not found! Local URL only.")
        return

    ready_event = asyncio.Event()

    async def _run_tunnel():
        global public_url, tunnel_proc
        while not stop_event.is_set():
            proc = await asyncio.create_subprocess_exec(
                "cloudflared",
                "tunnel",
                "--no-autoupdate",
                "--url",
                f"http://127.0.0.1:{SERVER_PORT}",
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.PIPE,
            )
            tunnel_proc = proc
            assert proc.stderr is not None
            try:
                while True:
                    line = await proc.stderr.readline()
                    if not line:
                        break
                    text = line.decode("utf-8", errors="ignore").strip()
                    m = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", text)
                    if m:
                        public_url = m.group(0)
                        print(f"[TUNNEL] Live HTTPS URL: {public_url}")
                        ready_event.set()
            except asyncio.CancelledError:
                with suppress(ProcessLookupError):
                    proc.terminate()
                raise
            finally:
                with suppress(Exception):
                    await proc.wait()

            if not stop_event.is_set():
                print("[TUNNEL] Reconnecting cloudflared in 3s...")
                await asyncio.sleep(3)

    global tunnel_task
    tunnel_task = asyncio.create_task(_run_tunnel())
    with suppress(asyncio.TimeoutError):
        await asyncio.wait_for(ready_event.wait(), timeout=20.0)


# ================= WATCH PARTY HTML PLAYER (2-WAY SYNC) =================
PLAYER_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
<title>__TITLE__ • Watch Party</title>
<style>
  :root {
    --bg: #050505;
    --card: rgba(20, 20, 26, 0.85);
    --border: rgba(255, 255, 255, 0.1);
    --accent: #7c5cff;
    --accent2: #2dd4ff;
    --text: #f4f4f8;
    --muted: #9a9ab0;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; }
  body { background: var(--bg); color: var(--text); min-height: 100dvh; display: flex; flex-direction: column; }
  header {
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    padding: 12px 16px; border-bottom: 1px solid var(--border);
    background: rgba(10, 10, 14, 0.9); backdrop-filter: blur(12px);
    position: sticky; top: 0; z-index: 20;
  }
  .title-wrap { min-width: 0; }
  .title { font-size: 15px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .sub { font-size: 12px; color: var(--muted); display: flex; align-items: center; gap: 8px; margin-top: 2px; }
  .dot { width: 8px; height: 8px; border-radius: 50%; background: #ff5555; display: inline-block; }
  .dot.on { background: #22c55e; box-shadow: 0 0 8px #22c55e; }
  .top-btns { display: flex; gap: 8px; flex-shrink: 0; }
  button {
    background: rgba(255,255,255,0.08); color: var(--text); border: 1px solid var(--border);
    padding: 8px 12px; border-radius: 10px; font-size: 13px; font-weight: 500; cursor: pointer;
    transition: transform .1s, background .15s;
  }
  button:hover { background: rgba(255,255,255,0.14); }
  button:active { transform: scale(0.96); }
  button.primary { background: linear-gradient(135deg, var(--accent), #4f46e5); border-color: transparent; }

  main { flex: 1; display: grid; grid-template-columns: 1fr 320px; gap: 14px; padding: 14px; max-width: 1500px; width: 100%; margin: 0 auto; }
  @media (max-width: 920px) { main { grid-template-columns: 1fr; padding: 10px; gap: 10px; } }

  .stage { display: flex; flex-direction: column; gap: 10px; }
  .video-box {
    position: relative; width: 100%; background: #000; border-radius: 14px; overflow: hidden;
    border: 1px solid var(--border); box-shadow: 0 12px 40px rgba(0,0,0,0.6);
  }
  video { width: 100%; max-height: 74dvh; display: block; background: #000; outline: none; }
  .toast {
    position: absolute; top: 14px; left: 50%; transform: translateX(-50%) translateY(-12px);
    background: rgba(12, 12, 18, 0.88); border: 1px solid rgba(124,92,255,0.5);
    padding: 7px 14px; border-radius: 999px; font-size: 13px; pointer-events: none;
    opacity: 0; transition: all .22s ease; backdrop-filter: blur(8px); white-space: nowrap;
  }
  .toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }

  .controls {
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px;
    padding: 10px 12px; background: var(--card); border: 1px solid var(--border); border-radius: 14px;
  }
  .ctrl-group { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
  .badge {
    font-size: 12px; color: var(--accent2); background: rgba(45,212,255,0.1);
    border: 1px solid rgba(45,212,255,0.25); padding: 4px 10px; border-radius: 999px;
  }

  .panel {
    background: var(--card); border: 1px solid var(--border); border-radius: 14px;
    display: flex; flex-direction: column; max-height: 78dvh; overflow: hidden;
  }
  .panel-head { padding: 12px 14px; border-bottom: 1px solid var(--border); font-size: 13px; font-weight: 600; display: flex; justify-content: space-between; align-items: center; }
  .viewers { padding: 8px 14px; border-bottom: 1px solid var(--border); display: flex; flex-wrap: wrap; gap: 6px; }
  .viewer-chip { font-size: 12px; padding: 3px 9px; border-radius: 999px; background: rgba(124,92,255,0.18); border: 1px solid rgba(124,92,255,0.35); }
  .chat-log { flex: 1; overflow-y: auto; padding: 12px; display: flex; flex-direction: column; gap: 8px; min-height: 180px; }
  .msg { font-size: 13px; line-height: 1.4; padding: 7px 10px; border-radius: 10px; background: rgba(255,255,255,0.05); word-break: break-word; }
  .msg b { color: var(--accent2); margin-right: 6px; }
  .msg.sys { background: transparent; color: var(--muted); font-size: 12px; text-align: center; padding: 2px; }
  .chat-form { display: flex; gap: 6px; padding: 10px; border-top: 1px solid var(--border); }
  input {
    flex: 1; background: rgba(255,255,255,0.06); border: 1px solid var(--border);
    color: var(--text); padding: 9px 12px; border-radius: 10px; font-size: 13px; outline: none;
  }
  input:focus { border-color: var(--accent); }

  .overlay {
    position: fixed; inset: 0; background: rgba(5,5,8,0.92); backdrop-filter: blur(14px);
    display: flex; align-items: center; justify-content: center; z-index: 50; padding: 16px;
  }
  .join-card {
    width: 100%; max-width: 380px; background: #111118; border: 1px solid var(--border);
    border-radius: 18px; padding: 24px; display: flex; flex-direction: column; gap: 14px; text-align: center;
  }
  .join-card h2 { font-size: 19px; }
  .join-card p { font-size: 13px; color: var(--muted); }
  .hidden { display: none !important; }
</style>
</head>
<body>
  <div id="joinOverlay" class="overlay">
    <div class="join-card">
      <h2>Watch Party Ready</h2>
      <p><b>__TITLE__</b><br/>Apna naam daalo aur Join dabao — dono ka video auto-sync ho jayega.</p>
      <input id="nameInput" type="text" maxlength="20" placeholder="Apna naam (e.g. Asif / Dost)" />
      <button id="joinBtn" class="primary">Join &amp; Sync Movie</button>
    </div>
  </div>

  <header>
    <div class="title-wrap">
      <div class="title">__TITLE__</div>
      <div class="sub">
        <span id="connDot" class="dot"></span>
        <span id="connText">Connecting...</span>
        <span>• __SIZE__</span>
      </div>
    </div>
    <div class="top-btns">
      <button id="copyBtn">Copy Link</button>
      <button id="resyncBtn" class="primary">Sync Now</button>
    </div>
  </header>

  <main>
    <section class="stage">
      <div class="video-box">
        <video id="player" controls playsinline preload="metadata" src="__VIDEO_SRC__"></video>
        <div id="toast" class="toast">Synced</div>
      </div>

      <div class="controls">
        <div class="ctrl-group">
          <button data-jump="-30">« 30s</button>
          <button data-jump="-10">« 10s</button>
          <button id="togglePlayBtn" class="primary">Play / Pause</button>
          <button data-jump="10">10s »</button>
          <button data-jump="30">30s »</button>
        </div>
        <div class="ctrl-group">
          <span id="timeBadge" class="badge">00:00 / 00:00</span>
        </div>
      </div>
    </section>

    <aside class="panel">
      <div class="panel-head">
        <span>Room Chat</span>
        <span id="viewerCount" class="badge">0 online</span>
      </div>
      <div id="viewersBox" class="viewers"></div>
      <div id="chatLog" class="chat-log"></div>
      <form id="chatForm" class="chat-form">
        <input id="chatInput" type="text" maxlength="250" placeholder="Message likho..." autocomplete="off" />
        <button type="submit" class="primary">Send</button>
      </form>
    </aside>
  </main>

<script>
(() => {
  const ROOM_ID = "__ROOM_ID__";
  const video = document.getElementById("player");
  const toastEl = document.getElementById("toast");
  const connDot = document.getElementById("connDot");
  const connText = document.getElementById("connText");
  const viewerCount = document.getElementById("viewerCount");
  const viewersBox = document.getElementById("viewersBox");
  const chatLog = document.getElementById("chatLog");
  const chatForm = document.getElementById("chatForm");
  const chatInput = document.getElementById("chatInput");
  const timeBadge = document.getElementById("timeBadge");
  const joinOverlay = document.getElementById("joinOverlay");
  const nameInput = document.getElementById("nameInput");
  const joinBtn = document.getElementById("joinBtn");
  const togglePlayBtn = document.getElementById("togglePlayBtn");

  let ws = null;
  let myId = null;
  let myName = localStorage.getItem("wp_name") || "";
  let joined = false;
  let suppressUntil = 0;
  let seekDebounce = null;
  let latestRoomState = null;
  let toastTimer = null;

  nameInput.value = myName;

  function fmtTime(sec) {
    if (!isFinite(sec) || sec < 0) return "00:00";
    sec = Math.floor(sec);
    const h = Math.floor(sec / 3600);
    const m = Math.floor((sec % 3600) / 60);
    const s = sec % 60;
    const pad = (n) => String(n).padStart(2, "0");
    return h > 0 ? `${pad(h)}:${pad(m)}:${pad(s)}` : `${pad(m)}:${pad(s)}`;
  }

  function showToast(text) {
    toastEl.textContent = text;
    toastEl.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove("show"), 2600);
  }

  function addChat(name, text, isSys = false) {
    const div = document.createElement("div");
    div.className = isSys ? "msg sys" : "msg";
    if (isSys) {
      div.textContent = text;
    } else {
      const b = document.createElement("b");
      b.textContent = name + ":";
      div.appendChild(b);
      div.appendChild(document.createTextNode(text));
    }
    chatLog.appendChild(div);
    chatLog.scrollTop = chatLog.scrollHeight;
  }

  function renderViewers(list) {
    viewerCount.textContent = `${list.length} online`;
    viewersBox.innerHTML = "";
    list.forEach((n) => {
      const span = document.createElement("span");
      span.className = "viewer-chip";
      span.textContent = n;
      viewersBox.appendChild(span);
    });
  }

  function suppress(ms = 900) {
    suppressUntil = Math.max(suppressUntil, Date.now() + ms);
  }

  function isSuppressed() {
    return Date.now() < suppressUntil;
  }

  function applyRoomState(state, reasonText = "") {
    latestRoomState = state;
    if (!joined) return;
    suppress(1100);

    const targetPos = Math.max(0, Number(state.position) || 0);
    if (Math.abs((video.currentTime || 0) - targetPos) > 0.7) {
      try { video.currentTime = targetPos; } catch (_) {}
    }

    if (state.playing) {
      if (video.paused) {
        video.play().catch(() => showToast("Screen par tap karke Play allow karo"));
      }
    } else {
      if (!video.paused) video.pause();
    }

    if (reasonText) showToast(reasonText);
  }

  function sendMsg(obj) {
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify(obj));
    }
  }

  function connectWS() {
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    const nameParam = encodeURIComponent(myName || "Guest");
    ws = new WebSocket(`${proto}//${location.host}/ws/${ROOM_ID}?name=${nameParam}`);

    ws.onopen = () => {
      connDot.classList.add("on");
      connText.textContent = "Synced Live";
    };

    ws.onclose = () => {
      connDot.classList.remove("on");
      connText.textContent = "Reconnecting...";
      setTimeout(connectWS, 2000);
    };

    ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.type === "init") {
        myId = msg.client_id;
        renderViewers(msg.viewers || []);
        applyRoomState(msg, `Synced at ${fmtTime(msg.position)}`);
      } else if (msg.type === "viewers") {
        renderViewers(msg.viewers || []);
        if (msg.note) addChat("", msg.note, true);
      } else if (msg.type === "sync") {
        if (msg.sender_id === myId) return;
        let label = "";
        if (msg.action === "play") label = `${msg.actor} ne Play kiya (${fmtTime(msg.position)})`;
        else if (msg.action === "pause") label = `${msg.actor} ne Pause kiya (${fmtTime(msg.position)})`;
        else if (msg.action === "seek") label = `${msg.actor} ne ${fmtTime(msg.position)} par seek kiya`;
        applyRoomState(msg, label);
      } else if (msg.type === "pong") {
        if (!joined || isSuppressed() || video.seeking) return;
        const drift = Math.abs((video.currentTime || 0) - msg.position);
        const stateMismatch = msg.playing ? video.paused : !video.paused;
        if (drift > 1.8 || stateMismatch) {
          applyRoomState(msg);
        }
      } else if (msg.type === "chat") {
        addChat(msg.name, msg.text, false);
      }
    };
  }

  // Native & custom player events -> broadcast to friend
  video.addEventListener("play", () => {
    togglePlayBtn.textContent = "Pause";
    if (!joined || isSuppressed()) return;
    sendMsg({ type: "play", position: video.currentTime });
  });

  video.addEventListener("pause", () => {
    togglePlayBtn.textContent = "Play";
    if (!joined || isSuppressed() || video.seeking) return;
    sendMsg({ type: "pause", position: video.currentTime });
  });

  video.addEventListener("seeked", () => {
    if (!joined || isSuppressed()) return;
    clearTimeout(seekDebounce);
    seekDebounce = setTimeout(() => {
      sendMsg({ type: "seek", position: video.currentTime, playing: !video.paused });
    }, 120);
  });

  video.addEventListener("timeupdate", () => {
    timeBadge.textContent = `${fmtTime(video.currentTime)} / ${fmtTime(video.duration)}`;
  });

  // Quick jump buttons (-30, -10, +10, +30)
  document.querySelectorAll("[data-jump]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const delta = Number(btn.dataset.jump);
      const next = Math.max(0, Math.min(video.duration || 1e9, (video.currentTime || 0) + delta));
      suppress(400);
      video.currentTime = next;
      sendMsg({ type: "seek", position: next, playing: !video.paused });
      showToast(`Jumped to ${fmtTime(next)}`);
    });
  });

  togglePlayBtn.addEventListener("click", () => {
    if (video.paused) video.play().catch(() => {});
    else video.pause();
  });

  document.getElementById("resyncBtn").addEventListener("click", () => {
    sendMsg({ type: "resync" });
    showToast("Syncing with room...");
  });

  document.getElementById("copyBtn").addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(location.href);
      showToast("Room link copy ho gaya!");
    } catch (_) {
      showToast("URL bar se link copy kar lo");
    }
  });

  chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const txt = chatInput.value.trim();
    if (!txt) return;
    sendMsg({ type: "chat", text: txt });
    chatInput.value = "";
  });

  joinBtn.addEventListener("click", () => {
    myName = (nameInput.value.trim() || "Dost").slice(0, 20);
    localStorage.setItem("wp_name", myName);
    joined = true;
    joinOverlay.classList.add("hidden");
    connectWS();
    // Unlock mobile playback gesture
    video.play().then(() => {
      if (latestRoomState && !latestRoomState.playing) video.pause();
    }).catch(() => {});
  });

  nameInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") joinBtn.click();
  });

  // Drift check heartbeat every 4s
  setInterval(() => {
    if (joined) sendMsg({ type: "ping" });
  }, 4000);
})();
</script>
</body>
</html>
"""


# ================= HTTP & WEBSOCKET HANDLERS =================
async def health_handler(_request: web.Request):
    return web.Response(text="Watch Party Bot Online")


async def room_page_handler(request: web.Request):
    room_id = request.match_info["room_id"]
    room = rooms.get(room_id)
    if not room:
        return web.Response(
            status=404,
            content_type="text/html",
            text="<body style='background:#050505;color:#fff;font-family:sans-serif;display:grid;place-items:center;height:100vh'><h2>Room expire ho chuka hai ya galat link hai.</h2></body>",
        )

    page = (
        PLAYER_HTML.replace("__TITLE__", html.escape(room.title))
        .replace("__SIZE__", html.escape(room.size_str))
        .replace("__VIDEO_SRC__", html.escape(room.video_src))
        .replace("__ROOM_ID__", html.escape(room.room_id))
    )
    return web.Response(text=page, content_type="text/html")


async def video_stream_handler(request: web.Request):
    room_id = request.match_info["room_id"]
    room = rooms.get(room_id)
    if not room or room.source_type != "tg" or not room.source_ref or not room.file_uid:
        return web.Response(status=404, text="Video not found")

    chat_id, msg_id = room.source_ref
    try:
        msg = await get_cached_message(chat_id, msg_id)
    except Exception:
        return web.Response(status=504, text="Telegram fetch timeout")
    if not msg:
        return web.Response(status=404, text="Message not found")

    file_size = room.file_size
    file_uid = room.file_uid
    range_header = request.headers.get("Range")
    start, end = 0, file_size - 1
    status = 200

    if range_header:
        m = re.match(r"bytes=(\d+)-(\d*)", range_header)
        if m:
            start = int(m.group(1))
            if m.group(2):
                end = min(int(m.group(2)), file_size - 1)
            if start >= file_size or start > end:
                return web.Response(
                    status=416, headers={"Content-Range": f"bytes */{file_size}"}
                )
            status = 206

    content_length = end - start + 1
    headers = {
        "Content-Type": room.mime_type,
        "Accept-Ranges": "bytes",
        "Content-Length": str(content_length),
        "Cache-Control": "private, max-age=3600",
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

    served = 0
    try:
        for idx in range(first_chunk, last_chunk + 1):
            if served >= 1:
                cache.prefetch_ahead(msg, file_uid, idx, max_chunk, source_ref=room.source_ref)

            chunk = await cache.get_chunk(msg, file_uid, idx, source_ref=room.source_ref)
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
            served += 1
    except (asyncio.TimeoutError, ConnectionError, BrokenPipeError, asyncio.CancelledError):
        pass
    except Exception as exc:
        print(f"[VIDEO STREAM] {exc.__class__.__name__}: {exc}")

    return response


async def broadcast_room(
    room: WatchRoom, payload: dict, *, exclude: web.WebSocketResponse | None = None
):
    raw = json.dumps(payload)
    dead = []
    for client_ws in list(room.clients.keys()):
        if client_ws is exclude:
            continue
        try:
            await client_ws.send_str(raw)
        except Exception:
            dead.append(client_ws)
    for d in dead:
        room.clients.pop(d, None)


async def ws_handler(request: web.Request):
    room_id = request.match_info["room_id"]
    room = rooms.get(room_id)
    if not room:
        return web.Response(status=404, text="Room not found")

    ws = web.WebSocketResponse(heartbeat=20.0)
    await ws.prepare(request)

    cid = secrets.token_hex(4)
    name = (request.query.get("name", "Dost").strip() or "Dost")[:20]
    room.clients[ws] = {"id": cid, "name": name}

    # Naye viewer ko current room time bhejo
    await ws.send_json(
        {
            "type": "init",
            "client_id": cid,
            "playing": room.playing,
            "position": round(room.live_position(), 3),
            "rate": room.rate,
            "seq": room.seq,
            "viewers": room.viewer_names(),
        }
    )
    await broadcast_room(
        room,
        {"type": "viewers", "viewers": room.viewer_names(), "note": f"{name} joined"},
        exclude=ws,
    )

    try:
        async for raw_msg in ws:
            if raw_msg.type != web.WSMsgType.TEXT:
                continue
            try:
                data = json.loads(raw_msg.data)
            except json.JSONDecodeError:
                continue

            mtype = data.get("type")

            if mtype == "ping":
                await ws.send_json(
                    {
                        "type": "pong",
                        "playing": room.playing,
                        "position": round(room.live_position(), 3),
                        "rate": room.rate,
                        "seq": room.seq,
                    }
                )
            elif mtype == "resync":
                await ws.send_json(
                    {
                        "type": "sync",
                        "action": "seek",
                        "actor": "Room",
                        "sender_id": "",
                        "playing": room.playing,
                        "position": round(room.live_position(), 3),
                        "rate": room.rate,
                        "seq": room.seq,
                    }
                )
            elif mtype in ("play", "pause", "seek"):
                pos = max(0.0, float(data.get("position", room.live_position())))
                room.position = pos
                room.updated_at = time.monotonic()
                if mtype == "play":
                    room.playing = True
                elif mtype == "pause":
                    room.playing = False
                elif "playing" in data:
                    room.playing = bool(data["playing"])
                room.seq += 1

                await broadcast_room(
                    room,
                    {
                        "type": "sync",
                        "action": mtype,
                        "actor": name,
                        "sender_id": cid,
                        "playing": room.playing,
                        "position": round(room.position, 3),
                        "rate": room.rate,
                        "seq": room.seq,
                    },
                    exclude=ws,
                )
            elif mtype == "chat":
                text = str(data.get("text", "")).strip()[:250]
                if text:
                    await broadcast_room(room, {"type": "chat", "name": name, "text": text})
    finally:
        room.clients.pop(ws, None)
        await broadcast_room(
            room,
            {"type": "viewers", "viewers": room.viewer_names(), "note": f"{name} left"},
        )

    return ws


# ================= ROOM CREATOR =================
async def create_room_from_tg_message(target: Message) -> WatchRoom:
    media = target.video or target.document
    if not media or not media.file_size:
        raise ValueError("Is message me koi valid MP4/MKV movie file nahi mili.")

    put_cached_message(target.chat.id, target.id, target)
    source_ref = (target.chat.id, target.id)
    await cache.warmup(target, media, source_ref=source_ref)

    title = getattr(media, "file_name", None) or (
        target.caption.splitlines()[0] if target.caption else "Telegram Movie"
    )
    room_id = secrets.token_hex(4)
    room = WatchRoom(
        room_id=room_id,
        title=title[:70],
        size_str=format_size(media.file_size),
        source_type="tg",
        video_src=f"/video/{room_id}",
        file_uid=media.file_unique_id,
        file_size=media.file_size,
        mime_type=browser_friendly_mime(title, getattr(media, "mime_type", None)),
        source_ref=source_ref,
    )
    register_room(room)
    return room


def create_room_from_direct_url(url: str) -> WatchRoom:
    clean_url = normalize_direct_url(url)
    title = clean_url.split("/")[-1].split("?")[0] or "Direct Movie"
    room_id = secrets.token_hex(4)
    room = WatchRoom(
        room_id=room_id,
        title=title[:70],
        size_str="Direct Stream",
        source_type="http",
        video_src=clean_url,
    )
    register_room(room)
    return room


def build_room_reply(room: WatchRoom) -> tuple[str, InlineKeyboardMarkup]:
    base = public_url or f"http://127.0.0.1:{SERVER_PORT}"
    link = f"{base}/room/{room.room_id}"
    text = (
        "<b>▸ ᴡᴀᴛᴄʜ ᴘᴀʀᴛʏ ʀᴏᴏᴍ ʀᴇᴀᴅʏ</b>\n"
        f"<blockquote>"
        f"<b>◈ Movie :</b> <code>{html.escape(room.title)}</code>\n"
        f"<b>◈ Size :</b> <code>{room.size_str}</code>\n"
        f"<b>◈ Room ID :</b> <code>{room.room_id}</code>\n"
        f"<b>◈ Link :</b> <code>{html.escape(link)}</code>"
        f"</blockquote>\n"
        "<i>Ye link apne dost ko bhej do — koi bhi aage/peeche ya pause karega toh dono ka ek saath hoga!</i>"
    )
    kb = InlineKeyboardMarkup(
        [[InlineKeyboardButton("🎬 Open Watch Party", url=link)]]
        if link.startswith("https://")
        else []
    )
    return text, kb


# ================= BOT COMMANDS =================
@bot.on_message(filters.command(["start", "help"], prefixes=["/", "!"], case_sensitive=False))
async def start_command(_, message: Message):
    await message.reply(
        "<b>▸ ᴡᴀᴛᴄʜ ᴘᴀʀᴛʏ ʙᴏᴛ (2-ᴡᴀʏ sʏɴᴄ)</b>\n"
        "<blockquote>"
        "<b>◈ Direct Forward :</b> DM me koi bhi movie file forward karo — turant Watch Party link mil jayega\n"
        "<b>◈ Link Se :</b> <code>/watch &lt;tg_channel_link_ya_direct_url&gt;</code>\n"
        "<b>◈ Video Reply :</b> Kisi video par reply karke <code>/watch</code> likho\n"
        "<b>◈ Active Rooms :</b> <code>/rooms</code>\n"
        "<b>◈ System Info :</b> <code>/status</code> | <code>/restart</code>"
        "</blockquote>\n"
        "<i>Link khol kar dono dost saath me movie dekho — koi bhi seek ya pause karega toh dono ka sync rahega.</i>"
    )


@bot.on_message(filters.command(["watch", "play"], prefixes=["/", "!"], case_sensitive=False))
async def watch_command(_, message: Message):
    if not public_url:
        return await message.reply(
            "<blockquote><code>Public tunnel abhi start ho raha hai, 5 second baad dubara try karo.</code></blockquote>"
        )

    status_msg = await message.reply(
        "<blockquote><code>Watch Party room bana raha hoon...</code></blockquote>"
    )
    try:
        if len(message.command) < 2:
            reply = message.reply_to_message
            if reply and (reply.video or reply.document):
                room = await create_room_from_tg_message(reply)
            else:
                return await status_msg.edit(
                    "<blockquote><code>Usage:\n/watch https://t.me/channel/123\nya /watch https://direct-video-link.mp4\nya kisi movie par reply karke /watch likho.</code></blockquote>"
                )
        else:
            raw_link = message.command[1].strip()
            ch_id, msg_id = parse_tg_link(raw_link)
            if ch_id:
                target = await get_cached_message(ch_id, msg_id)
                if not target:
                    raise ValueError("Post nahi mili ya bot channel me Admin nahi hai.")
                room = await create_room_from_tg_message(target)
            elif raw_link.startswith(("http://", "https://")):
                room = create_room_from_direct_url(raw_link)
            else:
                raise ValueError("Sahi Telegram channel link ya direct HTTP video URL do.")

        text, kb = build_room_reply(room)
        await status_msg.edit(text, reply_markup=kb if kb.inline_keyboard else None)
    except Exception as e:
        await status_msg.edit(
            f"<b>▸ ᴇʀʀᴏʀ</b>\n<blockquote><code>{html.escape(str(e) or e.__class__.__name__)}</code></blockquote>"
        )


@bot.on_message(filters.private & (filters.video | filters.document))
async def dm_file_handler(_, message: Message):
    """DM me seedha movie bhejne/forward karne par bina command ke Watch Party link ban jayega."""
    if not public_url:
        return await message.reply(
            "<blockquote><code>Public tunnel ready ho raha hai, 5 second baad dubara forward karo.</code></blockquote>"
        )
    status_msg = await message.reply(
        "<blockquote><code>Movie receive ho gayi • Watch Party link bana raha hoon...</code></blockquote>"
    )
    try:
        room = await create_room_from_tg_message(message)
        text, kb = build_room_reply(room)
        await status_msg.edit(text, reply_markup=kb if kb.inline_keyboard else None)
    except Exception as e:
        await status_msg.edit(
            f"<b>▸ ᴇʀʀᴏʀ</b>\n<blockquote><code>{html.escape(str(e) or e.__class__.__name__)}</code></blockquote>"
        )


@bot.on_message(filters.command("rooms", prefixes=["/", "!"], case_sensitive=False))
async def rooms_command(_, message: Message):
    if not rooms:
        return await message.reply(
            "<blockquote><code>Abhi koi active Watch Party room nahi hai.</code></blockquote>"
        )
    base = public_url or f"http://127.0.0.1:{SERVER_PORT}"
    lines = []
    for idx, r in enumerate(rooms.values(), 1):
        lines.append(
            f"<b>{idx}.</b> <code>{html.escape(r.title[:35])}</code> ({len(r.clients)} online)\n"
            f"   └ <code>{base}/room/{r.room_id}</code>"
        )
    await message.reply(
        "<b>▸ ᴀᴄᴛɪᴠᴇ ᴡᴀᴛᴄʜ ᴘᴀʀᴛʏ ʀᴏᴏᴍs</b>\n<blockquote>" + "\n".join(lines) + "</blockquote>"
    )


@bot.on_message(filters.command("clearrooms", prefixes=["/", "!"], case_sensitive=False))
async def clearrooms_command(_, message: Message):
    if not is_owner(message.from_user.id if message.from_user else None):
        return await message.reply("<blockquote><code>Sirf Bot Owner use kar sakta hai.</code></blockquote>")
    for r in list(rooms.values()):
        for ws in list(r.clients.keys()):
            with suppress(Exception):
                await ws.close()
        cache.clear_file(r.file_uid)
    rooms.clear()
    await message.reply("<blockquote><code>Sabhi Watch Party rooms aur cache clear ho gaye.</code></blockquote>")


@bot.on_message(filters.command("status", prefixes=["/", "!"], case_sensitive=False))
async def status_command(_, message: Message):
    uptime = format_uptime(int(time.monotonic() - BOOT_TIME))
    viewers = sum(len(r.clients) for r in rooms.values())
    await message.reply(
        "<b>▸ sʏsᴛᴇᴍ sᴛᴀᴛᴜs</b>\n"
        f"<blockquote>"
        f"<b>◈ Uptime :</b> <code>{uptime}</code>\n"
        f"<b>◈ Public URL :</b> <code>{html.escape(public_url or 'Starting...')}</code>\n"
        f"<b>◈ Active Rooms :</b> <code>{len(rooms)}</code>\n"
        f"<b>◈ Total Viewers :</b> <code>{viewers}</code>\n"
        f"<b>◈ RAM Cache :</b> <code>{len(cache.ram)}/{MAX_RAM_CHUNKS} MiB</code>\n"
        f"<b>◈ GH Run ID :</b> <code>{GH_RUN_ID or 'Local'}</code>"
        f"</blockquote>"
    )


@bot.on_message(filters.command("restart", prefixes=["/", "!"], case_sensitive=False))
async def restart_command(_, message: Message):
    if not is_owner(message.from_user.id if message.from_user else None):
        return await message.reply("<blockquote><code>Sirf Bot Owner /restart use kar sakta hai.</code></blockquote>")
    await message.reply(
        "<b>▸ ᴄᴜʀʀᴇɴᴛ ᴀᴄᴛɪᴏɴ sᴛᴏᴘᴘɪɴɢ...</b>\n"
        "<blockquote><code>Auto-restart 15-30s me naya Watch Party bot online le aayega.</code></blockquote>"
    )
    asyncio.create_task(trigger_action_stop(1.2))


# ================= STARTUP =================
async def start_web_server() -> web.AppRunner:
    app = web.Application()
    app.router.add_get("/", health_handler)
    app.router.add_get("/room/{room_id}", room_page_handler)
    app.router.add_get("/video/{room_id}", video_stream_handler)
    app.router.add_route("HEAD", "/video/{room_id}", video_stream_handler)
    app.router.add_get("/ws/{room_id}", ws_handler)
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", SERVER_PORT)
    await site.start()
    return runner


async def register_commands():
    cmds = [
        BotCommand("watch", "Telegram link, direct URL ya video reply se Watch Party link banayein"),
        BotCommand("rooms", "Active Watch Party rooms aur unke links dekhein"),
        BotCommand("clearrooms", "Sabhi rooms aur cache clear karein"),
        BotCommand("status", "Bot uptime, tunnel URL aur viewers dekhein"),
        BotCommand("restart", "Current Action band karke auto-restart karein"),
        BotCommand("help", "Usage guide dekhein"),
    ]
    with suppress(Exception):
        await bot.set_bot_commands(cmds)


async def main():
    cache.reset_dir()

    for sig in (signal.SIGINT, signal.SIGTERM):
        with suppress(NotImplementedError):
            loop.add_signal_handler(sig, stop_event.set)

    runner = await start_web_server()
    print(f"Watch Party server listening on 0.0.0.0:{SERVER_PORT}")

    await start_tunnel_manager()

    await bot.start()
    await register_commands()
    me = await bot.get_me()
    print(f"Bot online: @{me.username} | Tunnel: {public_url}")

    if OWNER_ID:
        with suppress(Exception):
            await bot.send_message(
                OWNER_ID,
                "<b>▸ ᴡᴀᴛᴄʜ ᴘᴀʀᴛʏ ʙᴏᴛ ᴏɴʟɪɴᴇ</b>\n"
                f"<blockquote>"
                f"<b>◈ Bot :</b> <code>@{me.username}</code>\n"
                f"<b>◈ URL :</b> <code>{html.escape(public_url or 'Local')}</code>\n"
                f"<b>◈ Run ID :</b> <code>{GH_RUN_ID or 'Local'}</code>"
                f"</blockquote>\n"
                "<i>DM me seedha koi movie forward karo ya /watch &lt;link&gt; bhejo!</i>",
            )

    try:
        await stop_event.wait()
    finally:
        print("Shutting down cleanly...")
        for r in list(rooms.values()):
            for ws in list(r.clients.keys()):
                with suppress(Exception):
                    await ws.close()
        if tunnel_task and not tunnel_task.done():
            tunnel_task.cancel()
            with suppress(asyncio.CancelledError):
                await tunnel_task
        if tunnel_proc and tunnel_proc.returncode is None:
            with suppress(ProcessLookupError):
                tunnel_proc.terminate()
        shutil.rmtree(DISK_CACHE_DIR, ignore_errors=True)
        await runner.cleanup()
        with suppress(Exception):
            await bot.stop()


if __name__ == "__main__":
    try:
        loop.run_until_complete(main())
    except KeyboardInterrupt:
        pass