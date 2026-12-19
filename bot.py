import asyncio
import base64
import html
import json
import math
import os
import random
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
from pyrogram.errors import FloodWait, MessageNotModified
from pyrogram.types import (
    BotCommand,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from ui import APP_HTML

# ================= CONFIG =================
API_ID = 37314366
API_HASH = "bd4c934697e7e91942ac911a5a287b46"
BOT_TOKEN = "9217689066:AAFE4YGyro0KHjshgsv5kNtjuhibnvwbY_o"

# Bot Owner ID (Admin buttons, /stopaction, /restart, /setdomain, /clearall sirf is ID par chalenge)
OWNER_ID = 9199947957

# Apna permanent Vercel domain yahan daal do (e.g. "https://movievcbot-bymm-phi.vercel.app")
VERCEL_DOMAIN = os.environ.get("VERCEL_DOMAIN", "").strip().rstrip("/")

# GitHub Actions env (auto-injected)
GH_TOKEN = (os.environ.get("GH_PAT") or os.environ.get("GITHUB_TOKEN") or "").strip()
GH_REPO = os.environ.get("GITHUB_REPOSITORY", "").strip()
GH_RUN_ID = os.environ.get("GITHUB_RUN_ID", "").strip()
GH_REF = os.environ.get("GITHUB_REF_NAME", "main").strip()

SERVER_PORT = int(os.environ.get("PORT", "8080"))
STORAGE_DIR = Path("/tmp/zubi_storage")
MIN_FREE_DISK_MB = 800
UPLOAD_CHUNK_LIMIT_MB = 6
STREAM_RANGE_CAP = 8 * 1024 * 1024   # 8 MB window (kam reconnects + 4G/Vercel proxy safe)
STREAM_WRITE_SIZE = 256 * 1024       # 256 KB live streaming chunks
CHUNK_TIMEOUT = 25.0
VIEWER_TTL_SEC = 45.0
GAME_ONLINE_TTL_SEC = 28.0
GAME_SEAT_EXPIRE_SEC = 300.0
RTC_PEER_TTL_SEC = 26.0              # WebRTC voice peer heartbeat timeout
# ==========================================

bot = Client(
    "zubi_watch_party",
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
reaper_task: asyncio.Task | None = None


# ================= MOVIE ROOM MODEL =================
@dataclass
class MovieRoom:
    room_id: str
    title: str
    raw_path: Path
    ready_path: Path | None = None
    total_bytes: int = 0
    done_bytes: int = 0
    duration: float = 0.0
    status: str = "uploading"
    status_text: str = "Starting..."
    created_at: float = field(default_factory=time.monotonic)
    last_activity: float = field(default_factory=time.monotonic)
    task: asyncio.Task | None = None
    # Multi-Audio Track State
    v_codec: str = ""
    pix_fmt: str = ""
    audio_tracks: list[dict] = field(default_factory=list)
    audio_index: int = 0
    audio_ver: int = 1
    switching_audio: bool = False
    track_paths: dict[int, Path] = field(default_factory=dict)
    audio_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    # 2-Way Sync State
    playing: bool = False
    position: float = 0.0
    updated_at: float = field(default_factory=time.monotonic)
    rate: float = 1.0
    seq: int = 0
    last_action: str = ""
    last_actor: str = ""
    last_sender: str = ""
    viewers: dict[str, dict] = field(default_factory=dict)
    chat_history: list[dict] = field(default_factory=list)
    msg_seq: int = 0
    reactions: list[dict] = field(default_factory=list)
    react_seq: int = 0

    def clamp_pos(self, pos: float) -> float:
        if not math.isfinite(pos) or pos < 0.0:
            return 0.0
        if self.duration > 0.0:
            return min(pos, self.duration)
        return pos

    def live_position(self) -> float:
        if self.playing:
            pos = self.position + (time.monotonic() - self.updated_at) * self.rate
            if self.duration > 0.0 and pos >= self.duration:
                self.position = self.duration
                self.playing = False
                self.updated_at = time.monotonic()
                return self.duration
            return self.clamp_pos(pos)
        return self.clamp_pos(self.position)

    def prune_viewers(self):
        now = time.monotonic()
        stale = [cid for cid, v in self.viewers.items() if (now - v["seen"]) > VIEWER_TTL_SEC]
        for cid in stale:
            name = self.viewers.pop(cid)["name"]
            self.add_chat("", f"{name} left the cozy room", is_sys=True)
        if self.playing and not self.viewers:
            self.position = self.live_position()
            self.playing = False
            self.updated_at = now

    def viewer_objects(self) -> list[dict]:
        self.prune_viewers()
        return [
            {"cid": cid, "name": v["name"], "avatar": v["avatar"], "speaking": v["speaking"]}
            for cid, v in self.viewers.items()
        ]

    def add_chat(self, name: str, text: str, avatar: str = "mimi", is_sys: bool = False):
        self.msg_seq += 1
        self.chat_history.append(
            {"id": self.msg_seq, "name": name, "avatar": avatar, "text": text, "sys": is_sys}
        )
        if len(self.chat_history) > 80:
            del self.chat_history[:-80]

    def add_reaction(self, sticker: str, sender: str):
        self.react_seq += 1
        self.reactions.append({"id": self.react_seq, "sticker": sticker, "sender": sender})
        if len(self.reactions) > 40:
            del self.reactions[:-40]

    def current_audio_label(self) -> str:
        if 0 <= self.audio_index < len(self.audio_tracks):
            return self.audio_tracks[self.audio_index]["label"]
        return "Default"

    def playable_path(self, track_idx: int | None = None) -> Path | None:
        idx = self.audio_index if track_idx is None else track_idx
        tp = self.track_paths.get(idx)
        if tp and tp.exists():
            return tp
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
            "audio_tracks": len(self.audio_tracks),
            "audio_label": self.current_audio_label(),
        }


# ================= MULTIPLAYER GAME ROOM MODEL (6 ZUBI GAMES) =================
GAME_META = {
    "ludo": ("Ludo", "🎲", 4),
    "chess": ("Chess", "♟️", 2),
    "carrom": ("Carrom", "🎯", 2),
    "snakes": ("Saanp Seedhi", "🐍", 4),
    "memory": ("Memory Match", "🃏", 2),
    "ttt": ("Tic-Tac-Toe", "🎀", 2),
}


def initial_game_state(gtype: str) -> dict:
    if gtype == "ttt":
        return {"board": [None] * 9, "turn": 0, "winner": None, "winLine": None, "scores": [0, 0], "round": 1}
    if gtype == "memory":
        keys = ["popcorn", "bow", "bunny", "cat", "bear", "duck", "sparkleHeart", "trophy"] * 2
        random.shuffle(keys)
        cards = [{"id": i, "key": k, "matched": False} for i, k in enumerate(keys)]
        return {"cards": cards, "open": [], "turn": 0, "scores": [0, 0], "winner": None}
    if gtype == "snakes":
        return {
            "positions": [1, 1, 1, 1],
            "dice": 1,
            "turn": 0,
            "winner": None,
            "note": "Roll 6 for a bonus turn!",
        }
    if gtype == "ludo":
        return {
            "tokens": [[-1, -1, -1, -1] for _ in range(4)],
            "dice": None,
            "phase": "roll",
            "turn": 0,
            "winner": None,
            "note": "Roll 6 to bring a pawn out!",
        }
    if gtype == "chess":
        board = [
            ["br", "bn", "bb", "bq", "bk", "bb", "bn", "br"],
            ["bp"] * 8,
            [None] * 8,
            [None] * 8,
            [None] * 8,
            [None] * 8,
            ["wp"] * 8,
            ["wr", "wn", "wb", "wq", "wk", "wb", "wn", "wr"],
        ]
        return {"board": board, "turn": 0, "winner": None, "last": None, "checkKing": None, "note": "White moves first"}
    if gtype == "carrom":
        coins = [{"x": 400, "y": 400, "r": 18, "color": "#FF4F9A", "type": "queen"}]
        for i in range(6):
            a = (i * math.pi) / 3
            coins.append(
                {
                    "x": round(400 + math.cos(a) * 38, 1),
                    "y": round(400 + math.sin(a) * 38, 1),
                    "r": 18,
                    "color": "#FFFDF5" if i % 2 == 0 else "#6D4C41",
                    "type": "w" if i % 2 == 0 else "b",
                }
            )
        for i in range(12):
            a = (i * math.pi) / 6
            coins.append(
                {
                    "x": round(400 + math.cos(a) * 75, 1),
                    "y": round(400 + math.sin(a) * 75, 1),
                    "r": 18,
                    "color": "#FFFDF5" if i % 2 == 0 else "#6D4C41",
                    "type": "w" if i % 2 == 0 else "b",
                }
            )
        return {"coins": coins, "scores": [0, 0], "turn": 0, "winner": None, "lastShot": None}
    return {"turn": 0, "winner": None}


@dataclass
class GameRoom:
    game_id: str
    gtype: str
    title: str
    emoji: str
    max_players: int
    state: dict
    created_at: float = field(default_factory=time.monotonic)
    last_activity: float = field(default_factory=time.monotonic)
    seq: int = 1
    seats: list[dict | None] = field(default_factory=list)
    chat: list[dict] = field(default_factory=list)
    msg_seq: int = 0
    reactions: list[dict] = field(default_factory=list)
    react_seq: int = 0

    def __post_init__(self):
        if not self.seats:
            self.seats = [None] * self.max_players

    def refresh_online(self):
        now = time.monotonic()
        for i, s in enumerate(self.seats):
            if s is None:
                continue
            age = now - s["seen"]
            s["online"] = age <= GAME_ONLINE_TTL_SEC
            if self.seq <= 1 and age > 45.0:
                self.seats[i] = None

    def find_seat(self, cid: str) -> int:
        for i, s in enumerate(self.seats):
            if s is not None and s["cid"] == cid:
                return i
        return -1

    def touch_player(self, cid: str, name: str, avatar: str) -> tuple[int, bool]:
        now = time.monotonic()
        self.last_activity = now
        self.refresh_online()

        existing = self.find_seat(cid)
        if existing >= 0:
            self.seats[existing]["name"] = name
            self.seats[existing]["avatar"] = avatar
            self.seats[existing]["seen"] = now
            self.seats[existing]["online"] = True
            return existing, False

        for i, s in enumerate(self.seats):
            if s is None:
                self.seats[i] = {"cid": cid, "name": name, "avatar": avatar, "seen": now, "online": True}
                return i, True

        for i, s in enumerate(self.seats):
            if s is not None and (now - s["seen"]) > GAME_SEAT_EXPIRE_SEC:
                self.seats[i] = {"cid": cid, "name": name, "avatar": avatar, "seen": now, "online": True}
                return i, True

        return -1, False

    def leave_player(self, cid: str):
        idx = self.find_seat(cid)
        if idx >= 0 and self.seats[idx] is not None:
            name = self.seats[idx]["name"]
            if self.seq <= 1:
                self.seats[idx] = None
            else:
                self.seats[idx]["online"] = False
                self.seats[idx]["seen"] = time.monotonic() - GAME_ONLINE_TTL_SEC - 1.0
            self.add_chat("", f"{name} left the table", is_sys=True)

    def seated_list(self) -> list[dict]:
        self.refresh_online()
        out = []
        for idx, s in enumerate(self.seats):
            if s is not None:
                out.append(
                    {
                        "seat": idx,
                        "cid": s["cid"],
                        "name": s["name"],
                        "avatar": s["avatar"],
                        "online": s["online"],
                    }
                )
        return out

    def add_chat(self, name: str, text: str, avatar: str = "mimi", is_sys: bool = False):
        self.msg_seq += 1
        self.chat.append(
            {"id": self.msg_seq, "name": name, "avatar": avatar, "text": text, "sys": is_sys}
        )
        if len(self.chat) > 60:
            del self.chat[:-60]

    def add_reaction(self, sticker: str, sender: str):
        self.react_seq += 1
        self.reactions.append({"id": self.react_seq, "sticker": sticker, "sender": sender})
        if len(self.reactions) > 40:
            del self.reactions[:-40]

    def summary(self) -> dict:
        plist = self.seated_list()
        online_cnt = sum(1 for p in plist if p["online"])
        return {
            "game_id": self.game_id,
            "type": self.gtype,
            "title": self.title,
            "emoji": self.emoji,
            "max_players": self.max_players,
            "players": online_cnt if online_cnt else len(plist),
            "player_names": [p["name"] for p in plist],
        }


# ================= REAL-TIME WEBRTC VOICE SIGNALING STORE =================
@dataclass
class VoiceChannel:
    channel_id: str
    peers: dict[str, dict] = field(default_factory=dict)       # cid -> {name, avatar, mic_on, seen}
    signals: dict[str, list[dict]] = field(default_factory=dict)  # target_cid -> [{from, type, data}]
    last_activity: float = field(default_factory=time.monotonic)

    def prune_stale(self):
        now = time.monotonic()
        stale = [cid for cid, p in self.peers.items() if (now - p["seen"]) > RTC_PEER_TTL_SEC]
        for cid in stale:
            self.peers.pop(cid, None)
            self.signals.pop(cid, None)
            for other_cid in list(self.peers.keys()):
                self.push_signal(other_cid, cid, "bye", None)

    def push_signal(self, to_cid: str, from_cid: str, sig_type: str, data):
        if to_cid not in self.peers:
            return
        q = self.signals.setdefault(to_cid, [])
        q.append({"from": from_cid, "type": sig_type, "data": data})
        if len(q) > 80:
            del q[:-80]

    def pop_signals(self, cid: str) -> list[dict]:
        return self.signals.pop(cid, [])

    def peer_list(self) -> list[dict]:
        self.prune_stale()
        return [
            {"cid": c, "name": p["name"], "avatar": p["avatar"], "mic_on": p["mic_on"]}
            for c, p in self.peers.items()
        ]


rooms: OrderedDict[str, MovieRoom] = OrderedDict()
game_rooms: OrderedDict[str, GameRoom] = OrderedDict()
rtc_channels: dict[str, VoiceChannel] = {}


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


def create_game_room(gtype: str) -> GameRoom:
    if gtype not in GAME_META:
        gtype = "ludo"
    title, emoji, max_p = GAME_META[gtype]
    gid = secrets.token_hex(3)
    gr = GameRoom(
        game_id=gid,
        gtype=gtype,
        title=title,
        emoji=emoji,
        max_players=max_p,
        state=initial_game_state(gtype),
    )
    game_rooms[gid] = gr
    while len(game_rooms) > 15:
        game_rooms.popitem(last=False)
    return gr


async def delete_room(room_id: str) -> bool:
    room = rooms.pop(room_id, None)
    rtc_channels.pop(f"m_{room_id}", None)
    if not room:
        return False
    if room.task and not room.task.done():
        room.task.cancel()
        with suppress(asyncio.CancelledError):
            await room.task
    paths = [room.raw_path, room.ready_path, *room.track_paths.values()]
    for p in paths:
        if p:
            with suppress(FileNotFoundError, OSError):
                p.unlink()
    for tmp in STORAGE_DIR.glob(f"{room.room_id}.*.tmp.mp4"):
        with suppress(FileNotFoundError, OSError):
            tmp.unlink()
    return True


async def ensure_disk_space(needed_bytes: int, keep_room_id: str | None = None):
    min_free = (MIN_FREE_DISK_MB * 1024 * 1024) + max(0, needed_bytes)
    if free_disk_bytes() >= min_free:
        return
    now = time.monotonic()
    for rid in list(rooms.keys()):
        if free_disk_bytes() >= min_free:
            break
        if rid == keep_room_id:
            continue
        r = rooms.get(rid)
        if not r:
            continue
        r.prune_viewers()
        abandoned_upload = r.status == "uploading" and (now - r.last_activity) > 900.0
        if (len(r.viewers) == 0 and r.status in ("ready", "error")) or abandoned_upload:
            await delete_room(rid)


async def cleanup_reaper_loop():
    while not stop_event.is_set():
        await asyncio.sleep(300.0)
        now = time.monotonic()
        for rid, r in list(rooms.items()):
            r.prune_viewers()
            if r.status == "uploading" and (now - r.last_activity) > 1500.0:
                await delete_room(rid)
        for gid, g in list(game_rooms.items()):
            g.refresh_online()
            if not any(s and s["online"] for s in g.seats) and (now - g.last_activity) > 7200.0:
                game_rooms.pop(gid, None)
                rtc_channels.pop(f"g_{gid}", None)
        for ch_id, ch in list(rtc_channels.items()):
            ch.prune_stale()
            if not ch.peers and (now - ch.last_activity) > 600.0:
                rtc_channels.pop(ch_id, None)


async def trigger_action_stop(delay: float = 1.2):
    await asyncio.sleep(delay)
    guard = threading.Timer(10.0, os._exit, args=(0,))
    guard.daemon = True
    guard.start()
    stop_event.set()


# ================= AUTO UPDATE VERCEL.JSON ON GITHUB =================
async def push_vercel_rewrite(new_tunnel_url: str) -> bool:
    if not GH_TOKEN or not GH_REPO or not new_tunnel_url.startswith("https://"):
        return False
    api_url = f"https://api.github.com/repos/{GH_REPO}/contents/vercel.json"
    headers = {
        "Authorization": f"Bearer {GH_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    config_obj = {
        "rewrites": [{"source": "/(.*)", "destination": f"{new_tunnel_url.rstrip('/')}/$1"}]
    }
    encoded = base64.b64encode((json.dumps(config_obj, indent=2) + "\n").encode()).decode("ascii")
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as session:
            sha = None
            async with session.get(api_url, headers=headers, params={"ref": GH_REF}) as resp:
                if resp.status == 200:
                    sha = (await resp.json()).get("sha")
            payload = {
                "message": "Update live Zubi backend route",
                "content": encoded,
                "branch": GH_REF or "main",
            }
            if sha:
                payload["sha"] = sha
            async with session.put(api_url, headers=headers, json=payload) as resp:
                if resp.status in (200, 201):
                    print(f"[VERCEL] vercel.json updated -> {new_tunnel_url}")
                    return True
                return False
    except Exception as exc:
        print(f"[VERCEL] Update error: {exc}")
        return False


# ================= FFPROBE + MULTI-AUDIO MP4 ENGINE =================
LANG_MAP = {
    "hin": "Hindi", "hi": "Hindi",
    "eng": "English", "en": "English",
    "tam": "Tamil", "ta": "Tamil",
    "tel": "Telugu", "te": "Telugu",
    "mal": "Malayalam", "ml": "Malayalam",
    "kan": "Kannada", "kn": "Kannada",
    "ben": "Bengali", "bn": "Bengali",
    "mar": "Marathi", "mr": "Marathi",
    "pun": "Punjabi", "pa": "Punjabi",
    "urd": "Urdu", "ur": "Urdu",
    "jpn": "Japanese", "ja": "Japanese",
    "kor": "Korean", "ko": "Korean",
    "spa": "Spanish", "es": "Spanish",
    "fre": "French", "fra": "French", "fr": "French",
    "und": "Audio",
}


async def probe_media_info(path: Path) -> dict:
    proc = await asyncio.create_subprocess_exec(
        "ffprobe", "-v", "quiet", "-print_format", "json", "-show_streams", "-show_format", str(path),
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=20.0)
    except asyncio.TimeoutError:
        with suppress(ProcessLookupError):
            proc.kill()
        return {"v_codec": "", "pix_fmt": "", "duration": 0.0, "audio_tracks": []}
    if proc.returncode != 0 or not stdout:
        return {"v_codec": "", "pix_fmt": "", "duration": 0.0, "audio_tracks": []}
    try:
        data = json.loads(stdout.decode("utf-8", errors="ignore"))
    except json.JSONDecodeError:
        return {"v_codec": "", "pix_fmt": "", "duration": 0.0, "audio_tracks": []}

    streams = data.get("streams", [])
    fmt = data.get("format") or {}
    dur = 0.0
    if fmt.get("duration"):
        with suppress(ValueError, TypeError):
            d_val = float(fmt["duration"])
            if math.isfinite(d_val) and d_val > 0:
                dur = d_val

    v = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_streams = [s for s in streams if s.get("codec_type") == "audio"]

    tracks = []
    for idx, s in enumerate(a_streams):
        tags = s.get("tags") or {}
        raw_lang = (tags.get("language") or "").strip().lower()
        lang_name = LANG_MAP.get(raw_lang, raw_lang.upper() if raw_lang else "")
        title = (tags.get("title") or "").strip()
        codec = (s.get("codec_name") or "").lower()
        ch = int(s.get("channels") or 2)
        ch_lbl = "5.1" if ch >= 6 else ("Stereo" if ch == 2 else f"{ch}ch")

        if title and lang_name and lang_name.lower() not in title.lower():
            base_lbl = f"{lang_name} • {title[:16]}"
        elif title:
            base_lbl = title[:22]
        elif lang_name and lang_name != "Audio":
            base_lbl = lang_name
        else:
            base_lbl = f"Track {idx + 1}"

        tracks.append({"index": idx, "label": f"{base_lbl} ({ch_lbl})", "codec": codec, "channels": ch})

    return {
        "v_codec": (v or {}).get("codec_name", ""),
        "pix_fmt": (v or {}).get("pix_fmt", ""),
        "duration": dur,
        "audio_tracks": tracks,
    }


async def build_track_mp4(room: MovieRoom, track_idx: int) -> Path:
    existing = room.track_paths.get(track_idx)
    if existing and existing.exists():
        return existing

    if not room.raw_path.exists():
        if room.ready_path and room.ready_path.exists():
            return room.ready_path
        raise FileNotFoundError("Original source file disk par nahi hai.")

    ext = room.raw_path.suffix.lower()
    is_h264 = room.v_codec == "h264" and room.pix_fmt in ("yuv420p", "yuvj420p", "")
    track_meta = room.audio_tracks[track_idx] if track_idx < len(room.audio_tracks) else {}
    a_codec = track_meta.get("codec", "")
    a_ch = int(track_meta.get("channels") or 2)
    is_stereo_ok = a_codec in ("aac", "mp3", "") and a_ch <= 2

    if len(room.audio_tracks) <= 1 and ext in (".mp4", ".m4v") and is_h264 and is_stereo_ok:
        room.track_paths[track_idx] = room.raw_path
        return room.raw_path

    raw_size = room.raw_path.stat().st_size
    if free_disk_bytes() < raw_size + (400 * 1024 * 1024):
        await ensure_disk_space(raw_size + (400 * 1024 * 1024), keep_room_id=room.room_id)
    if free_disk_bytes() < raw_size + (300 * 1024 * 1024):
        room.track_paths[track_idx] = room.raw_path
        return room.raw_path

    tmp_out = STORAGE_DIR / f"{room.room_id}.t{track_idx}.tmp.mp4"
    final_out = STORAGE_DIR / f"{room.room_id}.t{track_idx}.mp4"
    audio_map = f"0:a:{track_idx}?"

    if is_h264:
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-fflags", "+genpts+discardcorrupt", "-err_detect", "ignore_err",
            "-i", str(room.raw_path), "-map", "0:v:0", "-map", audio_map,
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-ar", "48000",
            "-af", "aresample=async=1:first_pts=0", "-avoid_negative_ts", "make_zero",
            "-video_track_timescale", "90000", "-max_muxing_queue_size", "4096",
            "-movflags", "+faststart", str(tmp_out),
        ]
    else:
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-fflags", "+genpts+discardcorrupt", "-err_detect", "ignore_err",
            "-i", str(room.raw_path), "-map", "0:v:0", "-map", audio_map,
            "-vf", "scale=-2:'min(1080,trunc(ih/2)*2)'",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23", "-pix_fmt", "yuv420p", "-threads", "4",
            "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-ar", "48000",
            "-af", "aresample=async=1:first_pts=0", "-avoid_negative_ts", "make_zero",
            "-max_muxing_queue_size", "4096", "-movflags", "+faststart", str(tmp_out),
        ]

    proc = await asyncio.create_subprocess_exec(
        *cmd, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE
    )
    await proc.communicate()

    if proc.returncode == 0 and tmp_out.exists() and tmp_out.stat().st_size > 0:
        os.replace(tmp_out, final_out)
        room.track_paths[track_idx] = final_out
        return final_out

    with suppress(FileNotFoundError, OSError):
        tmp_out.unlink()
    room.track_paths[track_idx] = room.raw_path
    return room.raw_path


async def optimize_for_browser(room: MovieRoom, notify_msg: Message | None = None):
    try:
        if not room.raw_path.exists():
            room.status = "error"
            room.status_text = "File save nahi hui."
            return

        room.status = "optimizing"
        room.status_text = "Detecting video & audio tracks..."
        info = await probe_media_info(room.raw_path)
        room.v_codec = info["v_codec"]
        room.pix_fmt = info["pix_fmt"]
        room.duration = info["duration"]
        room.audio_tracks = info["audio_tracks"]
        room.audio_index = 0

        track_cnt = len(room.audio_tracks)
        room.status_text = f"Fixing MP4 ({track_cnt} audio tracks)..." if track_cnt > 1 else "Preparing browser MP4..."

        async with room.audio_lock:
            out_path = await build_track_mp4(room, 0)
            room.ready_path = out_path
            room.total_bytes = out_path.stat().st_size
            room.done_bytes = room.total_bytes
            room.last_activity = time.monotonic()

            if track_cnt <= 1 and out_path != room.raw_path:
                with suppress(FileNotFoundError, OSError):
                    room.raw_path.unlink()

            room.status = "ready"
            room.status_text = "Ready"

        if notify_msg:
            text, kb = build_room_reply(room)
            with suppress(Exception):
                await notify_msg.edit(text, reply_markup=kb)
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        traceback.print_exc()
        room.status = "error"
        room.status_text = f"Error: {str(exc)[:80]}"
        if notify_msg:
            with suppress(Exception):
                await notify_msg.edit(f"<b>▸ ᴇʀʀᴏʀ</b>\n<blockquote><code>{html.escape(room.status_text)}</code></blockquote>")


async def switch_room_audio(room: MovieRoom, target_idx: int, actor: str = "Host") -> tuple[bool, str]:
    if not room.audio_tracks:
        return False, "Is movie me extra audio track nahi hai."
    if target_idx < 0 or target_idx >= len(room.audio_tracks):
        return False, f"1 se {len(room.audio_tracks)} ke beech track select karo."
    if target_idx == room.audio_index and target_idx in room.track_paths:
        return True, room.current_audio_label()

    async with room.audio_lock:
        room.switching_audio = True
        saved_pos = room.live_position()
        was_playing = room.playing
        room.position = saved_pos
        room.updated_at = time.monotonic()
        try:
            out_path = await build_track_mp4(room, target_idx)
            room.audio_index = target_idx
            room.ready_path = out_path
            room.audio_ver += 1
            room.position = saved_pos
            room.playing = was_playing
            room.updated_at = time.monotonic()
            room.seq += 1
            room.last_action = "audio"
            room.last_actor = actor
            room.last_sender = ""
            room.add_chat("", f"{actor} switched audio to {room.current_audio_label()}", is_sys=True)
            return True, room.current_audio_label()
        except Exception as exc:
            return False, str(exc)[:100]
        finally:
            room.switching_audio = False


# ================= BACKGROUND DOWNLOADERS (FLOODWAIT SAFE) =================
async def download_tg_to_storage(room: MovieRoom, target_msg: Message, notify_msg: Message | None):
    try:
        room.status = "downloading"
        room.status_text = "Downloading..."
        written, t0, last_edit, chunk_offset = 0, time.monotonic(), time.monotonic(), 0
        with open(room.raw_path, "wb") as f:
            while True:
                gen = bot.stream_media(target_msg, offset=chunk_offset)
                ait = gen.__aiter__()
                finished = False
                try:
                    while True:
                        try:
                            chunk = await asyncio.wait_for(ait.__anext__(), timeout=CHUNK_TIMEOUT)
                        except StopAsyncIteration:
                            finished = True
                            break
                        if not chunk:
                            finished = True
                            break
                        await asyncio.to_thread(f.write, chunk)
                        written += len(chunk)
                        chunk_offset += 1
                        room.done_bytes = written
                        room.last_activity = time.monotonic()

                        now = time.monotonic()
                        if now - last_edit >= 3.0:
                            last_edit = now
                            spd = written / max(1.0, now - t0) / (1024 * 1024)
                            room.status_text = f"Downloading {room.progress_pct():.0f}% ({spd:.1f} MB/s)"
                            if notify_msg:
                                with suppress(Exception):
                                    await notify_msg.edit(
                                        "<b>🎀 sᴀᴠɪɴɢ ᴛᴏ ᴢᴜʙɪ sᴛᴏʀᴀɢᴇ...</b>\n"
                                        f"<blockquote>"
                                        f"<b>◈ Movie :</b> <code>{html.escape(room.title)}</code>\n"
                                        f"<b>◈ Progress :</b> <code>{room.progress_pct():.1f}% ({format_size(written)} / {format_size(room.total_bytes)})</code>\n"
                                        f"<b>◈ Speed :</b> <code>{spd:.1f} MB/s</code>"
                                        f"</blockquote>"
                                    )
                except FloodWait as fw:
                    wait_s = min(int(fw.value) + 1, 20)
                    room.status_text = f"TG rate limit, resuming in {wait_s}s..."
                    await asyncio.sleep(wait_s)
                    continue
                finally:
                    with suppress(Exception):
                        await ait.aclose()
                if finished:
                    break
        await optimize_for_browser(room, notify_msg=notify_msg)
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        room.status = "error"
        room.status_text = f"TG Error: {str(exc)[:80]}"
        if notify_msg:
            with suppress(Exception):
                await notify_msg.edit(f"<b>▸ ᴇʀʀᴏʀ</b>\n<blockquote><code>{html.escape(room.status_text)}</code></blockquote>")


async def download_http_to_storage(room: MovieRoom, url: str, notify_msg: Message | None = None):
    try:
        room.status = "downloading"
        room.status_text = "Connecting..."
        timeout = aiohttp.ClientTimeout(total=None, sock_connect=20, sock_read=30)
        t0 = last_edit = time.monotonic()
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
                        room.last_activity = time.monotonic()
                        now = time.monotonic()
                        if now - last_edit >= 2.0:
                            last_edit = now
                            spd = written / max(1.0, now - t0) / (1024 * 1024)
                            pct = f"{room.progress_pct():.0f}%" if room.total_bytes else format_size(written)
                            room.status_text = f"Downloading {pct} ({spd:.1f} MB/s)"
                            if notify_msg:
                                with suppress(Exception):
                                    await notify_msg.edit(
                                        "<b>🎀 sᴀᴠɪɴɢ ᴜʀʟ ᴛᴏ ᴢᴜʙɪ...</b>\n"
                                        f"<blockquote><code>{html.escape(room.title)}</code>\n<code>{room.status_text}</code></blockquote>"
                                    )
        await optimize_for_browser(room, notify_msg=notify_msg)
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        room.status = "error"
        room.status_text = f"URL Error: {str(exc)[:80]}"
        if notify_msg:
            with suppress(Exception):
                await notify_msg.edit(f"<b>▸ ᴜʀʟ ᴇʀʀᴏʀ</b>\n<blockquote><code>{html.escape(room.status_text)}</code></blockquote>")


# ================= CLOUDFLARE TUNNEL =================
async def start_tunnel_manager():
    global tunnel_url, tunnel_proc, tunnel_task
    if not shutil.which("cloudflared"):
        return
    ready_event = asyncio.Event()

    async def _run_tunnel():
        global tunnel_url, tunnel_proc
        while not stop_event.is_set():
            proc = await asyncio.create_subprocess_exec(
                "cloudflared", "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{SERVER_PORT}",
                stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE,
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
                            was_existing = bool(tunnel_url)
                            tunnel_url = new_url
                            print(f"[TUNNEL] Zubi Backend: {tunnel_url}")
                            await push_vercel_rewrite(tunnel_url)
                            if was_existing and OWNER_ID and bot.is_connected:
                                with suppress(Exception):
                                    await bot.send_message(
                                        OWNER_ID,
                                        f"<b>🔄 ᴛᴜɴɴᴇʟ ʀᴇᴄᴏɴɴᴇᴄᴛᴇᴅ</b>\n<blockquote><code>{html.escape(tunnel_url)}</code>\n<code>vercel.json auto-updated (10s me live)</code></blockquote>",
                                    )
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


# ================= UNIFIED ZUBI SPA RENDERER =================
def serve_zubi_spa(init_mode: str = "home", init_id: str = "") -> web.Response:
    page = (
        APP_HTML.replace("__INIT_MODE__", html.escape(init_mode))
        .replace("__INIT_ID__", html.escape(init_id))
    )
    return web.Response(text=page, content_type="text/html", headers={"Cache-Control": "no-store"})


async def home_page_handler(_request: web.Request):
    return serve_zubi_spa("home", "")


async def games_lobby_handler(_request: web.Request):
    return serve_zubi_spa("games", "")


async def room_page_handler(request: web.Request):
    rid = request.match_info["room_id"]
    room = rooms.get(rid)
    if room and room.status != "ready":
        return web.Response(
            status=200,
            content_type="text/html",
            text=(
                "<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>"
                "<meta http-equiv='refresh' content='3'>"
                "<style>body{background:#FFFDF5;background-image:radial-gradient(#E6DEC9 1.5px,transparent 1.5px);background-size:18px 18px;color:#141414;font-family:sans-serif;display:grid;place-items:center;min-height:100dvh;margin:0;padding:16px}"
                ".box{background:#FFE169;border:2.5px solid #141414;border-radius:20px;box-shadow:4px 4px 0 #141414;padding:22px;max-width:360px;text-align:center}"
                ".pill{display:inline-block;background:#FF85B3;border:2px solid #141414;border-radius:999px;padding:3px 12px;font-weight:800;font-size:11px}</style></head>"
                f"<body><div class='box'><span class='pill'>PREPARING COZY ROOM</span>"
                f"<h2 style='margin:12px 0 6px;font-size:18px'>{html.escape(room.title)}</h2>"
                f"<p style='font-weight:700;font-size:13px'>{html.escape(room.status_text)}</p></div></body></html>"
            ),
        )
    return serve_zubi_spa("room", rid)


async def game_room_page_handler(request: web.Request):
    gid = request.match_info["game_id"]
    return serve_zubi_spa("game", gid)


# ================= WEBRTC VOICE SIGNALING HANDLERS =================
async def api_rtc_get(request: web.Request):
    ch_id = re.sub(r"[^a-zA-Z0-9_-]", "", request.match_info["channel_id"])[:32]
    cid = (request.query.get("cid") or "").strip()[:16]
    name = (request.query.get("name") or "Bestie").strip()[:18] or "Bestie"
    avatar = (request.query.get("avatar") or "mimi").strip()[:12]
    mic_on = request.query.get("mic_on", "0") == "1"

    ch = rtc_channels.get(ch_id)
    if not ch:
        ch = VoiceChannel(channel_id=ch_id)
        rtc_channels[ch_id] = ch

    now = time.monotonic()
    ch.last_activity = now
    if cid:
        if cid in ch.peers:
            ch.peers[cid]["name"] = name
            ch.peers[cid]["avatar"] = avatar
            ch.peers[cid]["mic_on"] = mic_on
            ch.peers[cid]["seen"] = now
        else:
            ch.peers[cid] = {"name": name, "avatar": avatar, "mic_on": mic_on, "seen": now}

    peers = ch.peer_list()
    sigs = ch.pop_signals(cid) if cid else []
    return web.json_response({"peers": peers, "signals": sigs}, headers={"Cache-Control": "no-store"})


async def api_rtc_post(request: web.Request):
    ch_id = re.sub(r"[^a-zA-Z0-9_-]", "", request.match_info["channel_id"])[:32]
    try:
        data = await request.json()
    except Exception:
        return web.Response(status=400, text="Invalid JSON")

    cid = str(data.get("cid") or "").strip()[:16]
    name = str(data.get("name") or "Bestie").strip()[:18] or "Bestie"
    avatar = str(data.get("avatar") or "mimi").strip()[:12]
    action = str(data.get("action") or "").strip()
    mic_on = bool(data.get("mic_on", False))

    if not cid:
        return web.Response(status=400, text="cid required")

    ch = rtc_channels.get(ch_id)
    if not ch:
        ch = VoiceChannel(channel_id=ch_id)
        rtc_channels[ch_id] = ch

    now = time.monotonic()
    ch.last_activity = now

    if action == "leave":
        ch.peers.pop(cid, None)
        ch.signals.pop(cid, None)
        for other_cid in list(ch.peers.keys()):
            ch.push_signal(other_cid, cid, "bye", None)
        return web.json_response({"ok": True})

    ch.peers[cid] = {"name": name, "avatar": avatar, "mic_on": mic_on, "seen": now}

    if action == "signal":
        to_cid = str(data.get("to") or "").strip()[:16]
        sig_type = str(data.get("sig_type") or "").strip()[:16]
        sig_data = data.get("data")
        if to_cid and sig_type:
            ch.push_signal(to_cid, cid, sig_type, sig_data)

    peers = ch.peer_list()
    sigs = ch.pop_signals(cid)
    return web.json_response({"peers": peers, "signals": sigs}, headers={"Cache-Control": "no-store"})


# ================= GAME API HANDLERS =================
async def api_list_games(_request: web.Request):
    return web.json_response(
        {"games": [g.summary() for g in reversed(list(game_rooms.values()))]},
        headers={"Cache-Control": "no-store"},
    )


async def api_create_game(request: web.Request):
    try:
        data = await request.json()
    except Exception:
        data = {}
    gtype = str(data.get("type") or "ludo").strip().lower()
    gr = create_game_room(gtype)
    return web.json_response({"game_id": gr.game_id, "type": gr.gtype, "title": gr.title})


async def api_delete_game(request: web.Request):
    gid = request.match_info["game_id"]
    if gid in game_rooms:
        game_rooms.pop(gid, None)
        rtc_channels.pop(f"g_{gid}", None)
        return web.json_response({"ok": True})
    return web.Response(status=404, text="Game not found")


def _game_payload(gr: GameRoom, since_msg: int = 0, since_react: int = 0, stale: bool = False) -> dict:
    return {
        "game_id": gr.game_id,
        "type": gr.gtype,
        "title": gr.title,
        "max_players": gr.max_players,
        "seq": gr.seq,
        "stale": stale,
        "state": gr.state,
        "players": gr.seated_list(),
        "messages": [m for m in gr.chat if m["id"] > since_msg],
        "reactions": [r for r in gr.reactions if r["id"] > since_react],
    }


async def api_game_sync_get(request: web.Request):
    gid = request.match_info["game_id"]
    gr = game_rooms.get(gid)
    if not gr:
        return web.Response(status=404, text="Game not found")
    cid = (request.query.get("cid") or "").strip()[:16]
    name = (request.query.get("name") or "Bestie").strip()[:18] or "Bestie"
    avatar = (request.query.get("avatar") or "mimi").strip()[:12]
    try:
        since_msg = int(request.query.get("since", "0"))
    except ValueError:
        since_msg = 0
    try:
        since_react = int(request.query.get("since_react", "0"))
    except ValueError:
        since_react = 0
    if cid:
        gr.touch_player(cid, name, avatar)
    return web.json_response(
        _game_payload(gr, since_msg, since_react), headers={"Cache-Control": "no-store"}
    )


async def api_game_sync_post(request: web.Request):
    gid = request.match_info["game_id"]
    gr = game_rooms.get(gid)
    if not gr:
        return web.Response(status=404, text="Game not found")
    try:
        data = await request.json()
    except Exception:
        return web.Response(status=400, text="Invalid JSON")

    cid = str(data.get("cid") or "").strip()[:16]
    name = str(data.get("name") or "Bestie").strip()[:18] or "Bestie"
    avatar = str(data.get("avatar") or "mimi").strip()[:12]
    action = str(data.get("action") or "").strip()
    since_msg = int(data.get("since") or 0)
    since_react = int(data.get("since_react") or 0)

    if action == "leave":
        if cid:
            gr.leave_player(cid)
        return web.json_response({"ok": True})

    seat_idx = -1
    if cid:
        seat_idx, added = gr.touch_player(cid, name, avatar)
        if action == "join" and added:
            gr.add_chat("", f"{name} joined the table", is_sys=True)

    stale = False
    if action == "state" and isinstance(data.get("state"), dict):
        base_seq = data.get("base_seq")
        if seat_idx < 0:
            stale = True
        elif base_seq is not None and int(base_seq) != gr.seq:
            stale = True
        else:
            gr.state = data["state"]
            gr.seq += 1
    elif action == "reset":
        if seat_idx >= 0:
            old_scores = gr.state.get("scores") if isinstance(gr.state, dict) else None
            old_round = gr.state.get("round", 1) if isinstance(gr.state, dict) else 1
            gr.state = initial_game_state(gr.gtype)
            if old_scores and "scores" in gr.state:
                gr.state["scores"] = old_scores
            if "round" in gr.state:
                gr.state["round"] = old_round + 1
            now = time.monotonic()
            for i, s in enumerate(gr.seats):
                if s is not None and (now - s["seen"]) > 120.0:
                    gr.seats[i] = None
            gr.seq += 1
            gr.add_chat("", f"{name} started a rematch", is_sys=True)
    elif action == "chat":
        txt = str(data.get("text") or "").strip()[:200]
        if txt:
            gr.add_chat(name, txt, avatar=avatar, is_sys=False)
    elif action == "react":
        stk = str(data.get("sticker") or "").strip()[:20]
        if stk:
            gr.add_reaction(stk, cid)

    return web.json_response(
        _game_payload(gr, since_msg, since_react, stale=stale), headers={"Cache-Control": "no-store"}
    )


# ================= MOVIE & AUDIO API HANDLERS =================
async def api_audio_get(request: web.Request):
    room = rooms.get(request.match_info["room_id"])
    if not room:
        return web.Response(status=404, text="Room not found")
    return web.json_response(
        {
            "audio_index": room.audio_index,
            "audio_ver": room.audio_ver,
            "label": room.current_audio_label(),
            "switching": room.switching_audio,
            "tracks": [{"index": t["index"], "label": t["label"]} for t in room.audio_tracks],
        },
        headers={"Cache-Control": "no-store"},
    )


async def api_audio_post(request: web.Request):
    room = rooms.get(request.match_info["room_id"])
    if not room:
        return web.Response(status=404, text="Room not found")
    try:
        data = await request.json()
        idx = int(data.get("index", 0))
        actor = str(data.get("actor") or "Bestie").strip()[:18]
    except Exception:
        return web.json_response({"ok": False, "error": "Invalid request"}, status=400)

    ok, msg = await switch_room_audio(room, idx, actor=actor)
    if not ok:
        return web.json_response({"ok": False, "error": msg}, status=400)
    return web.json_response(
        {
            "ok": True,
            "audio_index": room.audio_index,
            "audio_ver": room.audio_ver,
            "label": msg,
            "seq": room.seq,
            "position": round(room.live_position(), 3),
            "playing": room.playing,
        }
    )


async def api_list_rooms(_request: web.Request):
    return web.json_response(
        {"free_disk": free_disk_gb(), "rooms": [r.to_dict() for r in reversed(list(rooms.values()))]},
        headers={"Cache-Control": "no-store"},
    )


async def api_delete_room(request: web.Request):
    ok = await delete_room(request.match_info["room_id"])
    return web.json_response({"ok": True}) if ok else web.Response(status=404, text="Room not found")


async def api_upload_init(request: web.Request):
    try:
        data = await request.json()
    except Exception:
        return web.Response(status=400, text="Invalid JSON")
    filename = str(data.get("filename") or "movie.mp4").strip()
    size = int(data.get("size") or 0)
    if size <= 0:
        return web.Response(status=400, text="Invalid file size")
    room_id = secrets.token_hex(4)
    await ensure_disk_space(size, keep_room_id=room_id)
    if free_disk_bytes() < size + (300 * 1024 * 1024):
        return web.Response(status=507, text=f"SSD space low (Free: {free_disk_gb()}).")
    raw_path = STORAGE_DIR / f"{room_id}.raw{safe_ext(filename)}"
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(raw_path, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        os.ftruncate(fd, size)
    finally:
        os.close(fd)
    rooms[room_id] = MovieRoom(
        room_id=room_id, title=Path(filename).name[:70], raw_path=raw_path,
        total_bytes=size, status="uploading", status_text="Uploading 0%",
    )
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
    room = rooms.get(request.match_info["room_id"])
    if not room or room.status != "uploading":
        return web.Response(status=404, text="Upload session not found")
    try:
        offset = int(request.query.get("offset", "0"))
    except ValueError:
        return web.Response(status=400, text="Invalid offset")
    if offset < 0 or offset > room.total_bytes:
        return web.Response(status=400, text="Offset out of bounds")

    cur_off = offset
    async for part in request.content.iter_chunked(512 * 1024):
        if not part:
            continue
        await asyncio.to_thread(_pwrite_chunk_sync, room.raw_path, cur_off, part)
        cur_off += len(part)
        room.done_bytes = max(room.done_bytes, min(cur_off, room.total_bytes))
    room.last_activity = time.monotonic()
    room.status_text = f"Uploading {room.progress_pct():.0f}%"
    return web.json_response({"ok": True, "done": room.done_bytes})


async def api_upload_finish(request: web.Request):
    room = rooms.get(request.match_info["room_id"])
    if not room:
        return web.Response(status=404, text="Room not found")
    if room.status != "uploading":
        return web.json_response({"ok": True, "room_id": room.room_id})
    room.done_bytes = room.total_bytes
    room.status = "optimizing"
    room.status_text = "Optimizing..."
    room.last_activity = time.monotonic()
    room.task = asyncio.create_task(optimize_for_browser(room))
    return web.json_response({"ok": True, "room_id": room.room_id})


async def api_import_url(request: web.Request):
    try:
        data = await request.json()
    except Exception:
        return web.Response(status=400, text="Invalid JSON")
    raw_url = str(data.get("url") or "").strip()
    if not raw_url.startswith(("http://", "https://")):
        return web.Response(status=400, text="Valid http/https URL required")
    clean_url = normalize_direct_url(raw_url)
    title = clean_url.split("/")[-1].split("?")[0] or "Direct Movie.mp4"
    room_id = secrets.token_hex(4)
    room = MovieRoom(
        room_id=room_id, title=title[:70], raw_path=STORAGE_DIR / f"{room_id}.raw{safe_ext(title)}",
        status="downloading", status_text="Starting download...",
    )
    rooms[room_id] = room
    room.task = asyncio.create_task(download_http_to_storage(room, clean_url))
    return web.json_response({"ok": True, "room_id": room_id})


def _pread_fd_sync(fd: int, start: int, length: int) -> bytes:
    return os.pread(fd, length, start)


async def media_file_handler(request: web.Request):
    room = rooms.get(request.match_info["room_id"])
    if not room:
        return web.Response(status=404, text="Movie not found")

    raw_a = request.query.get("a")
    track_idx = int(raw_a) if (raw_a and raw_a.isdigit()) else None
    path = room.playable_path(track_idx=track_idx)
    if not path or not path.exists():
        return web.Response(status=404, text="Movie not ready")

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
    if not range_header:
        resp = web.StreamResponse(
            status=200,
            headers={
                "Content-Type": mime,
                "Accept-Ranges": "bytes",
                "Content-Length": str(file_size),
                "Cache-Control": "public, max-age=3600",
            },
        )
        start, total_len = 0, file_size
    else:
        m = re.match(r"bytes=(\d+)-(\d*)", range_header)
        if not m:
            return web.Response(status=416, headers={"Content-Range": f"bytes */{file_size}"})
        start = int(m.group(1))
        req_end = min(int(m.group(2)), file_size - 1) if m.group(2) else (file_size - 1)
        if start >= file_size or start > req_end:
            return web.Response(status=416, headers={"Content-Range": f"bytes */{file_size}"})
        end = min(req_end, start + STREAM_RANGE_CAP - 1)
        total_len = end - start + 1
        resp = web.StreamResponse(
            status=206,
            headers={
                "Content-Type": mime,
                "Accept-Ranges": "bytes",
                "Content-Range": f"bytes {start}-{end}/{file_size}",
                "Content-Length": str(total_len),
                "Cache-Control": "public, max-age=3600",
            },
        )

    await resp.prepare(request)
    fd = os.open(path, os.O_RDONLY)
    try:
        cur = start
        remaining = total_len
        while remaining > 0:
            to_read = min(STREAM_WRITE_SIZE, remaining)
            chunk = await asyncio.to_thread(_pread_fd_sync, fd, cur, to_read)
            if not chunk:
                break
            await resp.write(chunk)
            cur += len(chunk)
            remaining -= len(chunk)
    except Exception:
        pass
    finally:
        with suppress(OSError):
            os.close(fd)
    return resp


def _room_sync_payload(room: MovieRoom, since_msg: int = 0, since_react: int = 0) -> dict:
    return {
        "room_id": room.room_id,
        "title": room.title,
        "size_str": format_size(room.total_bytes),
        "status": room.status,
        "status_text": room.status_text,
        "playing": room.playing,
        "position": round(room.live_position(), 3),
        "duration": round(room.duration, 2),
        "rate": room.rate,
        "seq": room.seq,
        "last_action": room.last_action,
        "last_actor": room.last_actor,
        "last_sender": room.last_sender,
        "audio_index": room.audio_index,
        "audio_ver": room.audio_ver,
        "audio_label": room.current_audio_label(),
        "switching_audio": room.switching_audio,
        "audio_tracks": [{"index": t["index"], "label": t["label"]} for t in room.audio_tracks],
        "viewers": room.viewer_objects(),
        "messages": [m for m in room.chat_history if m["id"] > since_msg],
        "reactions": [r for r in room.reactions if r["id"] > since_react],
    }


async def api_sync_get(request: web.Request):
    room = rooms.get(request.match_info["room_id"])
    if not room:
        return web.Response(status=404, text="Room not found")
    cid = (request.query.get("cid") or "").strip()[:16]
    name = (request.query.get("name") or "Bestie").strip()[:18] or "Bestie"
    avatar = (request.query.get("avatar") or "mimi").strip()[:12]
    speaking = request.query.get("speaking", "0") == "1"
    try:
        since_msg = int(request.query.get("since", "0"))
    except ValueError:
        since_msg = 0
    try:
        since_react = int(request.query.get("since_react", "0"))
    except ValueError:
        since_react = 0
    if cid:
        room.viewers[cid] = {"name": name, "avatar": avatar, "speaking": speaking, "seen": time.monotonic()}
        room.last_activity = time.monotonic()
    return web.json_response(
        _room_sync_payload(room, since_msg, since_react), headers={"Cache-Control": "no-store"}
    )


async def api_sync_post(request: web.Request):
    room = rooms.get(request.match_info["room_id"])
    if not room:
        return web.Response(status=404, text="Room not found")
    try:
        data = await request.json()
    except Exception:
        return web.Response(status=400, text="Invalid JSON")

    cid = str(data.get("cid") or "").strip()[:16]
    name = str(data.get("name") or "Bestie").strip()[:18] or "Bestie"
    avatar = str(data.get("avatar") or "mimi").strip()[:12]
    speaking = bool(data.get("speaking", False))
    action = str(data.get("action") or "").strip()
    since_msg = int(data.get("since") or 0)
    since_react = int(data.get("since_react") or 0)

    if action == "leave":
        if cid in room.viewers:
            left = room.viewers.pop(cid)["name"]
            room.add_chat("", f"{left} left the cozy room", is_sys=True)
            if room.playing and not room.viewers:
                room.position = room.live_position()
                room.playing = False
                room.updated_at = time.monotonic()
        return web.json_response({"ok": True})

    if cid:
        was_here = cid in room.viewers
        room.viewers[cid] = {"name": name, "avatar": avatar, "speaking": speaking, "seen": time.monotonic()}
        room.last_activity = time.monotonic()
        if action == "join" and not was_here:
            room.add_chat("", f"{name} joined the cozy room", is_sys=True)

    if action in ("play", "pause", "seek"):
        try:
            raw_pos = float(data.get("position", room.live_position()))
        except (ValueError, TypeError):
            raw_pos = room.live_position()
        room.position = room.clamp_pos(raw_pos)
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
            room.add_chat(name, txt, avatar=avatar, is_sys=False)
    elif action == "react":
        stk = str(data.get("sticker") or "").strip()[:20]
        if stk:
            room.add_reaction(stk, cid)

    return web.json_response(
        _room_sync_payload(room, since_msg, since_react), headers={"Cache-Control": "no-store"}
    )


# ================= TELEGRAM BOT BUTTON DASHBOARD =================
def build_main_menu_kb() -> InlineKeyboardMarkup:
    base = get_public_base()
    rows = []
    if base.startswith("https://"):
        rows.append(
            [
                InlineKeyboardButton("🎀 Open Zubi Website", url=base),
                InlineKeyboardButton("🎮 Games Arcade", url=f"{base}/games"),
            ]
        )
    rows.extend(
        [
            [
                InlineKeyboardButton("🎬 Movie Rooms", callback_data="zb_rooms"),
                InlineKeyboardButton("🎲 Create Game", callback_data="zb_newgame"),
            ],
            [
                InlineKeyboardButton("🕹 Active Games", callback_data="zb_games"),
                InlineKeyboardButton("📊 System Status", callback_data="zb_status"),
            ],
            [
                InlineKeyboardButton("🗑 Clear Storage", callback_data="zb_clear_ask"),
                InlineKeyboardButton("🌐 Domain Info", callback_data="zb_domain"),
            ],
            [InlineKeyboardButton("🛑 Stop / Restart Action", callback_data="zb_stop_ask")],
        ]
    )
    return InlineKeyboardMarkup(rows)


def render_main_menu_text() -> str:
    base = get_public_base()
    m_viewers = sum(len(r.viewer_objects()) for r in rooms.values())
    g_players = sum(sum(1 for p in g.seated_list() if p["online"]) for g in game_rooms.values())
    return (
        "<b>🎀 ᴢᴜʙɪ • ᴄᴏᴢʏ ᴍᴏᴠɪᴇ &amp; ɢᴀᴍᴇs ᴘᴀɴᴇʟ</b>\n"
        f"<blockquote>"
        f"<b>◈ Website :</b> <code>{html.escape(base)}</code>\n"
        f"<b>◈ Free SSD :</b> <code>{free_disk_gb()}</code>\n"
        f"<b>◈ Movies :</b> <code>{len(rooms)} saved ({m_viewers} watching)</code>\n"
        f"<b>◈ Games :</b> <code>{len(game_rooms)} active ({g_players} playing)</code>\n"
        f"<b>◈ Voice Chat :</b> <code>WebRTC Live Mic Ready 🎙️</code>"
        f"</blockquote>\n"
        "<i>DM me seedha movie forward karo, ya niche buttons se sab kuch 1-tap me control karo!</i>"
    )


def render_rooms_panel() -> tuple[str, InlineKeyboardMarkup]:
    base = get_public_base()
    if not rooms:
        text = "<b>🎬 ᴍᴏᴠɪᴇ ʀᴏᴏᴍs</b>\n<blockquote><code>Abhi koi movie saved nahi hai.\nDM me movie forward karo ya website se upload karo!</code></blockquote>"
        return text, InlineKeyboardMarkup([[InlineKeyboardButton("◀️ Back", callback_data="zb_home")]])
    lines, rows = [], []
    for idx, r in enumerate(rooms.values(), 1):
        link = f"{base}/room/{r.room_id}"
        aud = f" • 🔊 {r.current_audio_label()}" if len(r.audio_tracks) > 1 else ""
        lines.append(f"<b>{idx}.</b> <code>{html.escape(r.title[:30])}</code> [{r.status_text}{aud}]\n   └ <code>{link}</code>")
        row = []
        if base.startswith("https://"):
            row.append(InlineKeyboardButton(f"▶ Open #{idx}", url=link))
        if len(r.audio_tracks) > 1:
            row.append(InlineKeyboardButton(f"🔊 Audio #{idx}", callback_data=f"zb_aud_{r.room_id}"))
        row.append(InlineKeyboardButton(f"🗑 #{idx}", callback_data=f"zb_delm_{r.room_id}"))
        rows.append(row)
    rows.append([InlineKeyboardButton("↻ Refresh", callback_data="zb_rooms"), InlineKeyboardButton("◀️ Back", callback_data="zb_home")])
    return "<b>🎬 ᴀᴄᴛɪᴠᴇ ᴢᴜʙɪ ᴍᴏᴠɪᴇ ʀᴏᴏᴍs</b>\n<blockquote>" + "\n".join(lines) + "</blockquote>", InlineKeyboardMarkup(rows)


def render_games_panel() -> tuple[str, InlineKeyboardMarkup]:
    base = get_public_base()
    if not game_rooms:
        text = "<b>🕹 ᴀᴄᴛɪᴠᴇ ɢᴀᴍᴇ ʀᴏᴏᴍs</b>\n<blockquote><code>Abhi koi active game room nahi hai.</code></blockquote>"
        kb = InlineKeyboardMarkup(
            [[InlineKeyboardButton("🎲 Create Game", callback_data="zb_newgame"), InlineKeyboardButton("◀️ Back", callback_data="zb_home")]]
        )
        return text, kb
    lines, rows = [], []
    for idx, g in enumerate(game_rooms.values(), 1):
        plist = g.seated_list()
        link = f"{base}/game/{g.game_id}"
        lines.append(f"<b>{idx}.</b> {g.emoji} <code>{g.title}</code> ({len(plist)}/{g.max_players})\n   └ <code>{link}</code>")
        r = []
        if base.startswith("https://"):
            r.append(InlineKeyboardButton(f"▶ Play #{idx}", url=link))
        r.append(InlineKeyboardButton(f"🗑 Del #{idx}", callback_data=f"zb_delg_{g.game_id}"))
        rows.append(r)
    rows.append([InlineKeyboardButton("↻ Refresh", callback_data="zb_games"), InlineKeyboardButton("◀️ Back", callback_data="zb_home")])
    return "<b>🕹 ᴀᴄᴛɪᴠᴇ ɢᴀᴍᴇ ʀᴏᴏᴍs</b>\n<blockquote>" + "\n".join(lines) + "</blockquote>", InlineKeyboardMarkup(rows)


def build_audio_menu(room: MovieRoom) -> tuple[str, InlineKeyboardMarkup]:
    lines, rows = [], []
    for t in room.audio_tracks:
        mark = "✅ " if t["index"] == room.audio_index else ""
        lines.append(f"<b>{t['index'] + 1}.</b> <code>{mark}{html.escape(t['label'])}</code>")
        rows.append(
            [
                InlineKeyboardButton(
                    f"{'✅ ' if t['index'] == room.audio_index else '🔊 '}{t['label']}",
                    callback_data=f"zb_seta_{room.room_id}_{t['index']}",
                )
            ]
        )
    if not lines:
        lines.append("<code>Is movie me sirf 1 default audio track hai.</code>")
    rows.append(
        [InlineKeyboardButton("◀️ Movie Rooms", callback_data="zb_rooms"), InlineKeyboardButton("📋 Panel", callback_data="zb_home")]
    )
    text = (
        f"<b>🔊 ᴀᴜᴅɪᴏ ᴛʀᴀᴄᴋs • {html.escape(room.title[:32])}</b>\n"
        f"<blockquote>" + "\n".join(lines) + "</blockquote>\n"
        "<i>Kisi bhi track par tap karo — 5-12s me change hokar player me live switch ho jayega!</i>"
    )
    return text, InlineKeyboardMarkup(rows)


def build_room_reply(room: MovieRoom) -> tuple[str, InlineKeyboardMarkup]:
    base = get_public_base()
    link = f"{base}/room/{room.room_id}"
    audio_info = (
        f"{room.current_audio_label()} ({len(room.audio_tracks)} tracks)"
        if len(room.audio_tracks) > 1
        else room.current_audio_label()
    )
    text = (
        "<b>🎀 ᴢᴜʙɪ ᴄᴏᴢʏ ʀᴏᴏᴍ ʀᴇᴀᴅʏ</b>\n"
        f"<blockquote>"
        f"<b>◈ Movie :</b> <code>{html.escape(room.title)}</code>\n"
        f"<b>◈ Size :</b> <code>{format_size(room.total_bytes)}</code>\n"
        f"<b>◈ Audio :</b> <code>{html.escape(audio_info)}</code>\n"
        f"<b>◈ Link :</b> <code>{html.escape(link)}</code>"
        f"</blockquote>\n"
        "<i>Link dost ko bhej do — live mic pe baat karte hue movie dekho &amp; sync karo!</i>"
    )
    rows = []
    if base.startswith("https://"):
        rows.append([InlineKeyboardButton("🎀 Open Cozy Room", url=link)])
    if len(room.audio_tracks) > 1:
        rows.append([InlineKeyboardButton("🔊 Change Audio Track", callback_data=f"zb_aud_{room.room_id}")])
    if base.startswith("https://"):
        rows.append([InlineKeyboardButton("🌐 Zubi Home", url=base), InlineKeyboardButton("🎮 Games", url=f"{base}/games")])
    rows.append([InlineKeyboardButton("📋 Control Panel", callback_data="zb_home")])
    return text, InlineKeyboardMarkup(rows)


async def start_tg_save_job(target: Message, status_msg: Message):
    media = target.video or target.document
    if not media or not media.file_size:
        raise ValueError("Is message me koi valid MP4/MKV movie file nahi mili.")
    room_id = secrets.token_hex(4)
    await ensure_disk_space(media.file_size, keep_room_id=room_id)
    if free_disk_bytes() < media.file_size + (300 * 1024 * 1024):
        raise ValueError(f"SSD par jagah kam hai (Free: {free_disk_gb()}). Clear Storage dabao.")
    title = getattr(media, "file_name", None) or (
        target.caption.splitlines()[0] if target.caption else "Zubi Movie.mp4"
    )
    room = MovieRoom(
        room_id=room_id, title=title[:70], raw_path=STORAGE_DIR / f"{room_id}.raw{safe_ext(title)}",
        total_bytes=media.file_size, status="downloading", status_text="Downloading...",
    )
    rooms[room_id] = room
    room.task = asyncio.create_task(download_tg_to_storage(room, target, notify_msg=status_msg))


# ================= BOT COMMANDS =================
@bot.on_message(filters.command(["start", "menu", "help", "site", "web"], prefixes=["/", "!"], case_sensitive=False))
async def start_command(_, message: Message):
    await message.reply(render_main_menu_text(), reply_markup=build_main_menu_kb())


@bot.on_message(filters.command("audio", prefixes=["/", "!"], case_sensitive=False))
async def audio_command(_, message: Message):
    if not rooms:
        return await message.reply("<blockquote><code>Abhi Zubi me koi saved movie nahi hai.</code></blockquote>")
    room = next(reversed(rooms.values()))
    if len(message.command) >= 2 and message.command[1].isdigit():
        pick = int(message.command[1]) - 1
        actor = message.from_user.first_name if message.from_user else "Host"
        wait_msg = await message.reply("<blockquote><code>🔊 Audio track switch kar raha hoon (5-12s)...</code></blockquote>")
        ok, info = await switch_room_audio(room, pick, actor=actor)
        if ok:
            text, kb = build_audio_menu(room)
            return await wait_msg.edit(f"<b>✅ Audio Switched: {html.escape(info)}</b>\n\n" + text, reply_markup=kb)
        return await wait_msg.edit(f"<blockquote><code>{html.escape(info)}</code></blockquote>")

    text, kb = build_audio_menu(room)
    await message.reply(text, reply_markup=kb)


@bot.on_message(filters.command("games", prefixes=["/", "!"], case_sensitive=False))
async def games_command(_, message: Message):
    kb = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🎲 Ludo", callback_data="zb_mk_ludo"), InlineKeyboardButton("♟️ Chess", callback_data="zb_mk_chess")],
            [InlineKeyboardButton("🎯 Carrom", callback_data="zb_mk_carrom"), InlineKeyboardButton("🐍 Saanp Seedhi", callback_data="zb_mk_snakes")],
            [InlineKeyboardButton("🃏 Memory Match", callback_data="zb_mk_memory"), InlineKeyboardButton("🎀 Tic-Tac-Toe", callback_data="zb_mk_ttt")],
            [InlineKeyboardButton("◀️ Back to Panel", callback_data="zb_home")],
        ]
    )
    await message.reply(
        "<b>🎮 ᴢᴜʙɪ ᴍᴜʟᴛɪᴘʟᴀʏᴇʀ ɢᴀᴍᴇs</b>\n<blockquote><code>Koi bhi game tap karo — turant shareable room link ban jayega!</code></blockquote>",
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
        f"<b>🎀 ᴠᴇʀᴄᴇʟ ᴅᴏᴍᴀɪɴ sᴀᴠᴇᴅ</b>\n<blockquote><code>{html.escape(vercel_domain)}</code></blockquote>",
        reply_markup=build_main_menu_kb(),
    )


@bot.on_message(filters.command(["watch", "play"], prefixes=["/", "!"], case_sensitive=False))
async def watch_command(_, message: Message):
    if not tunnel_url and not vercel_domain:
        return await message.reply("<blockquote><code>Zubi backend start ho raha hai, 5s baad try karo.</code></blockquote>")
    status_msg = await message.reply("<blockquote><code>Zubi storage me save kar raha hoon...</code></blockquote>")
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
                title = clean_url.split("/")[-1].split("?")[0] or "Zubi Movie.mp4"
                room_id = secrets.token_hex(4)
                room = MovieRoom(
                    room_id=room_id, title=title[:70], raw_path=STORAGE_DIR / f"{room_id}.raw{safe_ext(title)}",
                    status="downloading", status_text="Downloading URL...",
                )
                rooms[room_id] = room
                room.task = asyncio.create_task(download_http_to_storage(room, clean_url, notify_msg=status_msg))
            else:
                raise ValueError("Sahi Telegram channel link ya direct HTTP URL do.")
    except Exception as e:
        await status_msg.edit(f"<b>▸ ᴇʀʀᴏʀ</b>\n<blockquote><code>{html.escape(str(e) or e.__class__.__name__)}</code></blockquote>")


@bot.on_message(filters.private & (filters.video | filters.document))
async def dm_file_handler(_, message: Message):
    if not tunnel_url and not vercel_domain:
        return await message.reply("<blockquote><code>Zubi backend ready ho raha hai, 5s baad forward karo.</code></blockquote>")
    status_msg = await message.reply("<blockquote><code>Movie mil gayi • Zubi storage me save ho rahi hai...</code></blockquote>")
    try:
        await start_tg_save_job(message, status_msg)
    except Exception as e:
        await status_msg.edit(f"<b>▸ ᴇʀʀᴏʀ</b>\n<blockquote><code>{html.escape(str(e) or e.__class__.__name__)}</code></blockquote>")


@bot.on_message(filters.command(["stopaction", "restart", "off"], prefixes=["/", "!"], case_sensitive=False))
async def stop_action_command(_, message: Message):
    if not is_owner(message.from_user.id if message.from_user else None):
        return await message.reply("<blockquote><code>Sirf Bot Owner Action stop/restart kar sakta hai.</code></blockquote>")
    await message.reply(
        "<b>🛑 ᴄᴜʀʀᴇɴᴛ ᴀᴄᴛɪᴏɴ sᴛᴏᴘᴘɪɴɢ...</b>\n"
        "<blockquote><code>Abhi chal raha GitHub Action cleanly band ho raha hai.\n"
        "(Auto-restart active hone par 20-30s me fresh Zubi online aa jayega.)</code></blockquote>"
    )
    asyncio.create_task(trigger_action_stop(1.2))


@bot.on_message(filters.command("status", prefixes=["/", "!"], case_sensitive=False))
async def status_command(_, message: Message):
    uptime = format_uptime(int(time.monotonic() - BOOT_TIME))
    await message.reply(
        "<b>📊 ᴢᴜʙɪ sʏsᴛᴇᴍ sᴛᴀᴛᴜs</b>\n"
        f"<blockquote>"
        f"<b>◈ Uptime :</b> <code>{uptime}</code>\n"
        f"<b>◈ Vercel :</b> <code>{html.escape(vercel_domain or 'Not Set (/setdomain)')}</code>\n"
        f"<b>◈ Tunnel :</b> <code>{html.escape(tunnel_url or 'Starting...')}</code>\n"
        f"<b>◈ Movies :</b> <code>{len(rooms)} saved</code>\n"
        f"<b>◈ Games :</b> <code>{len(game_rooms)} active</code>\n"
        f"<b>◈ Voice Channels :</b> <code>{len(rtc_channels)} live</code>\n"
        f"<b>◈ Free SSD :</b> <code>{free_disk_gb()}</code>\n"
        f"<b>◈ Run ID :</b> <code>{GH_RUN_ID or 'Local'}</code>"
        f"</blockquote>",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ Back to Panel", callback_data="zb_home")]]),
    )


@bot.on_message(filters.command("clearall", prefixes=["/", "!"], case_sensitive=False))
async def clearall_command(_, message: Message):
    if not is_owner(message.from_user.id if message.from_user else None):
        return await message.reply("<blockquote><code>Sirf Bot Owner use kar sakta hai.</code></blockquote>")
    for rid in list(rooms.keys()):
        await delete_room(rid)
    game_rooms.clear()
    rtc_channels.clear()
    await message.reply("<blockquote><code>Sabhi saved movies aur game rooms clear ho gaye!</code></blockquote>", reply_markup=build_main_menu_kb())


# ================= INLINE BUTTON CALLBACKS =================
@bot.on_callback_query(filters.regex(r"^zb_"))
async def zubi_panel_callbacks(_, query: CallbackQuery):
    data = query.data
    uid = query.from_user.id if query.from_user else None
    actor = query.from_user.first_name if query.from_user else "Host"
    base = get_public_base()

    if data == "zb_home":
        with suppress(MessageNotModified):
            await query.message.edit_text(render_main_menu_text(), reply_markup=build_main_menu_kb())
        return await query.answer("Panel refreshed")

    if data == "zb_status":
        uptime = format_uptime(int(time.monotonic() - BOOT_TIME))
        text = (
            "<b>📊 ᴢᴜʙɪ sʏsᴛᴇᴍ sᴛᴀᴛᴜs</b>\n"
            f"<blockquote>"
            f"<b>◈ Uptime :</b> <code>{uptime}</code>\n"
            f"<b>◈ Vercel :</b> <code>{html.escape(vercel_domain or 'Not Set')}</code>\n"
            f"<b>◈ Tunnel :</b> <code>{html.escape(tunnel_url or 'Starting...')}</code>\n"
            f"<b>◈ Movies :</b> <code>{len(rooms)} saved</code>\n"
            f"<b>◈ Games :</b> <code>{len(game_rooms)} active</code>\n"
            f"<b>◈ Voice Channels :</b> <code>{len(rtc_channels)} live</code>\n"
            f"<b>◈ Free SSD :</b> <code>{free_disk_gb()}</code>\n"
            f"<b>◈ Run ID :</b> <code>{GH_RUN_ID or 'Local'}</code>"
            f"</blockquote>"
        )
        kb = InlineKeyboardMarkup(
            [[InlineKeyboardButton("↻ Refresh", callback_data="zb_status"), InlineKeyboardButton("◀️ Back", callback_data="zb_home")]]
        )
        with suppress(MessageNotModified):
            await query.message.edit_text(text, reply_markup=kb)
        return await query.answer()

    if data == "zb_domain":
        text = (
            "<b>🌐 ᴢᴜʙɪ ᴅᴏᴍᴀɪɴ &amp; ᴛᴜɴɴᴇʟ</b>\n"
            f"<blockquote>"
            f"<b>◈ Vercel Domain :</b> <code>{html.escape(vercel_domain or 'Not Set')}</code>\n"
            f"<b>◈ Live Tunnel :</b> <code>{html.escape(tunnel_url or 'Starting...')}</code>\n\n"
            f"Domain set karne ke liye bhejo:\n<code>/setdomain https://your-project.vercel.app</code>"
            f"</blockquote>"
        )
        with suppress(MessageNotModified):
            await query.message.edit_text(
                text, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ Back", callback_data="zb_home")]])
            )
        return await query.answer()

    if data == "zb_rooms":
        text, kb = render_rooms_panel()
        with suppress(MessageNotModified):
            await query.message.edit_text(text, reply_markup=kb)
        return await query.answer()

    if data.startswith("zb_aud_"):
        room = rooms.get(data[7:])
        if not room:
            return await query.answer("Movie room nahi mila.", show_alert=True)
        text, kb = build_audio_menu(room)
        with suppress(MessageNotModified):
            await query.message.edit_text(text, reply_markup=kb)
        return await query.answer()

    if data.startswith("zb_seta_"):
        parts = data.split("_")
        if len(parts) < 4:
            return await query.answer("Invalid track")
        rid, idx_str = parts[2], parts[3]
        room = rooms.get(rid)
        if not room or not idx_str.isdigit():
            return await query.answer("Room nahi mila.", show_alert=True)
        await query.answer("🔊 Switching audio track (5-12s)...")
        with suppress(MessageNotModified):
            await query.message.edit_text(
                f"<b>🔊 sᴡɪᴛᴄʜɪɴɢ ᴀᴜᴅɪᴏ...</b>\n<blockquote><code>{html.escape(room.title[:40])}\nNaya audio track prepare ho raha hai (5-12s)...</code></blockquote>"
            )
        ok, info = await switch_room_audio(room, int(idx_str), actor=actor)
        text, kb = build_audio_menu(room)
        prefix = f"<b>✅ Active Audio: {html.escape(info)}</b>\n\n" if ok else f"<b>⚠️ {html.escape(info)}</b>\n\n"
        with suppress(MessageNotModified):
            await query.message.edit_text(prefix + text, reply_markup=kb)
        return

    if data.startswith("zb_delm_"):
        if not is_owner(uid):
            return await query.answer("Sirf Owner delete kar sakta hai.", show_alert=True)
        await delete_room(data[8:])
        await query.answer("Movie deleted")
        text, kb = render_rooms_panel()
        with suppress(MessageNotModified):
            await query.message.edit_text(text, reply_markup=kb)
        return

    if data == "zb_newgame":
        kb = InlineKeyboardMarkup(
            [
                [InlineKeyboardButton("🎲 Ludo", callback_data="zb_mk_ludo"), InlineKeyboardButton("♟️ Chess", callback_data="zb_mk_chess")],
                [InlineKeyboardButton("🎯 Carrom", callback_data="zb_mk_carrom"), InlineKeyboardButton("🐍 Saanp Seedhi", callback_data="zb_mk_snakes")],
                [InlineKeyboardButton("🃏 Memory Match", callback_data="zb_mk_memory"), InlineKeyboardButton("🎀 Tic-Tac-Toe", callback_data="zb_mk_ttt")],
                [InlineKeyboardButton("◀️ Back to Panel", callback_data="zb_home")],
            ]
        )
        with suppress(MessageNotModified):
            await query.message.edit_text(
                "<b>🎲 ᴄʀᴇᴀᴛᴇ ᴍᴜʟᴛɪᴘʟᴀʏᴇʀ ɢᴀᴍᴇ</b>\n<blockquote><code>Konsa game khelna hai? 1 tap me room link ban jayega!</code></blockquote>",
                reply_markup=kb,
            )
        return await query.answer()

    if data.startswith("zb_mk_"):
        gr = create_game_room(data[6:])
        link = f"{base}/game/{gr.game_id}"
        text = (
            f"<b>{gr.emoji} {gr.title.upper()} ʀᴏᴏᴍ ʀᴇᴀᴅʏ</b>\n"
            f"<blockquote>"
            f"<b>◈ Room ID :</b> <code>#{gr.game_id}</code>\n"
            f"<b>◈ Players :</b> <code>Up to {gr.max_players}</code>\n"
            f"<b>◈ Link :</b> <code>{html.escape(link)}</code>"
            f"</blockquote>\n"
            "<i>Ye link apne dost ko bhej do aur live mic par baat karte hue khelo!</i>"
        )
        rows = []
        if base.startswith("https://"):
            rows.append([InlineKeyboardButton(f"{gr.emoji} Open {gr.title}", url=link)])
        rows.append([InlineKeyboardButton("🎲 Another Game", callback_data="zb_newgame"), InlineKeyboardButton("◀️ Panel", callback_data="zb_home")])
        with suppress(MessageNotModified):
            await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(rows))
        return await query.answer(f"{gr.title} room created!")

    if data == "zb_games":
        text, kb = render_games_panel()
        with suppress(MessageNotModified):
            await query.message.edit_text(text, reply_markup=kb)
        return await query.answer()

    if data.startswith("zb_delg_"):
        if not is_owner(uid):
            return await query.answer("Sirf Owner delete kar sakta hai.", show_alert=True)
        gid = data[8:]
        game_rooms.pop(gid, None)
        rtc_channels.pop(f"g_{gid}", None)
        await query.answer("Game room deleted")
        text, kb = render_games_panel()
        with suppress(MessageNotModified):
            await query.message.edit_text(text, reply_markup=kb)
        return

    if data == "zb_clear_ask":
        if not is_owner(uid):
            return await query.answer("Sirf Owner clear kar sakta hai.", show_alert=True)
        kb = InlineKeyboardMarkup(
            [[InlineKeyboardButton("✅ Yes, Clear All", callback_data="zb_clear_yes"), InlineKeyboardButton("✕ Cancel", callback_data="zb_home")]]
        )
        with suppress(MessageNotModified):
            await query.message.edit_text(
                "<b>🗑 ᴄʟᴇᴀʀ sᴛᴏʀᴀɢᴇ?</b>\n<blockquote><code>Sabhi saved movies aur active game rooms delete ho jayenge.</code></blockquote>",
                reply_markup=kb,
            )
        return await query.answer()

    if data == "zb_clear_yes":
        if not is_owner(uid):
            return await query.answer("Owner only.", show_alert=True)
        for rid in list(rooms.keys()):
            await delete_room(rid)
        game_rooms.clear()
        rtc_channels.clear()
        await query.answer("All movies & games cleared!")
        with suppress(MessageNotModified):
            await query.message.edit_text(render_main_menu_text(), reply_markup=build_main_menu_kb())
        return

    if data == "zb_stop_ask":
        if not is_owner(uid):
            return await query.answer("Sirf Owner Action stop kar sakta hai.", show_alert=True)
        kb = InlineKeyboardMarkup(
            [
                [InlineKeyboardButton("🛑 Confirm Stop Action", callback_data="zb_stop_yes")],
                [InlineKeyboardButton("◀️ Cancel", callback_data="zb_home")],
            ]
        )
        with suppress(MessageNotModified):
            await query.message.edit_text(
                "<b>🛑 sᴛᴏᴘ / ʀᴇsᴛᴀʀᴛ ɢɪᴛʜᴜʙ ᴀᴄᴛɪᴏɴ?</b>\n"
                "<blockquote><code>Current Action cleanly band ho jayega.\n"
                "Agar restart.yml ON hai toh 20-30s me fresh Zubi online aa jayega.</code></blockquote>",
                reply_markup=kb,
            )
        return await query.answer()

    if data == "zb_stop_yes":
        if not is_owner(uid):
            return await query.answer("Owner only.", show_alert=True)
        await query.answer("Stopping current GitHub Action...")
        with suppress(MessageNotModified):
            await query.message.edit_text(
                "<b>🛑 ᴀᴄᴛɪᴏɴ sᴛᴏᴘᴘɪɴɢ...</b>\n"
                "<blockquote><code>Current GitHub Action band kar diya gaya hai.</code></blockquote>"
            )
        asyncio.create_task(trigger_action_stop(1.2))
        return


# ================= STARTUP =================
async def start_web_server() -> web.AppRunner:
    app = web.Application(client_max_size=UPLOAD_CHUNK_LIMIT_MB * 1024 * 1024)
    # Unified Zubi SPA Pages
    app.router.add_get("/", home_page_handler)
    app.router.add_get("/room/{room_id}", room_page_handler)
    app.router.add_get("/games", games_lobby_handler)
    app.router.add_get("/game/{game_id}", game_room_page_handler)
    # Movie & Audio APIs
    app.router.add_get("/media/{room_id}", media_file_handler)
    app.router.add_get("/api/rooms", api_list_rooms)
    app.router.add_delete("/api/rooms/{room_id}", api_delete_room)
    app.router.add_post("/api/upload/init", api_upload_init)
    app.router.add_post("/api/upload/chunk/{room_id}", api_upload_chunk)
    app.router.add_post("/api/upload/finish/{room_id}", api_upload_finish)
    app.router.add_post("/api/import_url", api_import_url)
    app.router.add_get("/api/sync/{room_id}", api_sync_get)
    app.router.add_post("/api/sync/{room_id}", api_sync_post)
    app.router.add_get("/api/audio/{room_id}", api_audio_get)
    app.router.add_post("/api/audio/{room_id}", api_audio_post)
    # Multiplayer Games APIs
    app.router.add_get("/api/games", api_list_games)
    app.router.add_post("/api/games/create", api_create_game)
    app.router.add_delete("/api/games/{game_id}", api_delete_game)
    app.router.add_get("/api/games/{game_id}/sync", api_game_sync_get)
    app.router.add_post("/api/games/{game_id}/sync", api_game_sync_post)
    # Real-Time WebRTC Voice Chat Signaling
    app.router.add_get("/api/rtc/{channel_id}", api_rtc_get)
    app.router.add_post("/api/rtc/{channel_id}", api_rtc_post)

    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", SERVER_PORT)
    await site.start()
    return runner


async def register_commands():
    cmds = [
        BotCommand("start", "Zubi Button Control Panel kholein"),
        BotCommand("menu", "Zubi Control Panel buttons dekhein"),
        BotCommand("watch", "Telegram link ya direct URL ko Zubi me save karein"),
        BotCommand("audio", "Dual-audio movie ka audio track change karein"),
        BotCommand("games", "Ludo, Chess, Carrom, Saanp Seedhi, Memory & TTT"),
        BotCommand("setdomain", "Permanent Vercel domain set karein"),
        BotCommand("status", "Uptime, storage, voice aur active rooms dekhein"),
        BotCommand("clearall", "Sabhi movies aur game rooms clear karein"),
        BotCommand("stopaction", "Current GitHub Action band/restart karein"),
    ]
    with suppress(Exception):
        await bot.set_bot_commands(cmds)


async def main():
    global reaper_task
    shutil.rmtree(STORAGE_DIR, ignore_errors=True)
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)

    for sig in (signal.SIGINT, signal.SIGTERM):
        with suppress(NotImplementedError):
            loop.add_signal_handler(sig, stop_event.set)

    runner = await start_web_server()
    print(f"Zubi Backend listening on 0.0.0.0:{SERVER_PORT}")

    await start_tunnel_manager()
    reaper_task = asyncio.create_task(cleanup_reaper_loop())

    await bot.start()
    await register_commands()
    me = await bot.get_me()
    print(f"Zubi Bot online: @{me.username} | Public: {get_public_base()} | Tunnel: {tunnel_url}")

    if OWNER_ID:
        with suppress(Exception):
            await bot.send_message(OWNER_ID, render_main_menu_text(), reply_markup=build_main_menu_kb())

    try:
        await stop_event.wait()
    finally:
        print("Shutting down Zubi cleanly...")
        for t in (reaper_task, tunnel_task):
            if t and not t.done():
                t.cancel()
                with suppress(asyncio.CancelledError):
                    await t
        for rid in list(rooms.keys()):
            await delete_room(rid)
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