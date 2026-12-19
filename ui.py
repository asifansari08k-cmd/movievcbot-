# Zubi — Cozy Cinema Home & 2-Way Sync Watch Party UI (Glitch-Free Edition)

HOME_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
<title>Zubi • Cozy Movie Night</title>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Quicksand:wght@500;600;700&family=Nunito:wght@500;600;700;800&display=swap" rel="stylesheet" />
<style>
  :root {
    --bg: #FFF9F5;
    --surface: #FFFFFF;
    --blush: #FFF0F5;
    --blush-2: #FFE4EE;
    --border: #F5D5E0;
    --border-strong: #EDB8CA;
    --accent: #F07CA5;
    --accent-hover: #E56493;
    --accent-soft: #FCE4EC;
    --text: #463138;
    --text-2: #7D626B;
    --text-3: #A68D96;
    --ok: #3EB489;
    --warn: #E6A23C;
    --danger: #E05D72;
    --shadow: 0 10px 30px rgba(215, 130, 158, 0.14);
  }
  body.dim-mode {
    --bg: #241B1E;
    --surface: #302428;
    --blush: #3A2B30;
    --blush-2: #46343A;
    --border: #4D3A40;
    --border-strong: #6A4E57;
    --accent: #F28BB0;
    --accent-hover: #F79DBE;
    --accent-soft: #4A333B;
    --text: #FDF2F5;
    --text-2: #D4B9C1;
    --text-3: #9D8089;
    --shadow: 0 14px 36px rgba(0, 0, 0, 0.38);
  }

  * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
  body {
    background: var(--bg);
    color: var(--text);
    font-family: "Nunito", system-ui, -apple-system, sans-serif;
    min-height: 100dvh;
    padding-bottom: 56px;
    transition: background .28s ease, color .28s ease;
  }

  header {
    position: sticky; top: 0; z-index: 30;
    background: color-mix(in srgb, var(--bg) 88%, transparent);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border-bottom: 1px solid var(--border);
  }
  .nav-inner {
    max-width: 1080px; margin: 0 auto; padding: 12px 18px;
    display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  }
  .brand {
    display: inline-flex; align-items: center; gap: 8px;
    text-decoration: none; color: var(--text);
    font-family: "Quicksand", sans-serif; font-size: 21px; font-weight: 700; letter-spacing: -0.02em;
  }
  .nav-links { display: flex; align-items: center; gap: 6px; }
  .nav-link {
    text-decoration: none; color: var(--text-2); font-size: 14px; font-weight: 700;
    padding: 7px 14px; border-radius: 999px; transition: .18s;
  }
  .nav-link:hover, .nav-link.active { background: var(--blush-2); color: var(--text); }

  .nav-right { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .pill {
    display: inline-flex; align-items: center; gap: 6px;
    font-size: 12.5px; font-weight: 700; color: var(--text-2);
    background: var(--surface); border: 1.5px solid var(--border);
    padding: 6px 12px; border-radius: 999px;
  }
  .dot-ok { width: 8px; height: 8px; border-radius: 50%; background: var(--ok); }

  .btn {
    display: inline-flex; align-items: center; justify-content: center; gap: 7px;
    padding: 9px 18px; border-radius: 999px; font-size: 13.5px; font-weight: 700;
    font-family: inherit; text-decoration: none; cursor: pointer;
    border: 1.5px solid var(--border-strong); background: var(--surface); color: var(--text);
    transition: transform .1s, background .18s, border-color .18s;
    white-space: nowrap;
  }
  .btn:hover { background: var(--blush); }
  .btn:active { transform: scale(0.96); }
  .btn-pink {
    background: var(--accent); color: #FFFFFF; border-color: var(--accent);
    box-shadow: 0 6px 16px rgba(240, 124, 165, 0.34);
  }
  .btn-pink:hover { background: var(--accent-hover); border-color: var(--accent-hover); }
  .btn-sm { padding: 7px 14px; font-size: 12.5px; }
  .btn-icon { width: 36px; height: 36px; padding: 0; border-radius: 50%; }
  .btn-danger:hover { border-color: var(--danger); color: var(--danger); background: rgba(224, 93, 114, 0.1); }
  .btn:disabled { opacity: 0.5; pointer-events: none; }

  .wrap { max-width: 1080px; margin: 22px auto 0; padding: 0 18px; display: flex; flex-direction: column; gap: 28px; }

  .hero {
    background: linear-gradient(135deg, var(--blush) 0%, var(--blush-2) 100%);
    border: 1.5px solid var(--border);
    border-radius: 28px;
    padding: 28px 30px;
    display: grid; grid-template-columns: 1.15fr 0.85fr; align-items: center; gap: 22px;
    box-shadow: var(--shadow);
    position: relative; overflow: hidden;
  }
  @media (max-width: 780px) {
    .hero { grid-template-columns: 1fr; padding: 22px 18px; text-align: center; }
    .hero-actions, .hero-buddies { justify-content: center; }
  }
  .hero-badge {
    display: inline-flex; align-items: center; gap: 6px;
    font-size: 11.5px; font-weight: 800; letter-spacing: 0.05em;
    color: var(--accent); background: var(--surface);
    border: 1.5px solid var(--border); padding: 5px 13px; border-radius: 999px;
    margin-bottom: 12px;
  }
  .hero h1 {
    font-family: "Quicksand", sans-serif; font-size: clamp(26px, 4vw, 38px);
    font-weight: 700; line-height: 1.15; letter-spacing: -0.02em; margin-bottom: 10px;
  }
  .hero p { font-size: 14.5px; color: var(--text-2); line-height: 1.55; max-width: 470px; margin-bottom: 18px; }
  @media (max-width: 780px) { .hero p { margin-inline: auto; } }
  .hero-actions { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 16px; }
  .hero-buddies { display: flex; align-items: center; gap: 10px; font-size: 12.5px; color: var(--text-2); font-weight: 600; }
  .buddy-stack { display: flex; }
  .buddy-mini {
    width: 32px; height: 32px; border-radius: 50%; background: var(--surface);
    border: 2px solid var(--border-strong); margin-left: -8px;
    display: grid; place-items: center; overflow: hidden;
  }
  .buddy-mini:first-child { margin-left: 0; }
  .hero-art { display: flex; justify-content: center; align-items: center; }

  .sec-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 14px; flex-wrap: wrap; }
  .sec-title {
    font-family: "Quicksand", sans-serif; font-size: 19px; font-weight: 700;
    display: inline-flex; align-items: center; gap: 8px;
  }

  .card {
    background: var(--surface); border: 1.5px solid var(--border);
    border-radius: 24px; padding: 20px; box-shadow: var(--shadow);
  }
  .seg-tabs {
    display: inline-flex; background: var(--blush); border: 1.5px solid var(--border);
    border-radius: 999px; padding: 4px; gap: 4px; margin-bottom: 14px;
  }
  .seg-btn {
    border: none; background: transparent; color: var(--text-2); font-family: inherit;
    padding: 7px 16px; border-radius: 999px; font-size: 13px; font-weight: 700; cursor: pointer;
    transition: .18s;
  }
  .seg-btn.active { background: var(--surface); color: var(--text); box-shadow: 0 3px 10px rgba(240,124,165,0.2); }

  .dropzone {
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    width: 100%; min-height: 148px; padding: 22px 16px; gap: 8px;
    border: 2px dashed var(--border-strong); border-radius: 18px;
    background: var(--blush); cursor: pointer; text-align: center; transition: .18s;
  }
  .dropzone:hover, .dropzone.dragover { background: var(--blush-2); border-color: var(--accent); }
  .dz-title { font-size: 15px; font-weight: 700; }
  .dz-sub { font-size: 12.5px; color: var(--text-2); }
  input[type=file] { display: none; }

  .url-row { display: flex; gap: 8px; flex-wrap: wrap; }
  .input {
    flex: 1; min-width: 210px; height: 44px;
    background: var(--bg); border: 1.5px solid var(--border-strong);
    color: var(--text); padding: 0 16px; border-radius: 999px;
    font-size: 13.5px; font-family: inherit; font-weight: 600; outline: none;
  }
  .input:focus { border-color: var(--accent); }
  .input::placeholder { color: var(--text-3); }

  .prog-box {
    margin-top: 14px; padding: 14px 16px; border-radius: 16px;
    background: var(--blush); border: 1.5px solid var(--border); display: none;
  }
  .prog-box.show { display: block; }
  .prog-top { display: flex; justify-content: space-between; font-size: 13px; font-weight: 700; gap: 10px; }
  .prog-track { height: 8px; width: 100%; background: var(--surface); border-radius: 999px; overflow: hidden; margin: 9px 0 7px; border: 1px solid var(--border); }
  .prog-fill { height: 100%; width: 0%; background: linear-gradient(90deg, #F8A5C2, var(--accent)); transition: width .2s; border-radius: 999px; }
  .prog-sub { display: flex; justify-content: space-between; font-size: 12px; color: var(--text-2); font-weight: 600; }

  .note-row { margin-top: 12px; font-size: 12.5px; color: var(--text-2); font-weight: 600; }

  .rooms-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 16px; }
  .room-card {
    background: var(--surface); border: 1.5px solid var(--border);
    border-radius: 22px; padding: 14px; box-shadow: var(--shadow);
    display: flex; flex-direction: column; gap: 11px; transition: transform .15s;
  }
  .room-card:hover { transform: translateY(-2px); border-color: var(--border-strong); }
  .room-art {
    height: 118px; border-radius: 15px; overflow: hidden; position: relative;
    background: linear-gradient(135deg, #FFE4EE, #FFF3D9);
    border: 1px solid var(--border); display: flex; align-items: center; justify-content: center;
  }
  body.dim-mode .room-art { background: linear-gradient(135deg, #432E36, #3B2E26); }
  .room-status-pill {
    position: absolute; top: 9px; left: 9px;
    font-size: 11px; font-weight: 800; padding: 4px 10px; border-radius: 999px;
    background: var(--surface); border: 1px solid var(--border); color: var(--text);
    display: inline-flex; align-items: center; gap: 5px;
  }
  .audio-pill {
    position: absolute; top: 9px; right: 9px;
    font-size: 10.5px; font-weight: 800; padding: 3px 9px; border-radius: 999px;
    background: var(--surface); border: 1px solid var(--border); color: var(--accent);
  }
  .room-title { font-family: "Quicksand", sans-serif; font-size: 15.5px; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .room-sub { font-size: 12.5px; color: var(--text-2); font-weight: 600; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .room-foot { display: flex; align-items: center; justify-content: space-between; gap: 6px; margin-top: auto; padding-top: 4px; }
  .room-btns { display: flex; gap: 6px; flex: 1; }
  .room-btns .btn-pink { flex: 1; }

  .games-strip { display: grid; grid-template-columns: repeat(auto-fill, minmax(158px, 1fr)); gap: 12px; }
  .game-tile {
    background: var(--surface); border: 1.5px solid var(--border);
    border-radius: 20px; padding: 16px 14px; text-align: center;
    text-decoration: none; color: var(--text); box-shadow: var(--shadow);
    display: flex; flex-direction: column; align-items: center; gap: 8px;
    cursor: pointer; transition: transform .15s, border-color .15s;
  }
  .game-tile:hover { transform: translateY(-3px); border-color: var(--accent); background: var(--blush); }
  .game-ico {
    width: 48px; height: 48px; border-radius: 16px; background: var(--blush-2);
    border: 1.5px solid var(--border); display: grid; place-items: center; font-size: 24px;
  }
  .game-name { font-family: "Quicksand", sans-serif; font-size: 14.5px; font-weight: 700; }
  .game-tag { font-size: 11.5px; color: var(--text-2); font-weight: 600; }

  .empty-card {
    grid-column: 1 / -1; text-align: center; padding: 36px 18px;
    background: var(--surface); border: 1.5px dashed var(--border-strong); border-radius: 22px;
  }
  .empty-card p { font-size: 15px; font-weight: 700; margin-bottom: 4px; }
  .empty-card small { font-size: 13px; color: var(--text-2); }
  .hidden { display: none !important; }
</style>
</head>
<body>
  <header>
    <div class="nav-inner">
      <a href="/" class="brand">
        <svg width="26" height="22" viewBox="0 0 36 28" fill="none">
          <path d="M18 14C14 8 6 4 4 10C2 15 9 19 15 16L18 14Z" fill="#F8A5C2" stroke="#463138" stroke-width="1.8" stroke-linejoin="round"/>
          <path d="M18 14C22 8 30 4 32 10C34 15 27 19 21 16L18 14Z" fill="#F8A5C2" stroke="#463138" stroke-width="1.8" stroke-linejoin="round"/>
          <path d="M15 16L11 25L16 22L18 16" fill="#F07CA5" stroke="#463138" stroke-width="1.6" stroke-linejoin="round"/>
          <path d="M21 16L25 25L20 22L18 16" fill="#F07CA5" stroke="#463138" stroke-width="1.6" stroke-linejoin="round"/>
          <circle cx="18" cy="14" r="3.6" fill="#F07CA5" stroke="#463138" stroke-width="1.8"/>
        </svg>
        <span>Zubi</span>
      </a>

      <nav class="nav-links">
        <a href="/" class="nav-link active">Home</a>
        <a href="#roomsSection" class="nav-link">Rooms</a>
        <a href="/games" class="nav-link">Games</a>
      </nav>

      <div class="nav-right">
        <span class="pill"><span class="dot-ok"></span><span id="diskBadge">Storage...</span></span>
        <button id="dimBtn" class="btn btn-sm" type="button" title="Toggle Cozy Dim Lights">🌙 Dim</button>
        <a href="#addSection" class="btn btn-pink btn-sm">+ Add Movie</a>
      </div>
    </div>
  </header>

  <main class="wrap">
    <section class="hero">
      <div>
        <div class="hero-badge">✦ NOW STREAMING TOGETHER</div>
        <h1>Cozy Movie Night<br/>with your besties</h1>
        <p>Sync movies, switch dual-audio tracks live, float cute stickers, and play Ludo, Chess, Carrom &amp; Saanp Seedhi together in your private Zubi space.</p>
        <div class="hero-actions">
          <a href="#addSection" class="btn btn-pink">✦ Upload / Add Movie</a>
          <a href="/games" class="btn">🎲 Play Games Together</a>
        </div>
        <div class="hero-buddies">
          <div class="buddy-stack" id="heroBuddyStack"></div>
          <span>Mimi, Yuki, BunBun &amp; Pippin are ready to watch!</span>
        </div>
      </div>

      <div class="hero-art">
        <svg width="260" height="205" viewBox="0 0 260 205" fill="none">
          <rect x="155" y="22" width="84" height="58" rx="12" fill="#DCE4FF" stroke="#463138" stroke-width="2.2"/>
          <rect x="162" y="29" width="70" height="44" rx="7" fill="#A5B4FC"/>
          <circle cx="182" cy="46" r="3" fill="#FFF7CC"/>
          <circle cx="212" cy="40" r="2.2" fill="#FFF7CC"/>
          <circle cx="204" cy="59" r="2.5" fill="#FFF7CC"/>
          <path d="M126 24L129 31L136 34L129 37L126 44L123 37L116 34L123 31Z" fill="#FFD166"/>
          <path d="M36 52L38 57L43 59L38 61L36 66L34 61L29 59L34 57Z" fill="#FFD166"/>
          <rect x="26" y="102" width="208" height="84" rx="34" fill="#FDE2EB" stroke="#463138" stroke-width="2.2"/>
          <ellipse cx="74" cy="54" rx="12" ry="30" transform="rotate(-10 74 54)" fill="#FFFDF9" stroke="#463138" stroke-width="2.2"/>
          <ellipse cx="74" cy="56" rx="6" ry="20" transform="rotate(-10 74 56)" fill="#FBCFE0"/>
          <ellipse cx="102" cy="52" rx="12" ry="30" transform="rotate(8 102 52)" fill="#FFFDF9" stroke="#463138" stroke-width="2.2"/>
          <ellipse cx="102" cy="54" rx="6" ry="20" transform="rotate(8 102 54)" fill="#FBCFE0"/>
          <circle cx="88" cy="96" r="30" fill="#FFFDF9" stroke="#463138" stroke-width="2.2"/>
          <circle cx="77" cy="94" r="3" fill="#463138"/>
          <circle cx="99" cy="94" r="3" fill="#463138"/>
          <ellipse cx="71" cy="100" rx="5.5" ry="3.2" fill="#F9B4CC"/>
          <ellipse cx="105" cy="100" rx="5.5" ry="3.2" fill="#F9B4CC"/>
          <path d="M84 100Q88 104 92 100" stroke="#463138" stroke-width="2" stroke-linecap="round"/>
          <polygon points="145,76 152,50 170,68" fill="#E9D8C8" stroke="#463138" stroke-width="2.2" stroke-linejoin="round"/>
          <polygon points="198,76 193,50 175,68" fill="#E9D8C8" stroke="#463138" stroke-width="2.2" stroke-linejoin="round"/>
          <circle cx="172" cy="98" r="29" fill="#F6EDE4" stroke="#463138" stroke-width="2.2"/>
          <path d="M161 95Q164 91 167 95" stroke="#463138" stroke-width="2.2" stroke-linecap="round"/>
          <path d="M178 95Q181 91 184 95" stroke="#463138" stroke-width="2.2" stroke-linecap="round"/>
          <ellipse cx="155" cy="102" rx="5" ry="3" fill="#F9B4CC"/>
          <ellipse cx="189" cy="102" rx="5" ry="3" fill="#F9B4CC"/>
          <path d="M168 102Q172 107 176 102" stroke="#463138" stroke-width="2" stroke-linecap="round"/>
          <path d="M40 132C40 118 220 118 220 132L224 176C224 186 212 192 200 192H60C48 192 36 186 36 176L40 132Z" fill="#FFD1E3" stroke="#463138" stroke-width="2.2"/>
          <circle cx="118" cy="126" r="8" fill="#FFF3C4" stroke="#463138" stroke-width="1.8"/>
          <circle cx="130" cy="122" r="9" fill="#FFF7D6" stroke="#463138" stroke-width="1.8"/>
          <circle cx="142" cy="126" r="8" fill="#FFF3C4" stroke="#463138" stroke-width="1.8"/>
          <polygon points="110,132 150,132 144,184 116,184" fill="#FFFFFF" stroke="#463138" stroke-width="2.2" stroke-linejoin="round"/>
          <line x1="122" y1="132" x2="124" y2="184" stroke="#F07CA5" stroke-width="5"/>
          <line x1="137" y1="132" x2="135" y2="184" stroke="#F07CA5" stroke-width="5"/>
          <circle cx="130" cy="156" r="4" fill="#F07CA5" stroke="#463138" stroke-width="1.6"/>
          <ellipse cx="122" cy="156" rx="6" ry="4" fill="#F8A5C2" stroke="#463138" stroke-width="1.5"/>
          <ellipse cx="138" cy="156" rx="6" ry="4" fill="#F8A5C2" stroke="#463138" stroke-width="1.5"/>
        </svg>
      </div>
    </section>

    <section id="addSection">
      <div class="sec-head">
        <h2 class="sec-title">🎀 Add Movie to Zubi Storage</h2>
      </div>
      <div class="card">
        <div class="seg-tabs">
          <button id="tabFile" class="seg-btn active" type="button">Upload File</button>
          <button id="tabUrl" class="seg-btn" type="button">Direct URL</button>
        </div>

        <div id="paneFile">
          <label class="dropzone" for="fileInput" id="dropzone">
            <svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="var(--accent)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
              <polyline points="17 8 12 3 7 8"/>
              <line x1="12" y1="3" x2="12" y2="15"/>
            </svg>
            <div class="dz-title">Tap to pick a movie or drag it here</div>
            <div class="dz-sub">MP4, MKV, MOV • Chunked upload • Multi-audio &amp; browser-safe MP4 fix</div>
          </label>
          <input id="fileInput" type="file" accept="video/*,.mkv,.mp4,.mov,.webm" />
        </div>

        <div id="paneUrl" class="hidden">
          <div class="url-row">
            <input id="urlInput" class="input" type="text" placeholder="Paste direct .mp4, .mkv, or Pixeldrain link..." />
            <button id="urlBtn" class="btn btn-pink" type="button" style="height:44px;">Save to Zubi</button>
          </div>
        </div>

        <div id="uploadProg" class="prog-box">
          <div class="prog-top">
            <span id="upName" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">Uploading...</span>
            <span id="upPct">0%</span>
          </div>
          <div class="prog-track"><div id="upBar" class="prog-fill"></div></div>
          <div class="prog-sub">
            <span id="upDetail">0 MB / 0 MB</span>
            <span id="upSpeed">Starting...</span>
          </div>
        </div>

        <div class="note-row">💡 Tip: Tum seedha Telegram bot DM me koi bhi movie forward karoge tab bhi wo yahan aa jayegi!</div>
      </div>
    </section>

    <section id="roomsSection">
      <div class="sec-head">
        <h2 class="sec-title">✨ Active Cozy Rooms</h2>
        <button id="refreshBtn" class="btn btn-sm" type="button">↻ Refresh</button>
      </div>
      <div id="movieList" class="rooms-grid">
        <div class="empty-card"><p>Loading rooms...</p></div>
      </div>
    </section>

    <section>
      <div class="sec-head">
        <h2 class="sec-title">🎮 Zubi Multiplayer Games</h2>
        <a href="/games" class="btn btn-sm">Open Full Arcade →</a>
      </div>
      <div class="games-strip">
        <button class="game-tile" data-quick-game="ludo" type="button">
          <div class="game-ico">🎲</div>
          <div class="game-name">Ludo</div>
          <div class="game-tag">2–4 Players</div>
        </button>
        <button class="game-tile" data-quick-game="chess" type="button">
          <div class="game-ico">♟️</div>
          <div class="game-name">Chess</div>
          <div class="game-tag">2 Players</div>
        </button>
        <button class="game-tile" data-quick-game="carrom" type="button">
          <div class="game-ico">🎯</div>
          <div class="game-name">Carrom</div>
          <div class="game-tag">Striker Physics</div>
        </button>
        <button class="game-tile" data-quick-game="snakes" type="button">
          <div class="game-ico">🐍</div>
          <div class="game-name">Saanp Seedhi</div>
          <div class="game-tag">2–4 Players</div>
        </button>
        <button class="game-tile" data-quick-game="c4" type="button">
          <div class="game-ico">🔴</div>
          <div class="game-name">Connect 4</div>
          <div class="game-tag">2 Players</div>
        </button>
        <button class="game-tile" data-quick-game="ttt" type="button">
          <div class="game-ico">⭕</div>
          <div class="game-name">Tic-Tac-Toe</div>
          <div class="game-tag">Quick Match</div>
        </button>
      </div>
    </section>
  </main>

<script>
(() => {
  const CHUNK_SIZE = 3 * 1024 * 1024;
  const BUDDIES = {
    mimi: `<svg viewBox="0 0 64 64"><circle cx="32" cy="36" r="20" fill="#FFFDF9" stroke="#463138" stroke-width="2.5"/><ellipse cx="22" cy="16" rx="5.5" ry="13" fill="#FFFDF9" stroke="#463138" stroke-width="2.3"/><ellipse cx="22" cy="17" rx="2.6" ry="8" fill="#FBCFE0"/><ellipse cx="42" cy="16" rx="5.5" ry="13" fill="#FFFDF9" stroke="#463138" stroke-width="2.3"/><ellipse cx="42" cy="17" rx="2.6" ry="8" fill="#FBCFE0"/><circle cx="25" cy="35" r="2.3" fill="#463138"/><circle cx="39" cy="35" r="2.3" fill="#463138"/><ellipse cx="20" cy="40" rx="4" ry="2.2" fill="#F8A5C2"/><ellipse cx="44" cy="40" rx="4" ry="2.2" fill="#F8A5C2"/><path d="M29 40Q32 43 35 40" fill="none" stroke="#463138" stroke-width="2" stroke-linecap="round"/></svg>`,
    yuki: `<svg viewBox="0 0 64 64"><polygon points="15,28 19,11 31,21" fill="#E6D2C2" stroke="#463138" stroke-width="2.4" stroke-linejoin="round"/><polygon points="49,28 45,11 33,21" fill="#E6D2C2" stroke="#463138" stroke-width="2.4" stroke-linejoin="round"/><circle cx="32" cy="37" r="19" fill="#F6EDE4" stroke="#463138" stroke-width="2.5"/><path d="M23 36Q26 33 29 36" fill="none" stroke="#463138" stroke-width="2.2" stroke-linecap="round"/><path d="M35 36Q38 33 41 36" fill="none" stroke="#463138" stroke-width="2.2" stroke-linecap="round"/><ellipse cx="20" cy="41" rx="3.8" ry="2.2" fill="#F8A5C2"/><ellipse cx="44" cy="41" rx="3.8" ry="2.2" fill="#F8A5C2"/><path d="M29 41Q32 44 35 41" fill="none" stroke="#463138" stroke-width="2" stroke-linecap="round"/></svg>`,
    bunbun: `<svg viewBox="0 0 64 64"><circle cx="17" cy="21" r="8" fill="#C99679" stroke="#463138" stroke-width="2.4"/><circle cx="47" cy="21" r="8" fill="#C99679" stroke="#463138" stroke-width="2.4"/><circle cx="32" cy="36" r="20" fill="#D4A387" stroke="#463138" stroke-width="2.5"/><ellipse cx="32" cy="41" rx="8" ry="6" fill="#F7E3D4"/><circle cx="25" cy="33" r="2.3" fill="#463138"/><circle cx="39" cy="33" r="2.3" fill="#463138"/><circle cx="32" cy="39" r="2.2" fill="#463138"/></svg>`,
    pippin: `<svg viewBox="0 0 64 64"><circle cx="32" cy="37" r="20" fill="#FFE680" stroke="#463138" stroke-width="2.5"/><path d="M29 17Q32 10 36 16" fill="none" stroke="#463138" stroke-width="2.4" stroke-linecap="round"/><circle cx="25" cy="34" r="2.4" fill="#463138"/><circle cx="39" cy="34" r="2.4" fill="#463138"/><ellipse cx="32" cy="40" rx="6" ry="3.6" fill="#FF9F43" stroke="#463138" stroke-width="1.8"/><ellipse cx="19" cy="39" rx="3.5" ry="2" fill="#F8A5C2"/><ellipse cx="45" cy="39" rx="3.5" ry="2" fill="#F8A5C2"/></svg>`
  };

  const stack = document.getElementById("heroBuddyStack");
  Object.values(BUDDIES).forEach((svg) => {
    const d = document.createElement("div");
    d.className = "buddy-mini";
    d.innerHTML = svg;
    stack.appendChild(d);
  });

  const dimBtn = document.getElementById("dimBtn");
  function syncDim(isDim) {
    document.body.classList.toggle("dim-mode", isDim);
    dimBtn.textContent = isDim ? "☀️ Cozy Light" : "🌙 Dim";
    localStorage.setItem("zubi_dim", isDim ? "1" : "0");
  }
  syncDim(localStorage.getItem("zubi_dim") === "1");
  dimBtn.addEventListener("click", () => syncDim(!document.body.classList.contains("dim-mode")));

  const tabFile = document.getElementById("tabFile");
  const tabUrl = document.getElementById("tabUrl");
  const paneFile = document.getElementById("paneFile");
  const paneUrl = document.getElementById("paneUrl");
  tabFile.addEventListener("click", () => {
    tabFile.classList.add("active"); tabUrl.classList.remove("active");
    paneFile.classList.remove("hidden"); paneUrl.classList.add("hidden");
  });
  tabUrl.addEventListener("click", () => {
    tabUrl.classList.add("active"); tabFile.classList.remove("active");
    paneUrl.classList.remove("hidden"); paneFile.classList.add("hidden");
    document.getElementById("urlInput").focus();
  });

  const dropzone = document.getElementById("dropzone");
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
  let lastHash = "";

  ["dragenter", "dragover"].forEach((ev) => dropzone.addEventListener(ev, (e) => { e.preventDefault(); dropzone.classList.add("dragover"); }));
  ["dragleave", "drop"].forEach((ev) => dropzone.addEventListener(ev, (e) => { e.preventDefault(); dropzone.classList.remove("dragover"); }));
  dropzone.addEventListener("drop", (e) => { const f = e.dataTransfer?.files?.[0]; if (f) uploadFile(f); });

  function fmtMB(b) { return (b / (1024 * 1024)).toFixed(1) + " MB"; }

  function sendChunk(url, blob, onProg) {
    return new Promise((res, rej) => {
      const xhr = new XMLHttpRequest();
      xhr.open("POST", url, true);
      xhr.timeout = 60000;
      xhr.upload.onprogress = (e) => { if (e.lengthComputable && onProg) onProg(e.loaded); };
      xhr.onload = () => (xhr.status >= 200 && xhr.status < 300) ? res() : rej(new Error(xhr.responseText || `HTTP ${xhr.status}`));
      xhr.onerror = () => rej(new Error("Network error"));
      xhr.ontimeout = () => rej(new Error("Chunk timed out"));
      xhr.send(blob);
    });
  }

  async function uploadFile(file) {
    if (uploading) return alert("Ek upload pehle se chal raha hai!");
    if (!file.size) return alert("Empty file select ki hai.");
    uploading = true;
    uploadProg.classList.add("show");
    upName.textContent = file.name;
    upPct.textContent = "0%";
    upBar.style.width = "0%";
    upDetail.textContent = `0 MB / ${fmtMB(file.size)}`;
    upSpeed.textContent = "Starting...";

    let createdRoomId = null;
    try {
      const initRes = await fetch("/api/upload/init", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filename: file.name, size: file.size }),
      });
      if (!initRes.ok) throw new Error(await initRes.text());
      const { room_id } = await initRes.json();
      createdRoomId = room_id;

      const t0 = Date.now();
      let offset = 0;
      while (offset < file.size) {
        const end = Math.min(offset + CHUNK_SIZE, file.size);
        const slice = file.slice(offset, end);
        for (let a = 1; a <= 4; a++) {
          try {
            await sendChunk(`/api/upload/chunk/${room_id}?offset=${offset}`, slice, (loaded) => {
              const done = offset + loaded;
              const pct = Math.min(99.9, (done / file.size) * 100);
              const spd = (done / Math.max(0.5, (Date.now() - t0) / 1000)) / (1024 * 1024);
              upPct.textContent = pct.toFixed(1) + "%";
              upBar.style.width = pct + "%";
              upDetail.textContent = `${fmtMB(done)} / ${fmtMB(file.size)}`;
              upSpeed.textContent = `${spd.toFixed(1)} MB/s`;
            });
            break;
          } catch (err) {
            if (a === 4) throw err;
            upSpeed.textContent = `Retrying (${a}/3)...`;
            await new Promise((r) => setTimeout(r, 1400 * a));
          }
        }
        offset = end;
      }

      upPct.textContent = "100%"; upBar.style.width = "100%"; upSpeed.textContent = "Optimizing...";
      const fin = await fetch(`/api/upload/finish/${room_id}`, { method: "POST" });
      if (!fin.ok) throw new Error(await fin.text());
      upSpeed.textContent = "Saved!";
      setTimeout(() => uploadProg.classList.remove("show"), 2500);
      lastHash = "";
      await loadRooms();
    } catch (err) {
      if (createdRoomId) {
        fetch(`/api/rooms/${createdRoomId}`, { method: "DELETE" }).catch(() => {});
      }
      alert("Upload Error: " + err.message);
      upSpeed.textContent = "Failed";
    } finally {
      uploading = false; fileInput.value = "";
    }
  }

  fileInput.addEventListener("change", () => { if (fileInput.files?.[0]) uploadFile(fileInput.files[0]); });

  urlBtn.addEventListener("click", async () => {
    const url = urlInput.value.trim();
    if (!url.startsWith("http://") && !url.startsWith("https://")) return alert("Sahi http/https link daalo!");
    urlBtn.disabled = true; urlBtn.textContent = "Saving...";
    try {
      const r = await fetch("/api/import_url", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url }),
      });
      if (!r.ok) throw new Error(await r.text());
      urlInput.value = ""; lastHash = ""; await loadRooms();
    } catch (e) { alert("Error: " + e.message); }
    finally { urlBtn.disabled = false; urlBtn.textContent = "Save to Zubi"; }
  });
  urlInput.addEventListener("keydown", (e) => { if (e.key === "Enter") urlBtn.click(); });

  document.querySelectorAll("[data-quick-game]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const type = btn.dataset.quickGame;
      btn.disabled = true;
      try {
        const res = await fetch("/api/games/create", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ type }),
        });
        const data = await res.json();
        if (data.game_id) location.href = `/game/${data.game_id}`;
      } catch (_) { alert("Game room create nahi hua, dubara try karo."); }
      finally { btn.disabled = false; }
    });
  });

  const ROOM_THEMES = [
    `<svg width="120" height="72" viewBox="0 0 120 72" fill="none"><rect x="14" y="18" width="92" height="44" rx="12" fill="#FFF" stroke="#463138" stroke-width="2"/><path d="M14 26H106" stroke="#F07CA5" stroke-width="6"/><circle cx="60" cy="44" r="10" fill="#FFE4EE" stroke="#463138" stroke-width="1.8"/><polygon points="57,39 66,44 57,49" fill="#F07CA5"/></svg>`,
    `<svg width="120" height="72" viewBox="0 0 120 72" fill="none"><circle cx="92" cy="20" r="9" fill="#FFE680" stroke="#463138" stroke-width="1.8"/><path d="M10 56Q45 30 80 48T114 44V64H10Z" fill="#C7E8CA" stroke="#463138" stroke-width="2"/><rect x="26" y="30" width="28" height="24" rx="5" fill="#FFFDF9" stroke="#463138" stroke-width="2"/><polygon points="22,32 40,16 58,32" fill="#F8A5C2" stroke="#463138" stroke-width="2" stroke-linejoin="round"/></svg>`,
    `<svg width="120" height="72" viewBox="0 0 120 72" fill="none"><rect x="18" y="16" width="84" height="46" rx="12" fill="#FFFDF9" stroke="#463138" stroke-width="2"/><path d="M22 22Q60 34 98 22" stroke="#F07CA5" stroke-width="2" fill="none"/><circle cx="38" cy="26" r="3" fill="#FFD166"/><circle cx="60" cy="28" r="3" fill="#FFD166"/><circle cx="82" cy="26" r="3" fill="#FFD166"/><rect x="30" y="38" width="60" height="18" rx="6" fill="#FFD1E3" stroke="#463138" stroke-width="1.8"/></svg>`
  ];

  async function loadRooms() {
    if (document.hidden) return;
    try {
      const res = await fetch("/api/rooms", { cache: "no-store" });
      if (!res.ok) return;
      const data = await res.json();
      diskBadge.textContent = `${data.free_disk} free`;

      const list = data.rooms || [];
      const h = JSON.stringify(list);
      if (h === lastHash) return;
      lastHash = h;

      if (!list.length) {
        movieList.innerHTML = `<div class="empty-card"><p>No cozy rooms yet 🎀</p><small>Upar se movie upload karo, link paste karo, ya Telegram bot DM me movie forward kar do!</small></div>`;
        return;
      }

      movieList.innerHTML = "";
      list.forEach((m, idx) => {
        const card = document.createElement("div");
        card.className = "room-card";
        const roomUrl = `${location.origin}/room/${m.room_id}`;
        const dotColor = m.status === "ready" ? "var(--ok)" : (m.status === "error" ? "var(--danger)" : "var(--warn)");
        const audioTag = (m.audio_tracks && m.audio_tracks > 1)
          ? `<span class="audio-pill">🔊 ${m.audio_tracks} Audio</span>` : "";

        card.innerHTML = `
          <div class="room-art">
            <span class="room-status-pill"><span style="width:7px;height:7px;border-radius:50%;background:${dotColor};display:inline-block;"></span><span class="st"></span></span>
            ${audioTag}
            ${ROOM_THEMES[idx % ROOM_THEMES.length]}
          </div>
          <div class="room-title"></div>
          <div class="room-sub">
            <span class="sz"></span> • <span class="vw"></span>
          </div>
          <div class="room-foot">
            <div class="room-btns"></div>
          </div>
        `;
        card.querySelector(".st").textContent = m.status === "ready" ? "Ready" : m.status_text;
        card.querySelector(".room-title").textContent = m.title;
        card.querySelector(".sz").textContent = m.size_str;
        card.querySelector(".vw").textContent = `${m.viewers} bestie${m.viewers === 1 ? "" : "s"} watching`;

        const btns = card.querySelector(".room-btns");
        if (m.status === "ready") {
          const j = document.createElement("a");
          j.className = "btn btn-pink btn-sm";
          j.href = `/room/${m.room_id}`;
          j.textContent = "Join Room";
          btns.appendChild(j);

          const c = document.createElement("button");
          c.className = "btn btn-sm";
          c.type = "button";
          c.textContent = "Copy";
          c.onclick = async () => {
            try { await navigator.clipboard.writeText(roomUrl); c.textContent = "Copied!"; setTimeout(() => c.textContent = "Copy", 1500); }
            catch (_) { prompt("Share Zubi Room link:", roomUrl); }
          };
          btns.appendChild(c);
        }

        const del = document.createElement("button");
        del.className = "btn btn-icon btn-danger";
        del.type = "button";
        del.title = "Delete room";
        del.textContent = "✕";
        del.onclick = async () => {
          if (!confirm(`"${m.title}" ko delete karein?`)) return;
          await fetch(`/api/rooms/${m.room_id}`, { method: "DELETE" });
          lastHash = ""; loadRooms();
        };
        btns.appendChild(del);

        movieList.appendChild(card);
      });
    } catch (_) {}
  }

  document.getElementById("refreshBtn").addEventListener("click", () => { lastHash = ""; loadRooms(); });
  document.addEventListener("visibilitychange", () => { if (!document.hidden) loadRooms(); });
  loadRooms();
  setInterval(loadRooms, 3500);
})();
</script>
</body>
</html>
"""


PLAYER_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
<title>__TITLE__ • Zubi</title>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Quicksand:wght@500;600;700&family=Nunito:wght@500;600;700;800&display=swap" rel="stylesheet" />
<style>
  :root {
    --bg: #FFF9F5;
    --surface: #FFFFFF;
    --blush: #FFF0F5;
    --blush-2: #FFE4EE;
    --border: #F5D5E0;
    --border-strong: #EDB8CA;
    --accent: #F07CA5;
    --accent-hover: #E56493;
    --text: #463138;
    --text-2: #7D626B;
    --text-3: #A68D96;
    --ok: #3EB489;
    --shadow: 0 10px 28px rgba(215, 130, 158, 0.14);
  }
  body.dim-mode {
    --bg: #241B1E;
    --surface: #302428;
    --blush: #3A2B30;
    --blush-2: #46343A;
    --border: #4D3A40;
    --border-strong: #6A4E57;
    --accent: #F28BB0;
    --accent-hover: #F79DBE;
    --text: #FDF2F5;
    --text-2: #D4B9C1;
    --text-3: #9D8089;
    --shadow: 0 14px 36px rgba(0, 0, 0, 0.42);
  }

  * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
  body {
    background: var(--bg); color: var(--text);
    font-family: "Nunito", system-ui, -apple-system, sans-serif;
    min-height: 100dvh; display: flex; flex-direction: column;
    transition: background .3s ease, color .3s ease;
  }

  header {
    position: sticky; top: 0; z-index: 25;
    background: color-mix(in srgb, var(--bg) 90%, transparent);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border-bottom: 1px solid var(--border);
    padding: 10px 16px;
    display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
  }
  .head-left { display: flex; align-items: center; gap: 10px; min-width: 0; flex: 1; }
  .back-btn {
    width: 34px; height: 34px; border-radius: 50%; flex-shrink: 0;
    background: var(--surface); border: 1.5px solid var(--border);
    color: var(--text); display: grid; place-items: center; text-decoration: none; font-weight: 800;
  }
  .title-wrap { min-width: 0; }
  .title { font-family: "Quicksand", sans-serif; font-size: 15.5px; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .sub { font-size: 12px; color: var(--text-2); display: flex; align-items: center; gap: 7px; font-weight: 600; }
  .dot { width: 7px; height: 7px; border-radius: 50%; background: #E05D72; display: inline-block; }
  .dot.on { background: var(--ok); }

  .top-btns { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
  button, a.btn {
    display: inline-flex; align-items: center; justify-content: center; gap: 5px;
    padding: 7px 13px; border-radius: 999px; font-size: 12.5px; font-weight: 700;
    font-family: inherit; cursor: pointer; text-decoration: none;
    background: var(--surface); color: var(--text); border: 1.5px solid var(--border-strong);
    transition: transform .1s, background .15s;
  }
  button:hover, a.btn:hover { background: var(--blush); }
  button:active { transform: scale(0.95); }
  button.primary { background: var(--accent); color: #FFF; border-color: var(--accent); }
  button.primary:hover { background: var(--accent-hover); }
  select.audio-sel {
    height: 33px; padding: 0 11px; border-radius: 999px; font-size: 12px; font-weight: 700;
    font-family: inherit; background: var(--surface); color: var(--text);
    border: 1.5px solid var(--border-strong); outline: none; cursor: pointer; max-width: 155px;
  }
  select.audio-sel:focus { border-color: var(--accent); }

  main {
    flex: 1; display: grid; grid-template-columns: 1fr 340px; gap: 16px;
    padding: 16px; max-width: 1460px; width: 100%; margin: 0 auto;
  }
  @media (max-width: 960px) { main { grid-template-columns: 1fr; padding: 10px 12px 28px; gap: 12px; } }

  .stage { display: flex; flex-direction: column; gap: 12px; }

  .player-frame {
    background: var(--surface); border: 1.5px solid var(--border);
    border-radius: 24px; padding: 12px; box-shadow: var(--shadow);
  }
  .video-box {
    position: relative; width: 100%; background: #0D0A0B;
    border-radius: 16px; overflow: hidden;
  }
  video { width: 100%; max-height: 68dvh; display: block; background: #000; outline: none; }

  .float-layer { position: absolute; inset: 0; pointer-events: none; overflow: hidden; z-index: 6; }
  .float-sticker {
    position: absolute; bottom: 16px; right: 20px; width: 52px; height: 52px;
    animation: floatUp 2.3s cubic-bezier(.22,.61,.36,1) forwards;
    filter: drop-shadow(0 6px 12px rgba(0,0,0,0.28));
  }
  @keyframes floatUp {
    0% { opacity: 0; transform: translate(0, 14px) scale(0.6) rotate(-8deg); }
    15% { opacity: 1; transform: translate(var(--dx1), -28px) scale(1.1) rotate(6deg); }
    65% { opacity: 1; transform: translate(var(--dx2), -145px) scale(1) rotate(-5deg); }
    100% { opacity: 0; transform: translate(var(--dx3), -235px) scale(0.85) rotate(8deg); }
  }

  .toast {
    position: absolute; top: 14px; left: 50%; transform: translateX(-50%) translateY(-8px);
    background: color-mix(in srgb, var(--surface) 94%, transparent);
    border: 1.5px solid var(--border-strong); color: var(--text);
    padding: 7px 15px; border-radius: 999px; font-size: 12.5px; font-weight: 700;
    pointer-events: none; opacity: 0; transition: .22s ease; white-space: nowrap; z-index: 8;
  }
  .toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }

  .controls-bar {
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px;
    margin-top: 10px; padding: 2px 4px;
  }
  .ctrl-group { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
  .time-pill {
    font-size: 12.5px; font-weight: 700; color: var(--text-2);
    background: var(--blush); border: 1px solid var(--border);
    padding: 5px 12px; border-radius: 999px; font-variant-numeric: tabular-nums;
  }

  .sticker-dock-wrap { display: flex; justify-content: center; }
  .sticker-dock {
    display: inline-flex; align-items: center; gap: 8px; flex-wrap: wrap; justify-content: center;
    background: var(--surface); border: 1.5px solid var(--border);
    padding: 8px 14px; border-radius: 999px; box-shadow: var(--shadow);
  }
  .stk-btn {
    width: 44px; height: 44px; padding: 5px; border-radius: 50%;
    border: 1.5px solid transparent; background: var(--blush);
    display: grid; place-items: center; cursor: pointer; transition: transform .15s, border-color .15s;
  }
  .stk-btn:hover { transform: translateY(-4px) scale(1.08); border-color: var(--accent); background: var(--blush-2); }
  .stk-btn:active { transform: scale(0.92); }
  .stk-btn svg { width: 30px; height: 30px; }

  .sidebar {
    background: var(--surface); border: 1.5px solid var(--border);
    border-radius: 24px; box-shadow: var(--shadow);
    display: flex; flex-direction: column; max-height: 82dvh; overflow: hidden;
  }
  .side-head {
    padding: 12px 14px; border-bottom: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between;
    background: var(--blush);
  }
  .side-title { font-family: "Quicksand", sans-serif; font-size: 14.5px; font-weight: 700; }
  .online-pill {
    font-size: 11.5px; font-weight: 700; color: var(--accent);
    background: var(--surface); border: 1px solid var(--border);
    padding: 3px 10px; border-radius: 999px;
  }

  .buddies-grid {
    padding: 12px; border-bottom: 1px solid var(--border);
    display: grid; grid-template-columns: repeat(auto-fill, minmax(70px, 1fr)); gap: 8px;
  }
  .buddy-card {
    background: var(--blush); border: 1.5px solid var(--border);
    border-radius: 16px; padding: 8px 4px; text-align: center;
    display: flex; flex-direction: column; align-items: center; gap: 4px;
    transition: .2s;
  }
  .buddy-avatar {
    width: 46px; height: 46px; border-radius: 50%; background: var(--surface);
    border: 2px solid var(--border-strong); display: grid; place-items: center;
    padding: 3px; position: relative;
  }
  .buddy-card.speaking .buddy-avatar {
    border-color: var(--accent);
    animation: pinkPulse 1.3s infinite;
  }
  @keyframes pinkPulse {
    0% { box-shadow: 0 0 0 0 rgba(240, 124, 165, 0.65); }
    70% { box-shadow: 0 0 0 9px rgba(240, 124, 165, 0); }
    100% { box-shadow: 0 0 0 0 rgba(240, 124, 165, 0); }
  }
  .buddy-name { font-size: 11.5px; font-weight: 700; max-width: 66px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  .chat-log {
    flex: 1; overflow-y: auto; padding: 12px; display: flex; flex-direction: column; gap: 9px; min-height: 190px;
  }
  .chat-row { display: flex; align-items: flex-start; gap: 8px; }
  .chat-av {
    width: 28px; height: 28px; border-radius: 50%; background: var(--blush);
    border: 1.5px solid var(--border); flex-shrink: 0; padding: 2px;
  }
  .chat-bubble {
    background: var(--blush); border: 1px solid var(--border);
    padding: 7px 12px; border-radius: 4px 16px 16px 16px;
    font-size: 13px; line-height: 1.4; word-break: break-word; max-width: 86%;
  }
  .chat-bubble b { display: block; font-size: 11.5px; color: var(--accent); margin-bottom: 1px; }
  .chat-sys { text-align: center; font-size: 11.5px; color: var(--text-3); font-weight: 700; padding: 2px 0; }

  .chat-form { display: flex; gap: 6px; padding: 10px 12px; border-top: 1px solid var(--border); background: var(--blush); }
  input {
    flex: 1; height: 38px; background: var(--surface); border: 1.5px solid var(--border-strong);
    color: var(--text); padding: 0 14px; border-radius: 999px; font-size: 13px; font-family: inherit; font-weight: 600; outline: none;
  }
  input:focus { border-color: var(--accent); }

  .overlay {
    position: fixed; inset: 0; z-index: 60; padding: 16px;
    background: color-mix(in srgb, var(--bg) 92%, transparent);
    backdrop-filter: blur(18px);
    display: flex; align-items: center; justify-content: center;
  }
  .join-card {
    width: 100%; max-width: 410px; background: var(--surface);
    border: 2px solid var(--border-strong); border-radius: 28px;
    padding: 24px 22px; box-shadow: var(--shadow);
    display: flex; flex-direction: column; gap: 14px; text-align: center;
  }
  .join-card h2 { font-family: "Quicksand", sans-serif; font-size: 20px; font-weight: 700; }
  .join-card p { font-size: 13px; color: var(--text-2); font-weight: 600; }
  .pick-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }
  .pick-item {
    background: var(--blush); border: 2px solid var(--border);
    border-radius: 18px; padding: 10px 4px; cursor: pointer;
    display: flex; flex-direction: column; align-items: center; gap: 5px;
    transition: .16s;
  }
  .pick-item.selected { border-color: var(--accent); background: var(--blush-2); transform: translateY(-2px); box-shadow: 0 6px 14px rgba(240,124,165,0.25); }
  .pick-item svg { width: 46px; height: 46px; }
  .pick-item span { font-size: 12px; font-weight: 700; color: var(--text); }
  .hidden { display: none !important; }
</style>
</head>
<body>
  <div id="joinOverlay" class="overlay">
    <div class="join-card">
      <div style="font-size:12px;font-weight:800;color:var(--accent);letter-spacing:.06em;">🎀 ZUBI COZY ROOM</div>
      <h2>__TITLE__</h2>
      <p>Pick your Watch Buddy &amp; enter your name to sync with your besties!</p>

      <div class="pick-grid" id="buddyPicker"></div>

      <input id="nameInput" type="text" maxlength="18" placeholder="Apna naam (e.g. Zubi / Asif)" style="height:44px;font-size:14px;" />
      <button id="joinBtn" class="primary" style="height:44px;font-size:14px;">✦ Enter Cozy Room</button>
    </div>
  </div>

  <header>
    <div class="head-left">
      <a href="/" class="back-btn" title="Back to Zubi Home">←</a>
      <div class="title-wrap">
        <div class="title">__TITLE__ 🎀</div>
        <div class="sub">
          <span id="connDot" class="dot"></span>
          <span id="connText">Connecting</span>
          <span>• __SIZE__</span>
        </div>
      </div>
    </div>
    <div class="top-btns" id="topBtns">
      <select id="audioSelect" class="audio-sel hidden" title="Switch Audio Track"></select>
      <button id="dimBtn" type="button" title="Dim Lights">🌙 Dim Lights</button>
      <button id="micPulseBtn" type="button" title="Toggle Speaking Glow">🎙️ Mic Vibe</button>
      <button id="copyBtn" type="button">🔗 Invite</button>
      <button id="resyncBtn" class="primary" type="button">↻ Sync</button>
    </div>
  </header>

  <main>
    <section class="stage">
      <div class="player-frame">
        <div class="video-box">
          <video id="player" controls playsinline preload="auto" src="/media/__ROOM_ID__"></video>
          <div id="floatLayer" class="float-layer"></div>
          <div id="toast" class="toast">Synced</div>
        </div>

        <div class="controls-bar">
          <div class="ctrl-group">
            <button data-jump="-30" type="button">« 30s</button>
            <button data-jump="-10" type="button">« 10s</button>
            <button id="togglePlayBtn" class="primary" type="button">▶ Play</button>
            <button data-jump="10" type="button">10s »</button>
            <button data-jump="30" type="button">30s »</button>
          </div>
          <span id="timeBadge" class="time-pill">00:00 / 00:00</span>
        </div>
      </div>

      <div class="sticker-dock-wrap">
        <div class="sticker-dock" id="stickerDock"></div>
      </div>
    </section>

    <aside class="sidebar">
      <div class="side-head">
        <span class="side-title">Watch Buddies &amp; Chat</span>
        <span id="viewerCount" class="online-pill">0 online</span>
      </div>
      <div id="buddiesBox" class="buddies-grid"></div>
      <div id="chatLog" class="chat-log"></div>
      <form id="chatForm" class="chat-form">
        <input id="chatInput" type="text" maxlength="250" placeholder="Type a cute message..." autocomplete="off" />
        <button type="submit" class="primary" style="height:38px;padding:0 16px;">Send</button>
      </form>
    </aside>
  </main>

<script>
(() => {
  const ROOM_ID = "__ROOM_ID__";

  const BUDDY_LIST = [
    { id: "mimi", label: "Mimi", svg: `<svg viewBox="0 0 64 64"><path d="M12 34C12 18 52 18 52 34" fill="none" stroke="#F07CA5" stroke-width="4" stroke-linecap="round"/><rect x="8" y="30" width="7" height="14" rx="3.5" fill="#F8A5C2" stroke="#463138" stroke-width="1.8"/><rect x="49" y="30" width="7" height="14" rx="3.5" fill="#F8A5C2" stroke="#463138" stroke-width="1.8"/><ellipse cx="23" cy="17" rx="5" ry="12" fill="#FFFDF9" stroke="#463138" stroke-width="2.1"/><ellipse cx="23" cy="18" rx="2.3" ry="7.5" fill="#FBCFE0"/><ellipse cx="41" cy="17" rx="5" ry="12" fill="#FFFDF9" stroke="#463138" stroke-width="2.1"/><ellipse cx="41" cy="18" rx="2.3" ry="7.5" fill="#FBCFE0"/><circle cx="32" cy="38" r="18" fill="#FFFDF9" stroke="#463138" stroke-width="2.2"/><circle cx="25.5" cy="36.5" r="2.2" fill="#463138"/><circle cx="38.5" cy="36.5" r="2.2" fill="#463138"/><ellipse cx="21" cy="41.5" rx="3.8" ry="2.2" fill="#F8A5C2"/><ellipse cx="43" cy="41.5" rx="3.8" ry="2.2" fill="#F8A5C2"/><path d="M29 41.5Q32 44.5 35 41.5" fill="none" stroke="#463138" stroke-width="1.9" stroke-linecap="round"/></svg>` },
    { id: "yuki", label: "Yuki", svg: `<svg viewBox="0 0 64 64"><path d="M12 34C12 18 52 18 52 34" fill="none" stroke="#A78BFA" stroke-width="4" stroke-linecap="round"/><rect x="8" y="30" width="7" height="14" rx="3.5" fill="#C4B5FD" stroke="#463138" stroke-width="1.8"/><rect x="49" y="30" width="7" height="14" rx="3.5" fill="#C4B5FD" stroke="#463138" stroke-width="1.8"/><polygon points="16,28 20,12 31,22" fill="#E6D2C2" stroke="#463138" stroke-width="2.1" stroke-linejoin="round"/><polygon points="48,28 44,12 33,22" fill="#E6D2C2" stroke="#463138" stroke-width="2.1" stroke-linejoin="round"/><circle cx="32" cy="38" r="18" fill="#F6EDE4" stroke="#463138" stroke-width="2.2"/><path d="M23.5 37Q26 34 28.5 37" fill="none" stroke="#463138" stroke-width="2.1" stroke-linecap="round"/><path d="M35.5 37Q38 34 40.5 37" fill="none" stroke="#463138" stroke-width="2.1" stroke-linecap="round"/><ellipse cx="21" cy="42" rx="3.5" ry="2.1" fill="#F8A5C2"/><ellipse cx="43" cy="42" rx="3.5" ry="2.1" fill="#F8A5C2"/><path d="M29 42Q32 45 35 42" fill="none" stroke="#463138" stroke-width="1.9" stroke-linecap="round"/></svg>` },
    { id: "bunbun", label: "BunBun", svg: `<svg viewBox="0 0 64 64"><path d="M12 34C12 18 52 18 52 34" fill="none" stroke="#F07CA5" stroke-width="4" stroke-linecap="round"/><rect x="8" y="30" width="7" height="14" rx="3.5" fill="#F8A5C2" stroke="#463138" stroke-width="1.8"/><rect x="49" y="30" width="7" height="14" rx="3.5" fill="#F8A5C2" stroke="#463138" stroke-width="1.8"/><circle cx="18" cy="22" r="7" fill="#C99679" stroke="#463138" stroke-width="2.1"/><circle cx="46" cy="22" r="7" fill="#C99679" stroke="#463138" stroke-width="2.1"/><circle cx="32" cy="38" r="18" fill="#D6A68A" stroke="#463138" stroke-width="2.2"/><ellipse cx="32" cy="43" rx="7.5" ry="5.5" fill="#F7E3D4"/><circle cx="25.5" cy="35.5" r="2.2" fill="#463138"/><circle cx="38.5" cy="35.5" r="2.2" fill="#463138"/><circle cx="32" cy="41" r="2.1" fill="#463138"/></svg>` },
    { id: "pippin", label: "Pippin", svg: `<svg viewBox="0 0 64 64"><path d="M12 34C12 18 52 18 52 34" fill="none" stroke="#7CC6FE" stroke-width="4" stroke-linecap="round"/><rect x="8" y="30" width="7" height="14" rx="3.5" fill="#BAE0FF" stroke="#463138" stroke-width="1.8"/><rect x="49" y="30" width="7" height="14" rx="3.5" fill="#BAE0FF" stroke="#463138" stroke-width="1.8"/><circle cx="32" cy="38" r="18" fill="#FFE680" stroke="#463138" stroke-width="2.2"/><circle cx="25.5" cy="35.5" r="2.2" fill="#463138"/><circle cx="38.5" cy="35.5" r="2.2" fill="#463138"/><ellipse cx="32" cy="41.5" rx="5.5" ry="3.4" fill="#FF9F43" stroke="#463138" stroke-width="1.7"/><ellipse cx="20.5" cy="40.5" rx="3.2" ry="1.8" fill="#F8A5C2"/><ellipse cx="43.5" cy="40.5" rx="3.2" ry="1.8" fill="#F8A5C2"/></svg>` }
  ];
  const BUDDY_MAP = Object.fromEntries(BUDDY_LIST.map((b) => [b.id, b.svg]));

  const STICKERS = {
    bunny: `<svg viewBox="0 0 48 48"><ellipse cx="17" cy="13" rx="4.5" ry="10" fill="#FFFDF9" stroke="#463138" stroke-width="2"/><ellipse cx="31" cy="13" rx="4.5" ry="10" fill="#FFFDF9" stroke="#463138" stroke-width="2"/><ellipse cx="17" cy="14" rx="2" ry="6" fill="#FBCFE0"/><ellipse cx="31" cy="14" rx="2" ry="6" fill="#FBCFE0"/><circle cx="24" cy="29" r="14" fill="#FFFDF9" stroke="#463138" stroke-width="2.1"/><circle cx="19" cy="28" r="1.9" fill="#463138"/><circle cx="29" cy="28" r="1.9" fill="#463138"/><ellipse cx="15" cy="32" rx="3.2" ry="1.8" fill="#F8A5C2"/><ellipse cx="33" cy="32" rx="3.2" ry="1.8" fill="#F8A5C2"/><path d="M21 32Q24 35 27 32" fill="none" stroke="#463138" stroke-width="1.8" stroke-linecap="round"/></svg>`,
    bow: `<svg viewBox="0 0 48 48"><path d="M24 23C18 13 6 10 5 20C4 28 14 31 21 26Z" fill="#F8A5C2" stroke="#463138" stroke-width="2.1" stroke-linejoin="round"/><path d="M24 23C30 13 42 10 43 20C44 28 34 31 27 26Z" fill="#F8A5C2" stroke="#463138" stroke-width="2.1" stroke-linejoin="round"/><path d="M21 26L14 40L21 36L24 26" fill="#F07CA5" stroke="#463138" stroke-width="1.9" stroke-linejoin="round"/><path d="M27 26L34 40L27 36L24 26" fill="#F07CA5" stroke="#463138" stroke-width="1.9" stroke-linejoin="round"/><circle cx="24" cy="23" r="4.8" fill="#F07CA5" stroke="#463138" stroke-width="2.1"/></svg>`,
    popcorn: `<svg viewBox="0 0 48 48"><circle cx="16" cy="15" r="5" fill="#FFF3C4" stroke="#463138" stroke-width="1.8"/><circle cx="24" cy="12" r="5.5" fill="#FFF8DC" stroke="#463138" stroke-width="1.8"/><circle cx="32" cy="15" r="5" fill="#FFF3C4" stroke="#463138" stroke-width="1.8"/><polygon points="11,18 37,18 33,42 15,42" fill="#FFFFFF" stroke="#463138" stroke-width="2.1" stroke-linejoin="round"/><line x1="19" y1="18" x2="20" y2="42" stroke="#F07CA5" stroke-width="4"/><line x1="29" y1="18" x2="28" y2="42" stroke="#F07CA5" stroke-width="4"/></svg>`,
    cat: `<svg viewBox="0 0 48 48"><polygon points="10,20 14,7 22,15" fill="#E6D2C2" stroke="#463138" stroke-width="2" stroke-linejoin="round"/><polygon points="38,20 34,7 26,15" fill="#E6D2C2" stroke="#463138" stroke-width="2" stroke-linejoin="round"/><circle cx="24" cy="28" r="14" fill="#F6EDE4" stroke="#463138" stroke-width="2.1"/><path d="M16 26Q19 22 22 26" fill="none" stroke="#463138" stroke-width="2" stroke-linecap="round"/><path d="M26 26Q29 22 32 26" fill="none" stroke="#463138" stroke-width="2" stroke-linecap="round"/><path d="M20 31Q24 36 28 31Z" fill="#F07CA5" stroke="#463138" stroke-width="1.6"/></svg>`,
    heart: `<svg viewBox="0 0 48 48"><path d="M24 41C24 41 7 30 7 18.5C7 12.5 11.8 8 17.5 8C20.9 8 23.2 9.8 24 11.5C24.8 9.8 27.1 8 30.5 8C36.2 8 41 12.5 41 18.5C41 30 24 41 24 41Z" fill="#FF7597" stroke="#463138" stroke-width="2.2" stroke-linejoin="round"/><path d="M14 16C14 13.5 16 12 18 12" fill="none" stroke="#FFF" stroke-width="2.2" stroke-linecap="round"/></svg>`,
    cry: `<svg viewBox="0 0 48 48"><circle cx="24" cy="24" r="17" fill="#FFE680" stroke="#463138" stroke-width="2.2"/><rect x="14" y="23" width="4.5" height="14" rx="2" fill="#89CFF0"/><rect x="29.5" y="23" width="4.5" height="14" rx="2" fill="#89CFF0"/><circle cx="16.5" cy="21" r="2.2" fill="#463138"/><circle cx="31.5" cy="21" r="2.2" fill="#463138"/><path d="M19 31Q24 27 29 31" fill="none" stroke="#463138" stroke-width="2" stroke-linecap="round"/></svg>`
  };

  const video = document.getElementById("player");
  const floatLayer = document.getElementById("floatLayer");
  const toastEl = document.getElementById("toast");
  const connDot = document.getElementById("connDot");
  const connText = document.getElementById("connText");
  const viewerCount = document.getElementById("viewerCount");
  const buddiesBox = document.getElementById("buddiesBox");
  const chatLog = document.getElementById("chatLog");
  const chatForm = document.getElementById("chatForm");
  const chatInput = document.getElementById("chatInput");
  const timeBadge = document.getElementById("timeBadge");
  const joinOverlay = document.getElementById("joinOverlay");
  const nameInput = document.getElementById("nameInput");
  const joinBtn = document.getElementById("joinBtn");
  const togglePlayBtn = document.getElementById("togglePlayBtn");
  const dimBtn = document.getElementById("dimBtn");
  const micPulseBtn = document.getElementById("micPulseBtn");
  const audioSelect = document.getElementById("audioSelect");

  // Stable tab ID (page refresh par duplicate buddy nahi banega)
  const cidKey = `zubi_cid_${ROOM_ID}`;
  let myCid = sessionStorage.getItem(cidKey);
  if (!myCid) {
    myCid = Math.random().toString(36).slice(2, 10);
    sessionStorage.setItem(cidKey, myCid);
  }

  let myName = localStorage.getItem("zubi_name") || "";
  let myAvatar = localStorage.getItem("zubi_avatar") || "mimi";
  let mySpeaking = false;
  let joined = false;
  let lastSeq = -1;
  let lastMsgId = 0;
  let lastReactId = 0;
  let lastBuddiesHash = "";

  // Audio Track Sync State
  let curAudioVer = 0;
  let curAudioIdx = 0;
  let audioTracksLoaded = false;
  let audioReloading = false;

  // Anti-Ping-Pong & Scrub-Smart Sync Locks
  let pendingPosts = 0;
  let lastLocalActionAt = 0;
  let remoteLockUntil = 0;
  let remoteSeekActive = false;
  let mismatchTicks = 0;
  let pauseTimer = null;
  let seekTimer = null;
  let localScrubbing = false;
  let intendedPlayOnSeek = false;
  let polling = false;
  let roomGone = false;
  let toastTimer = null;

  nameInput.value = myName;

  function setDim(isDim) {
    document.body.classList.toggle("dim-mode", isDim);
    dimBtn.textContent = isDim ? "☀️ Lights On" : "🌙 Dim Lights";
    localStorage.setItem("zubi_dim", isDim ? "1" : "0");
  }
  setDim(localStorage.getItem("zubi_dim") === "1");
  dimBtn.addEventListener("click", () => setDim(!document.body.classList.contains("dim-mode")));

  const buddyPicker = document.getElementById("buddyPicker");
  BUDDY_LIST.forEach((b) => {
    const el = document.createElement("button");
    el.type = "button";
    el.className = "pick-item" + (b.id === myAvatar ? " selected" : "");
    el.innerHTML = `${b.svg}<span>${b.label}</span>`;
    el.addEventListener("click", () => {
      myAvatar = b.id;
      localStorage.setItem("zubi_avatar", myAvatar);
      buddyPicker.querySelectorAll(".pick-item").forEach((x) => x.classList.remove("selected"));
      el.classList.add("selected");
    });
    buddyPicker.appendChild(el);
  });

  const stickerDock = document.getElementById("stickerDock");
  Object.entries(STICKERS).forEach(([key, svg]) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "stk-btn";
    btn.title = key;
    btn.innerHTML = svg;
    btn.addEventListener("click", () => {
      spawnFloatingSticker(key);
      if (joined) postAction("react", { sticker: key });
    });
    stickerDock.appendChild(btn);
  });

  function spawnFloatingSticker(key) {
    const svg = STICKERS[key];
    if (!svg) return;
    const node = document.createElement("div");
    node.className = "float-sticker";
    node.innerHTML = svg;
    const r = (min, max) => Math.round(min + Math.random() * (max - min));
    node.style.right = r(14, 72) + "px";
    node.style.setProperty("--dx1", r(-22, 16) + "px");
    node.style.setProperty("--dx2", r(-38, 24) + "px");
    node.style.setProperty("--dx3", r(-45, 30) + "px");
    floatLayer.appendChild(node);
    setTimeout(() => node.remove(), 2350);
  }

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

  function addChat(name, text, avatar = "mimi", isSys = false) {
    if (isSys) {
      const s = document.createElement("div");
      s.className = "chat-sys";
      s.textContent = text;
      chatLog.appendChild(s);
    } else {
      const row = document.createElement("div");
      row.className = "chat-row";
      const av = document.createElement("div");
      av.className = "chat-av";
      av.innerHTML = BUDDY_MAP[avatar] || BUDDY_MAP.mimi;
      const bub = document.createElement("div");
      bub.className = "chat-bubble";
      const b = document.createElement("b");
      b.textContent = name;
      const sp = document.createElement("span");
      sp.textContent = text;
      bub.appendChild(b);
      bub.appendChild(sp);
      row.appendChild(av);
      row.appendChild(bub);
      chatLog.appendChild(row);
    }
    chatLog.scrollTop = chatLog.scrollHeight;
  }

  function renderBuddies(list) {
    const hash = JSON.stringify(list);
    if (hash === lastBuddiesHash) return;
    lastBuddiesHash = hash;
    viewerCount.textContent = `${list.length} online`;
    buddiesBox.innerHTML = "";
    list.forEach((v) => {
      const card = document.createElement("div");
      card.className = "buddy-card" + (v.speaking ? " speaking" : "");
      card.innerHTML = `
        <div class="buddy-avatar">${BUDDY_MAP[v.avatar] || BUDDY_MAP.mimi}</div>
        <div class="buddy-name"></div>
      `;
      card.querySelector(".buddy-name").textContent = (v.name || "Bestie") + (v.speaking ? " 🎙️" : "");
      buddiesBox.appendChild(card);
    });
  }

  function lockRemote(ms = 1200) { remoteLockUntil = Math.max(remoteLockUntil, Date.now() + ms); }
  function isRemoteLocked() { return audioReloading || remoteSeekActive || Date.now() < remoteLockUntil; }
  function markLocalAction() { lastLocalActionAt = Date.now(); mismatchTicks = 0; }

  function populateAudioDropdown(tracks, activeIdx) {
    if (!tracks || tracks.length <= 1) return;
    if (!audioTracksLoaded) {
      audioTracksLoaded = true;
      audioSelect.innerHTML = "";
      tracks.forEach((tr) => {
        const opt = document.createElement("option");
        opt.value = String(tr.index);
        opt.textContent = "🔊 " + tr.label;
        audioSelect.appendChild(opt);
      });
      audioSelect.classList.remove("hidden");
    }
    if (!audioReloading) audioSelect.value = String(activeIdx || 0);
  }

  function reloadVideoWithAudio(newIdx, newVer, targetPos, shouldPlay, label) {
    audioReloading = true;
    curAudioIdx = newIdx;
    curAudioVer = newVer;
    audioSelect.value = String(newIdx);
    clearTimeout(pauseTimer); clearTimeout(seekTimer);
    pauseTimer = null; seekTimer = null; localScrubbing = false;
    lockRemote(3000);

    const safePos = Math.max(0, Number(targetPos) || video.currentTime || 0);
    video.src = `/media/${ROOM_ID}?a=${newIdx}&v=${newVer}`;
    const finishReload = () => {
      lockRemote(1600);
      try { video.currentTime = safePos; } catch (_) {}
      if (shouldPlay) video.play().catch(() => showToast("Tap ▶ Play to resume"));
      else video.pause();
      togglePlayBtn.textContent = shouldPlay ? "❚❚ Pause" : "▶ Play";
      showToast(`🔊 Audio: ${label || "Updated"}`);
      setTimeout(() => { audioReloading = false; }, 1000);
    };
    video.addEventListener("loadedmetadata", finishReload, { once: true });
    setTimeout(() => { audioReloading = false; }, 8000);
    video.load();
  }

  audioSelect.addEventListener("change", async () => {
    if (audioReloading) return;
    const idx = Number(audioSelect.value);
    audioReloading = true;
    audioSelect.disabled = true;
    showToast("🔊 Switching audio track (5-12s)...");
    try {
      const res = await fetch(`/api/audio/${ROOM_ID}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ index: idx, actor: myName || "Bestie" }),
      });
      const out = await res.json();
      if (res.ok && out.ok) {
        lastSeq = Math.max(lastSeq, out.seq || lastSeq);
        reloadVideoWithAudio(out.audio_index, out.audio_ver, out.position ?? video.currentTime, out.playing ?? !video.paused, out.label);
      } else {
        showToast(out.error || "Audio switch failed");
        audioSelect.value = String(curAudioIdx);
        audioReloading = false;
      }
    } catch (_) {
      showToast("Audio switch error");
      audioSelect.value = String(curAudioIdx);
      audioReloading = false;
    } finally {
      audioSelect.disabled = false;
    }
  });

  function applyRemoteState(st, reasonText = "") {
    if (!joined || audioReloading) return;
    clearTimeout(pauseTimer); clearTimeout(seekTimer);
    pauseTimer = null; seekTimer = null; localScrubbing = false; mismatchTicks = 0;
    lockRemote(1500);

    const targetPos = Math.max(0, Number(st.position) || 0);
    if (Math.abs((video.currentTime || 0) - targetPos) > 0.8) {
      remoteSeekActive = true;
      try { video.currentTime = targetPos; } catch (_) { remoteSeekActive = false; }
      setTimeout(() => { remoteSeekActive = false; }, 4000);
    }
    if (st.playing) {
      if (video.paused) video.play().catch(() => showToast("Tap ▶ Play to resume"));
    } else {
      if (!video.paused) video.pause();
    }
    togglePlayBtn.textContent = st.playing ? "❚❚ Pause" : "▶ Play";
    if (reasonText) showToast(reasonText);
  }

  function handleSyncData(data, forceApply = false, reqStartedAt = 0) {
    connDot.classList.add("on");
    connText.textContent = "Synced";
    renderBuddies(data.viewers || []);
    populateAudioDropdown(data.audio_tracks || [], data.audio_index || 0);

    (data.messages || []).forEach((m) => {
      if (m.id > lastMsgId) {
        lastMsgId = m.id;
        addChat(m.name, m.text, m.avatar || "mimi", m.sys);
      }
    });

    (data.reactions || []).forEach((r) => {
      if (r.id > lastReactId) {
        lastReactId = r.id;
        if (!forceApply && r.sender !== myCid) {
          spawnFloatingSticker(r.sticker);
        }
      }
    });

    // Audio track version sync (join ya remote switch par)
    if (curAudioVer === 0) {
      curAudioVer = data.audio_ver || 1;
      curAudioIdx = data.audio_index || 0;
      if (curAudioIdx > 0) {
        reloadVideoWithAudio(curAudioIdx, curAudioVer, data.position, data.playing, data.audio_label);
        lastSeq = Math.max(lastSeq, data.seq);
        return;
      }
    } else if (!audioReloading && data.audio_ver && data.audio_ver > curAudioVer) {
      lastSeq = Math.max(lastSeq, data.seq);
      reloadVideoWithAudio(data.audio_index || 0, data.audio_ver, data.position, data.playing, data.audio_label);
      return;
    }

    if (forceApply) {
      lastSeq = Math.max(lastSeq, data.seq);
      applyRemoteState(data, `Synced at ${fmtTime(data.position)}`);
      return;
    }

    if (data.seq < lastSeq) return;
    if (pendingPosts > 0 || audioReloading) return;
    if (reqStartedAt && reqStartedAt < lastLocalActionAt) return;

    if (data.seq > lastSeq) {
      lastSeq = data.seq;
      if (data.last_sender !== myCid && data.last_action !== "audio") {
        let label = "";
        if (data.last_action === "play") label = `${data.last_actor} played • ${fmtTime(data.position)}`;
        else if (data.last_action === "pause") label = `${data.last_actor} paused • ${fmtTime(data.position)}`;
        else if (data.last_action === "seek") label = `${data.last_actor} jumped to ${fmtTime(data.position)}`;
        applyRemoteState(data, label);
      }
      return;
    }

    // Passive drift guard: sirf 2+ viewers hone par, jab video smoothly chal rahi ho
    if (
      (data.viewers || []).length > 1 &&
      !isRemoteLocked() && !localScrubbing && !video.seeking &&
      video.readyState >= 4 && (Date.now() - lastLocalActionAt) > 3500
    ) {
      const drift = Math.abs((video.currentTime || 0) - data.position);
      const mismatch = data.playing ? video.paused : !video.paused;
      if (drift > 4.5 || mismatch) {
        mismatchTicks += 1;
        if (mismatchTicks >= 3) applyRemoteState(data);
      } else {
        mismatchTicks = 0;
      }
    }
  }

  async function postAction(action, extra = {}) {
    if (roomGone) return null;
    const isPb = (action === "play" || action === "pause" || action === "seek");
    if (isPb) { markLocalAction(); pendingPosts += 1; }
    try {
      const res = await fetch(`/api/sync/${ROOM_ID}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          cid: myCid, name: myName, avatar: myAvatar, speaking: mySpeaking,
          action, since: lastMsgId, since_react: lastReactId, ...extra
        }),
      });
      if (res.status === 404) {
        roomGone = true;
        connDot.classList.remove("on");
        connText.textContent = "Room Ended";
        showToast("Room delete ho gaya ya server restart hua");
        return null;
      }
      if (!res.ok) return null;
      const data = await res.json();
      if (isPb) lastSeq = Math.max(lastSeq, data.seq);
      return data;
    } catch (_) {
      connDot.classList.remove("on"); connText.textContent = "Reconnecting";
      return null;
    } finally {
      if (isPb) pendingPosts = Math.max(0, pendingPosts - 1);
    }
  }

  async function pollLoop(forceSync = false) {
    if (!joined || roomGone || polling || pendingPosts > 0) return;
    polling = true;
    const startedAt = Date.now();
    try {
      const q = new URLSearchParams({
        cid: myCid, name: myName, avatar: myAvatar,
        speaking: mySpeaking ? "1" : "0",
        since: String(lastMsgId), since_react: String(lastReactId)
      });
      const res = await fetch(`/api/sync/${ROOM_ID}?${q.toString()}`, { cache: "no-store" });
      if (res.status === 404) {
        roomGone = true;
        connDot.classList.remove("on");
        connText.textContent = "Room Ended";
        showToast("Room close ho gaya hai");
      } else if (res.ok) {
        handleSyncData(await res.json(), forceSync, startedAt);
      } else {
        connDot.classList.remove("on"); connText.textContent = "Reconnecting";
      }
    } catch (_) {
      connDot.classList.remove("on"); connText.textContent = "Reconnecting";
    } finally { polling = false; }
  }

  // ---- Scrub-Safe Native Video Listeners ----
  video.addEventListener("seeking", () => {
    if (isRemoteLocked()) { lockRemote(1500); return; }
    if (!joined) return;
    if (!localScrubbing) {
      const hadPause = pauseTimer !== null;
      if (hadPause) { clearTimeout(pauseTimer); pauseTimer = null; }
      intendedPlayOnSeek = hadPause || !video.paused;
      localScrubbing = true;
    }
    markLocalAction();
  });

  video.addEventListener("waiting", () => {
    if (remoteSeekActive || isRemoteLocked()) lockRemote(1500);
  });

  video.addEventListener("seeked", () => {
    if (remoteSeekActive) { remoteSeekActive = false; lockRemote(800); return; }
    if (!joined || isRemoteLocked()) return;
    clearTimeout(pauseTimer); pauseTimer = null;
    clearTimeout(seekTimer); markLocalAction();

    seekTimer = setTimeout(() => {
      seekTimer = null;
      const shouldPlay = intendedPlayOnSeek || !video.paused;
      localScrubbing = false;
      if (shouldPlay && video.paused) { lockRemote(500); video.play().catch(() => {}); }
      postAction("seek", { position: video.currentTime, playing: shouldPlay });
    }, 240);
  });

  video.addEventListener("play", () => {
    togglePlayBtn.textContent = "❚❚ Pause";
    clearTimeout(pauseTimer); pauseTimer = null;
    if (!joined || isRemoteLocked() || localScrubbing || video.seeking) return;
    postAction("play", { position: video.currentTime });
  });

  video.addEventListener("pause", () => {
    togglePlayBtn.textContent = "▶ Play";
    if (!joined || isRemoteLocked() || localScrubbing || video.seeking) return;
    clearTimeout(pauseTimer);
    pauseTimer = setTimeout(() => {
      pauseTimer = null;
      if (!video.paused || video.seeking || localScrubbing || isRemoteLocked()) return;
      postAction("pause", { position: video.currentTime });
    }, 280);
  });

  video.addEventListener("ended", () => {
    togglePlayBtn.textContent = "▶ Play";
    if (joined && !isRemoteLocked()) postAction("pause", { position: video.duration || video.currentTime });
  });

  video.addEventListener("timeupdate", () => {
    timeBadge.textContent = `${fmtTime(video.currentTime)} / ${fmtTime(video.duration)}`;
  });

  document.querySelectorAll("[data-jump]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (audioReloading) return;
      const delta = Number(btn.dataset.jump);
      const next = Math.max(0, Math.min(video.duration || 1e9, (video.currentTime || 0) + delta));
      const shouldPlay = !video.paused;
      clearTimeout(pauseTimer); clearTimeout(seekTimer);
      pauseTimer = null; seekTimer = null; localScrubbing = false;
      lockRemote(900);
      video.currentTime = next;
      postAction("seek", { position: next, playing: shouldPlay });
      showToast(`Jumped to ${fmtTime(next)}`);
    });
  });

  togglePlayBtn.addEventListener("click", () => {
    if (video.paused) video.play().catch(() => {});
    else video.pause();
  });

  // Desktop keyboard shortcuts (Space, Left/Right arrows)
  document.addEventListener("keydown", (e) => {
    if (!joined || e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA" || e.target.tagName === "SELECT") return;
    if (e.code === "Space") { e.preventDefault(); togglePlayBtn.click(); }
    else if (e.code === "ArrowRight") { e.preventDefault(); document.querySelector('[data-jump="10"]')?.click(); }
    else if (e.code === "ArrowLeft") { e.preventDefault(); document.querySelector('[data-jump="-10"]')?.click(); }
  });

  micPulseBtn.addEventListener("click", async () => {
    mySpeaking = !mySpeaking;
    micPulseBtn.classList.toggle("primary", mySpeaking);
    micPulseBtn.textContent = mySpeaking ? "🎙️ Glowing" : "🎙️ Mic Vibe";
    if (joined) {
      const d = await postAction("vibe");
      if (d) handleSyncData(d, false);
    }
  });

  document.getElementById("resyncBtn").addEventListener("click", () => pollLoop(true));

  document.getElementById("copyBtn").addEventListener("click", async () => {
    const btn = document.getElementById("copyBtn");
    try {
      await navigator.clipboard.writeText(location.href);
      btn.textContent = "✓ Copied"; showToast("Invite link copied 🎀");
      setTimeout(() => (btn.textContent = "🔗 Invite"), 1600);
    } catch (_) { prompt("Share Zubi link:", location.href); }
  });

  chatForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const txt = chatInput.value.trim();
    if (!txt) return;
    chatInput.value = "";
    const d = await postAction("chat", { text: txt });
    if (d) handleSyncData(d, false);
  });

  joinBtn.addEventListener("click", async () => {
    myName = (nameInput.value.trim() || "Bestie").slice(0, 18);
    localStorage.setItem("zubi_name", myName);
    joined = true;
    joinOverlay.classList.add("hidden");
    lockRemote(2000);

    // Silent mobile autoplay unlock (no loud 0.2s audio blip!)
    const prevMuted = video.muted;
    video.muted = true;
    video.play().then(() => { video.pause(); video.muted = prevMuted; }).catch(() => { video.muted = prevMuted; });

    const initData = await postAction("join");
    if (initData) handleSyncData(initData, true);
    setInterval(() => pollLoop(false), 1000);

    // Auto-Unstick Watchdog (corrupt frame par 7s freeze -> +2s nudge)
    let lastWatchTime = -1;
    let stuckSec = 0;
    setInterval(() => {
      if (!joined || audioReloading || video.paused || video.seeking || localScrubbing) {
        stuckSec = 0;
        lastWatchTime = video.currentTime;
        return;
      }
      if (Math.abs(video.currentTime - lastWatchTime) < 0.05) {
        stuckSec += 1;
        if (stuckSec >= 7 && video.readyState >= 2) {
          stuckSec = 0;
          const jumpTo = Math.min(video.duration || 1e9, video.currentTime + 2.0);
          lockRemote(1200);
          try { video.currentTime = jumpTo; } catch (_) {}
          video.play().catch(() => {});
          showToast("Unstuck bad frame (+2s)");
        }
      } else {
        stuckSec = 0;
        lastWatchTime = video.currentTime;
      }
    }, 1000);
  });

  nameInput.addEventListener("keydown", (e) => { if (e.key === "Enter") joinBtn.click(); });

  // WhatsApp / Lock-Screen se wapas aate hi instant resync
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && joined) pollLoop(false);
  });

  const sendLeave = () => {
    if (!joined) return;
    const body = JSON.stringify({ cid: myCid, name: myName, action: "leave" });
    navigator.sendBeacon(`/api/sync/${ROOM_ID}`, new Blob([body], { type: "application/json" }));
  };
  window.addEventListener("pagehide", sendLeave);
  window.addEventListener("beforeunload", sendLeave);
})();
</script>
</body>
</html>
"""