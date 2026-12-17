import asyncio
import base64
import html
import json
import os
import re
import secrets
import shutil
import signal
import threading
import time
import traceback
from collections import OrderedDict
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

# Bot Owner ID (/restart, /setdomain & /clearall sirf is ID par chalega)
OWNER_ID = 9199947957

# Apna Vercel domain yahan daal do (e.g. "https://movievcbot.vercel.app") — /setdomain se bhi badal sakte ho
VERCEL_DOMAIN = os.environ.get("VERCEL_DOMAIN", "").strip().rstrip("/")

# GitHub Actions env (auto-injected — vercel.json update karne ke liye)
GH_TOKEN = (os.environ.get("GH_PAT") or os.environ.get("GITHUB_TOKEN") or "").strip()
GH_REPO = os.environ.get("GITHUB_REPOSITORY", "").strip()
GH_RUN_ID = os.environ.get("GITHUB_RUN_ID", "").strip()
GH_REF = os.environ.get("GITHUB_REF_NAME", "main").strip()

SERVER_PORT = int(os.environ.get("PORT", "8080"))
STORAGE_DIR = Path("/tmp/wp_storage")
MIN_FREE_DISK_MB = 800          # SSD 800 MB se kam bache toh sabse purani unused movie auto-delete
UPLOAD_CHUNK_LIMIT_MB = 6       # Browser 3 MB chunks bhejega (Vercel 4.5 MB limit safe)
STREAM_RANGE_CAP = 4 * 1024 * 1024  # 4 MB per HTTP 206 chunk (Vercel proxy timeout-proof)
CHUNK_TIMEOUT = 20.0
VIEWER_TTL_SEC = 16.0           # 16s tak poll na aaye toh viewer offline mark hoga
# ==========================================

bot = Client(
    "watch_party_backend",
    api_id=API_ID,
    api_hash=API_HASH.strip(),
    bot_token=BOT_TOKEN.strip(),
    parse_mode=enums.ParseMode.HTML,
    max_concurrent_transmissions=4,
    in_memory=True,
)

BOOT_TIME = time.monotonic()
stop_event = asyncio.Event()
vercel_domain: str = VERCEL_DOMAIN
tunnel_url: str = ""
tunnel_proc: asyncio.subprocess.Process | None = None
tunnel_task: asyncio.Task | None = None


# ================= ROOM / STORAGE MODEL =================
@dataclass
class MovieRoom:
    room_id: str
    title: str
    raw_path: Path
    ready_path: Path | None = None
    total_bytes: int = 0
    done_bytes: int = 0
    status: str = "uploading"        # uploading | downloading | optimizing | ready | error
    status_text: str = "Starting..."
    created_at: float = field(default_factory=time.monotonic)
    task: asyncio.Task | None = None
    # 2-Way HTTP Sync State (Vercel-proof, no WebSocket needed)
    playing: bool = False
    position: float = 0.0
    updated_at: float = field(default_factory=time.monotonic)
    rate: float = 1.0
    seq: int = 0
    last_action: str = ""
    last_actor: str = ""
    last_sender: str = ""
    viewers: dict[str, dict] = field(default_factory=dict)   # cid -> {name, seen}
    chat_history: list[dict] = field(default_factory=list)
    msg_seq: int = 0

    def live_position(self) -> float:
        if self.playing:
            return max(0.0, self.position + (time.monotonic() - self.updated_at) * self.rate)
        return max(0.0, self.position)

    def prune_viewers(self):
        now = time.monotonic()
        stale = [cid for cid, v in self.viewers.items() if (now - v["seen"]) > VIEWER_TTL_SEC]
        for cid in stale:
            name = self.viewers.pop(cid)["name"]
            self.add_chat("", f"{name} left", is_sys=True)

    def viewer_names(self) -> list[str]:
        self.prune_viewers()
        return [v["name"] for v in self.viewers.values()]

    def add_chat(self, name: str, text: str, is_sys: bool = False):
        self.msg_seq += 1
        self.chat_history.append(
            {"id": self.msg_seq, "name": name, "text": text, "sys": is_sys}
        )
        if len(self.chat_history) > 80:
            del self.chat_history[:-80]

    def playable_path(self) -> Path | None:
        if self.ready_path and self.ready_path.exists():
            return self.ready_path
        if self.status == "ready" and self.raw_path.exists():
            return self.raw_path
        return None

    def progress_pct(self) -> float:
        if self.status == "ready":
            return 100.0
        if self.total_bytes > 0:
            return min(99.9, (self.done_bytes / self.total_bytes) * 100.0)
        return 0.0

    def to_dict(self) -> dict:
        p = self.playable_path()
        size_b = p.stat().st_size if p and p.exists() else (self.total_bytes or self.done_bytes)
        self.prune_viewers()
        return {
            "room_id": self.room_id,
            "title": self.title,
            "status": self.status,
            "status_text": self.status_text,
            "progress": round(self.progress_pct(), 1),
            "size_str": format_size(size_b),
            "viewers": len(self.viewers),
        }


rooms: OrderedDict[str, MovieRoom] = OrderedDict()


# ================= HELPERS =================
def is_owner(user_id: int | None) -> bool:
    return OWNER_ID is None or user_id == OWNER_ID


def get_public_base() -> str:
    return vercel_domain or tunnel_url or f"http://127.0.0.1:{SERVER_PORT}"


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


def safe_ext(filename: str | None) -> str:
    if filename:
        ext = Path(filename).suffix.lower()
        if ext in (".mp4", ".mkv", ".webm", ".mov", ".m4v", ".avi", ".ts"):
            return ext
    return ".mp4"


def format_size(num_bytes: int | None) -> str:
    if not num_bytes:
        return "0 MB"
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


def free_disk_bytes() -> int:
    try:
        return shutil.disk_usage(STORAGE_DIR).free
    except Exception:
        return 0


def free_disk_gb() -> str:
    fb = free_disk_bytes()
    return f"{fb / (1024 * 1024 * 1024):.1f} GB" if fb else "N/A"


async def delete_room(room_id: str) -> bool:
    room = rooms.pop(room_id, None)
    if not room:
        return False
    if room.task and not room.task.done():
        room.task.cancel()
        with suppress(asyncio.CancelledError):
            await room.task
    for p in (room.raw_path, room.ready_path):
        if p:
            with suppress(FileNotFoundError, OSError):
                p.unlink()
    tmp_mp4 = STORAGE_DIR / f"{room.room_id}.converting.mp4"
    with suppress(FileNotFoundError, OSError):
        tmp_mp4.unlink()
    return True


async def ensure_disk_space(needed_bytes: int, keep_room_id: str | None = None):
    min_free = (MIN_FREE_DISK_MB * 1024 * 1024) + max(0, needed_bytes)
    if free_disk_bytes() >= min_free:
        return
    for rid in list(rooms.keys()):
        if free_disk_bytes() >= min_free:
            break
        if rid == keep_room_id:
            continue
        r = rooms.get(rid)
        if r:
            r.prune_viewers()
            if len(r.viewers) == 0 and r.status in ("ready", "error"):
                print(f"[STORAGE] Auto-removing old movie {rid} to free SSD space")
                await delete_room(rid)


async def trigger_action_stop(delay: float = 1.2):
    await asyncio.sleep(delay)
    guard = threading.Timer(10.0, os._exit, args=(0,))
    guard.daemon = True
    guard.start()
    stop_event.set()


# ================= AUTO UPDATE VERCEL.JSON ON GITHUB =================
async def push_vercel_rewrite(new_tunnel_url: str) -> bool:
    """
    Naya tunnel URL milte hi GitHub repo ki vercel.json update kar deta hai.
    Vercel 5-8s me auto-deploy hokar naye GitHub Actions backend se connect ho jata hai!
    """
    if not GH_TOKEN or not GH_REPO or not new_tunnel_url.startswith("https://"):
        print("[VERCEL] GH_TOKEN/GH_REPO missing -> skipping vercel.json auto-update")
        return False

    api_url = f"https://api.github.com/repos/{GH_REPO}/contents/vercel.json"
    headers = {
        "Authorization": f"Bearer {GH_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    config_obj = {
        "rewrites": [
            {"source": "/(.*)", "destination": f"{new_tunnel_url.rstrip('/')}/$1"}
        ]
    }
    raw_bytes = (json.dumps(config_obj, indent=2) + "\n").encode("utf-8")
    encoded = base64.b64encode(raw_bytes).decode("ascii")

    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as session:
            sha = None
            async with session.get(api_url, headers=headers, params={"ref": GH_REF}) as resp:
                if resp.status == 200:
                    info = await resp.json()
                    sha = info.get("sha")

            payload = {
                "message": "Update live backend tunnel route",
                "content": encoded,
                "branch": GH_REF or "main",
            }
            if sha:
                payload["sha"] = sha

            async with session.put(api_url, headers=headers, json=payload) as resp:
                if resp.status in (200, 201):
                    print(f"[VERCEL] vercel.json updated -> {new_tunnel_url}")
                    return True
                body = await resp.text()
                print(f"[VERCEL] Update failed ({resp.status}): {body[:160]}")
                return False
    except Exception as exc:
        print(f"[VERCEL] Update error: {exc}")
        return False


# ================= AUTO BROWSER-SAFE MP4 OPTIMIZER =================
async def probe_codecs(path: Path) -> tuple[str, str, str]:
    proc = await asyncio.create_subprocess_exec(
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_streams",
        str(path),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=20.0)
    except asyncio.TimeoutError:
        with suppress(ProcessLookupError):
            proc.kill()
        return "", "", ""

    if proc.returncode != 0 or not stdout:
        return "", "", ""
    try:
        data = json.loads(stdout.decode("utf-8", errors="ignore"))
    except json.JSONDecodeError:
        return "", "", ""

    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    return (
        (v or {}).get("codec_name", ""),
        (v or {}).get("pix_fmt", ""),
        (a or {}).get("codec_name", ""),
    )


async def optimize_for_browser(room: MovieRoom, notify_msg: Message | None = None):
    try:
        if not room.raw_path.exists():
            room.status = "error"
            room.status_text = "File save nahi ho payi."
            return

        room.status = "optimizing"
        room.status_text = "Checking codec for browser..."
        v_codec, pix_fmt, a_codec = await probe_codecs(room.raw_path)
        ext = room.raw_path.suffix.lower()

        is_h264 = v_codec == "h264" and pix_fmt in ("yuv420p", "yuvj420p", "")
        is_browser_audio = a_codec in ("aac", "mp3", "")

        if ext in (".mp4", ".m4v") and is_h264 and is_browser_audio:
            room.ready_path = room.raw_path
            room.status = "ready"
            room.status_text = "Ready (Direct MP4)"
            print(f"[READY] {room.room_id}: Direct MP4 ready ({room.title})")
        else:
            raw_size = room.raw_path.stat().st_size
            if free_disk_bytes() < raw_size + (400 * 1024 * 1024):
                room.ready_path = room.raw_path
                room.status = "ready"
                room.status_text = "Ready (Original File)"
            else:
                tmp_out = STORAGE_DIR / f"{room.room_id}.converting.mp4"
                final_out = STORAGE_DIR / f"{room.room_id}.ready.mp4"

                if is_h264:
                    room.status_text = "Fixing MKV/Audio -> MP4 (10-15s)..."
                    cmd = [
                        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                        "-i", str(room.raw_path),
                        "-map", "0:v:0", "-map", "0:a:0?",
                        "-c:v", "copy",
                        "-c:a", "aac", "-b:a", "192k", "-ac", "2",
                        "-movflags", "+faststart",
                        str(tmp_out),
                    ]
                else:
                    room.status_text = f"Converting {v_codec or 'HEVC'} -> Browser MP4..."
                    cmd = [
                        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                        "-i", str(room.raw_path),
                        "-map", "0:v:0", "-map", "0:a:0?",
                        "-vf", "scale=-2:'min(1080,trunc(ih/2)*2)'",
                        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
                        "-pix_fmt", "yuv420p", "-threads", "4",
                        "-c:a", "aac", "-b:a", "160k", "-ac", "2",
                        "-movflags", "+faststart",
                        str(tmp_out),
                    ]

                t0 = time.monotonic()
                proc = await asyncio.create_subprocess_exec(
                    *cmd, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE
                )
                await proc.communicate()

                if proc.returncode == 0 and tmp_out.exists() and tmp_out.stat().st_size > 0:
                    os.replace(tmp_out, final_out)
                    with suppress(FileNotFoundError, OSError):
                        room.raw_path.unlink()
                    room.ready_path = final_out
                    room.total_bytes = final_out.stat().st_size
                    room.done_bytes = room.total_bytes
                    room.status = "ready"
                    room.status_text = f"Ready (Browser MP4 • {time.monotonic() - t0:.0f}s)"
                    print(f"[OPTIMIZED] {room.room_id}: Browser MP4 ready in {time.monotonic() - t0:.1f}s")
                else:
                    with suppress(FileNotFoundError, OSError):
                        tmp_out.unlink()
                    room.ready_path = room.raw_path
                    room.status = "ready"
                    room.status_text = "Ready (Original File)"

        if notify_msg:
            text, kb = build_room_reply(room)
            with suppress(Exception):
                await notify_msg.edit(text, reply_markup=kb)
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        traceback.print_exc()
        room.status = "error"
        room.status_text = f"Optimize error: {str(exc)[:100]}"
        if notify_msg:
            with suppress(Exception):
                await notify_msg.edit(
                    f"<b>▸ ᴇʀʀᴏʀ</b>\n<blockquote><code>{html.escape(room.status_text)}</code></blockquote>"
                )


# ================= BACKGROUND DOWNLOADERS (TG & DIRECT HTTP) =================
async def download_tg_to_storage(room: MovieRoom, target_msg: Message, notify_msg: Message | None):
    try:
        room.status = "downloading"
        room.status_text = "Downloading from Telegram to SSD..."
        written = 0
        last_edit = time.monotonic()
        t0 = time.monotonic()

        with open(room.raw_path, "wb") as f:
            gen = bot.stream_media(target_msg)
            ait = gen.__aiter__()
            try:
                while True:
                    try:
                        chunk = await asyncio.wait_for(ait.__anext__(), timeout=CHUNK_TIMEOUT)
                    except StopAsyncIteration:
                        break
                    if not chunk:
                        break
                    await asyncio.to_thread(f.write, chunk)
                    written += len(chunk)
                    room.done_bytes = written

                    now = time.monotonic()
                    if now - last_edit >= 3.0:
                        last_edit = now
                        spd = written / max(1.0, now - t0) / (1024 * 1024)
                        room.status_text = f"Downloading {room.progress_pct():.1f}% ({spd:.1f} MB/s)"
                        if notify_msg:
                            with suppress(Exception):
                                await notify_msg.edit(
                                    "<b>▸ sᴀᴠɪɴɢ ᴛᴏ ᴡᴇʙsɪᴛᴇ sᴛᴏʀᴀɢᴇ...</b>\n"
                                    f"<blockquote>"
                                    f"<b>◈ Movie :</b> <code>{html.escape(room.title)}</code>\n"
                                    f"<b>◈ Progress :</b> <code>{room.progress_pct():.1f}% ({format_size(written)} / {format_size(room.total_bytes)})</code>\n"
                                    f"<b>◈ Speed :</b> <code>{spd:.1f} MB/s</code>"
                                    f"</blockquote>"
                                )
            finally:
                with suppress(Exception):
                    await ait.aclose()

        await optimize_for_browser(room, notify_msg=notify_msg)
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        traceback.print_exc()
        room.status = "error"
        room.status_text = f"TG Download error: {str(exc)[:100]}"
        if notify_msg:
            with suppress(Exception):
                await notify_msg.edit(
                    f"<b>▸ ᴅᴏᴡɴʟᴏᴀᴅ ᴇʀʀᴏʀ</b>\n<blockquote><code>{html.escape(room.status_text)}</code></blockquote>"
                )


async def download_http_to_storage(room: MovieRoom, url: str, notify_msg: Message | None = None):
    try:
        room.status = "downloading"
        room.status_text = "Connecting to URL..."
        timeout = aiohttp.ClientTimeout(total=None, sock_connect=20, sock_read=30)
        t0 = time.monotonic()
        last_edit = t0

        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url, allow_redirects=True) as resp:
                if resp.status >= 400:
                    raise RuntimeError(f"HTTP {resp.status} from URL")
                cl = resp.headers.get("Content-Length")
                if cl and cl.isdigit():
                    room.total_bytes = int(cl)
                    await ensure_disk_space(room.total_bytes, keep_room_id=room.room_id)

                written = 0
                with open(room.raw_path, "wb") as f:
                    async for chunk in resp.content.iter_chunked(512 * 1024):
                        if not chunk:
                            continue
                        await asyncio.to_thread(f.write, chunk)
                        written += len(chunk)
                        room.done_bytes = written

                        now = time.monotonic()
                        if now - last_edit >= 2.0:
                            last_edit = now
                            spd = written / max(1.0, now - t0) / (1024 * 1024)
                            pct_txt = f"{room.progress_pct():.1f}%" if room.total_bytes else format_size(written)
                            room.status_text = f"Downloading {pct_txt} ({spd:.1f} MB/s)"
                            if notify_msg:
                                with suppress(Exception):
                                    await notify_msg.edit(
                                        "<b>▸ sᴀᴠɪɴɢ ᴜʀʟ ᴛᴏ ᴡᴇʙsɪᴛᴇ sᴛᴏʀᴀɢᴇ...</b>\n"
                                        f"<blockquote><code>{html.escape(room.title)}</code>\n"
                                        f"<code>{room.status_text}</code></blockquote>"
                                    )

        await optimize_for_browser(room, notify_msg=notify_msg)
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        traceback.print_exc()
        room.status = "error"
        room.status_text = f"URL Error: {str(exc)[:100]}"
        if notify_msg:
            with suppress(Exception):
                await notify_msg.edit(
                    f"<b>▸ ᴜʀʟ ᴇʀʀᴏʀ</b>\n<blockquote><code>{html.escape(room.status_text)}</code></blockquote>"
                )


# ================= CLOUDFLARE TUNNEL + AUTO VERCEL ROUTE PUSH =================
async def start_tunnel_manager():
    global tunnel_url, tunnel_proc, tunnel_task
    if not shutil.which("cloudflared"):
        print("[TUNNEL] cloudflared not found! Local only.")
        return

    ready_event = asyncio.Event()

    async def _run_tunnel():
        global tunnel_url, tunnel_proc
        while not stop_event.is_set():
            proc = await asyncio.create_subprocess_exec(
                "cloudflared", "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{SERVER_PORT}",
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
                        new_url = m.group(0)
                        if new_url != tunnel_url:
                            tunnel_url = new_url
                            print(f"[TUNNEL] Backend tunnel ready: {tunnel_url}")
                            await push_vercel_rewrite(tunnel_url)
                        ready_event.set()
            except asyncio.CancelledError:
                with suppress(ProcessLookupError):
                    proc.terminate()
                raise
            finally:
                with suppress(Exception):
                    await proc.wait()

            if not stop_event.is_set():
                await asyncio.sleep(3)

    tunnel_task = asyncio.create_task(_run_tunnel())
    with suppress(asyncio.TimeoutError):
        await asyncio.wait_for(ready_event.wait(), timeout=25.0)


# ================= WEBSITE HTML: HOME (3MB CHUNKED UPLOAD + STORAGE LIBRARY) =================
HOME_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Watch Party • Cloud Storage</title>
<style>
  :root {
    --bg: #050505;
    --card: rgba(20, 20, 28, 0.85);
    --border: rgba(255, 255, 255, 0.1);
    --accent: #7c5cff;
    --accent2: #2dd4ff;
    --text: #f4f4f8;
    --muted: #9a9ab0;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; }
  body { background: var(--bg); color: var(--text); min-height: 100dvh; padding-bottom: 40px; }
  header {
    padding: 16px 20px; border-bottom: 1px solid var(--border);
    background: rgba(10,10,15,0.92); backdrop-filter: blur(12px);
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;
    position: sticky; top: 0; z-index: 20;
  }
  header h1 { font-size: 18px; background: linear-gradient(90deg, #fff, var(--accent2)); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
  .pill { font-size: 12px; padding: 5px 11px; border-radius: 999px; background: rgba(45,212,255,0.12); border: 1px solid rgba(45,212,255,0.3); color: var(--accent2); }

  .wrap { max-width: 960px; margin: 20px auto; padding: 0 14px; display: flex; flex-direction: column; gap: 18px; }
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 16px; padding: 18px; backdrop-filter: blur(10px); }
  .card h2 { font-size: 15px; margin-bottom: 12px; color: #fff; }

  .dropzone {
    border: 1.5px dashed rgba(124,92,255,0.55); border-radius: 14px; padding: 26px 16px;
    text-align: center; background: rgba(124,92,255,0.06); cursor: pointer; transition: .2s;
  }
  .dropzone:hover { background: rgba(124,92,255,0.12); border-color: var(--accent2); }
  .dropzone p { font-size: 14px; margin-bottom: 6px; }
  .dropzone small { font-size: 12px; color: var(--muted); }
  input[type=file] { display: none; }

  .row { display: flex; gap: 8px; margin-top: 12px; flex-wrap: wrap; }
  input[type=text] {
    flex: 1; min-width: 200px; background: rgba(255,255,255,0.06); border: 1px solid var(--border);
    color: var(--text); padding: 10px 13px; border-radius: 10px; font-size: 13px; outline: none;
  }
  input[type=text]:focus { border-color: var(--accent); }

  button, a.btn {
    text-decoration: none; display: inline-flex; align-items: center; justify-content: center;
    background: rgba(255,255,255,0.08); color: var(--text); border: 1px solid var(--border);
    padding: 9px 14px; border-radius: 10px; font-size: 13px; font-weight: 500; cursor: pointer;
    transition: .15s;
  }
  button.primary, a.btn.primary { background: linear-gradient(135deg, var(--accent), #4f46e5); border-color: transparent; }
  button.danger { background: rgba(239,68,68,0.16); border-color: rgba(239,68,68,0.35); color: #fca5a5; }
  button:disabled { opacity: 0.5; cursor: not-allowed; }

  .prog-wrap { margin-top: 14px; display: none; }
  .prog-wrap.show { display: block; }
  .bar-bg { width: 100%; height: 10px; background: rgba(255,255,255,0.08); border-radius: 999px; overflow: hidden; margin: 8px 0; }
  .bar-fill { height: 100%; width: 0%; background: linear-gradient(90deg, var(--accent), var(--accent2)); transition: width .2s; }
  .prog-info { font-size: 12px; color: var(--muted); display: flex; justify-content: space-between; }

  .list { display: flex; flex-direction: column; gap: 10px; }
  .movie-item {
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px;
    padding: 13px 14px; border-radius: 12px; background: rgba(255,255,255,0.04); border: 1px solid var(--border);
  }
  .m-meta { min-width: 0; flex: 1; }
  .m-title { font-size: 14px; font-weight: 600; word-break: break-word; }
  .m-sub { font-size: 12px; color: var(--muted); margin-top: 4px; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
  .tag { font-size: 11px; padding: 2px 8px; border-radius: 999px; background: rgba(255,255,255,0.08); }
  .tag.ready { background: rgba(34,197,94,0.18); color: #86efac; border: 1px solid rgba(34,197,94,0.35); }
  .tag.work { background: rgba(45,212,255,0.15); color: var(--accent2); border: 1px solid rgba(45,212,255,0.3); }
  .tag.err { background: rgba(239,68,68,0.18); color: #fca5a5; }
  .m-actions { display: flex; gap: 6px; flex-wrap: wrap; }
  .empty { text-align: center; padding: 24px; color: var(--muted); font-size: 13px; }
</style>
</head>
<body>
  <header>
    <h1>Watch Party • Cloud Storage</h1>
    <span id="diskBadge" class="pill">Free SSD: ...</span>
  </header>

  <div class="wrap">
    <section class="card">
      <h2>1. Movie Storage Me Daalo (Upload / URL / Telegram DM)</h2>
      <label class="dropzone" for="fileInput" id="dropzone">
        <p><b>Tap karke Phone/PC se Movie upload karo</b> (MP4 / MKV / MOV)</p>
        <small>3 MB smart chunks (Vercel proxy safe) • Auto browser-safe MP4 fix</small>
      </label>
      <input id="fileInput" type="file" accept="video/*,.mkv,.mp4,.mov,.webm" />

      <div id="uploadProg" class="prog-wrap">
        <div class="prog-info">
          <span id="upName">Uploading...</span>
          <span id="upPct">0%</span>
        </div>
        <div class="bar-bg"><div id="upBar" class="bar-fill"></div></div>
        <div class="prog-info">
          <span id="upDetail">0 MB / 0 MB</span>
          <span id="upSpeed">0 MB/s</span>
        </div>
      </div>

      <div class="row">
        <input id="urlInput" type="text" placeholder="Ya Direct MP4 / MKV / Pixeldrain link paste karo..." />
        <button id="urlBtn" class="primary">Save URL to Storage</button>
      </div>
    </section>

    <section class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
        <h2 style="margin:0;">2. Saved Movies (Watch Together)</h2>
        <button id="refreshBtn">Refresh</button>
      </div>
      <div id="movieList" class="list">
        <div class="empty">Loading storage...</div>
      </div>
    </section>
  </div>

<script>
(() => {
  const CHUNK_SIZE = 3 * 1024 * 1024; // 3 MB per chunk -> Vercel 4.5MB payload limit safe!
  const fileInput = document.getElementById("fileInput");
  const uploadProg = document.getElementById("uploadProg");
  const upName = document.getElementById("upName");
  const upPct = document.getElementById("upPct");
  const upBar = document.getElementById("upBar");
  const upDetail = document.getElementById("upDetail");
  const upSpeed = document.getElementById("upSpeed");
  const urlInput = document.getElementById("urlInput");
  const urlBtn = document.getElementById("urlBtn");
  const movieList = document.getElementById("movieList");
  const diskBadge = document.getElementById("diskBadge");

  let uploading = false;

  function fmtMB(bytes) {
    return (bytes / (1024 * 1024)).toFixed(1) + " MB";
  }

  function sendChunk(url, blob, onProgress) {
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open("POST", url, true);
      xhr.upload.onprogress = (e) => {
        if (e.lengthComputable && onProgress) onProgress(e.loaded);
      };
      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300) resolve();
        else reject(new Error(`HTTP ${xhr.status}: ${xhr.responseText || "Upload failed"}`));
      };
      xhr.onerror = () => reject(new Error("Network drop during chunk upload"));
      xhr.send(blob);
    });
  }

  async function uploadFile(file) {
    if (uploading) return alert("Ek upload pehle se chal raha hai.");
    uploading = true;
    uploadProg.classList.add("show");
    upName.textContent = file.name;
    upPct.textContent = "0%";
    upBar.style.width = "0%";

    try {
      const initRes = await fetch("/api/upload/init", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filename: file.name, size: file.size }),
      });
      if (!initRes.ok) throw new Error(await initRes.text());
      const { room_id } = await initRes.json();

      const startedAt = Date.now();
      let offset = 0;
      while (offset < file.size) {
        const end = Math.min(offset + CHUNK_SIZE, file.size);
        const slice = file.slice(offset, end);

        let sent = false;
        for (let attempt = 1; attempt <= 4; attempt++) {
          try {
            await sendChunk(`/api/upload/chunk/${room_id}?offset=${offset}`, slice, (loaded) => {
              const totalDone = offset + loaded;
              const pct = Math.min(99.9, (totalDone / file.size) * 100);
              const secs = Math.max(0.5, (Date.now() - startedAt) / 1000);
              const spd = (totalDone / secs) / (1024 * 1024);
              upPct.textContent = pct.toFixed(1) + "%";
              upBar.style.width = pct + "%";
              upDetail.textContent = `${fmtMB(totalDone)} / ${fmtMB(file.size)}`;
              upSpeed.textContent = `${spd.toFixed(1)} MB/s`;
            });
            sent = true;
            break;
          } catch (err) {
            if (attempt === 4) throw err;
            await new Promise((r) => setTimeout(r, 1200));
          }
        }
        if (!sent) throw new Error("Chunk upload failed");
        offset = end;
      }

      upPct.textContent = "100%";
      upBar.style.width = "100%";
      upSpeed.textContent = "Finalizing...";

      const finRes = await fetch(`/api/upload/finish/${room_id}`, { method: "POST" });
      if (!finRes.ok) throw new Error(await finRes.text());

      upSpeed.textContent = "Saved!";
      await loadRooms();
    } catch (err) {
      alert("Upload Error: " + err.message);
      upSpeed.textContent = "Failed";
    } finally {
      uploading = false;
      fileInput.value = "";
    }
  }

  fileInput.addEventListener("change", () => {
    if (fileInput.files && fileInput.files[0]) uploadFile(fileInput.files[0]);
  });

  urlBtn.addEventListener("click", async () => {
    const url = urlInput.value.trim();
    if (!url.startsWith("http://") && !url.startsWith("https://")) {
      return alert("Sahi http:// ya https:// direct movie link paste karo.");
    }
    urlBtn.disabled = true;
    try {
      const res = await fetch("/api/import_url", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url }),
      });
      if (!res.ok) throw new Error(await res.text());
      urlInput.value = "";
      await loadRooms();
    } catch (err) {
      alert("Error: " + err.message);
    } finally {
      urlBtn.disabled = false;
    }
  });

  async function loadRooms() {
    try {
      const res = await fetch("/api/rooms", { cache: "no-store" });
      const data = await res.json();
      diskBadge.textContent = `Free SSD: ${data.free_disk}`;
      const list = data.rooms || [];

      if (!list.length) {
        movieList.innerHTML = `<div class="empty">Abhi storage khaali hai. Upar se movie upload karo ya Telegram bot DM me forward kar do!</div>`;
        return;
      }

      movieList.innerHTML = "";
      list.forEach((m) => {
        const div = document.createElement("div");
        div.className = "movie-item";
        const tagClass = m.status === "ready" ? "ready" : (m.status === "error" ? "err" : "work");
        const roomUrl = `${location.origin}/room/${m.room_id}`;

        const meta = document.createElement("div");
        meta.className = "m-meta";
        meta.innerHTML = `
          <div class="m-title"></div>
          <div class="m-sub">
            <span class="tag ${tagClass}"></span>
            <span>${m.size_str}</span>
            <span>• ${m.viewers} watching</span>
          </div>
        `;
        meta.querySelector(".m-title").textContent = m.title;
        meta.querySelector(".tag").textContent = m.status === "ready" ? "Ready" : m.status_text;

        const actions = document.createElement("div");
        actions.className = "m-actions";

        if (m.status === "ready") {
          const watchBtn = document.createElement("a");
          watchBtn.className = "btn primary";
          watchBtn.href = `/room/${m.room_id}`;
          watchBtn.textContent = "Watch Together";

          const copyBtn = document.createElement("button");
          copyBtn.textContent = "Copy Link";
          copyBtn.onclick = async () => {
            try {
              await navigator.clipboard.writeText(roomUrl);
              copyBtn.textContent = "Copied!";
              setTimeout(() => (copyBtn.textContent = "Copy Link"), 1600);
            } catch (_) {
              prompt("Ye link dost ko bhej do:", roomUrl);
            }
          };
          actions.appendChild(watchBtn);
          actions.appendChild(copyBtn);
        }

        const delBtn = document.createElement("button");
        delBtn.className = "danger";
        delBtn.textContent = "Delete";
        delBtn.onclick = async () => {
          if (!confirm(`"${m.title}" ko storage se delete karein?`)) return;
          await fetch(`/api/rooms/${m.room_id}`, { method: "DELETE" });
          loadRooms();
        };
        actions.appendChild(delBtn);

        div.appendChild(meta);
        div.appendChild(actions);
        movieList.appendChild(div);
      });
    } catch (_) {}
  }

  document.getElementById("refreshBtn").addEventListener("click", loadRooms);
  loadRooms();
  setInterval(loadRooms, 3000);
})();
</script>
</body>
</html>
"""


# ================= WEBSITE HTML: VERCEL-PROOF 2-WAY HTTP SYNC PLAYER =================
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
    background: rgba(10, 10, 14, 0.92); backdrop-filter: blur(12px);
    position: sticky; top: 0; z-index: 20;
  }
  .title-wrap { min-width: 0; }
  .title { font-size: 15px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .sub { font-size: 12px; color: var(--muted); display: flex; align-items: center; gap: 8px; margin-top: 2px; }
  .dot { width: 8px; height: 8px; border-radius: 50%; background: #ff5555; display: inline-block; }
  .dot.on { background: #22c55e; box-shadow: 0 0 8px #22c55e; }
  .top-btns { display: flex; gap: 8px; flex-shrink: 0; }
  button, a.btn {
    text-decoration: none; display: inline-flex; align-items: center;
    background: rgba(255,255,255,0.08); color: var(--text); border: 1px solid var(--border);
    padding: 8px 12px; border-radius: 10px; font-size: 13px; font-weight: 500; cursor: pointer;
    transition: transform .1s, background .15s;
  }
  button:hover, a.btn:hover { background: rgba(255,255,255,0.14); }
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
      <p><b>__TITLE__</b><br/>Apna naam daalo aur Join dabao — dono ka player exact sync ho jayega.</p>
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
      <a href="/" class="btn">Library</a>
      <button id="copyBtn">Copy Link</button>
      <button id="resyncBtn" class="primary">Sync</button>
    </div>
  </header>

  <main>
    <section class="stage">
      <div class="video-box">
        <video id="player" controls playsinline preload="metadata" src="/media/__ROOM_ID__"></video>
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

  const myCid = Math.random().toString(36).slice(2, 10);
  let myName = localStorage.getItem("wp_name") || "";
  let joined = false;
  let lastSeq = -1;
  let lastMsgId = 0;
  let suppressUntil = 0;
  let seekDebounce = null;
  let polling = false;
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

  function suppress(ms = 1100) {
    suppressUntil = Math.max(suppressUntil, Date.now() + ms);
  }

  function isSuppressed() {
    return Date.now() < suppressUntil;
  }

  function applyState(st, reasonText = "") {
    if (!joined) return;
    suppress(1200);
    const targetPos = Math.max(0, Number(st.position) || 0);
    if (Math.abs((video.currentTime || 0) - targetPos) > 0.7) {
      try { video.currentTime = targetPos; } catch (_) {}
    }
    if (st.playing) {
      if (video.paused) video.play().catch(() => showToast("Play button dabao"));
    } else {
      if (!video.paused) video.pause();
    }
    togglePlayBtn.textContent = st.playing ? "Pause" : "Play";
    if (reasonText) showToast(reasonText);
  }

  function handleSyncData(data, forceApply = false) {
    connDot.classList.add("on");
    connText.textContent = "Synced Live";
    renderViewers(data.viewers || []);

    (data.messages || []).forEach((m) => {
      if (m.id > lastMsgId) {
        lastMsgId = m.id;
        addChat(m.name, m.text, m.sys);
      }
    });

    if (forceApply) {
      lastSeq = data.seq;
      applyState(data, `Synced at ${fmtTime(data.position)}`);
      return;
    }

    if (data.seq > lastSeq) {
      lastSeq = data.seq;
      if (data.last_sender !== myCid) {
        let label = "";
        if (data.last_action === "play") label = `${data.last_actor} ne Play kiya (${fmtTime(data.position)})`;
        else if (data.last_action === "pause") label = `${data.last_actor} ne Pause kiya (${fmtTime(data.position)})`;
        else if (data.last_action === "seek") label = `${data.last_actor} ne ${fmtTime(data.position)} par seek kiya`;
        applyState(data, label);
      }
      return;
    }

    // Auto drift guard
    if (!isSuppressed() && !video.seeking && video.readyState >= 2) {
      const drift = Math.abs((video.currentTime || 0) - data.position);
      const mismatch = data.playing ? video.paused : !video.paused;
      if (drift > 1.8 || mismatch) {
        applyState(data);
      }
    }
  }

  async function postAction(action, extra = {}) {
    try {
      const res = await fetch(`/api/sync/${ROOM_ID}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ cid: myCid, name: myName, action, since: lastMsgId, ...extra }),
      });
      if (!res.ok) return null;
      const data = await res.json();
      if (action === "play" || action === "pause" || action === "seek") {
        lastSeq = Math.max(lastSeq, data.seq);
      }
      return data;
    } catch (_) {
      connDot.classList.remove("on");
      connText.textContent = "Reconnecting...";
      return null;
    }
  }

  async function pollLoop() {
    if (!joined || polling) return;
    polling = true;
    try {
      const q = new URLSearchParams({ cid: myCid, name: myName, since: String(lastMsgId) });
      const res = await fetch(`/api/sync/${ROOM_ID}?${q.toString()}`, { cache: "no-store" });
      if (res.ok) {
        const data = await res.json();
        handleSyncData(data, false);
      } else {
        connDot.classList.remove("on");
        connText.textContent = "Reconnecting...";
      }
    } catch (_) {
      connDot.classList.remove("on");
      connText.textContent = "Reconnecting...";
    } finally {
      polling = false;
    }
  }

  video.addEventListener("play", () => {
    togglePlayBtn.textContent = "Pause";
    if (!joined || isSuppressed()) return;
    postAction("play", { position: video.currentTime });
  });

  video.addEventListener("pause", () => {
    togglePlayBtn.textContent = "Play";
    if (!joined || isSuppressed() || video.seeking) return;
    postAction("pause", { position: video.currentTime });
  });

  video.addEventListener("seeked", () => {
    if (!joined || isSuppressed()) return;
    clearTimeout(seekDebounce);
    seekDebounce = setTimeout(() => {
      postAction("seek", { position: video.currentTime, playing: !video.paused });
    }, 120);
  });

  video.addEventListener("timeupdate", () => {
    timeBadge.textContent = `${fmtTime(video.currentTime)} / ${fmtTime(video.duration)}`;
  });

  document.querySelectorAll("[data-jump]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const delta = Number(btn.dataset.jump);
      const next = Math.max(0, Math.min(video.duration || 1e9, (video.currentTime || 0) + delta));
      suppress(600);
      video.currentTime = next;
      postAction("seek", { position: next, playing: !video.paused });
      showToast(`Jumped to ${fmtTime(next)}`);
    });
  });

  togglePlayBtn.addEventListener("click", () => {
    if (video.paused) video.play().catch(() => {});
    else video.pause();
  });

  document.getElementById("resyncBtn").addEventListener("click", async () => {
    const q = new URLSearchParams({ cid: myCid, name: myName, since: String(lastMsgId) });
    const res = await fetch(`/api/sync/${ROOM_ID}?${q.toString()}`, { cache: "no-store" });
    if (res.ok) handleSyncData(await res.json(), true);
  });

  document.getElementById("copyBtn").addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(location.href);
      showToast("Room link copy ho gaya!");
    } catch (_) {
      prompt("Ye link dost ko bhej do:", location.href);
    }
  });

  chatForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const txt = chatInput.value.trim();
    if (!txt) return;
    chatInput.value = "";
    const data = await postAction("chat", { text: txt });
    if (data) handleSyncData(data, false);
  });

  joinBtn.addEventListener("click", async () => {
    myName = (nameInput.value.trim() || "Dost").slice(0, 20);
    localStorage.setItem("wp_name", myName);
    joined = true;
    joinOverlay.classList.add("hidden");
    suppress(1400);

    // Unlock mobile playback gesture
    video.play().then(() => video.pause()).catch(() => {});

    const initData = await postAction("join");
    if (initData) handleSyncData(initData, true);
    setInterval(pollLoop, 1000);
  });

  nameInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") joinBtn.click();
  });

  window.addEventListener("beforeunload", () => {
    if (!joined) return;
    const body = JSON.stringify({ cid: myCid, name: myName, action: "leave" });
    navigator.sendBeacon(`/api/sync/${ROOM_ID}`, new Blob([body], { type: "application/json" }));
  });
})();
</script>
</body>
</html>
"""


# ================= WEB & API HANDLERS =================
async def home_page_handler(_request: web.Request):
    return web.Response(
        text=HOME_HTML,
        content_type="text/html",
        headers={"Cache-Control": "no-store"},
    )


async def api_list_rooms(_request: web.Request):
    return web.json_response(
        {
            "free_disk": free_disk_gb(),
            "rooms": [r.to_dict() for r in reversed(list(rooms.values()))],
        },
        headers={"Cache-Control": "no-store"},
    )


async def api_delete_room(request: web.Request):
    room_id = request.match_info["room_id"]
    ok = await delete_room(room_id)
    if not ok:
        return web.Response(status=404, text="Room not found")
    return web.json_response({"ok": True})


async def api_upload_init(request: web.Request):
    data = await request.json()
    filename = str(data.get("filename") or "movie.mp4").strip()
    size = int(data.get("size") or 0)
    if size <= 0:
        return web.Response(status=400, text="Invalid file size")

    room_id = secrets.token_hex(4)
    await ensure_disk_space(size, keep_room_id=room_id)
    if free_disk_bytes() < size + (300 * 1024 * 1024):
        return web.Response(
            status=507,
            text=f"Server SSD par jagah kam hai (Free: {free_disk_gb()}). Purani movie delete karo.",
        )

    ext = safe_ext(filename)
    raw_path = STORAGE_DIR / f"{room_id}.raw{ext}"
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(raw_path, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        os.ftruncate(fd, size)
    finally:
        os.close(fd)

    room = MovieRoom(
        room_id=room_id,
        title=Path(filename).name[:70],
        raw_path=raw_path,
        total_bytes=size,
        done_bytes=0,
        status="uploading",
        status_text="Uploading 0%",
    )
    rooms[room_id] = room
    return web.json_response({"room_id": room_id})


def _pwrite_chunk_sync(path: Path, offset: int, data: bytes):
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        written = 0
        mv = memoryview(data)
        while written < len(data):
            n = os.pwrite(fd, mv[written:], offset + written)
            if n <= 0:
                raise OSError("Short disk write")
            written += n
    finally:
        os.close(fd)


async def api_upload_chunk(request: web.Request):
    room_id = request.match_info["room_id"]
    room = rooms.get(room_id)
    if not room or room.status != "uploading":
        return web.Response(status=404, text="Upload session not found")

    try:
        offset = int(request.query.get("offset", "0"))
    except ValueError:
        return web.Response(status=400, text="Invalid offset")

    cur_off = offset
    async for part in request.content.iter_chunked(512 * 1024):
        if not part:
            continue
        await asyncio.to_thread(_pwrite_chunk_sync, room.raw_path, cur_off, part)
        cur_off += len(part)
        room.done_bytes = max(room.done_bytes, cur_off)

    room.status_text = f"Uploading {room.progress_pct():.1f}%"
    return web.json_response({"ok": True, "done": room.done_bytes})


async def api_upload_finish(request: web.Request):
    room_id = request.match_info["room_id"]
    room = rooms.get(room_id)
    if not room:
        return web.Response(status=404, text="Room not found")

    room.done_bytes = room.total_bytes
    room.status = "optimizing"
    room.status_text = "Checking browser compatibility..."
    room.task = asyncio.create_task(optimize_for_browser(room))
    return web.json_response({"ok": True, "room_id": room_id})


async def api_import_url(request: web.Request):
    data = await request.json()
    raw_url = str(data.get("url") or "").strip()
    if not raw_url.startswith(("http://", "https://")):
        return web.Response(status=400, text="Valid http/https URL chahiye")

    clean_url = normalize_direct_url(raw_url)
    title = clean_url.split("/")[-1].split("?")[0] or "Direct Movie.mp4"
    room_id = secrets.token_hex(4)
    ext = safe_ext(title)
    room = MovieRoom(
        room_id=room_id,
        title=title[:70],
        raw_path=STORAGE_DIR / f"{room_id}.raw{ext}",
        status="downloading",
        status_text="Starting URL download...",
    )
    rooms[room_id] = room
    room.task = asyncio.create_task(download_http_to_storage(room, clean_url))
    return web.json_response({"ok": True, "room_id": room_id})


async def room_page_handler(request: web.Request):
    room_id = request.match_info["room_id"]
    room = rooms.get(room_id)
    if not room:
        return web.Response(
            status=404,
            content_type="text/html",
            text="<body style='background:#050505;color:#fff;font-family:sans-serif;display:grid;place-items:center;height:100vh'><div><h2>Room nahi mila ya delete ho chuka hai.</h2><p style='margin-top:10px'><a href='/' style='color:#2dd4ff'>Home Library par wapas jao</a></p></div></body>",
        )
    if room.status != "ready":
        return web.Response(
            status=200,
            content_type="text/html",
            text=f"<meta http-equiv='refresh' content='3'><body style='background:#050505;color:#fff;font-family:sans-serif;display:grid;place-items:center;height:100vh;text-align:center'><div><h2>{html.escape(room.title)}</h2><p style='color:#2dd4ff;margin-top:10px'>{html.escape(room.status_text)}</p><p style='color:#888;margin-top:8px;font-size:13px'>Page khud refresh ho jayega jaise hi movie ready hogi...</p></div></body>",
        )

    p = room.playable_path()
    size_str = format_size(p.stat().st_size if p and p.exists() else room.total_bytes)
    page = (
        PLAYER_HTML.replace("__TITLE__", html.escape(room.title))
        .replace("__SIZE__", html.escape(size_str))
        .replace("__ROOM_ID__", html.escape(room.room_id))
    )
    return web.Response(text=page, content_type="text/html", headers={"Cache-Control": "no-store"})


def _pread_range_sync(path: Path, start: int, length: int) -> bytes:
    fd = os.open(path, os.O_RDONLY)
    try:
        return os.pread(fd, length, start)
    finally:
        os.close(fd)


async def media_file_handler(request: web.Request):
    """
    4 MB capped 206 Partial Content streaming from local SSD.
    Vercel reverse proxy timeout-proof + browser me 0.1s instant seek!
    """
    room_id = request.match_info["room_id"]
    room = rooms.get(room_id)
    if not room:
        return web.Response(status=404, text="Movie not found")
    path = room.playable_path()
    if not path or not path.exists():
        return web.Response(status=404, text="Movie not ready yet")

    file_size = path.stat().st_size
    mime = "video/webm" if path.suffix.lower() == ".webm" else "video/mp4"

    if request.method == "HEAD":
        return web.Response(
            status=200,
            headers={
                "Content-Type": mime,
                "Accept-Ranges": "bytes",
                "Content-Length": str(file_size),
                "Cache-Control": "public, max-age=3600",
            },
        )

    range_header = request.headers.get("Range")
    start = 0
    end = min(file_size - 1, STREAM_RANGE_CAP - 1)

    if range_header:
        m = re.match(r"bytes=(\d+)-(\d*)", range_header)
        if m:
            start = int(m.group(1))
            req_end = min(int(m.group(2)), file_size - 1) if m.group(2) else (file_size - 1)
            if start >= file_size or start > req_end:
                return web.Response(
                    status=416, headers={"Content-Range": f"bytes */{file_size}"}
                )
            end = min(req_end, start + STREAM_RANGE_CAP - 1)

    length = end - start + 1
    data = await asyncio.to_thread(_pread_range_sync, path, start, length)
    actual_end = start + len(data) - 1

    return web.Response(
        status=206,
        body=data,
        headers={
            "Content-Type": mime,
            "Accept-Ranges": "bytes",
            "Content-Range": f"bytes {start}-{actual_end}/{file_size}",
            "Content-Length": str(len(data)),
            "Cache-Control": "public, max-age=3600",
        },
    )


def _room_sync_payload(room: MovieRoom, since_msg: int = 0) -> dict:
    return {
        "playing": room.playing,
        "position": round(room.live_position(), 3),
        "rate": room.rate,
        "seq": room.seq,
        "last_action": room.last_action,
        "last_actor": room.last_actor,
        "last_sender": room.last_sender,
        "viewers": room.viewer_names(),
        "messages": [m for m in room.chat_history if m["id"] > since_msg],
    }


async def api_sync_get(request: web.Request):
    room_id = request.match_info["room_id"]
    room = rooms.get(room_id)
    if not room:
        return web.Response(status=404, text="Room not found")

    cid = (request.query.get("cid") or "").strip()[:16]
    name = (request.query.get("name") or "Dost").strip()[:20] or "Dost"
    try:
        since_msg = int(request.query.get("since", "0"))
    except ValueError:
        since_msg = 0

    if cid:
        room.viewers[cid] = {"name": name, "seen": time.monotonic()}

    return web.json_response(
        _room_sync_payload(room, since_msg),
        headers={"Cache-Control": "no-store"},
    )


async def api_sync_post(request: web.Request):
    room_id = request.match_info["room_id"]
    room = rooms.get(room_id)
    if not room:
        return web.Response(status=404, text="Room not found")

    try:
        data = await request.json()
    except Exception:
        return web.Response(status=400, text="Invalid JSON")

    cid = str(data.get("cid") or "").strip()[:16]
    name = str(data.get("name") or "Dost").strip()[:20] or "Dost"
    action = str(data.get("action") or "").strip()
    since_msg = int(data.get("since") or 0)

    if action == "leave":
        if cid in room.viewers:
            left_name = room.viewers.pop(cid)["name"]
            room.add_chat("", f"{left_name} left", is_sys=True)
        return web.json_response({"ok": True})

    if cid:
        was_here = cid in room.viewers
        room.viewers[cid] = {"name": name, "seen": time.monotonic()}
        if action == "join" and not was_here:
            room.add_chat("", f"{name} joined", is_sys=True)

    if action in ("play", "pause", "seek"):
        pos = max(0.0, float(data.get("position", room.live_position())))
        room.position = pos
        room.updated_at = time.monotonic()
        if action == "play":
            room.playing = True
        elif action == "pause":
            room.playing = False
        elif "playing" in data:
            room.playing = bool(data["playing"])
        room.seq += 1
        room.last_action = action
        room.last_actor = name
        room.last_sender = cid
    elif action == "chat":
        txt = str(data.get("text") or "").strip()[:250]
        if txt:
            room.add_chat(name, txt, is_sys=False)

    return web.json_response(
        _room_sync_payload(room, since_msg),
        headers={"Cache-Control": "no-store"},
    )


# ================= TELEGRAM BOT HELPERS & COMMANDS =================
def build_room_reply(room: MovieRoom) -> tuple[str, InlineKeyboardMarkup | None]:
    base = get_public_base()
    link = f"{base}/room/{room.room_id}"
    text = (
        "<b>▸ ᴍᴏᴠɪᴇ sᴀᴠᴇᴅ &amp; ᴡᴀᴛᴄʜ ᴘᴀʀᴛʏ ʀᴇᴀᴅʏ</b>\n"
        f"<blockquote>"
        f"<b>◈ Movie :</b> <code>{html.escape(room.title)}</code>\n"
        f"<b>◈ Size :</b> <code>{format_size(room.total_bytes)}</code>\n"
        f"<b>◈ Status :</b> <code>{html.escape(room.status_text)}</code>\n"
        f"<b>◈ Watch Link :</b> <code>{html.escape(link)}</code>"
        f"</blockquote>\n"
        "<i>Ye link apne dost ko bhej do — koi bhi aage/peeche ya pause karega toh dono ka ek saath hoga!</i>"
    )
    kb = (
        InlineKeyboardMarkup(
            [
                [InlineKeyboardButton("🎬 Open Watch Party", url=link)],
                [InlineKeyboardButton("🌐 Open Website Library", url=base)],
            ]
        )
        if base.startswith("https://")
        else None
    )
    return text, kb


async def start_tg_save_job(target: Message, status_msg: Message):
    media = target.video or target.document
    if not media or not media.file_size:
        raise ValueError("Is message me koi valid MP4/MKV movie file nahi mili.")

    room_id = secrets.token_hex(4)
    await ensure_disk_space(media.file_size, keep_room_id=room_id)
    if free_disk_bytes() < media.file_size + (300 * 1024 * 1024):
        raise ValueError(f"SSD par jagah kam hai (Free: {free_disk_gb()}). Website se purani movie delete karo.")

    title = getattr(media, "file_name", None) or (
        target.caption.splitlines()[0] if target.caption else "Telegram Movie.mp4"
    )
    ext = safe_ext(title)
    room = MovieRoom(
        room_id=room_id,
        title=title[:70],
        raw_path=STORAGE_DIR / f"{room_id}.raw{ext}",
        total_bytes=media.file_size,
        status="downloading",
        status_text="Downloading from Telegram...",
    )
    rooms[room_id] = room
    room.task = asyncio.create_task(download_tg_to_storage(room, target, notify_msg=status_msg))


@bot.on_message(filters.command(["start", "help", "site", "web"], prefixes=["/", "!"], case_sensitive=False))
async def start_command(_, message: Message):
    base = get_public_base()
    kb = (
        InlineKeyboardMarkup([[InlineKeyboardButton("🌐 Open Movie Website", url=base)]])
        if base.startswith("https://")
        else None
    )
    await message.reply(
        "<b>▸ ᴡᴀᴛᴄʜ ᴘᴀʀᴛʏ (ᴠᴇʀᴄᴇʟ ᴅᴏᴍᴀɪɴ + ɢɪᴛʜᴜʙ ʙᴀᴄᴋᴇɴᴅ)</b>\n"
        f"<blockquote>"
        f"<b>◈ Website :</b> <code>{html.escape(base)}</code>\n"
        f"<b>◈ Free SSD :</b> <code>{free_disk_gb()}</code>\n"
        f"<b>◈ Direct Upload :</b> Website kholo -> Movie upload karo -> Watch Together link dost ko bhejo\n"
        f"<b>◈ Telegram Se :</b> DM me movie forward karo ya <code>/watch &lt;link&gt;</code> bhejo\n"
        f"<b>◈ Commands :</b> <code>/site</code> | <code>/rooms</code> | <code>/setdomain</code> | <code>/status</code> | <code>/restart</code>"
        f"</blockquote>",
        reply_markup=kb,
    )


@bot.on_message(filters.command("setdomain", prefixes=["/", "!"], case_sensitive=False))
async def setdomain_command(_, message: Message):
    global vercel_domain
    if not is_owner(message.from_user.id if message.from_user else None):
        return await message.reply("<blockquote><code>Sirf Bot Owner use kar sakta hai.</code></blockquote>")
    if len(message.command) < 2 or not message.command[1].startswith("https://"):
        return await message.reply(
            f"<blockquote><code>Current: {html.escape(vercel_domain or 'Not Set')}\n\n"
            f"Usage: /setdomain https://your-project.vercel.app</code></blockquote>"
        )
    vercel_domain = message.command[1].strip().rstrip("/")
    await message.reply(
        f"<b>▸ ᴠᴇʀᴄᴇʟ ᴅᴏᴍᴀɪɴ sᴀᴠᴇᴅ</b>\n<blockquote><code>{html.escape(vercel_domain)}</code></blockquote>"
    )


@bot.on_message(filters.command(["watch", "play"], prefixes=["/", "!"], case_sensitive=False))
async def watch_command(_, message: Message):
    if not tunnel_url and not vercel_domain:
        return await message.reply("<blockquote><code>Backend tunnel start ho raha hai, 5s baad try karo.</code></blockquote>")

    status_msg = await message.reply("<blockquote><code>Storage me save karna start kar raha hoon...</code></blockquote>")
    try:
        if len(message.command) < 2:
            reply = message.reply_to_message
            if reply and (reply.video or reply.document):
                await start_tg_save_job(reply, status_msg)
            else:
                return await status_msg.edit(
                    "<blockquote><code>Usage:\n/watch https://t.me/channel/123\nya /watch https://direct-link.mp4\nya video par reply karke /watch likho.</code></blockquote>"
                )
        else:
            raw_link = message.command[1].strip()
            ch_id, msg_id = parse_tg_link(raw_link)
            if ch_id:
                target = await asyncio.wait_for(bot.get_messages(ch_id, msg_id), timeout=15.0)
                if not target or target.empty:
                    raise ValueError("Post nahi mili ya bot channel me Admin nahi hai.")
                await start_tg_save_job(target, status_msg)
            elif raw_link.startswith(("http://", "https://")):
                clean_url = normalize_direct_url(raw_link)
                title = clean_url.split("/")[-1].split("?")[0] or "Direct Movie.mp4"
                room_id = secrets.token_hex(4)
                room = MovieRoom(
                    room_id=room_id,
                    title=title[:70],
                    raw_path=STORAGE_DIR / f"{room_id}.raw{safe_ext(title)}",
                    status="downloading",
                    status_text="Downloading URL...",
                )
                rooms[room_id] = room
                room.task = asyncio.create_task(
                    download_http_to_storage(room, clean_url, notify_msg=status_msg)
                )
            else:
                raise ValueError("Sahi Telegram channel link ya direct HTTP URL do.")
    except Exception as e:
        await status_msg.edit(
            f"<b>▸ ᴇʀʀᴏʀ</b>\n<blockquote><code>{html.escape(str(e) or e.__class__.__name__)}</code></blockquote>"
        )


@bot.on_message(filters.private & (filters.video | filters.document))
async def dm_file_handler(_, message: Message):
    if not tunnel_url and not vercel_domain:
        return await message.reply("<blockquote><code>Backend tunnel ready ho raha hai, 5s baad forward karo.</code></blockquote>")
    status_msg = await message.reply("<blockquote><code>Movie receive ho gayi • SSD storage me save kar raha hoon...</code></blockquote>")
    try:
        await start_tg_save_job(message, status_msg)
    except Exception as e:
        await status_msg.edit(
            f"<b>▸ ᴇʀʀᴏʀ</b>\n<blockquote><code>{html.escape(str(e) or e.__class__.__name__)}</code></blockquote>"
        )


@bot.on_message(filters.command("rooms", prefixes=["/", "!"], case_sensitive=False))
async def rooms_command(_, message: Message):
    if not rooms:
        return await message.reply("<blockquote><code>Storage me abhi koi movie nahi hai. /site se upload karo!</code></blockquote>")
    base = get_public_base()
    lines = []
    for idx, r in enumerate(rooms.values(), 1):
        lines.append(
            f"<b>{idx}.</b> <code>{html.escape(r.title[:35])}</code> [{r.status_text}]\n"
            f"   └ <code>{base}/room/{r.room_id}</code>"
        )
    await message.reply("<b>▸ sᴀᴠᴇᴅ ᴍᴏᴠɪᴇs &amp; ʀᴏᴏᴍs</b>\n<blockquote>" + "\n".join(lines) + "</blockquote>")


@bot.on_message(filters.command("clearall", prefixes=["/", "!"], case_sensitive=False))
async def clearall_command(_, message: Message):
    if not is_owner(message.from_user.id if message.from_user else None):
        return await message.reply("<blockquote><code>Sirf Bot Owner use kar sakta hai.</code></blockquote>")
    for rid in list(rooms.keys()):
        await delete_room(rid)
    await message.reply("<blockquote><code>Website storage ki sabhi movies delete kar di gayi hain.</code></blockquote>")


@bot.on_message(filters.command("status", prefixes=["/", "!"], case_sensitive=False))
async def status_command(_, message: Message):
    uptime = format_uptime(int(time.monotonic() - BOOT_TIME))
    viewers = sum(len(r.viewer_names()) for r in rooms.values())
    await message.reply(
        "<b>▸ sʏsᴛᴇᴍ sᴛᴀᴛᴜs</b>\n"
        f"<blockquote>"
        f"<b>◈ Uptime :</b> <code>{uptime}</code>\n"
        f"<b>◈ Vercel Domain :</b> <code>{html.escape(vercel_domain or 'Not Set (/setdomain)')}</code>\n"
        f"<b>◈ Backend Tunnel :</b> <code>{html.escape(tunnel_url or 'Starting...')}</code>\n"
        f"<b>◈ Saved Movies :</b> <code>{len(rooms)}</code>\n"
        f"<b>◈ Watching Now :</b> <code>{viewers}</code>\n"
        f"<b>◈ Free SSD :</b> <code>{free_disk_gb()}</code>\n"
        f"<b>◈ GH Run ID :</b> <code>{GH_RUN_ID or 'Local'}</code>"
        f"</blockquote>"
    )


@bot.on_message(filters.command("restart", prefixes=["/", "!"], case_sensitive=False))
async def restart_command(_, message: Message):
    if not is_owner(message.from_user.id if message.from_user else None):
        return await message.reply("<blockquote><code>Sirf Bot Owner /restart use kar sakta hai.</code></blockquote>")
    await message.reply(
        "<b>▸ ᴄᴜʀʀᴇɴᴛ ᴀᴄᴛɪᴏɴ sᴛᴏᴘᴘɪɴɢ...</b>\n"
        "<blockquote><code>Auto-restart 15-30s me naya backend chala kar vercel.json khud update kar dega.</code></blockquote>"
    )
    asyncio.create_task(trigger_action_stop(1.2))


# ================= STARTUP =================
async def start_web_server() -> web.AppRunner:
    app = web.Application(client_max_size=UPLOAD_CHUNK_LIMIT_MB * 1024 * 1024)
    app.router.add_get("/", home_page_handler)
    app.router.add_get("/room/{room_id}", room_page_handler)
    app.router.add_get("/media/{room_id}", media_file_handler)
    app.router.add_get("/api/rooms", api_list_rooms)
    app.router.add_delete("/api/rooms/{room_id}", api_delete_room)
    app.router.add_post("/api/upload/init", api_upload_init)
    app.router.add_post("/api/upload/chunk/{room_id}", api_upload_chunk)
    app.router.add_post("/api/upload/finish/{room_id}", api_upload_finish)
    app.router.add_post("/api/import_url", api_import_url)
    app.router.add_get("/api/sync/{room_id}", api_sync_get)
    app.router.add_post("/api/sync/{room_id}", api_sync_post)

    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", SERVER_PORT)
    await site.start()
    return runner


async def register_commands():
    cmds = [
        BotCommand("site", "Apna Vercel Movie Website link kholein"),
        BotCommand("watch", "Telegram link ya direct URL ko storage me save karke room banayein"),
        BotCommand("rooms", "Saved movies aur unke Watch Party links dekhein"),
        BotCommand("setdomain", "Apna permanent Vercel domain set karein"),
        BotCommand("clearall", "Storage ki sabhi movies delete karein"),
        BotCommand("status", "Uptime, Vercel domain, tunnel aur free SSD dekhein"),
        BotCommand("restart", "Current Action band karke auto-restart karein"),
        BotCommand("help", "Usage guide dekhein"),
    ]
    with suppress(Exception):
        await bot.set_bot_commands(cmds)


async def main():
    shutil.rmtree(STORAGE_DIR, ignore_errors=True)
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)

    for sig in (signal.SIGINT, signal.SIGTERM):
        with suppress(NotImplementedError):
            loop.add_signal_handler(sig, stop_event.set)

    runner = await start_web_server()
    print(f"Watch Party Backend listening on 0.0.0.0:{SERVER_PORT}")

    await start_tunnel_manager()

    await bot.start()
    await register_commands()
    me = await bot.get_me()
    base = get_public_base()
    print(f"Bot online: @{me.username} | Public: {base} | Tunnel: {tunnel_url}")

    if OWNER_ID:
        kb = (
            InlineKeyboardMarkup([[InlineKeyboardButton("🌐 Open Movie Website", url=base)]])
            if base.startswith("https://")
            else None
        )
        with suppress(Exception):
            await bot.send_message(
                OWNER_ID,
                "<b>▸ ᴡᴀᴛᴄʜ ᴘᴀʀᴛʏ ʙᴀᴄᴋᴇɴᴅ ᴏɴʟɪɴᴇ</b>\n"
                f"<blockquote>"
                f"<b>◈ Website :</b> <code>{html.escape(base)}</code>\n"
                f"<b>◈ Tunnel :</b> <code>{html.escape(tunnel_url or 'Local')}</code>\n"
                f"<b>◈ Free SSD :</b> <code>{free_disk_gb()}</code>\n"
                f"<b>◈ Run ID :</b> <code>{GH_RUN_ID or 'Local'}</code>"
                f"</blockquote>\n"
                "<i>vercel.json auto-update ho gayi hai — 10s me Vercel domain live ho jayega!</i>",
                reply_markup=kb,
            )

    try:
        await stop_event.wait()
    finally:
        print("Shutting down cleanly...")
        for rid in list(rooms.keys()):
            await delete_room(rid)
        if tunnel_task and not tunnel_task.done():
            tunnel_task.cancel()
            with suppress(asyncio.CancelledError):
                await tunnel_task
        if tunnel_proc and tunnel_proc.returncode is None:
            with suppress(ProcessLookupError):
                tunnel_proc.terminate()
        shutil.rmtree(STORAGE_DIR, ignore_errors=True)
        await runner.cleanup()
        with suppress(Exception):
            await bot.stop()


if __name__ == "__main__":
    try:
        loop.run_until_complete(main())
    except KeyboardInterrupt:
        pass