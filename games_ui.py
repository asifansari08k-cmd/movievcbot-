# Zubi — Cozy Game Night Lobby & All 6 Animated Multiplayer Games (Glitch-Free Edition)
# Games: Ludo, Chess, Carrom, Saanp Seedhi, Connect 4, Tic-Tac-Toe

GAMES_LOBBY_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
<title>Zubi • Cozy Game Night</title>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Quicksand:wght@600;700&family=Nunito:wght@500;600;700;800&display=swap" rel="stylesheet" />
<style>
  :root {
    --bg: #FFF9F5;
    --surface: #FFFFFF;
    --blush: #FFF0F5;
    --blush-2: #FFE4EE;
    --cream-art: #FDF6EE;
    --border: #F5D5E0;
    --border-strong: #EDB8CA;
    --accent: #F07CA5;
    --accent-hover: #E56493;
    --text: #463138;
    --text-2: #7D626B;
    --text-3: #A68D96;
    --ok: #3EB489;
    --danger: #E05D72;
    --shadow: 0 10px 28px rgba(215, 130, 158, 0.14);
  }
  body.dim-mode {
    --bg: #241B1E;
    --surface: #302428;
    --blush: #3A2B30;
    --blush-2: #46343A;
    --cream-art: #3F3136;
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
    min-height: 100dvh; padding-bottom: 56px;
    transition: background .28s ease, color .28s ease;
  }

  header {
    position: sticky; top: 0; z-index: 30;
    background: color-mix(in srgb, var(--bg) 90%, transparent);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border-bottom: 1px solid var(--border);
  }
  .nav-inner {
    max-width: 1080px; margin: 0 auto; padding: 12px 18px;
    display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  }
  .brand {
    display: inline-flex; align-items: center; gap: 8px; text-decoration: none; color: var(--text);
    font-family: "Quicksand", sans-serif; font-size: 21px; font-weight: 700; letter-spacing: -0.02em;
  }
  .nav-links { display: flex; align-items: center; gap: 6px; }
  .nav-link {
    text-decoration: none; color: var(--text-2); font-size: 14px; font-weight: 700;
    padding: 7px 14px; border-radius: 999px; position: relative; transition: .18s;
  }
  .nav-link:hover, .nav-link.active { background: var(--blush-2); color: var(--text); }
  .nav-link.active::after {
    content: "🎀"; position: absolute; bottom: -11px; left: 50%; transform: translateX(-50%); font-size: 11px;
  }
  .nav-right { display: flex; align-items: center; gap: 8px; }

  .btn {
    display: inline-flex; align-items: center; justify-content: center; gap: 6px;
    padding: 8px 16px; border-radius: 999px; font-size: 13px; font-weight: 700;
    font-family: inherit; cursor: pointer; text-decoration: none;
    background: var(--surface); color: var(--text); border: 1.5px solid var(--border-strong);
    transition: transform .1s, background .16s;
    white-space: nowrap;
  }
  .btn:hover { background: var(--blush); }
  .btn:active { transform: scale(0.96); }
  .btn-pink {
    background: var(--accent); color: #FFF; border-color: var(--accent);
    box-shadow: 0 6px 16px rgba(240, 124, 165, 0.32);
  }
  .btn-pink:hover { background: var(--accent-hover); border-color: var(--accent-hover); }
  .btn-sm { padding: 6px 13px; font-size: 12.5px; }
  .btn-danger:hover { border-color: var(--danger); color: var(--danger); }
  .btn:disabled { opacity: 0.5; pointer-events: none; }

  .wrap { max-width: 1080px; margin: 22px auto 0; padding: 0 18px; display: flex; flex-direction: column; gap: 26px; }

  .hero {
    background: linear-gradient(135deg, var(--blush) 0%, var(--blush-2) 100%);
    border: 1.5px solid var(--border); border-radius: 26px; padding: 22px 26px;
    box-shadow: var(--shadow);
    display: grid; grid-template-columns: auto 1fr auto; align-items: center; gap: 22px;
  }
  @media (max-width: 860px) {
    .hero { grid-template-columns: 1fr; text-align: center; justify-items: center; padding: 20px 18px; }
  }
  .hero-copy h1 { font-family: "Quicksand", sans-serif; font-size: clamp(24px, 3.2vw, 31px); font-weight: 700; margin-bottom: 6px; }
  .hero-copy p { font-size: 14px; color: var(--text-2); font-weight: 600; line-height: 1.5; max-width: 400px; }

  .join-box {
    background: var(--surface); border: 1.5px solid var(--border);
    border-radius: 20px; padding: 14px 16px; min-width: 280px;
    display: flex; flex-direction: column; gap: 8px;
  }
  .join-box label { font-size: 12.5px; font-weight: 800; color: var(--text); text-align: left; }
  .join-row { display: flex; gap: 7px; }
  .code-input {
    flex: 1; min-width: 130px; height: 38px; padding: 0 13px; border-radius: 12px;
    background: var(--bg); border: 1.5px solid var(--border-strong);
    color: var(--text); font-family: inherit; font-size: 13px; font-weight: 700; outline: none;
  }
  .code-input:focus { border-color: var(--accent); }
  .code-input::placeholder { color: var(--text-3); font-weight: 600; }

  .catalog { display: grid; grid-template-columns: repeat(3, 1fr); gap: 18px; }
  @media (max-width: 900px) { .catalog { grid-template-columns: repeat(2, 1fr); } }
  @media (max-width: 580px) { .catalog { grid-template-columns: 1fr; } }

  .g-card {
    background: var(--surface); border: 1.5px solid var(--border);
    border-radius: 24px; padding: 14px; box-shadow: var(--shadow);
    display: flex; flex-direction: column; gap: 12px;
    transition: transform .16s ease, border-color .16s ease;
  }
  .g-card:hover { transform: translateY(-3px); border-color: var(--accent); }
  .g-art {
    height: 144px; border-radius: 16px; background: var(--cream-art);
    border: 1.5px solid var(--border); display: grid; place-items: center; overflow: hidden;
  }
  .g-art svg { width: 100%; height: 100%; max-width: 220px; max-height: 132px; }
  .g-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .g-name { font-family: "Quicksand", sans-serif; font-size: 17px; font-weight: 700; }
  .g-cap {
    font-size: 11px; font-weight: 800; color: var(--text-2);
    background: var(--blush); border: 1px solid var(--border);
    padding: 3px 9px; border-radius: 999px; white-space: nowrap;
  }
  .g-foot { display: flex; align-items: flex-end; justify-content: space-between; gap: 10px; margin-top: auto; }
  .g-desc { font-size: 12.5px; color: var(--text-2); font-weight: 600; line-height: 1.4; }

  .sec-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
  .sec-title { font-family: "Quicksand", sans-serif; font-size: 18px; font-weight: 700; }
  .active-list { display: grid; grid-template-columns: repeat(auto-fill, minmax(270px, 1fr)); gap: 12px; }
  .active-card {
    background: var(--surface); border: 1.5px solid var(--border); border-radius: 20px;
    padding: 14px 16px; box-shadow: var(--shadow); display: flex; flex-direction: column; gap: 10px;
  }
  .ac-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
  .ac-title { font-family: "Quicksand", sans-serif; font-size: 15px; font-weight: 700; }
  .ac-pill { font-size: 11px; font-weight: 800; padding: 3px 9px; border-radius: 999px; background: var(--blush); border: 1px solid var(--border); color: var(--accent); }
  .ac-sub { font-size: 12px; color: var(--text-2); font-weight: 600; }
  .ac-btns { display: flex; gap: 6px; }
  .ac-btns .btn-pink { flex: 1; }
  .empty {
    grid-column: 1 / -1; text-align: center; padding: 26px;
    background: var(--surface); border: 1.5px dashed var(--border-strong);
    border-radius: 20px; color: var(--text-2); font-size: 13px; font-weight: 600;
  }
  footer.arcade-foot { text-align: center; font-size: 12.5px; color: var(--text-3); font-weight: 700; padding-top: 8px; }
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
        <a href="/" class="nav-link">Home</a>
        <a href="/#roomsSection" class="nav-link">Rooms</a>
        <a href="/games" class="nav-link active">Games</a>
      </nav>
      <div class="nav-right">
        <button id="dimBtn" class="btn btn-sm" type="button">🌙 Dim</button>
        <a href="/" class="btn btn-pink btn-sm">🎬 Movies</a>
      </div>
    </div>
  </header>

  <main class="wrap">
    <section class="hero">
      <svg width="150" height="114" viewBox="0 0 160 120" fill="none" aria-hidden="true">
        <path d="M18 48L20 53L25 55L20 57L18 62L16 57L11 55L16 53Z" fill="#FFD166"/>
        <path d="M142 36L144 40L148 42L144 44L142 48L140 44L136 42L140 40Z" fill="#FFD166"/>
        <path d="M80 20C74 12 63 10 62 18C61 24 70 27 77 23Z" fill="#F8A5C2" stroke="#463138" stroke-width="1.8"/>
        <path d="M80 20C86 12 97 10 98 18C99 24 90 27 83 23Z" fill="#F8A5C2" stroke="#463138" stroke-width="1.8"/>
        <circle cx="80" cy="20" r="3.5" fill="#F07CA5" stroke="#463138" stroke-width="1.6"/>
        <ellipse cx="42" cy="26" rx="7" ry="18" transform="rotate(-12 42 26)" fill="#FFFDF9" stroke="#463138" stroke-width="2"/>
        <ellipse cx="42" cy="27" rx="3.4" ry="11" transform="rotate(-12 42 27)" fill="#FBCFE0"/>
        <ellipse cx="59" cy="24" rx="7" ry="18" transform="rotate(8 59 24)" fill="#FFFDF9" stroke="#463138" stroke-width="2"/>
        <ellipse cx="59" cy="25" rx="3.4" ry="11" transform="rotate(8 59 25)" fill="#FBCFE0"/>
        <circle cx="51" cy="56" r="22" fill="#FFFDF9" stroke="#463138" stroke-width="2"/>
        <circle cx="43" cy="54" r="2.2" fill="#463138"/>
        <circle cx="59" cy="54" r="2.2" fill="#463138"/>
        <ellipse cx="38" cy="59" rx="4" ry="2.2" fill="#F8A5C2"/>
        <ellipse cx="64" cy="59" rx="4" ry="2.2" fill="#F8A5C2"/>
        <path d="M48 59Q51 62 54 59" stroke="#463138" stroke-width="1.8" stroke-linecap="round"/>
        <ellipse cx="51" cy="88" rx="20" ry="18" fill="#FFFDF9" stroke="#463138" stroke-width="2"/>
        <polygon points="94,46 99,28 111,40" fill="#E6D2C2" stroke="#463138" stroke-width="2" stroke-linejoin="round"/>
        <polygon points="132,46 127,28 115,40" fill="#E6D2C2" stroke="#463138" stroke-width="2" stroke-linejoin="round"/>
        <circle cx="113" cy="58" r="21" fill="#F6EDE4" stroke="#463138" stroke-width="2"/>
        <path d="M104 56Q107 52 110 56" stroke="#463138" stroke-width="2" stroke-linecap="round"/>
        <path d="M116 56Q119 52 122 56" stroke="#463138" stroke-width="2" stroke-linecap="round"/>
        <ellipse cx="100" cy="61" rx="3.8" ry="2.1" fill="#F8A5C2"/>
        <ellipse cx="126" cy="61" rx="3.8" ry="2.1" fill="#F8A5C2"/>
        <path d="M110 61Q113 64 116 61" stroke="#463138" stroke-width="1.8" stroke-linecap="round"/>
        <ellipse cx="113" cy="88" rx="19" ry="17" fill="#F6EDE4" stroke="#463138" stroke-width="2"/>
        <rect x="52" y="76" width="26" height="26" rx="6" transform="rotate(-10 52 76)" fill="#CBE7FF" stroke="#463138" stroke-width="2"/>
        <circle cx="62" cy="84" r="2" fill="#463138"/><circle cx="71" cy="91" r="2" fill="#463138"/><circle cx="65" cy="94" r="2" fill="#463138"/>
        <rect x="82" y="80" width="26" height="26" rx="6" transform="rotate(8 82 80)" fill="#FFD6E5" stroke="#463138" stroke-width="2"/>
        <circle cx="91" cy="89" r="2" fill="#463138"/><circle cx="99" cy="90" r="2" fill="#463138"/><circle cx="90" cy="98" r="2" fill="#463138"/><circle cx="98" cy="99" r="2" fill="#463138"/>
      </svg>

      <div class="hero-copy">
        <h1>Cozy Game Night</h1>
        <p>Play classic board games with smooth animations, cozy sound effects, live chat &amp; cute stickers!</p>
      </div>

      <div class="join-box">
        <label for="roomCodeInput">Join with Room Code</label>
        <div class="join-row">
          <input id="roomCodeInput" class="code-input" type="text" maxlength="80" placeholder="Code ya link paste karo" />
          <button id="joinCodeBtn" class="btn btn-pink btn-sm" type="button">Join Table</button>
        </div>
      </div>
    </section>

    <section class="catalog">
      <div class="g-card">
        <div class="g-art">
          <svg viewBox="0 0 200 120" fill="none">
            <rect x="42" y="8" width="116" height="104" rx="14" fill="#FFFDF9" stroke="#7A5A63" stroke-width="2"/>
            <rect x="48" y="14" width="38" height="36" rx="8" fill="#B5E3C7" stroke="#7A5A63" stroke-width="1.6"/>
            <rect x="114" y="14" width="38" height="36" rx="8" fill="#F9B4CC" stroke="#7A5A63" stroke-width="1.6"/>
            <rect x="48" y="70" width="38" height="36" rx="8" fill="#FFE699" stroke="#7A5A63" stroke-width="1.6"/>
            <rect x="114" y="70" width="38" height="36" rx="8" fill="#B7DCFF" stroke="#7A5A63" stroke-width="1.6"/>
            <rect x="88" y="50" width="24" height="20" rx="4" fill="#FFE4EE" stroke="#7A5A63" stroke-width="1.4"/>
            <circle cx="60" cy="27" r="5" fill="#FFF" stroke="#7A5A63" stroke-width="1.5"/>
            <circle cx="74" cy="38" r="5" fill="#FFF" stroke="#7A5A63" stroke-width="1.5"/>
            <circle cx="126" cy="27" r="5" fill="#F07CA5" stroke="#7A5A63" stroke-width="1.5"/>
            <circle cx="140" cy="38" r="5" fill="#F07CA5" stroke="#7A5A63" stroke-width="1.5"/>
            <circle cx="60" cy="83" r="5" fill="#F4B942" stroke="#7A5A63" stroke-width="1.5"/>
            <circle cx="140" cy="94" r="5" fill="#6CA6F8" stroke="#7A5A63" stroke-width="1.5"/>
            <rect x="16" y="70" width="18" height="18" rx="4" transform="rotate(-12 16 70)" fill="#B5E3C7" stroke="#7A5A63" stroke-width="1.6"/>
            <rect x="166" y="34" width="18" height="18" rx="4" transform="rotate(14 166 34)" fill="#F9B4CC" stroke="#7A5A63" stroke-width="1.6"/>
          </svg>
        </div>
        <div class="g-head"><span class="g-name">Ludo</span><span class="g-cap">♡ 2–4P</span></div>
        <div class="g-foot">
          <div class="g-desc">Roll dice &amp; hop tile-by-tile to the home finish!</div>
          <button class="btn btn-pink btn-sm" data-create="ludo" type="button">🎲 Play</button>
        </div>
      </div>

      <div class="g-card">
        <div class="g-art">
          <svg viewBox="0 0 200 120" fill="none">
            <rect x="34" y="20" width="132" height="86" rx="12" fill="#E8C2CF" stroke="#7A5A63" stroke-width="2"/>
            <rect x="40" y="26" width="120" height="74" rx="7" fill="#FFF7F9" stroke="#7A5A63" stroke-width="1.4"/>
            <rect x="40" y="26" width="30" height="24" fill="#F3CBD8"/><rect x="100" y="26" width="30" height="24" fill="#F3CBD8"/>
            <rect x="70" y="50" width="30" height="24" fill="#F3CBD8"/><rect x="130" y="50" width="30" height="24" fill="#F3CBD8"/>
            <rect x="40" y="74" width="30" height="26" fill="#F3CBD8"/><rect x="100" y="74" width="30" height="26" fill="#F3CBD8"/>
            <text x="56" y="50" font-size="24" fill="#5A3E47">♜</text>
            <text x="90" y="48" font-size="28" fill="#5A3E47">♛</text>
            <text x="128" y="52" font-size="24" fill="#5A3E47">♞</text>
            <text x="72" y="90" font-size="26" fill="#FFFFFF" stroke="#5A3E47" stroke-width="1">♔</text>
            <text x="112" y="92" font-size="22" fill="#FFFFFF" stroke="#5A3E47" stroke-width="1">♙</text>
          </svg>
        </div>
        <div class="g-head"><span class="g-name">Chess</span><span class="g-cap">♡ 2P</span></div>
        <div class="g-foot">
          <div class="g-desc">Smooth gliding pieces, check chimes &amp; pastel board.</div>
          <button class="btn btn-pink btn-sm" data-create="chess" type="button">♟️ Play</button>
        </div>
      </div>

      <div class="g-card">
        <div class="g-art">
          <svg viewBox="0 0 200 120" fill="none">
            <rect x="42" y="10" width="116" height="100" rx="14" fill="#C89B7B" stroke="#6E4E3D" stroke-width="2.2"/>
            <rect x="52" y="19" width="96" height="82" rx="8" fill="#F8EBDC" stroke="#8C624A" stroke-width="1.6"/>
            <circle cx="60" cy="27" r="6" fill="#5E4034"/><circle cx="140" cy="27" r="6" fill="#5E4034"/>
            <circle cx="60" cy="93" r="6" fill="#5E4034"/><circle cx="140" cy="93" r="6" fill="#5E4034"/>
            <circle cx="100" cy="60" r="21" fill="none" stroke="#E589A8" stroke-width="1.6"/>
            <circle cx="100" cy="60" r="7" fill="#F07CA5" stroke="#5E4034" stroke-width="1.4"/>
            <circle cx="87" cy="54" r="5" fill="#FFFDF9" stroke="#6E4E3D" stroke-width="1.4"/>
            <circle cx="114" cy="65" r="5" fill="#6E4E3D" stroke="#FFF" stroke-width="1.2"/>
            <circle cx="128" cy="79" r="8" fill="#F9B4CC" stroke="#5E4034" stroke-width="1.6"/>
          </svg>
        </div>
        <div class="g-head"><span class="g-name">Carrom</span><span class="g-cap">♡ 2P • Physics</span></div>
        <div class="g-foot">
          <div class="g-desc">Real wooden clack sounds, sparks &amp; smooth physics.</div>
          <button class="btn btn-pink btn-sm" data-create="carrom" type="button">🎯 Play</button>
        </div>
      </div>

      <div class="g-card">
        <div class="g-art">
          <svg viewBox="0 0 200 120" fill="none">
            <rect x="42" y="10" width="116" height="100" rx="12" fill="#FFFDF9" stroke="#7A5A63" stroke-width="2"/>
            <path d="M42 35H158M42 60H158M42 85H158M71 10V110M100 10V110M129 10V110" stroke="#F5D5E0" stroke-width="1.4"/>
            <path d="M62 96L82 30M72 96L92 30" stroke="#C88D6B" stroke-width="3" stroke-linecap="round"/>
            <path d="M65 82H75M69 68H79M73 54H83M77 40H87" stroke="#C88D6B" stroke-width="2.4"/>
            <path d="M138 28C116 32 142 60 112 72C94 80 116 96 128 98" stroke="#68C39F" stroke-width="7" stroke-linecap="round" fill="none"/>
            <circle cx="138" cy="28" r="6" fill="#68C39F" stroke="#463138" stroke-width="1.5"/>
            <circle cx="136" cy="27" r="1.4" fill="#463138"/><circle cx="140" cy="27" r="1.4" fill="#463138"/>
          </svg>
        </div>
        <div class="g-head"><span class="g-name">Saanp Seedhi</span><span class="g-cap">♡ 2–4P</span></div>
        <div class="g-foot">
          <div class="g-desc">Climb ladders with chimes &amp; slide down cute snakes!</div>
          <button class="btn btn-pink btn-sm" data-create="snakes" type="button">🐍 Play</button>
        </div>
      </div>

      <div class="g-card">
        <div class="g-art">
          <svg viewBox="0 0 200 120" fill="none">
            <rect x="44" y="16" width="112" height="84" rx="12" fill="#F8C8D8" stroke="#7A5A63" stroke-width="2"/>
            <rect x="38" y="96" width="124" height="10" rx="5" fill="#F4A7C1" stroke="#7A5A63" stroke-width="1.8"/>
            <circle cx="64" cy="36" r="7" fill="#FFF9F5" stroke="#C98FA4" stroke-width="1.5"/>
            <circle cx="88" cy="36" r="7" fill="#FFF9F5" stroke="#C98FA4" stroke-width="1.5"/>
            <circle cx="112" cy="36" r="7" fill="#FFF9F5" stroke="#C98FA4" stroke-width="1.5"/>
            <circle cx="136" cy="36" r="7" fill="#FFF9F5" stroke="#C98FA4" stroke-width="1.5"/>
            <circle cx="64" cy="58" r="7" fill="#F07CA5" stroke="#7A5A63" stroke-width="1.5"/>
            <circle cx="88" cy="58" r="7" fill="#FFE082" stroke="#7A5A63" stroke-width="1.5"/>
            <circle cx="112" cy="58" r="7" fill="#F07CA5" stroke="#7A5A63" stroke-width="1.5"/>
            <circle cx="136" cy="58" r="7" fill="#FFF9F5" stroke="#C98FA4" stroke-width="1.5"/>
            <circle cx="64" cy="80" r="7" fill="#FFE082" stroke="#7A5A63" stroke-width="1.5"/>
            <circle cx="88" cy="80" r="7" fill="#F07CA5" stroke="#7A5A63" stroke-width="1.5"/>
            <circle cx="112" cy="80" r="7" fill="#FFE082" stroke="#7A5A63" stroke-width="1.5"/>
            <circle cx="136" cy="80" r="7" fill="#F07CA5" stroke="#7A5A63" stroke-width="1.5"/>
          </svg>
        </div>
        <div class="g-head"><span class="g-name">Connect 4</span><span class="g-cap">♡ 2P</span></div>
        <div class="g-foot">
          <div class="g-desc">Bouncy gravity chip drops — match 4 in a row to win!</div>
          <button class="btn btn-pink btn-sm" data-create="c4" type="button">🔴 Play</button>
        </div>
      </div>

      <div class="g-card">
        <div class="g-art">
          <svg viewBox="0 0 200 120" fill="none">
            <rect x="50" y="10" width="100" height="100" rx="14" fill="#FFFDF9" stroke="#7A5A63" stroke-width="2"/>
            <path d="M83 18V102M117 18V102M58 43H142M58 77H142" stroke="#C59FA9" stroke-width="2.2" stroke-linecap="round"/>
            <text x="58" y="37" font-size="18">🎀</text>
            <text x="92" y="69" font-size="18">🎀</text>
            <text x="125" y="99" font-size="18">🎀</text>
            <text x="93" y="37" font-size="17">🤎</text>
            <text x="60" y="99" font-size="17">🤎</text>
          </svg>
        </div>
        <div class="g-head"><span class="g-name">Tic-Tac-Toe</span><span class="g-cap">♡ 2P</span></div>
        <div class="g-foot">
          <div class="g-desc">Spring-pop Pink Bows vs Cocoa Hearts rapid match!</div>
          <button class="btn btn-pink btn-sm" data-create="ttt" type="button">🎀 Play</button>
        </div>
      </div>
    </section>

    <section>
      <div class="sec-head">
        <h2 class="sec-title">🎀 Active Game Tables</h2>
        <button id="refreshBtn" class="btn btn-sm" type="button">↻ Refresh</button>
      </div>
      <div id="activeGames" class="active-list">
        <div class="empty">Loading active game tables...</div>
      </div>
    </section>

    <footer class="arcade-foot">🎲 Zubi Cozy Arcade • Play with live chat, sound effects &amp; floating stickers!</footer>
  </main>

<script>
(() => {
  const dimBtn = document.getElementById("dimBtn");
  function setDim(d) {
    document.body.classList.toggle("dim-mode", d);
    dimBtn.textContent = d ? "☀️ Light" : "🌙 Dim";
    localStorage.setItem("zubi_dim", d ? "1" : "0");
  }
  setDim(localStorage.getItem("zubi_dim") === "1");
  dimBtn.addEventListener("click", () => setDim(!document.body.classList.contains("dim-mode")));

  const codeInput = document.getElementById("roomCodeInput");
  document.getElementById("joinCodeBtn").addEventListener("click", () => {
    let raw = codeInput.value.trim();
    if (!raw) return codeInput.focus();
    const m = raw.match(/\/game\/([a-zA-Z0-9_-]+)/);
    const code = (m ? m[1] : raw).replace(/^#/, "").trim();
    if (!code) return codeInput.focus();
    location.href = `/game/${encodeURIComponent(code)}`;
  });
  codeInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") document.getElementById("joinCodeBtn").click();
  });

  document.querySelectorAll("[data-create]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const type = btn.dataset.create;
      const old = btn.textContent;
      btn.disabled = true; btn.textContent = "...";
      try {
        const res = await fetch("/api/games/create", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ type }),
        });
        const data = await res.json();
        if (data.game_id) location.href = `/game/${data.game_id}`;
      } catch (_) { alert("Room create nahi hua, dubara try karo!"); }
      finally { btn.disabled = false; btn.textContent = old; }
    });
  });

  const box = document.getElementById("activeGames");
  let lastLobbyHash = "";
  async function loadGames(force = false) {
    if (!force && document.hidden) return;
    try {
      const res = await fetch("/api/games", { cache: "no-store" });
      if (!res.ok) return;
      const data = await res.json();
      const list = data.games || [];
      const h = JSON.stringify(list);
      if (!force && h === lastLobbyHash) return;
      lastLobbyHash = h;

      if (!list.length) {
        box.innerHTML = `<div class="empty">Abhi koi active table nahi hai — upar se koi bhi game Play dabao!</div>`;
        return;
      }
      box.innerHTML = "";
      list.forEach((g) => {
        const c = document.createElement("div");
        c.className = "active-card";
        const link = `${location.origin}/game/${g.game_id}`;
        c.innerHTML = `
          <div class="ac-head">
            <div class="ac-title">${g.emoji} ${g.title}</div>
            <span class="ac-pill">${g.players}/${g.max_players} Players</span>
          </div>
          <div class="ac-sub">Code: <b>${g.game_id}</b> • <span class="ac-names"></span></div>
          <div class="ac-btns">
            <a class="btn btn-pink btn-sm" href="/game/${g.game_id}">Join Table</a>
            <button class="btn btn-sm copy-b" type="button">Copy</button>
            <button class="btn btn-sm btn-danger del-b" type="button">✕</button>
          </div>
        `;
        c.querySelector(".ac-names").textContent = g.player_names.length ? g.player_names.join(", ") : "Waiting for besties";
        const cb = c.querySelector(".copy-b");
        cb.onclick = async () => {
          try { await navigator.clipboard.writeText(link); cb.textContent = "Copied!"; setTimeout(() => cb.textContent = "Copy", 1400); }
          catch (_) { prompt("Share game link:", link); }
        };
        c.querySelector(".del-b").onclick = async () => {
          await fetch(`/api/games/${g.game_id}`, { method: "DELETE" });
          loadGames(true);
        };
        box.appendChild(c);
      });
    } catch (_) {}
  }
  document.getElementById("refreshBtn").addEventListener("click", () => loadGames(true));
  document.addEventListener("visibilitychange", () => { if (!document.hidden) loadGames(false); });
  loadGames(true);
  setInterval(() => loadGames(false), 3500);
})();
</script>
</body>
</html>
"""


GAME_ROOM_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
<title>__GAME_TITLE__ • Zubi</title>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Quicksand:wght@600;700&family=Nunito:wght@500;600;700;800&display=swap" rel="stylesheet" />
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
    --shadow: 0 10px 28px rgba(215, 130, 158, 0.16);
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
    --shadow: 0 14px 36px rgba(0, 0, 0, 0.44);
  }
  * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; user-select: none; }
  body {
    background: var(--bg); color: var(--text);
    font-family: "Nunito", system-ui, -apple-system, sans-serif;
    min-height: 100dvh; display: flex; flex-direction: column;
    transition: background .28s ease, color .28s ease;
  }

  header {
    position: sticky; top: 0; z-index: 25; padding: 10px 16px;
    background: color-mix(in srgb, var(--bg) 92%, transparent);
    backdrop-filter: blur(14px); border-bottom: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
  }
  .h-left { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
  .back-btn {
    width: 34px; height: 34px; border-radius: 50%; background: var(--surface);
    border: 1.5px solid var(--border); color: var(--text);
    display: grid; place-items: center; text-decoration: none; font-weight: 800;
  }
  .g-title { font-family: "Quicksand", sans-serif; font-size: 16.5px; font-weight: 700; }
  .room-pill {
    font-size: 12px; font-weight: 800; color: var(--text-2);
    background: var(--blush); border: 1px solid var(--border);
    padding: 4px 10px; border-radius: 999px;
  }
  .turn-pill {
    font-size: 12px; font-weight: 800; color: #1E7E5C;
    background: #E2F8EE; border: 1px solid #AEEBD1;
    padding: 4px 11px; border-radius: 999px;
  }
  body.dim-mode .turn-pill { background: #223B32; color: #8CE8C3; border-color: #356352; }

  .h-right { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }
  button {
    display: inline-flex; align-items: center; justify-content: center; gap: 5px;
    padding: 7px 13px; border-radius: 999px; font-size: 12.5px; font-weight: 700; font-family: inherit;
    cursor: pointer; background: var(--surface); color: var(--text); border: 1.5px solid var(--border-strong);
    transition: transform .1s, background .15s;
  }
  button:hover { background: var(--blush); }
  button:active { transform: scale(0.95); }
  button.primary { background: var(--accent); color: #FFF; border-color: var(--accent); }
  button.primary:hover { background: var(--accent-hover); }
  button:disabled { opacity: 0.45; pointer-events: none; }

  main {
    flex: 1; display: grid; grid-template-columns: 1fr 336px; gap: 16px;
    padding: 16px; max-width: 1380px; width: 100%; margin: 0 auto; align-items: start;
  }
  @media (max-width: 940px) { main { grid-template-columns: 1fr; padding: 10px 12px 28px; gap: 14px; } }

  .stage-col { display: flex; flex-direction: column; align-items: center; gap: 12px; }
  .board-card {
    width: 100%; background: var(--surface); border: 1.5px solid var(--border);
    border-radius: 26px; padding: 16px; box-shadow: var(--shadow);
    display: flex; flex-direction: column; align-items: center; gap: 12px;
    position: relative; overflow: hidden;
  }
  .board-stage { width: 100%; display: flex; flex-direction: column; align-items: center; gap: 12px; position: relative; }

  .float-layer { position: absolute; inset: 0; pointer-events: none; overflow: hidden; z-index: 16; }
  .float-sticker {
    position: absolute; bottom: 18px; right: 24px; width: 50px; height: 50px;
    animation: floatUp 2.2s cubic-bezier(.22,.61,.36,1) forwards;
    filter: drop-shadow(0 6px 12px rgba(70, 49, 56, 0.25));
  }
  @keyframes floatUp {
    0% { opacity: 0; transform: translate(0, 12px) scale(0.6) rotate(-8deg); }
    16% { opacity: 1; transform: translate(var(--dx1), -32px) scale(1.1) rotate(6deg); }
    65% { opacity: 1; transform: translate(var(--dx2), -145px) scale(1) rotate(-5deg); }
    100% { opacity: 0; transform: translate(var(--dx3), -240px) scale(0.85) rotate(8deg); }
  }
  .confetti-piece {
    position: absolute; top: -16px; width: 10px; height: 14px; border-radius: 3px;
    animation: confettiFall 2.4s cubic-bezier(.2,.7,.3,1) forwards;
  }
  @keyframes confettiFall {
    0% { opacity: 1; transform: translate(0, 0) rotate(0deg); }
    100% { opacity: 0; transform: translate(var(--cx), 520px) rotate(var(--cr)); }
  }

  canvas.game-cv {
    width: min(90vw, 490px); height: min(90vw, 490px);
    border-radius: 20px; border: 2px solid var(--border-strong);
    touch-action: none; display: block; background: #FFFDF9;
    box-shadow: 0 10px 26px rgba(140, 94, 70, 0.14);
  }

  .sticker-dock {
    display: inline-flex; align-items: center; gap: 7px; flex-wrap: wrap; justify-content: center;
    background: var(--surface); border: 1.5px solid var(--border);
    padding: 7px 13px; border-radius: 999px; box-shadow: var(--shadow);
  }
  .stk-btn {
    width: 42px; height: 42px; padding: 5px; border-radius: 50%;
    border: 1.5px solid transparent; background: var(--blush);
    display: grid; place-items: center; cursor: pointer; font-size: 20px;
    transition: transform .15s, border-color .15s;
  }
  .stk-btn:hover { transform: translateY(-4px) scale(1.08); border-color: var(--accent); background: var(--blush-2); }
  .stk-btn svg { width: 28px; height: 28px; }

  /* Tic-Tac-Toe */
  .ttt-wrap {
    background: #FFF9F5; border: 2px solid var(--border-strong); border-radius: 24px;
    padding: 16px; box-shadow: inset 0 0 0 3px var(--blush);
  }
  body.dim-mode .ttt-wrap { background: #3A2B30; }
  .ttt-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; width: min(82vw, 300px); }
  .ttt-cell {
    aspect-ratio: 1; border-radius: 18px; background: var(--surface);
    border: 2px solid var(--border-strong); display: grid; place-items: center;
    cursor: pointer; transition: background .15s, transform .15s; padding: 14px;
  }
  .ttt-cell:hover { background: var(--blush); }
  .ttt-cell.win {
    background: var(--blush-2); border-color: var(--accent);
    animation: winPulse 0.9s ease-in-out infinite alternate;
  }
  .ttt-cell svg { width: 100%; height: 100%; }
  .ttt-cell.pop-in svg { animation: tttPop 0.36s cubic-bezier(.34,1.56,.64,1); }
  @keyframes tttPop {
    0% { opacity: 0; transform: scale(0.15) rotate(-22deg); }
    100% { opacity: 1; transform: scale(1) rotate(0deg); }
  }
  @keyframes winPulse {
    0% { transform: scale(1); box-shadow: 0 0 0 0 rgba(240,124,165,0.45); }
    100% { transform: scale(1.06); box-shadow: 0 0 16px rgba(240,124,165,0.5); }
  }

  /* Connect 4 */
  .c4-wrap { display: flex; flex-direction: column; align-items: center; gap: 6px; width: min(90vw, 420px); }
  .c4-nums { display: grid; grid-template-columns: repeat(7, 1fr); gap: 6px; width: 100%; padding: 0 12px; }
  .c4-num {
    text-align: center; font-size: 11.5px; font-weight: 800; color: var(--text-2);
    background: var(--blush); border: 1px solid var(--border); border-radius: 999px; padding: 2px 0; cursor: pointer;
    transition: .14s;
  }
  .c4-num:hover { background: var(--accent); color: #FFF; }
  .c4-board {
    width: 100%; background: #F5A3BF; border: 3px solid #D97296; border-radius: 22px;
    padding: 10px; display: grid; grid-template-columns: repeat(7, 1fr); gap: 7px;
    box-shadow: 0 8px 20px rgba(217, 114, 150, 0.28); overflow: hidden;
  }
  .c4-slot {
    aspect-ratio: 1; border-radius: 50%; background: var(--bg);
    border: 2px solid rgba(70, 49, 56, 0.14); cursor: pointer; position: relative;
  }
  .c4-disc { position: absolute; inset: -1px; border-radius: 50%; }
  .c4-disc.p0 { background: radial-gradient(circle at 32% 30%, #FF8EB4, #EC4C84); border: 2px solid #B83364; }
  .c4-disc.p1 { background: radial-gradient(circle at 32% 30%, #FFF0A6, #F5C33B); border: 2px solid #C79B2A; }
  .c4-disc.win { box-shadow: 0 0 0 3px #FFF, 0 0 14px #FFF; animation: winPulse 0.8s ease-in-out infinite alternate; }
  .c4-disc.dropping { animation: c4Bounce 0.48s cubic-bezier(.32,0,.78,.28) forwards; }
  @keyframes c4Bounce {
    0% { transform: translateY(var(--drop-y)); }
    62% { transform: translateY(0%); }
    78% { transform: translateY(-16%); }
    90% { transform: translateY(0%); }
    95% { transform: translateY(-5%); }
    100% { transform: translateY(0%); }
  }

  /* Chess */
  .chess-outer { display: flex; flex-direction: column; align-items: center; gap: 6px; position: relative; }
  .chess-mid { display: flex; align-items: center; gap: 6px; position: relative; }
  .ch-ranks { display: grid; grid-template-rows: repeat(8, 1fr); height: min(86vw, 440px); font-size: 11px; font-weight: 800; color: var(--text-3); align-items: center; }
  .ch-files { display: grid; grid-template-columns: repeat(8, 1fr); width: min(86vw, 440px); margin-left: 16px; text-align: center; font-size: 11px; font-weight: 800; color: var(--text-3); }
  .chess-grid {
    display: grid; grid-template-columns: repeat(8, 1fr);
    width: min(86vw, 440px); aspect-ratio: 1;
    border-radius: 14px; overflow: hidden; border: 2.5px solid var(--border-strong); position: relative;
  }
  .ch-sq { display: grid; place-items: center; font-size: clamp(22px, 5.8vw, 34px); cursor: pointer; position: relative; line-height: 1; transition: background .15s; }
  .ch-sq.light { background: #FFF7F9; }
  .ch-sq.dark { background: #E9B9C9; }
  body.dim-mode .ch-sq.light { background: #F5E2E8; }
  body.dim-mode .ch-sq.dark { background: #AE7185; }
  .ch-sq.last-mv { background: #FFE3AE !important; }
  body.dim-mode .ch-sq.last-mv { background: #8E6E46 !important; }
  .ch-sq.sel { box-shadow: inset 0 0 0 3px #F07CA5; background: #FFD6E5 !important; }
  .ch-sq.hint::after { content: ""; width: 28%; height: 28%; border-radius: 50%; background: rgba(240, 124, 165, 0.78); position: absolute; }
  .ch-sq.cap { box-shadow: inset 0 0 0 3px #E05D72; }
  .pc-w { color: #FFFFFF; text-shadow: 0 1px 3px #463138, 0 0 2px #463138; }
  .pc-b { color: #4A3038; text-shadow: 0 1px 0 rgba(255,255,255,0.45); }
  .chess-fly {
    position: absolute; z-index: 15; pointer-events: none;
    display: grid; place-items: center; font-size: clamp(22px, 5.8vw, 34px); line-height: 1;
    transition: transform 0.28s cubic-bezier(0.22, 1, 0.36, 1);
    filter: drop-shadow(0 8px 10px rgba(70, 49, 56, 0.35));
  }

  /* Dice & Carrom Slider */
  .action-strip { display: flex; align-items: center; justify-content: center; gap: 12px; flex-wrap: wrap; width: 100%; }
  .dice-box {
    width: 54px; height: 54px; border-radius: 16px; background: var(--blush);
    border: 2px solid var(--accent); font-size: 28px; display: grid; place-items: center;
    box-shadow: 0 4px 12px rgba(240, 124, 165, 0.22);
  }
  .dice-box.rolling { animation: diceShake 0.44s ease-in-out infinite; }
  @keyframes diceShake {
    0% { transform: rotate(0deg) scale(1); }
    25% { transform: rotate(-18deg) scale(1.16) translateY(-4px); }
    50% { transform: rotate(18deg) scale(0.95); }
    75% { transform: rotate(-12deg) scale(1.12) translateY(-2px); }
    100% { transform: rotate(0deg) scale(1); }
  }
  .slider-wrap {
    display: flex; align-items: center; gap: 10px; width: min(90vw, 470px);
    background: var(--blush); padding: 9px 14px; border-radius: 999px; border: 1.5px solid var(--border);
  }
  input[type="range"] { flex: 1; accent-color: var(--accent); }

  /* Right Sidebar */
  .sidebar {
    background: var(--surface); border: 1.5px solid var(--border); border-radius: 24px;
    box-shadow: var(--shadow); display: flex; flex-direction: column; max-height: 82dvh; overflow: hidden;
  }
  .buddies-row {
    padding: 12px; border-bottom: 1px solid var(--border);
    display: grid; grid-template-columns: repeat(auto-fit, minmax(96px, 1fr)); gap: 8px;
    background: var(--blush);
  }
  .pl-card {
    background: var(--surface); border: 2px solid var(--border);
    border-radius: 18px; padding: 10px 6px; text-align: center;
    display: flex; flex-direction: column; align-items: center; gap: 4px; transition: .18s;
  }
  .pl-card.turn { border-color: var(--accent); box-shadow: 0 6px 16px rgba(240, 124, 165, 0.22); }
  .pl-card.offline { opacity: 0.55; }
  .pl-av {
    width: 48px; height: 48px; border-radius: 50%; background: var(--blush);
    border: 2px solid var(--border-strong); padding: 3px;
  }
  .pl-name { font-size: 12.5px; font-weight: 800; max-width: 90px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .pl-tag { font-size: 10.5px; font-weight: 800; padding: 2px 8px; border-radius: 999px; background: #E2F8EE; color: #1E7E5C; }
  .pl-tag.off { background: var(--blush); color: var(--text-3); }
  body.dim-mode .pl-tag { background: #223B32; color: #8CE8C3; }
  body.dim-mode .pl-tag.off { background: var(--blush); color: var(--text-3); }
  .pl-score { font-family: "Quicksand", sans-serif; font-size: 18px; font-weight: 700; color: var(--text); }

  .chat-log { flex: 1; overflow-y: auto; padding: 12px; display: flex; flex-direction: column; gap: 9px; min-height: 190px; user-select: text; }
  .chat-row { display: flex; align-items: flex-start; gap: 8px; }
  .chat-av { width: 28px; height: 28px; border-radius: 50%; background: var(--blush); border: 1.5px solid var(--border); flex-shrink: 0; padding: 2px; }
  .chat-bubble {
    background: var(--blush); border: 1px solid var(--border);
    padding: 7px 11px; border-radius: 4px 15px 15px 15px;
    font-size: 12.5px; line-height: 1.4; word-break: break-word; max-width: 86%;
  }
  .chat-bubble b { display: block; font-size: 11px; color: var(--accent); }
  .c-sys { text-align: center; font-size: 11.5px; color: var(--text-3); font-weight: 700; }
  .chat-form { display: flex; gap: 6px; padding: 10px 12px; border-top: 1px solid var(--border); background: var(--blush); }
  input[type="text"] {
    flex: 1; height: 38px; background: var(--surface); border: 1.5px solid var(--border-strong);
    color: var(--text); padding: 0 14px; border-radius: 999px; font-size: 13px; font-family: inherit; font-weight: 600; outline: none; user-select: text;
  }

  .overlay {
    position: fixed; inset: 0; z-index: 60; padding: 16px;
    background: color-mix(in srgb, var(--bg) 92%, transparent); backdrop-filter: blur(18px);
    display: flex; align-items: center; justify-content: center;
  }
  .join-card {
    width: 100%; max-width: 400px; background: var(--surface); border: 2px solid var(--border-strong);
    border-radius: 28px; padding: 24px 20px; box-shadow: var(--shadow);
    display: flex; flex-direction: column; gap: 14px; text-align: center;
  }
  .join-card h2 { font-family: "Quicksand", sans-serif; font-size: 20px; }
  .join-card p { font-size: 13px; color: var(--text-2); font-weight: 600; }
  .pick-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }
  .pick-item {
    background: var(--blush); border: 2px solid var(--border); border-radius: 16px;
    padding: 9px 4px; cursor: pointer; display: flex; flex-direction: column; align-items: center; gap: 4px; transition: .15s;
  }
  .pick-item.selected { border-color: var(--accent); background: var(--blush-2); transform: translateY(-2px); }
  .pick-item svg { width: 44px; height: 44px; }
  .pick-item span { font-size: 11.5px; font-weight: 700; color: var(--text); }
  .hidden { display: none !important; }
</style>
</head>
<body>
  <div id="joinOverlay" class="overlay">
    <div class="join-card">
      <div style="font-size:12px;font-weight:800;color:var(--accent);letter-spacing:.05em;">🎀 ZUBI GAME TABLE</div>
      <h2>__GAME_TITLE__</h2>
      <p>Pick your Watch Buddy &amp; join the table with your bestie!</p>
      <div class="pick-grid" id="buddyPicker"></div>
      <input id="nameInput" type="text" maxlength="18" placeholder="Apna naam (e.g. Zubi / Asif)" style="height:44px;font-size:14px;" />
      <button id="joinBtn" class="primary" style="height:44px;font-size:14px;">✦ Join Table</button>
    </div>
  </div>

  <header>
    <div class="h-left">
      <a href="/games" class="back-btn" title="All Games">←</a>
      <span class="g-title">__GAME_TITLE__ 🎀</span>
      <span class="room-pill">Room: __GAME_ID__</span>
      <span id="turnText" class="turn-pill">Waiting...</span>
    </div>
    <div class="h-right">
      <span id="seatBadge" class="room-pill">Joining...</span>
      <button id="sfxBtn" type="button" title="Toggle Sound Effects">🔊 Sound</button>
      <button id="dimBtn" type="button">🌙 Dim</button>
      <button id="copyBtn" type="button">🔗 Invite</button>
      <button id="resetBtn" class="primary" type="button">↻ Rematch</button>
    </div>
  </header>

  <main>
    <section class="stage-col">
      <div class="board-card">
        <div id="floatLayer" class="float-layer"></div>
        <div id="boardStage" class="board-stage"></div>
      </div>

      <div class="sticker-dock" id="stickerDock"></div>
    </section>

    <aside class="sidebar">
      <div id="playersBox" class="buddies-row"></div>
      <div id="chatLog" class="chat-log"></div>
      <form id="chatForm" class="chat-form">
        <input id="chatInput" type="text" maxlength="200" placeholder="Type a message..." autocomplete="off" />
        <button type="submit" class="primary" style="height:38px;padding:0 16px;">Send</button>
      </form>
    </aside>
  </main>

<script>
(() => {
  const GAME_ID = "__GAME_ID__";
  const GAME_TYPE = "__GAME_TYPE__";
  const PLAYER_COLORS = ["#F07CA5", "#68C39F", "#72AEFA", "#F5BD4F"];
  const COLOR_NAMES = ["Pink", "Mint", "Sky", "Honey"];

  // ==================== COZY WEB AUDIO SOUND ENGINE ====================
  const SFX = (() => {
    let ctx = null;
    let enabled = localStorage.getItem("zubi_sfx") !== "0";
    let lastHitAt = 0;

    function ensure() {
      if (!enabled) return null;
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      if (!ctx) ctx = new AC();
      if (ctx.state === "suspended") ctx.resume().catch(() => {});
      return ctx;
    }

    function tone(freq, dur, type = "sine", vol = 0.14, endFreq = null, delay = 0) {
      const c = ensure(); if (!c) return;
      const t0 = c.currentTime + delay;
      const osc = c.createOscillator();
      const gain = c.createGain();
      osc.type = type;
      osc.frequency.setValueAtTime(freq, t0);
      if (endFreq !== null) osc.frequency.exponentialRampToValueAtTime(Math.max(20, endFreq), t0 + dur);
      gain.gain.setValueAtTime(0.0001, t0);
      gain.gain.linearRampToValueAtTime(vol, t0 + 0.012);
      gain.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
      osc.connect(gain); gain.connect(c.destination);
      osc.start(t0); osc.stop(t0 + dur + 0.02);
    }

    function noiseBurst(dur, filterFreq, vol = 0.12, delay = 0) {
      const c = ensure(); if (!c) return;
      const t0 = c.currentTime + delay;
      const len = Math.max(1, Math.floor(c.sampleRate * dur));
      const buf = c.createBuffer(1, len, c.sampleRate);
      const d = buf.getChannelData(0);
      for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.exp(-i / (len * 0.35));
      const src = c.createBufferSource(); src.buffer = buf;
      const flt = c.createBiquadFilter(); flt.type = "bandpass"; flt.frequency.setValueAtTime(filterFreq, t0); flt.Q.value = 2.2;
      const g = c.createGain(); g.gain.setValueAtTime(vol, t0); g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
      src.connect(flt); flt.connect(g); g.connect(c.destination);
      src.start(t0);
    }

    return {
      isOn: () => enabled,
      toggle: () => { enabled = !enabled; localStorage.setItem("zubi_sfx", enabled ? "1" : "0"); if (enabled) SFX.click(); return enabled; },
      unlock: () => { ensure(); },
      click: () => tone(520, 0.06, "triangle", 0.09, 680),
      place: () => { tone(360, 0.09, "sine", 0.16, 620); tone(740, 0.08, "triangle", 0.08, 880, 0.04); },
      hop: (step = 0) => tone(420 + (step % 6) * 45, 0.085, "triangle", 0.14, 290),
      dice: () => {
        for (let i = 0; i < 6; i++) {
          noiseBurst(0.045, 1200 + Math.random() * 900, 0.14, i * 0.065);
          tone(220 + Math.random() * 180, 0.04, "triangle", 0.08, 120, i * 0.065);
        }
      },
      capture: () => {
        tone(540, 0.14, "sawtooth", 0.12, 160);
        noiseBurst(0.11, 800, 0.16, 0.02);
        tone(220, 0.18, "triangle", 0.14, 110, 0.08);
      },
      ladder: () => { [523, 659, 784, 1046].forEach((f, i) => tone(f, 0.15, "triangle", 0.14, f * 1.03, i * 0.085)); },
      snake: () => { tone(760, 0.48, "sine", 0.14, 190); tone(620, 0.42, "triangle", 0.08, 160, 0.06); },
      drop: () => {
        tone(260, 0.11, "sine", 0.18, 115);
        tone(340, 0.07, "sine", 0.11, 180, 0.11);
      },
      chessMove: () => { noiseBurst(0.045, 950, 0.15); tone(210, 0.075, "triangle", 0.15, 95); },
      check: () => { tone(660, 0.13, "triangle", 0.15); tone(880, 0.18, "triangle", 0.16, null, 0.11); },
      carromHit: (speed = 6) => {
        const now = performance.now();
        if (now - lastHitAt < 34) return;
        lastHitAt = now;
        const v = Math.min(0.24, Math.max(0.04, speed * 0.018));
        noiseBurst(0.032, 1900 + Math.random() * 600, v);
        tone(780 + Math.random() * 240, 0.038, "triangle", v * 0.6, 360);
      },
      carromPocket: (isQueen = false) => {
        tone(240, 0.14, "sine", 0.18, 95);
        noiseBurst(0.08, 600, 0.12, 0.02);
        if (isQueen) [587, 740, 880, 1175].forEach((f, i) => tone(f, 0.16, "triangle", 0.14, null, 0.05 + i * 0.07));
        else tone(523, 0.12, "triangle", 0.11, 659, 0.06);
      },
      sticker: () => { tone(580, 0.08, "sine", 0.1, 920); tone(880, 0.1, "sine", 0.08, 1240, 0.05); },
      chat: () => tone(640, 0.07, "sine", 0.07, 820),
      win: () => { [523, 659, 784, 1046, 1318].forEach((f, i) => tone(f, 0.24, "triangle", 0.15, null, i * 0.1)); }
    };
  })();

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
    heart: `<svg viewBox="0 0 48 48"><path d="M24 41C24 41 7 30 7 18.5C7 12.5 11.8 8 17.5 8C20.9 8 23.2 9.8 24 11.5C24.8 9.8 27.1 8 30.5 8C36.2 8 41 12.5 41 18.5C41 30 24 41 24 41Z" fill="#FF7597" stroke="#463138" stroke-width="2.2" stroke-linejoin="round"/></svg>`,
    cry: `<svg viewBox="0 0 48 48"><circle cx="24" cy="24" r="17" fill="#FFE680" stroke="#463138" stroke-width="2.2"/><rect x="14" y="23" width="4.5" height="14" rx="2" fill="#89CFF0"/><rect x="29.5" y="23" width="4.5" height="14" rx="2" fill="#89CFF0"/><circle cx="16.5" cy="21" r="2.2" fill="#463138"/><circle cx="31.5" cy="21" r="2.2" fill="#463138"/><path d="M19 31Q24 27 29 31" fill="none" stroke="#463138" stroke-width="2" stroke-linecap="round"/></svg>`,
    gg: `<svg viewBox="0 0 48 48"><circle cx="24" cy="24" r="17" fill="#FFE4EE" stroke="#463138" stroke-width="2.2"/><text x="24" y="31" text-anchor="middle" font-size="22">👍</text></svg>`,
    target: `<svg viewBox="0 0 48 48"><circle cx="24" cy="24" r="17" fill="#FFFDF9" stroke="#F07CA5" stroke-width="3"/><circle cx="24" cy="24" r="10" fill="#FFE4EE" stroke="#F07CA5" stroke-width="2.5"/><circle cx="24" cy="24" r="4.5" fill="#F07CA5"/></svg>`
  };

  const TTT_BOW = STICKERS.bow;
  const TTT_HEART = `<svg viewBox="0 0 48 48"><path d="M24 40C24 40 8 29.5 8 18.5C8 12.8 12.5 8.5 17.8 8.5C21 8.5 23.2 10.2 24 12C24.8 10.2 27 8.5 30.2 8.5C35.5 8.5 40 12.8 40 18.5C40 29.5 24 40 24 40Z" fill="#9A7268" stroke="#463138" stroke-width="2.2" stroke-linejoin="round"/></svg>`;
  const DICE_FACES = ["🎲", "⚀", "⚁", "⚂", "⚃", "⚄", "⚅"];

  // Stable tab CID (refresh par same fixed seat par reconnect hoga!)
  const cidKey = `zubi_gcid_${GAME_ID}`;
  let myCid = sessionStorage.getItem(cidKey);
  if (!myCid) {
    myCid = Math.random().toString(36).slice(2, 10);
    sessionStorage.setItem(cidKey, myCid);
  }

  let myName = localStorage.getItem("zubi_name") || "";
  let myAvatar = localStorage.getItem("zubi_avatar") || "mimi";
  let joined = false;
  let mySeat = -1;
  let lastSeq = -1;
  let lastMsgId = 0;
  let lastReactId = 0;
  let lastAnimId = 0;
  let lastShotId = 0;
  let lastPlayersHash = "";
  let lastWinnerAnnounced = null;
  let polling = false;
  let sendingMove = false;
  let isAnimating = false;
  let animGen = 0;
  let pendingRenderState = null;
  let roomGone = false;
  let currentData = null;

  const joinOverlay = document.getElementById("joinOverlay");
  const nameInput = document.getElementById("nameInput");
  const joinBtn = document.getElementById("joinBtn");
  const turnText = document.getElementById("turnText");
  const seatBadge = document.getElementById("seatBadge");
  const boardStage = document.getElementById("boardStage");
  const floatLayer = document.getElementById("floatLayer");
  const playersBox = document.getElementById("playersBox");
  const chatLog = document.getElementById("chatLog");
  const chatForm = document.getElementById("chatForm");
  const chatInput = document.getElementById("chatInput");
  const dimBtn = document.getElementById("dimBtn");
  const sfxBtn = document.getElementById("sfxBtn");

  nameInput.value = myName;

  function syncSfxBtn() { sfxBtn.textContent = SFX.isOn() ? "🔊 Sound" : "🔇 Muted"; }
  syncSfxBtn();
  sfxBtn.addEventListener("click", () => { SFX.toggle(); syncSfxBtn(); });

  function setDim(d) {
    document.body.classList.toggle("dim-mode", d);
    dimBtn.textContent = d ? "☀️ Light" : "🌙 Dim";
    localStorage.setItem("zubi_dim", d ? "1" : "0");
  }
  setDim(localStorage.getItem("zubi_dim") === "1");
  dimBtn.addEventListener("click", () => { SFX.click(); setDim(!document.body.classList.contains("dim-mode")); });

  function launchConfetti() {
    SFX.win();
    const cols = ["#F07CA5", "#FFE07D", "#68C39F", "#72AEFA", "#F8A5C2", "#FFFFFF"];
    for (let i = 0; i < 36; i++) {
      const p = document.createElement("div");
      p.className = "confetti-piece";
      p.style.left = (8 + Math.random() * 84) + "%";
      p.style.background = cols[i % cols.length];
      p.style.animationDelay = (Math.random() * 0.45) + "s";
      p.style.setProperty("--cx", Math.round((Math.random() - 0.5) * 180) + "px");
      p.style.setProperty("--cr", Math.round((Math.random() - 0.5) * 720) + "deg");
      floatLayer.appendChild(p);
      setTimeout(() => p.remove(), 2900);
    }
  }

  const buddyPicker = document.getElementById("buddyPicker");
  BUDDY_LIST.forEach((b) => {
    const el = document.createElement("button");
    el.type = "button";
    el.className = "pick-item" + (b.id === myAvatar ? " selected" : "");
    el.innerHTML = `${b.svg}<span>${b.label}</span>`;
    el.onclick = () => {
      SFX.click();
      myAvatar = b.id; localStorage.setItem("zubi_avatar", myAvatar);
      buddyPicker.querySelectorAll(".pick-item").forEach((x) => x.classList.remove("selected"));
      el.classList.add("selected");
    };
    buddyPicker.appendChild(el);
  });

  const stickerDock = document.getElementById("stickerDock");
  Object.entries(STICKERS).forEach(([key, svg]) => {
    const btn = document.createElement("button");
    btn.type = "button"; btn.className = "stk-btn"; btn.innerHTML = svg;
    btn.onclick = () => {
      SFX.sticker();
      spawnFloatingSticker(key);
      if (joined) sendGameAction("react", { sticker: key });
    };
    stickerDock.appendChild(btn);
  });

  function spawnFloatingSticker(key) {
    const svg = STICKERS[key]; if (!svg) return;
    const node = document.createElement("div");
    node.className = "float-sticker"; node.innerHTML = svg;
    const r = (a, b) => Math.round(a + Math.random() * (b - a));
    node.style.right = r(16, 80) + "px";
    node.style.setProperty("--dx1", r(-20, 16) + "px");
    node.style.setProperty("--dx2", r(-36, 22) + "px");
    node.style.setProperty("--dx3", r(-45, 28) + "px");
    floatLayer.appendChild(node);
    setTimeout(() => node.remove(), 2250);
  }

  document.getElementById("copyBtn").addEventListener("click", async () => {
    SFX.click();
    const b = document.getElementById("copyBtn");
    try { await navigator.clipboard.writeText(location.href); b.textContent = "✓ Copied"; setTimeout(() => b.textContent = "🔗 Invite", 1500); }
    catch (_) { prompt("Share game link:", location.href); }
  });

  function addChat(m, playSound = false) {
    if (m.sys) {
      const s = document.createElement("div"); s.className = "c-sys"; s.textContent = m.text;
      chatLog.appendChild(s);
    } else {
      const row = document.createElement("div"); row.className = "chat-row";
      const av = document.createElement("div"); av.className = "chat-av";
      av.innerHTML = BUDDY_MAP[m.avatar] || BUDDY_MAP.mimi;
      const bub = document.createElement("div"); bub.className = "chat-bubble";
      const b = document.createElement("b"); b.textContent = m.name;
      bub.appendChild(b); bub.appendChild(document.createTextNode(m.text));
      row.append(av, bub); chatLog.appendChild(row);
      if (playSound && m.name !== myName) SFX.chat();
    }
    chatLog.scrollTop = chatLog.scrollHeight;
  }

  function animateDiceEl(diceEl, finalVal, gen, onDone) {
    SFX.dice();
    diceEl.classList.add("rolling");
    let ticks = 0;
    const iv = setInterval(() => {
      if (gen !== animGen) { clearInterval(iv); return; }
      diceEl.textContent = DICE_FACES[1 + Math.floor(Math.random() * 6)];
      ticks += 1;
      if (ticks >= 7) {
        clearInterval(iv);
        diceEl.classList.remove("rolling");
        diceEl.textContent = DICE_FACES[finalVal] || "🎲";
        if (onDone && gen === animGen) onDone();
      }
    }, 58);
  }

  function getSeatMap(players) {
    const map = {};
    (players || []).forEach((p, idx) => {
      const s = (typeof p.seat === "number") ? p.seat : idx;
      map[s] = { ...p, seat: s };
    });
    return map;
  }

  function nextMultiSeat(curSeat) {
    const seats = (currentData?.players || [])
      .map((p, i) => (typeof p.seat === "number" ? p.seat : i))
      .sort((a, b) => a - b);
    if (seats.length >= 2) {
      const pos = seats.indexOf(curSeat);
      return pos >= 0 ? seats[(pos + 1) % seats.length] : seats[0];
    }
    return curSeat === 0 ? 1 : 0;
  }

  function activeSeatSlots() {
    const seats = (currentData?.players || [])
      .map((p, i) => (typeof p.seat === "number" ? p.seat : i));
    const maxS = seats.length ? Math.max(1, ...seats) : 1;
    return Math.min(4, maxS + 1);
  }

  async function sendGameAction(action, extra = {}) {
    if (roomGone) return null;
    const isMove = (action === "state");
    if (isMove) {
      if (sendingMove) return null;
      sendingMove = true;
    }
    try {
      const payload = {
        cid: myCid, name: myName, avatar: myAvatar, action,
        since: lastMsgId, since_react: lastReactId, ...extra
      };
      if (isMove) payload.base_seq = lastSeq;
      const res = await fetch(`/api/games/${GAME_ID}/sync`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (res.status === 404) {
        roomGone = true; turnText.textContent = "Room Expired";
        return null;
      }
      if (!res.ok) return null;
      const data = await res.json();
      applyServerData(data);
      return data;
    } catch (_) { return null; }
    finally { if (isMove) sendingMove = false; }
  }

  async function pollGame() {
    if (!joined || roomGone || polling || sendingMove || document.hidden) return;
    polling = true;
    try {
      const q = new URLSearchParams({
        cid: myCid, name: myName, avatar: myAvatar,
        since: String(lastMsgId), since_react: String(lastReactId)
      });
      const res = await fetch(`/api/games/${GAME_ID}/sync?${q.toString()}`, { cache: "no-store" });
      if (res.status === 404) {
        roomGone = true; turnText.textContent = "Room Expired";
      } else if (res.ok) {
        applyServerData(await res.json());
      }
    } catch (_) {} finally { polling = false; }
  }

  function renderPlayers(players, turnSeat, scores) {
    const me = (players || []).find((p) => p.cid === myCid);
    mySeat = me ? ((typeof me.seat === "number") ? me.seat : players.indexOf(me)) : -1;

    if (mySeat >= 0) {
      let label = `Seat #${mySeat + 1}`;
      if (GAME_TYPE === "chess") label = mySeat === 0 ? "White ♔" : "Black ♚";
      else if (GAME_TYPE === "ttt") label = mySeat === 0 ? "You: Pink Bow" : "You: Cocoa Heart";
      else if (GAME_TYPE === "c4") label = mySeat === 0 ? "You: Pink" : "You: Honey";
      else if (GAME_TYPE === "carrom") label = mySeat === 0 ? "You: Cream Coins" : "You: Cocoa Coins";
      else label = `You: ${COLOR_NAMES[mySeat % 4]}`;
      seatBadge.textContent = label;
    } else {
      seatBadge.textContent = "Spectator";
    }

    const hash = JSON.stringify({ players, turnSeat, scores });
    if (hash === lastPlayersHash) return;
    lastPlayersHash = hash;

    playersBox.innerHTML = "";
    (players || []).forEach((p, idx) => {
      const sIdx = (typeof p.seat === "number") ? p.seat : idx;
      const isOnline = p.online !== false;
      const card = document.createElement("div");
      card.className = "pl-card" + (sIdx === turnSeat ? " turn" : "") + (isOnline ? "" : " offline");
      const hasScores = scores && scores[sIdx] !== undefined;
      card.innerHTML = `
        <div class="pl-av" style="border-color:${PLAYER_COLORS[sIdx % 4]}">${BUDDY_MAP[p.avatar] || BUDDY_MAP.mimi}</div>
        <div class="pl-name"></div>
        ${!isOnline ? `<span class="pl-tag off">Offline</span>` : (sIdx === turnSeat ? `<span class="pl-tag">• ${p.cid === myCid ? "Your Turn" : "Turn"}</span>` : "")}
        ${hasScores ? `<div class="pl-score">${scores[sIdx]}</div>` : ""}
      `;
      card.querySelector(".pl-name").textContent = p.name;
      playersBox.appendChild(card);
    });
  }

  function flushPendingRender() {
    isAnimating = false;
    if (pendingRenderState) {
      const next = pendingRenderState;
      pendingRenderState = null;
      renderBoard(next);
    }
  }

  function applyServerData(data) {
    const firstLoad = currentData === null;
    currentData = data;
    (data.messages || []).forEach((m) => { if (m.id > lastMsgId) { lastMsgId = m.id; addChat(m, !firstLoad); } });
    (data.reactions || []).forEach((r) => {
      if (r.id > lastReactId) {
        lastReactId = r.id;
        if (!firstLoad && r.sender !== myCid) { SFX.sticker(); spawnFloatingSticker(r.sticker); }
      }
    });

    const st = data.state || {};
    const seatMap = getSeatMap(data.players || []);
    renderPlayers(data.players || [], st.turn ?? 0, st.scores);

    if (st.winner !== null && st.winner !== undefined) {
      if (st.winner === -1) turnText.textContent = "🤝 Draw! Rematch";
      else {
        const wName = seatMap[st.winner]?.name || `Player ${st.winner + 1}`;
        turnText.textContent = `🏆 ${wName} Wins!`;
        if (!firstLoad && lastWinnerAnnounced !== data.seq) {
          lastWinnerAnnounced = data.seq;
          setTimeout(launchConfetti, 350);
        }
      }
    } else {
      lastWinnerAnnounced = null;
      const tIdx = st.turn ?? 0;
      const tName = seatMap[tIdx]?.name || `Player ${tIdx + 1}`;
      turnText.textContent = (tIdx === mySeat) ? "• Your Turn" : `• ${tName}'s Turn`;
    }

    if (data.seq !== lastSeq) {
      lastSeq = data.seq;
      chessSel = null;
      if (firstLoad) {
        if (st.anim?.id) lastAnimId = st.anim.id;
        if (st.lastShot?.id) lastShotId = st.lastShot.id;
        renderBoard(st);
        return;
      }

      if (GAME_TYPE === "carrom" && st.lastShot && st.lastShot.id > lastShotId && st.lastShot.shooter !== myCid) {
        lastShotId = st.lastShot.id;
        animateRemoteCarromShot(st.lastShot);
        return;
      }

      if (isAnimating) {
        pendingRenderState = st;
      } else {
        renderBoard(st);
      }
    }
  }

  function canAct(st) {
    return !isAnimating && !sendingMove && mySeat >= 0 && (st.winner === null || st.winner === undefined) && st.turn === mySeat;
  }

  // ==================== 1. TIC-TAC-TOE ====================
  function renderTTT(st) {
    boardStage.innerHTML = "";
    const anim = (st.anim && st.anim.id > lastAnimId) ? st.anim : null;
    if (anim) { lastAnimId = anim.id; SFX.place(); }

    const wrap = document.createElement("div"); wrap.className = "ttt-wrap";
    const grid = document.createElement("div"); grid.className = "ttt-grid";
    const winSet = new Set(st.winLine || []);
    (st.board || Array(9).fill(null)).forEach((val, idx) => {
      const cell = document.createElement("div");
      const isNew = anim && anim.idx === idx;
      cell.className = "ttt-cell" + (winSet.has(idx) ? " win" : "") + (isNew ? " pop-in" : "");
      cell.innerHTML = val === 0 ? TTT_BOW : (val === 1 ? TTT_HEART : "");
      cell.onclick = () => {
        if (!canAct(st) || val !== null) return;
        const nb = [...st.board]; nb[idx] = mySeat;
        const lines = [[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]];
        let winner = null, winLine = [];
        for (const l of lines) {
          if (nb[l[0]] !== null && nb[l[0]] === nb[l[1]] && nb[l[1]] === nb[l[2]]) { winner = nb[l[0]]; winLine = l; break; }
        }
        if (winner === null && nb.every((x) => x !== null)) winner = -1;
        const scores = [...(st.scores || [0, 0])];
        if (winner === 0 || winner === 1) scores[winner] += 1;
        sendGameAction("state", {
          state: { ...st, board: nb, turn: 1 - mySeat, winner, winLine, scores, anim: { id: Date.now(), idx, p: mySeat } }
        });
      };
      grid.appendChild(cell);
    });
    wrap.appendChild(grid);
    boardStage.appendChild(wrap);
  }

  // ==================== 2. CONNECT 4 ====================
  function renderC4(st) {
    boardStage.innerHTML = "";
    const anim = (st.anim && st.anim.id > lastAnimId) ? st.anim : null;
    if (anim) {
      lastAnimId = anim.id;
      const g = animGen;
      setTimeout(() => { if (g === animGen) SFX.drop(); }, 260);
    }

    const wrap = document.createElement("div"); wrap.className = "c4-wrap";
    const nums = document.createElement("div"); nums.className = "c4-nums";
    const b = st.board;

    function dropCol(c) {
      if (!canAct(st)) return;
      let dropR = -1;
      for (let rr = 5; rr >= 0; rr--) { if (b[rr][c] === null) { dropR = rr; break; } }
      if (dropR < 0) return;
      const nb = b.map((row) => [...row]); nb[dropR][c] = mySeat;
      let winner = null, winCells = [];
      for (const [dr, dc] of [[0,1],[1,0],[1,1],[1,-1]]) {
        const line = [[dropR, c]];
        for (const sgn of [1, -1]) {
          let rr = dropR + dr * sgn, cc = c + dc * sgn;
          while (rr >= 0 && rr < 6 && cc >= 0 && cc < 7 && nb[rr][cc] === mySeat) {
            line.push([rr, cc]); rr += dr * sgn; cc += dc * sgn;
          }
        }
        if (line.length >= 4) { winner = mySeat; winCells = line; break; }
      }
      if (winner === null && nb[0].every((x) => x !== null)) winner = -1;
      const scores = [...(st.scores || [0, 0])];
      if (winner === 0 || winner === 1) scores[winner] += 1;
      sendGameAction("state", {
        state: { ...st, board: nb, turn: 1 - mySeat, winner, winCells, scores, anim: { id: Date.now(), r: dropR, c, p: mySeat } }
      });
    }

    for (let c = 0; c < 7; c++) {
      const n = document.createElement("div"); n.className = "c4-num"; n.textContent = String(c + 1);
      n.onclick = () => dropCol(c);
      nums.appendChild(n);
    }
    const grid = document.createElement("div"); grid.className = "c4-board";
    const winSet = new Set((st.winCells || []).map((x) => `${x[0]},${x[1]}`));
    for (let r = 0; r < 6; r++) {
      for (let c = 0; c < 7; c++) {
        const slot = document.createElement("div"); slot.className = "c4-slot";
        const v = b[r][c];
        if (v !== null) {
          const disc = document.createElement("div");
          const isDrop = anim && anim.r === r && anim.c === c;
          disc.className = "c4-disc " + (v === 0 ? "p0" : "p1") + (winSet.has(`${r},${c}`) ? " win" : "") + (isDrop ? " dropping" : "");
          if (isDrop) disc.style.setProperty("--drop-y", `-${(r + 1.4) * 116}%`);
          slot.appendChild(disc);
        }
        slot.onclick = () => dropCol(c);
        grid.appendChild(slot);
      }
    }
    wrap.append(nums, grid);
    boardStage.appendChild(wrap);
  }

  // ==================== 3. SAANP SEEDHI ====================
  const LADDERS = { 4: 25, 13: 46, 33: 49, 42: 63, 50: 69, 62: 81, 74: 92 };
  const SNAKES = { 27: 5, 40: 3, 43: 18, 54: 31, 66: 45, 76: 58, 89: 53, 99: 41 };
  const SNAKE_LIST = Object.entries(SNAKES);

  function tileXY(num, S) {
    const idx = num - 1, rBot = Math.floor(idx / 10), colRaw = idx % 10;
    const col = (rBot % 2 === 0) ? colRaw : (9 - colRaw);
    const row = 9 - rBot, C = S / 10;
    return { x: col * C + C / 2, y: row * C + C / 2 };
  }

  function drawSnakesCanvas(ctx, positions, pCount, overrideTok = null, sparkles = []) {
    const S = 500, C = S / 10;
    for (let n = 1; n <= 100; n++) {
      const p = tileXY(n, S), x = p.x - C / 2, y = p.y - C / 2;
      ctx.fillStyle = ((Math.floor(y / C) + Math.floor(x / C)) % 2 === 0) ? "#FFF7F9" : "#FCE6EE";
      ctx.fillRect(x, y, C, C);
      ctx.strokeStyle = "#F0C8D6"; ctx.lineWidth = 1; ctx.strokeRect(x, y, C, C);
      ctx.fillStyle = "#8C6D77"; ctx.font = "700 11px Nunito, sans-serif"; ctx.textAlign = "left";
      ctx.fillText(String(n), x + 4, y + 14);
    }

    Object.entries(LADDERS).forEach(([a, b]) => {
      const p1 = tileXY(Number(a), S), p2 = tileXY(Number(b), S);
      const dx = p2.x - p1.x, dy = p2.y - p1.y, len = Math.hypot(dx, dy);
      const nx = (-dy / len) * 6, ny = (dx / len) * 6;
      ctx.strokeStyle = "#C68B66"; ctx.lineWidth = 3.5; ctx.lineCap = "round";
      ctx.beginPath(); ctx.moveTo(p1.x + nx, p1.y + ny); ctx.lineTo(p2.x + nx, p2.y + ny);
      ctx.moveTo(p1.x - nx, p1.y - ny); ctx.lineTo(p2.x - nx, p2.y - ny); ctx.stroke();
      const steps = Math.max(3, Math.floor(len / 18));
      for (let i = 1; i < steps; i++) {
        const t = i / steps, mx = p1.x + dx * t, my = p1.y + dy * t;
        ctx.beginPath(); ctx.moveTo(mx + nx, my + ny); ctx.lineTo(mx - nx, my - ny); ctx.stroke();
      }
    });

    SNAKE_LIST.forEach(([a, b], idx) => {
      const p1 = tileXY(Number(a), S), p2 = tileXY(Number(b), S);
      const mx = (p1.x + p2.x) / 2 + (idx % 2 === 0 ? 26 : -26), my = (p1.y + p2.y) / 2 - 12;
      const col = idx % 2 === 0 ? "#6EC5A0" : "#EC8AA9";
      ctx.strokeStyle = "#463138"; ctx.lineWidth = 8.5; ctx.lineCap = "round";
      ctx.beginPath(); ctx.moveTo(p1.x, p1.y); ctx.quadraticCurveTo(mx, my, p2.x, p2.y); ctx.stroke();
      ctx.strokeStyle = col; ctx.lineWidth = 5.5;
      ctx.beginPath(); ctx.moveTo(p1.x, p1.y); ctx.quadraticCurveTo(mx, my, p2.x, p2.y); ctx.stroke();
      ctx.fillStyle = col; ctx.strokeStyle = "#463138"; ctx.lineWidth = 1.8;
      ctx.beginPath(); ctx.arc(p1.x, p1.y, 8, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      ctx.fillStyle = "#463138";
      ctx.beginPath(); ctx.arc(p1.x - 2.5, p1.y - 1.5, 1.5, 0, Math.PI * 2); ctx.arc(p1.x + 2.5, p1.y - 1.5, 1.5, 0, Math.PI * 2); ctx.fill();
    });

    for (let i = 0; i < Math.min(4, pCount); i++) {
      let cx, cy, r = 9.5;
      if (overrideTok && overrideTok.p === i) {
        cx = overrideTok.x; cy = overrideTok.y; r = overrideTok.r || 11;
      } else {
        const pt = tileXY(Math.max(1, positions[i] || 1), S), off = [[-9,-7],[9,-7],[-9,9],[9,9]][i];
        cx = pt.x + off[0]; cy = pt.y + off[1];
      }
      ctx.fillStyle = "rgba(70,49,56,0.18)";
      ctx.beginPath(); ctx.ellipse(cx, cy + 7, r * 0.85, 4, 0, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = PLAYER_COLORS[i]; ctx.strokeStyle = "#463138"; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      ctx.fillStyle = "#FFF"; ctx.font = "800 9.5px Nunito"; ctx.textAlign = "center";
      ctx.fillText(String(i + 1), cx, cy + 3.2);
    }

    sparkles.forEach((sp) => {
      ctx.fillStyle = sp.c; ctx.globalAlpha = sp.a;
      ctx.beginPath(); ctx.arc(sp.x, sp.y, sp.r, 0, Math.PI * 2); ctx.fill();
      ctx.globalAlpha = 1;
    });
  }

  function renderSnakes(st) {
    boardStage.innerHTML = "";
    const cv = document.createElement("canvas"); cv.className = "game-cv"; cv.width = 500; cv.height = 500;
    const ctx = cv.getContext("2d");
    const pos = st.positions || [1, 1, 1, 1];
    const pCount = activeSeatSlots();
    const myGen = animGen;
    boardStage.appendChild(cv);

    const strip = document.createElement("div"); strip.className = "action-strip";
    const dice = document.createElement("div"); dice.className = "dice-box";
    dice.textContent = st.dice ? DICE_FACES[st.dice] : "🎲";
    const rollBtn = document.createElement("button"); rollBtn.className = "primary"; rollBtn.textContent = "Roll Dice 🎲";
    rollBtn.disabled = !canAct(st);
    rollBtn.onclick = () => {
      if (!canAct(st)) return;
      rollBtn.disabled = true;
      const rollGen = animGen;
      const d = 1 + Math.floor(Math.random() * 6);
      const from = pos[mySeat] || 1;
      animateDiceEl(dice, d, rollGen, () => {
        const npos = [...pos];
        let mid = from + d, nextPos = mid, kind = null;
        let note = `${myName} rolled ${d}`;
        if (mid <= 100) {
          if (LADDERS[mid]) { note += ` • Ladder to ${LADDERS[mid]}! 🪜`; nextPos = LADDERS[mid]; kind = "ladder"; }
          else if (SNAKES[mid]) { note += ` • Snake to ${SNAKES[mid]}! 🐍`; nextPos = SNAKES[mid]; kind = "snake"; }
          npos[mySeat] = nextPos;
        } else {
          mid = from; nextPos = from; note += " (need exact 100!)";
        }
        const winner = npos[mySeat] === 100 ? mySeat : null;
        const nextTurn = (d === 6 && winner === null) ? mySeat : nextMultiSeat(mySeat);
        sendGameAction("state", {
          state: { ...st, positions: npos, dice: d, turn: nextTurn, winner, note, anim: { id: Date.now(), p: mySeat, from, mid, to: nextPos, kind, dice: d } }
        });
      });
    };
    const info = document.createElement("span"); info.style.cssText = "font-size:13px;font-weight:700;color:var(--text-2);";
    info.textContent = st.note || "Roll 6 for a bonus turn!";
    strip.append(dice, rollBtn, info);
    boardStage.appendChild(strip);

    const anim = (st.anim && st.anim.id > lastAnimId) ? st.anim : null;
    if (anim && anim.to !== anim.from) {
      lastAnimId = anim.id;
      isAnimating = true;
      rollBtn.disabled = true;
      const startPos = [...pos]; startPos[anim.p] = anim.from;
      const off = [[-9,-7],[9,-7],[-9,9],[9,9]][anim.p];

      function runHopSteps() {
        if (myGen !== animGen) return;
        const steps = [];
        for (let n = anim.from; n <= anim.mid; n++) {
          const pt = tileXY(n, 500);
          steps.push({ x: pt.x + off[0], y: pt.y + off[1] });
        }
        let seg = 0, segStart = performance.now();
        const segDur = 145;
        function frame(now) {
          if (myGen !== animGen) return;
          const u = Math.min(1, (now - segStart) / segDur);
          const a = steps[seg], b = steps[seg + 1] || a;
          const x = a.x + (b.x - a.x) * u;
          const y = a.y + (b.y - a.y) * u - Math.sin(u * Math.PI) * 18;
          drawSnakesCanvas(ctx, startPos, pCount, { p: anim.p, x, y, r: 11.5 });
          if (u < 1) { requestAnimationFrame(frame); return; }
          SFX.hop(seg);
          seg += 1;
          if (seg < steps.length - 1) { segStart = performance.now(); requestAnimationFrame(frame); return; }

          if (anim.kind === "ladder" || anim.kind === "snake") {
            setTimeout(() => {
              if (myGen !== animGen) return;
              const p1 = tileXY(anim.mid, 500), p2 = tileXY(anim.to, 500);
              const isLadder = anim.kind === "ladder";
              if (isLadder) SFX.ladder(); else SFX.snake();
              const sIdx = SNAKE_LIST.findIndex(([k]) => Number(k) === anim.mid);
              const mx = (p1.x + p2.x) / 2 + (sIdx % 2 === 0 ? 26 : -26), my = (p1.y + p2.y) / 2 - 12;
              const gStart = performance.now(), gDur = isLadder ? 560 : 660;
              function glide(tNow) {
                if (myGen !== animGen) return;
                const t = Math.min(1, (tNow - gStart) / gDur);
                const ease = t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
                let gx, gy;
                if (isLadder) {
                  gx = p1.x + (p2.x - p1.x) * ease; gy = p1.y + (p2.y - p1.y) * ease;
                } else {
                  const inv = 1 - ease;
                  gx = inv * inv * p1.x + 2 * inv * ease * mx + ease * ease * p2.x;
                  gy = inv * inv * p1.y + 2 * inv * ease * my + ease * ease * p2.y;
                }
                const sparks = Array.from({ length: 5 }, () => ({
                  x: gx + (Math.random() - 0.5) * 26, y: gy + (Math.random() - 0.5) * 26,
                  r: 2.5 + Math.random() * 2.5, c: isLadder ? "#FFD166" : "#F07CA5", a: 1 - t * 0.7
                }));
                drawSnakesCanvas(ctx, startPos, pCount, { p: anim.p, x: gx + off[0], y: gy + off[1], r: 12 }, sparks);
                if (t < 1) requestAnimationFrame(glide);
                else {
                  drawSnakesCanvas(ctx, pos, pCount);
                  flushPendingRender();
                  rollBtn.disabled = !canAct(st);
                }
              }
              requestAnimationFrame(glide);
            }, 140);
          } else {
            drawSnakesCanvas(ctx, pos, pCount);
            flushPendingRender();
            rollBtn.disabled = !canAct(st);
          }
        }
        requestAnimationFrame(frame);
      }

      if (anim.p !== mySeat) animateDiceEl(dice, anim.dice || st.dice, myGen, runHopSteps);
      else runHopSteps();
    } else {
      drawSnakesCanvas(ctx, pos, pCount);
    }
  }

  // ==================== 4. LUDO ====================
  const LUDO_TRACK = [
    [6,1],[6,2],[6,3],[6,4],[6,5],[5,6],[4,6],[3,6],[2,6],[1,6],[0,6],[0,7],[0,8],
    [1,8],[2,8],[3,8],[4,8],[5,8],[6,9],[6,10],[6,11],[6,12],[6,13],[6,14],[7,14],[8,14],
    [8,13],[8,12],[8,11],[8,10],[8,9],[9,8],[10,8],[11,8],[12,8],[13,8],[14,8],[14,7],[14,6],
    [13,6],[12,6],[11,6],[10,6],[9,6],[8,5],[8,4],[8,3],[8,2],[8,1],[8,0],[7,0],[6,0]
  ];
  const LUDO_START = [0, 13, 26, 39];
  const LUDO_HOME_PATH = [
    [[7,1],[7,2],[7,3],[7,4],[7,5],[7,6]],
    [[1,7],[2,7],[3,7],[4,7],[5,7],[6,7]],
    [[7,13],[7,12],[7,11],[7,10],[7,9],[7,8]],
    [[13,7],[12,7],[11,7],[10,7],[9,7],[8,7]]
  ];
  const LUDO_BASES = [
    [[1.7,1.7],[1.7,4.1],[4.1,1.7],[4.1,4.1]],
    [[1.7,10.9],[1.7,13.3],[4.1,10.9],[4.1,13.3]],
    [[10.9,10.9],[10.9,13.3],[13.3,10.9],[13.3,13.3]],
    [[10.9,1.7],[10.9,4.1],[13.3,1.7],[13.3,4.1]]
  ];
  const LUDO_SAFE = new Set([0, 8, 13, 21, 26, 34, 39, 47]);
  const LUDO_YARD_BG = ["#FBCFE0", "#C5EBD7", "#C6E0FF", "#FDE7A2"];

  function ludoTokenXY(pIdx, tIdx, val) {
    const C = 480 / 15;
    let rc;
    if (val === -1) rc = LUDO_BASES[pIdx][tIdx];
    else if (val >= 0 && val <= 50) rc = LUDO_TRACK[(LUDO_START[pIdx] + val) % 52];
    else rc = LUDO_HOME_PATH[pIdx][Math.min(5, val - 51)];
    const [r, c] = rc;
    return {
      x: (val === -1 ? c * C : c * C + C / 2) + ((tIdx % 2) * 4 - 2),
      y: (val === -1 ? r * C : r * C + C / 2) + (Math.floor(tIdx / 2) * 4 - 2)
    };
  }

  function ludoMovable(tokens, pIdx, dice) {
    const res = [];
    (tokens[pIdx] || []).forEach((v, ti) => { if ((v === -1 && dice === 6) || (v >= 0 && v + dice <= 56)) res.push(ti); });
    return res;
  }

  function drawCutePawn(ctx, cx, cy, color, glowing, scale = 1) {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(scale, scale);
    ctx.fillStyle = "rgba(70,49,56,0.16)";
    ctx.beginPath(); ctx.ellipse(0, 9.5, 8, 3.2, 0, 0, Math.PI * 2); ctx.fill();
    if (glowing) {
      ctx.strokeStyle = "#463138"; ctx.lineWidth = 3.2;
      ctx.beginPath(); ctx.arc(0, 0, 13.5, 0, Math.PI * 2); ctx.stroke();
    }
    ctx.fillStyle = color; ctx.strokeStyle = "#463138"; ctx.lineWidth = 1.9;
    ctx.beginPath(); ctx.moveTo(-8, 9); ctx.quadraticCurveTo(0, -2, 8, 9); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.arc(0, -3.5, 6, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "rgba(255,255,255,0.65)";
    ctx.beginPath(); ctx.arc(-2, -5, 1.8, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  }

  function drawLudoBoard(ctx, tokens, pTotal, movable, myP, overrides = {}, sparks = []) {
    const C = 480 / 15;
    ctx.fillStyle = "#FFFDF9"; ctx.fillRect(0, 0, 480, 480);

    [[0,0,0],[0,9,1],[9,9,2],[9,0,3]].forEach(([r, c, pi]) => {
      ctx.fillStyle = LUDO_YARD_BG[pi]; ctx.fillRect(c * C, r * C, 6 * C, 6 * C);
      ctx.strokeStyle = "#A68590"; ctx.lineWidth = 1.4; ctx.strokeRect(c * C, r * C, 6 * C, 6 * C);
      ctx.fillStyle = "#FFFDF9"; ctx.fillRect((c + 0.7) * C, (r + 0.7) * C, 4.6 * C, 4.6 * C);
      ctx.strokeRect((c + 0.7) * C, (r + 0.7) * C, 4.6 * C, 4.6 * C);
      LUDO_BASES[pi].forEach(([br, bc]) => {
        ctx.fillStyle = LUDO_YARD_BG[pi]; ctx.beginPath(); ctx.arc(bc * C, br * C, 12, 0, Math.PI * 2); ctx.fill();
      });
    });

    LUDO_TRACK.forEach(([r, c], idx) => {
      const sIdx = LUDO_START.indexOf(idx);
      ctx.fillStyle = sIdx >= 0 ? LUDO_YARD_BG[sIdx] : (LUDO_SAFE.has(idx) ? "#FFF0F5" : "#FFFFFF");
      ctx.fillRect(c * C, r * C, C, C);
      ctx.strokeStyle = "#E5C6D2"; ctx.lineWidth = 1; ctx.strokeRect(c * C, r * C, C, C);
      if (LUDO_SAFE.has(idx)) {
        ctx.fillStyle = sIdx >= 0 ? "#463138" : "#F07CA5"; ctx.font = "14px sans-serif"; ctx.textAlign = "center";
        ctx.fillText("★", c * C + C / 2, r * C + C / 2 + 5);
      }
    });

    LUDO_HOME_PATH.forEach((path, pi) => {
      path.forEach(([r, c], i) => {
        if (i < 5) {
          ctx.fillStyle = LUDO_YARD_BG[pi]; ctx.fillRect(c * C, r * C, C, C);
          ctx.strokeStyle = "#FFF"; ctx.strokeRect(c * C, r * C, C, C);
        }
      });
    });

    const cx = 7.5 * C, cy = 7.5 * C;
    [[[6*C,6*C],[6*C,9*C],LUDO_YARD_BG[0]],[[6*C,6*C],[9*C,6*C],LUDO_YARD_BG[1]],[[9*C,6*C],[9*C,9*C],LUDO_YARD_BG[2]],[[6*C,9*C],[9*C,9*C],LUDO_YARD_BG[3]]].forEach(([a, b, col]) => {
      ctx.fillStyle = col; ctx.strokeStyle = "#A68590"; ctx.lineWidth = 1.4;
      ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.closePath(); ctx.fill(); ctx.stroke();
    });

    const hitSpots = [];
    const delayed = [];
    for (let p = 0; p < pTotal; p++) {
      tokens[p].forEach((val, ti) => {
        const key = `${p},${ti}`;
        if (overrides[key]) { delayed.push({ p, ...overrides[key] }); return; }
        const pt = ludoTokenXY(p, ti, val);
        const isMov = (p === myP && movable.includes(ti));
        drawCutePawn(ctx, pt.x, pt.y, PLAYER_COLORS[p], isMov);
        if (isMov) hitSpots.push({ ti, cx: pt.x, cy: pt.y });
      });
    }
    delayed.forEach((d) => drawCutePawn(ctx, d.x, d.y, PLAYER_COLORS[d.p], false, d.scale || 1.15));

    sparks.forEach((sp) => {
      ctx.fillStyle = sp.c; ctx.globalAlpha = sp.a;
      ctx.beginPath(); ctx.arc(sp.x, sp.y, sp.r, 0, Math.PI * 2); ctx.fill();
      ctx.globalAlpha = 1;
    });
    return hitSpots;
  }

  function renderLudo(st) {
    boardStage.innerHTML = "";
    const cv = document.createElement("canvas"); cv.className = "game-cv"; cv.width = 480; cv.height = 480;
    const ctx = cv.getContext("2d");
    const pTotal = activeSeatSlots();
    const movable = (canAct(st) && st.phase === "move") ? ludoMovable(st.tokens, mySeat, st.dice) : [];
    const myGen = animGen;
    let hitSpots = [];
    boardStage.appendChild(cv);

    const strip = document.createElement("div"); strip.className = "action-strip";
    const dice = document.createElement("div"); dice.className = "dice-box";
    dice.textContent = st.dice ? DICE_FACES[st.dice] : "🎲";
    const rollBtn = document.createElement("button"); rollBtn.className = "primary";
    rollBtn.textContent = (st.phase === "move" && canAct(st)) ? "Tap a Highlighted Pawn" : "Roll Dice 🎲";
    rollBtn.disabled = !canAct(st) || st.phase !== "roll";
    const info = document.createElement("span"); info.style.cssText = "font-size:13px;font-weight:700;color:var(--text-2);";
    info.textContent = st.note || "Roll 6 to bring a pawn out!";
    strip.append(dice, rollBtn, info);
    boardStage.appendChild(strip);

    function executeLudoMove(ti, diceVal) {
      const ntok = st.tokens.map((arr) => [...arr]);
      const fromV = ntok[mySeat][ti];
      const nextV = (fromV === -1) ? 0 : (fromV + diceVal);
      ntok[mySeat][ti] = nextV;
      const capturedList = [];
      if (nextV >= 0 && nextV <= 50) {
        const gCell = (LUDO_START[mySeat] + nextV) % 52;
        if (!LUDO_SAFE.has(gCell)) {
          for (let op = 0; op < pTotal; op++) {
            if (op === mySeat) continue;
            ntok[op].forEach((ov, oti) => {
              if (ov >= 0 && ov <= 50 && ((LUDO_START[op] + ov) % 52) === gCell) {
                capturedList.push({ p: op, ti: oti, from: ov });
                ntok[op][oti] = -1;
              }
            });
          }
        }
      }
      const winner = ntok[mySeat].every((x) => x === 56) ? mySeat : null;
      const bonus = (diceVal === 6 || capturedList.length > 0 || nextV === 56) && winner === null;
      const nextTurn = bonus ? mySeat : nextMultiSeat(mySeat);
      const note = capturedList.length ? `${myName} captured a pawn! 💥 Bonus roll!` : (bonus ? `${myName} gets a bonus roll! ✨` : `${myName} moved`);
      sendGameAction("state", {
        state: {
          ...st, dice: diceVal, tokens: ntok, phase: "roll", turn: nextTurn, winner, note,
          anim: { id: Date.now(), p: mySeat, ti, from: fromV, to: nextV, captured: capturedList, dice: diceVal }
        }
      });
    }

    rollBtn.onclick = () => {
      if (!canAct(st) || st.phase !== "roll") return;
      rollBtn.disabled = true;
      const rollGen = animGen;
      const d = 1 + Math.floor(Math.random() * 6);
      animateDiceEl(dice, d, rollGen, () => {
        const mov = ludoMovable(st.tokens, mySeat, d);
        if (mov.length === 0) {
          sendGameAction("state", {
            state: { ...st, dice: d, phase: "roll", turn: nextMultiSeat(mySeat), note: `${myName} rolled ${d} (no move)`, anim: { id: Date.now(), p: mySeat, ti: -1, dice: d } }
          });
        } else if (mov.length === 1) {
          executeLudoMove(mov[0], d);
        } else {
          sendGameAction("state", {
            state: { ...st, dice: d, phase: "move", note: `${myName} rolled ${d} — pick a pawn!`, anim: { id: Date.now(), p: mySeat, ti: -1, dice: d } }
          });
        }
      });
    };

    cv.onclick = (e) => {
      if (!hitSpots.length || isAnimating || sendingMove) return;
      const rect = cv.getBoundingClientRect();
      const x = (e.clientX - rect.left) * (480 / rect.width), y = (e.clientY - rect.top) * (480 / rect.height);
      let best = null, bestD = 34;
      hitSpots.forEach((h) => { const d = Math.hypot(h.cx - x, h.cy - y); if (d < bestD) { bestD = d; best = h.ti; } });
      if (best !== null) executeLudoMove(best, st.dice);
    };

    const anim = (st.anim && st.anim.id > lastAnimId) ? st.anim : null;
    if (anim) {
      lastAnimId = anim.id;
      if (anim.ti === -1) {
        hitSpots = drawLudoBoard(ctx, st.tokens, pTotal, movable, mySeat);
        if (anim.p !== mySeat) animateDiceEl(dice, anim.dice || st.dice, myGen);
        return;
      }

      isAnimating = true;
      rollBtn.disabled = true;
      const baseTokens = st.tokens.map((arr) => [...arr]);
      baseTokens[anim.p][anim.ti] = anim.from;
      (anim.captured || []).forEach((cap) => { baseTokens[cap.p][cap.ti] = cap.from; });

      const waypoints = [];
      if (anim.from === -1) {
        waypoints.push(ludoTokenXY(anim.p, anim.ti, -1), ludoTokenXY(anim.p, anim.ti, 0));
      } else {
        for (let v = anim.from; v <= anim.to; v++) waypoints.push(ludoTokenXY(anim.p, anim.ti, v));
      }

      function startHop() {
        if (myGen !== animGen) return;
        let seg = 0, segStart = performance.now();
        const segDur = anim.from === -1 ? 260 : 140;
        function frame(now) {
          if (myGen !== animGen) return;
          const u = Math.min(1, (now - segStart) / segDur);
          const a = waypoints[seg], b = waypoints[seg + 1] || a;
          const x = a.x + (b.x - a.x) * u;
          const y = a.y + (b.y - a.y) * u - Math.sin(u * Math.PI) * 16;
          drawLudoBoard(ctx, baseTokens, pTotal, [], mySeat, { [`${anim.p},${anim.ti}`]: { x, y, scale: 1.18 } });
          if (u < 1) { requestAnimationFrame(frame); return; }
          SFX.hop(seg);
          seg += 1;
          if (seg < waypoints.length - 1) { segStart = performance.now(); requestAnimationFrame(frame); return; }

          if (anim.captured && anim.captured.length) {
            SFX.capture();
            const cap = anim.captured[0];
            const cFrom = ludoTokenXY(cap.p, cap.ti, cap.from);
            const cTo = ludoTokenXY(cap.p, cap.ti, -1);
            baseTokens[anim.p][anim.ti] = anim.to;
            const fStart = performance.now(), fDur = 460;
            function flyBack(tNow) {
              if (myGen !== animGen) return;
              const t = Math.min(1, (tNow - fStart) / fDur);
              const x2 = cFrom.x + (cTo.x - cFrom.x) * t;
              const y2 = cFrom.y + (cTo.y - cFrom.y) * t - Math.sin(t * Math.PI) * 42;
              const sparks = Array.from({ length: 8 }, (_, k) => {
                const ang = (k / 8) * Math.PI * 2;
                return { x: cFrom.x + Math.cos(ang) * t * 34, y: cFrom.y + Math.sin(ang) * t * 34, r: 3.5 * (1 - t), c: "#F07CA5", a: 1 - t };
              });
              drawLudoBoard(ctx, baseTokens, pTotal, [], mySeat, { [`${cap.p},${cap.ti}`]: { x: x2, y: y2, scale: 1.1 } }, sparks);
              if (t < 1) requestAnimationFrame(flyBack);
              else {
                hitSpots = drawLudoBoard(ctx, st.tokens, pTotal, movable, mySeat);
                flushPendingRender();
                rollBtn.disabled = !canAct(st) || st.phase !== "roll";
              }
            }
            requestAnimationFrame(flyBack);
          } else {
            hitSpots = drawLudoBoard(ctx, st.tokens, pTotal, movable, mySeat);
            flushPendingRender();
            rollBtn.disabled = !canAct(st) || st.phase !== "roll";
          }
        }
        requestAnimationFrame(frame);
      }

      if (anim.p !== mySeat) animateDiceEl(dice, anim.dice || st.dice, myGen, startHop);
      else startHop();
    } else {
      hitSpots = drawLudoBoard(ctx, st.tokens, pTotal, movable, mySeat);
    }
  }

  // ==================== 5. CHESS ====================
  const CHESS_GLYPH = { K:"♔", Q:"♕", R:"♖", B:"♗", N:"♘", P:"♙", k:"♚", q:"♛", r:"♜", b:"♝", n:"♞", p:"♟" };
  let chessSel = null;
  function isWhiteP(ch) { return ch && ch === ch.toUpperCase(); }

  function chessRawMoves(b, r, c) {
    const p = b[r][c]; if (!p) return [];
    const w = isWhiteP(p), low = p.toLowerCase(), res = [];
    const inB = (rr, cc) => rr >= 0 && rr < 8 && cc >= 0 && cc < 8;
    const isEnemy = (rr, cc) => b[rr][cc] && isWhiteP(b[rr][cc]) !== w;
    if (low === "p") {
      const dir = w ? -1 : 1;
      if (inB(r + dir, c) && !b[r + dir][c]) {
        res.push([r + dir, c]);
        if (((w && r === 6) || (!w && r === 1)) && !b[r + dir * 2][c]) res.push([r + dir * 2, c]);
      }
      for (const dc of [-1, 1]) if (inB(r + dir, c + dc) && isEnemy(r + dir, c + dc)) res.push([r + dir, c + dc]);
    } else if (low === "n") {
      for (const [dr, dc] of [[-2,-1],[-2,1],[-1,-2],[-1,2],[1,-2],[1,2],[2,-1],[2,1]]) {
        const rr = r + dr, cc = c + dc; if (inB(rr, cc) && (!b[rr][cc] || isEnemy(rr, cc))) res.push([rr, cc]);
      }
    } else if (low === "k") {
      for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) {
        if (!dr && !dc) continue;
        const rr = r + dr, cc = c + dc; if (inB(rr, cc) && (!b[rr][cc] || isEnemy(rr, cc))) res.push([rr, cc]);
      }
    } else {
      const dirs = [];
      if (low === "r" || low === "q") dirs.push([1,0],[-1,0],[0,1],[0,-1]);
      if (low === "b" || low === "q") dirs.push([1,1],[1,-1],[-1,1],[-1,-1]);
      for (const [dr, dc] of dirs) {
        let rr = r + dr, cc = c + dc;
        while (inB(rr, cc)) {
          if (!b[rr][cc]) res.push([rr, cc]);
          else { if (isEnemy(rr, cc)) res.push([rr, cc]); break; }
          rr += dr; cc += dc;
        }
      }
    }
    return res;
  }

  function isKingInCheck(b, whiteKing) {
    let kr = -1, kc = -1, target = whiteKing ? "K" : "k";
    for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) if (b[r][c] === target) { kr = r; kc = c; }
    if (kr < 0) return true;
    for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) {
      if (b[r][c] && isWhiteP(b[r][c]) !== whiteKing && chessRawMoves(b, r, c).some(([mr, mc]) => mr === kr && mc === kc)) return true;
    }
    return false;
  }

  function chessLegalMoves(b, r, c) {
    const p = b[r][c]; if (!p) return [];
    const w = isWhiteP(p);
    return chessRawMoves(b, r, c).filter(([tr, tc]) => {
      const nb = b.map((row) => [...row]); nb[tr][tc] = nb[r][c]; nb[r][c] = "";
      return !isKingInCheck(nb, w);
    });
  }

  function renderChess(st) {
    boardStage.innerHTML = "";
    const anim = (st.anim && st.anim.id > lastAnimId) ? st.anim : null;
    if (anim) lastAnimId = anim.id;
    const myGen = animGen;

    const outer = document.createElement("div"); outer.className = "chess-outer";
    const mid = document.createElement("div"); mid.className = "chess-mid";
    const flip = (mySeat === 1);

    const ranks = document.createElement("div"); ranks.className = "ch-ranks";
    for (let i = 0; i < 8; i++) {
      const d = document.createElement("div"); d.textContent = String(flip ? i + 1 : 8 - i);
      ranks.appendChild(d);
    }

    const grid = document.createElement("div"); grid.className = "chess-grid";
    const b = st.board;
    const legal = chessSel ? chessLegalMoves(b, chessSel[0], chessSel[1]) : [];
    const legalMap = new Set(legal.map(([r, c]) => `${r},${c}`));
    const lm = st.lastMove;
    let fromSqEl = null, toSqEl = null, toPieceEl = null;

    for (let vi = 0; vi < 8; vi++) {
      for (let vj = 0; vj < 8; vj++) {
        const r = flip ? 7 - vi : vi, c = flip ? 7 - vj : vj;
        const sq = document.createElement("div"), p = b[r][c];
        const isSel = chessSel && chessSel[0] === r && chessSel[1] === c;
        const isLeg = legalMap.has(`${r},${c}`);
        const isLM = lm && ((lm.fr === r && lm.fc === c) || (lm.tr === r && lm.tc === c));
        sq.className = "ch-sq " + ((r + c) % 2 === 0 ? "light" : "dark")
          + (isLM ? " last-mv" : "") + (isSel ? " sel" : "") + (isLeg ? (p ? " cap" : " hint") : "");

        if (p) {
          const sp = document.createElement("span");
          sp.className = isWhiteP(p) ? "pc-w" : "pc-b";
          sp.textContent = CHESS_GLYPH[p];
          if (anim && anim.tr === r && anim.tc === c) {
            sp.style.visibility = "hidden";
            toPieceEl = sp;
          }
          sq.appendChild(sp);
        }
        if (anim && anim.fr === r && anim.fc === c) fromSqEl = sq;
        if (anim && anim.tr === r && anim.tc === c) toSqEl = sq;

        sq.onclick = () => {
          if (!canAct(st)) return;
          const myWhite = (mySeat === 0);
          if (chessSel && legalMap.has(`${r},${c}`)) {
            const nb = b.map((row) => [...row]);
            const captured = !!nb[r][c];
            let movedP = nb[chessSel[0]][chessSel[1]];
            if (movedP === "P" && r === 0) movedP = "Q";
            if (movedP === "p" && r === 7) movedP = "q";
            nb[r][c] = movedP; nb[chessSel[0]][chessSel[1]] = "";
            const fr = chessSel[0], fc = chessSel[1];
            chessSel = null;
            const oppWhite = !myWhite;
            let oppHas = false;
            for (let rr = 0; rr < 8; rr++) for (let cc = 0; cc < 8; cc++) {
              if (nb[rr][cc] && isWhiteP(nb[rr][cc]) === oppWhite && chessLegalMoves(nb, rr, cc).length) oppHas = true;
            }
            const inChk = isKingInCheck(nb, oppWhite);
            let winner = null, note = inChk ? "Check! 👑" : "";
            if (!oppHas) { winner = inChk ? mySeat : -1; note = inChk ? "Checkmate! 🏆" : "Stalemate!"; }
            sendGameAction("state", {
              state: {
                ...st, board: nb, turn: 1 - mySeat, winner, note,
                lastMove: { fr, fc, tr: r, tc: c },
                anim: { id: Date.now(), fr, fc, tr: r, tc: c, piece: movedP, captured, check: inChk }
              }
            });
          } else if (p && isWhiteP(p) === myWhite) {
            SFX.click(); chessSel = [r, c]; renderChess(st);
          } else {
            chessSel = null; renderChess(st);
          }
        };
        grid.appendChild(sq);
      }
    }

    const files = document.createElement("div"); files.className = "ch-files";
    const fChars = flip ? ["H","G","F","E","D","C","B","A"] : ["A","B","C","D","E","F","G","H"];
    fChars.forEach((ch) => { const d = document.createElement("div"); d.textContent = ch; files.appendChild(d); });

    mid.append(ranks, grid);
    outer.append(mid, files);
    boardStage.appendChild(outer);

    if (st.note) {
      const n = document.createElement("div");
      n.style.cssText = "font-size:13px;font-weight:800;color:var(--accent);";
      n.textContent = st.note;
      boardStage.appendChild(n);
    }

    if (anim && fromSqEl && toSqEl && toPieceEl) {
      isAnimating = true;
      const gRect = grid.getBoundingClientRect();
      const fRect = fromSqEl.getBoundingClientRect();
      const tRect = toSqEl.getBoundingClientRect();
      const fly = document.createElement("div");
      fly.className = "chess-fly " + (isWhiteP(anim.piece) ? "pc-w" : "pc-b");
      fly.textContent = CHESS_GLYPH[anim.piece];
      fly.style.width = fRect.width + "px";
      fly.style.height = fRect.height + "px";
      fly.style.left = (fRect.left - gRect.left) + "px";
      fly.style.top = (fRect.top - gRect.top) + "px";
      grid.appendChild(fly);

      const dx = tRect.left - fRect.left, dy = tRect.top - fRect.top;
      requestAnimationFrame(() => {
        if (myGen !== animGen) return;
        fly.style.transform = `translate(${dx}px, ${dy}px) scale(1.12)`;
      });
      setTimeout(() => {
        if (myGen !== animGen) return;
        if (anim.captured) SFX.capture(); else SFX.chessMove();
        if (anim.check) setTimeout(() => { if (myGen === animGen) SFX.check(); }, 110);
        fly.remove();
        toPieceEl.style.visibility = "visible";
        flushPendingRender();
      }, 290);
    }
  }

  // ==================== 6. CARROM ====================
  let carromAnim = null;
  let carromSliderX = 240;
  let activeCarromDrag = null;

  window.addEventListener("mousemove", (e) => { if (activeCarromDrag) activeCarromDrag.move(e); });
  window.addEventListener("mouseup", () => { if (activeCarromDrag) activeCarromDrag.end(); });
  window.addEventListener("touchmove", (e) => { if (activeCarromDrag) activeCarromDrag.move(e); }, { passive: false });
  window.addEventListener("touchend", () => { if (activeCarromDrag) activeCarromDrag.end(); });
  window.addEventListener("touchcancel", () => { if (activeCarromDrag) activeCarromDrag.end(); });

  function drawCarromBoard(ctx, coins, striker, dragPt, pocketRings = []) {
    const S = 480;
    ctx.fillStyle = "#B38063"; ctx.fillRect(0, 0, S, S);
    ctx.strokeStyle = "#7D523C"; ctx.lineWidth = 5; ctx.strokeRect(2.5, 2.5, S - 5, S - 5);
    ctx.fillStyle = "#F7E7D5"; ctx.fillRect(24, 24, S - 48, S - 48);
    ctx.strokeStyle = "#8C5E46"; ctx.lineWidth = 2.5; ctx.strokeRect(24, 24, S - 48, S - 48);

    ctx.strokeStyle = "rgba(179, 128, 99, 0.14)"; ctx.lineWidth = 2;
    for (let y = 44; y < S - 36; y += 26) {
      ctx.beginPath(); ctx.moveTo(26, y); ctx.bezierCurveTo(150, y + 6, 330, y - 6, S - 26, y); ctx.stroke();
    }

    const pockets = [[42,42],[S-42,42],[42,S-42],[S-42,S-42]];
    pockets.forEach(([px, py]) => {
      ctx.fillStyle = "#4A3631"; ctx.beginPath(); ctx.arc(px, py, 19, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = "rgba(255,255,255,0.22)"; ctx.lineWidth = 1;
      for (let d = -12; d <= 12; d += 6) {
        ctx.beginPath(); ctx.moveTo(px + d, py - 14); ctx.lineTo(px + d, py + 14);
        ctx.moveTo(px - 14, py + d); ctx.lineTo(px + 14, py + d); ctx.stroke();
      }
      ctx.strokeStyle = "#7D523C"; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(px, py, 19, 0, Math.PI * 2); ctx.stroke();
    });

    ctx.strokeStyle = "#A3725B"; ctx.lineWidth = 1.6;
    [[64,64,148,148],[S-64,64,S-148,148],[64,S-64,148,S-148],[S-64,S-64,S-148,S-148]].forEach(([x1,y1,x2,y2]) => {
      ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
    });

    ctx.strokeStyle = "#D6829F"; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(S/2, S/2, 58, 0, Math.PI * 2); ctx.stroke();
    ctx.fillStyle = "#FBE2EA"; ctx.beginPath(); ctx.arc(S/2, S/2, 46, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    for (let i = 0; i < 8; i++) {
      const a = (i * Math.PI) / 4;
      ctx.fillStyle = i % 2 === 0 ? "#F497B8" : "#FDECF2";
      ctx.beginPath(); ctx.ellipse(S/2 + Math.cos(a) * 26, S/2 + Math.sin(a) * 26, 14, 7, a, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    }
    ctx.fillStyle = "#F07CA5"; ctx.beginPath(); ctx.arc(S/2, S/2, 14, 0, Math.PI * 2); ctx.fill(); ctx.stroke();

    ctx.strokeStyle = "#B37D63"; ctx.lineWidth = 1.8;
    ctx.strokeRect(94, 76, S - 188, 22); ctx.strokeRect(94, S - 98, S - 188, 22);
    ctx.strokeRect(76, 94, 22, S - 188); ctx.strokeRect(S - 98, 94, 22, S - 188);
    [[94,87],[S-94,87],[94,S-87],[S-94,S-87]].forEach(([x,y]) => {
      ctx.fillStyle = "#F5A3BF"; ctx.strokeStyle = "#8C5E46"; ctx.lineWidth = 1.6;
      ctx.beginPath(); ctx.arc(x, y, 10, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    });

    if (dragPt && striker) {
      const dx = striker.x - dragPt.x, dy = striker.y - dragPt.y;
      const dist = Math.min(110, Math.hypot(dx, dy));
      ctx.strokeStyle = "rgba(240, 124, 165, 0.35)"; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.arc(striker.x, striker.y, 18 + dist * 0.45, 0, Math.PI * 2); ctx.stroke();
      ctx.strokeStyle = "rgba(140, 82, 98, 0.88)"; ctx.lineWidth = 2.6; ctx.setLineDash([6, 6]);
      ctx.beginPath(); ctx.moveTo(striker.x, striker.y); ctx.lineTo(striker.x + dx * 1.65, striker.y + dy * 1.65); ctx.stroke();
      ctx.setLineDash([]);
    }

    coins.forEach((c) => {
      if (c.pocketed) return;
      ctx.fillStyle = c.t === "q" ? "#F07CA5" : (c.t === "w" ? "#FFFDF7" : "#6E4C3E");
      ctx.strokeStyle = c.t === "w" ? "#B89A89" : "#463138"; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(c.x, c.y, c.r, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      ctx.strokeStyle = c.t === "w" ? "rgba(184,154,137,0.5)" : "rgba(255,255,255,0.28)"; ctx.lineWidth = 1.2;
      ctx.beginPath(); ctx.arc(c.x, c.y, c.r - 4, 0, Math.PI * 2); ctx.stroke();
    });

    if (striker) {
      ctx.fillStyle = "#F8A5C2"; ctx.strokeStyle = "#7D4758"; ctx.lineWidth = 2.4;
      ctx.beginPath(); ctx.arc(striker.x, striker.y, striker.r, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      ctx.strokeStyle = "#FFF"; ctx.lineWidth = 1.6;
      ctx.beginPath(); ctx.arc(striker.x, striker.y, striker.r - 5, 0, Math.PI * 2); ctx.stroke();
      ctx.fillStyle = "#F07CA5"; ctx.beginPath(); ctx.arc(striker.x, striker.y, 4, 0, Math.PI * 2); ctx.fill();
    }

    pocketRings.forEach((pr) => {
      ctx.strokeStyle = pr.c; ctx.lineWidth = 3 * pr.life; ctx.globalAlpha = pr.life;
      ctx.beginPath(); ctx.arc(pr.x, pr.y, pr.r, 0, Math.PI * 2); ctx.stroke();
      ctx.globalAlpha = 1;
    });
  }

  function runCarromPhysics(cv, startCoins, strikerObj, gen, onSettled) {
    cancelAnimationFrame(carromAnim);
    isAnimating = true;
    const ctx = cv.getContext("2d"), S = 480, minB = 24, maxB = S - 24;
    const pockets = [[42,42],[S-42,42],[42,S-42],[S-42,S-42]];
    const bodies = startCoins.map((c) => ({ ...c, vx: 0, vy: 0 }));
    const st = { ...strikerObj, isStriker: true, pocketed: false };
    const all = [...bodies, st];
    const newlyPocketed = [];
    const pocketRings = [];
    SFX.carromHit(Math.hypot(st.vx, st.vy) * 0.8);

    function step() {
      if (gen !== animGen) { isAnimating = false; return; }
      let moving = false;
      for (const b of all) {
        if (b.pocketed) continue;
        b.x += b.vx; b.y += b.vy;
        b.vx *= 0.978; b.vy *= 0.978;
        const spd = Math.hypot(b.vx, b.vy);
        if (spd < 0.09) { b.vx = 0; b.vy = 0; } else moving = true;
        if (b.x - b.r < minB) { b.x = minB + b.r; b.vx = -b.vx * 0.85; SFX.carromHit(spd); }
        if (b.x + b.r > maxB) { b.x = maxB - b.r; b.vx = -b.vx * 0.85; SFX.carromHit(spd); }
        if (b.y - b.r < minB) { b.y = minB + b.r; b.vy = -b.vy * 0.85; SFX.carromHit(spd); }
        if (b.y + b.r > maxB) { b.y = maxB - b.r; b.vy = -b.vy * 0.85; SFX.carromHit(spd); }
        for (const [px, py] of pockets) {
          if (Math.hypot(b.x - px, b.y - py) < 20) {
            b.pocketed = true; b.vx = 0; b.vy = 0;
            const kind = b.isStriker ? "striker" : b.t;
            newlyPocketed.push(kind);
            SFX.carromPocket(kind === "q");
            pocketRings.push({ x: px, y: py, r: 16, life: 1, c: kind === "q" ? "#F07CA5" : "#FFE07D" });
          }
        }
      }
      for (let i = 0; i < all.length; i++) {
        for (let j = i + 1; j < all.length; j++) {
          const a = all[i], b = all[j];
          if (a.pocketed || b.pocketed) continue;
          const dx = b.x - a.x, dy = b.y - a.y, dist = Math.hypot(dx, dy), minD = a.r + b.r;
          if (dist > 0 && dist < minD) {
            const nx = dx / dist, ny = dy / dist, ov = (minD - dist) / 2;
            a.x -= nx * ov; a.y -= ny * ov; b.x += nx * ov; b.y += ny * ov;
            const dot = (a.vx - b.vx) * nx + (a.vy - b.vy) * ny;
            if (dot > 0) {
              SFX.carromHit(dot);
              const imp = dot * 0.92;
              a.vx -= imp * nx; a.vy -= imp * ny; b.vx += imp * nx; b.vy += imp * ny;
            }
          }
        }
      }
      for (let i = pocketRings.length - 1; i >= 0; i--) {
        pocketRings[i].r += 1.5; pocketRings[i].life -= 0.045;
        if (pocketRings[i].life <= 0) pocketRings.splice(i, 1);
      }

      drawCarromBoard(ctx, bodies, st.pocketed ? null : st, null, pocketRings);
      if (moving || pocketRings.length > 0) carromAnim = requestAnimationFrame(step);
      else {
        isAnimating = false;
        if (gen === animGen) onSettled(bodies.map(({vx, vy, ...rest}) => rest), newlyPocketed);
      }
    }
    step();
  }

  function animateRemoteCarromShot(shot) {
    const cv = boardStage.querySelector("canvas.game-cv");
    if (!cv) { renderBoard(currentData.state); return; }
    const g = animGen;
    runCarromPhysics(cv, shot.beforeCoins, { x: shot.sx, y: shot.sy, r: 15, vx: shot.vx, vy: shot.vy }, g, () => {
      renderBoard(currentData.state);
    });
  }

  function renderCarrom(st) {
    activeCarromDrag = null;
    boardStage.innerHTML = "";
    const cv = document.createElement("canvas"); cv.className = "game-cv"; cv.width = 480; cv.height = 480;
    const ctx = cv.getContext("2d");
    const myTurn = canAct(st);
    const strikerY = (st.turn === 0) ? (480 - 87) : 87;
    const strikerObj = { x: carromSliderX, y: strikerY, r: 15 };
    let dragging = false, dragPt = null;

    drawCarromBoard(ctx, st.coins, myTurn ? strikerObj : null, null);

    function ptFromEv(e) {
      const rect = cv.getBoundingClientRect();
      const t = (e.touches && e.touches[0]) ? e.touches[0] : (e.changedTouches && e.changedTouches[0]) ? e.changedTouches[0] : e;
      return { x: (t.clientX - rect.left) * (480 / rect.width), y: (t.clientY - rect.top) * (480 / rect.height) };
    }
    function onMove(e) {
      if (!dragging) return;
      if (e.cancelable) e.preventDefault();
      dragPt = ptFromEv(e);
      drawCarromBoard(ctx, st.coins, strikerObj, dragPt);
    }
    function onEnd() {
      if (!dragging) return;
      dragging = false; activeCarromDrag = null;
      if (!dragPt) { drawCarromBoard(ctx, st.coins, strikerObj, null); return; }
      const dx = strikerObj.x - dragPt.x, dy = strikerObj.y - dragPt.y; dragPt = null;
      const power = Math.min(20, Math.hypot(dx, dy) * 0.19);
      if (power < 1.5) { drawCarromBoard(ctx, st.coins, strikerObj, null); return; }
      const ang = Math.atan2(dy, dx), vx = Math.cos(ang) * power, vy = Math.sin(ang) * power;
      const beforeCoins = st.coins.map((c) => ({ ...c }));
      const shotObj = { id: Date.now(), shooter: myCid, sx: strikerObj.x, sy: strikerObj.y, vx, vy, beforeCoins };
      lastShotId = shotObj.id;
      const shotGen = animGen;

      runCarromPhysics(cv, beforeCoins, { x: strikerObj.x, y: strikerObj.y, r: 15, vx, vy }, shotGen, (finalCoins, pock) => {
        const scores = [...(st.scores || [0, 0])];
        let scoredOwn = false;
        const myCoinType = mySeat === 0 ? "w" : "b";
        pock.forEach((pt) => {
          if (pt === "q") { scores[mySeat] += 3; scoredOwn = true; }
          else if (pt === myCoinType) { scores[mySeat] += 1; scoredOwn = true; }
          else if (pt === "striker") { scores[mySeat] = Math.max(0, scores[mySeat] - 1); }
          else { scores[1 - mySeat] += 1; }
        });
        const remW = finalCoins.filter((c) => c.t === "w" && !c.pocketed).length;
        const remB = finalCoins.filter((c) => c.t === "b" && !c.pocketed).length;
        let winner = null;
        if (remW === 0 || remB === 0) winner = scores[0] >= scores[1] ? 0 : 1;
        const nextTurn = (scoredOwn && !pock.includes("striker") && winner === null) ? mySeat : (1 - mySeat);
        sendGameAction("state", { state: { ...st, coins: finalCoins, scores, turn: nextTurn, winner, lastShot: shotObj } });
      });
    }
    function onStart(e) {
      if (!myTurn || isAnimating || sendingMove) return;
      const p = ptFromEv(e);
      if (Math.hypot(p.x - strikerObj.x, p.y - strikerObj.y) < 38) {
        SFX.click();
        dragging = true; dragPt = p;
        activeCarromDrag = { move: onMove, end: onEnd };
      }
    }

    cv.addEventListener("mousedown", onStart);
    cv.addEventListener("touchstart", onStart, { passive: true });
    boardStage.appendChild(cv);

    const sw = document.createElement("div"); sw.className = "slider-wrap";
    sw.innerHTML = `<span style="font-size:12px;font-weight:800;">Striker Position</span><input type="range" min="100" max="380" value="${carromSliderX}" ${myTurn ? "" : "disabled"} /><span style="font-size:11.5px;color:var(--text-2);font-weight:700;">Pull striker back to shoot</span>`;
    sw.querySelector("input").addEventListener("input", (e) => {
      if (isAnimating) return;
      carromSliderX = Number(e.target.value); strikerObj.x = carromSliderX;
      drawCarromBoard(ctx, st.coins, myTurn ? strikerObj : null, null);
    });
    boardStage.appendChild(sw);
  }

  function renderBoard(st) {
    if (GAME_TYPE === "ttt") renderTTT(st);
    else if (GAME_TYPE === "c4") renderC4(st);
    else if (GAME_TYPE === "snakes") renderSnakes(st);
    else if (GAME_TYPE === "ludo") renderLudo(st);
    else if (GAME_TYPE === "chess") renderChess(st);
    else if (GAME_TYPE === "carrom") renderCarrom(st);
  }

  document.getElementById("resetBtn").addEventListener("click", () => {
    SFX.click();
    animGen += 1; // Cancel any active dice/hop/carrom physics cleanly
    cancelAnimationFrame(carromAnim);
    activeCarromDrag = null;
    chessSel = null;
    isAnimating = false;
    pendingRenderState = null;
    sendGameAction("reset");
  });

  chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const txt = chatInput.value.trim(); if (!txt) return;
    chatInput.value = ""; SFX.click();
    sendGameAction("chat", { text: txt });
  });

  joinBtn.addEventListener("click", async () => {
    SFX.unlock(); SFX.place();
    myName = (nameInput.value.trim() || "Bestie").slice(0, 18);
    localStorage.setItem("zubi_name", myName);
    joined = true;
    joinOverlay.classList.add("hidden");
    await sendGameAction("join");
    setInterval(pollGame, 1000);
  });
  nameInput.addEventListener("keydown", (e) => { if (e.key === "Enter") joinBtn.click(); });

  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && joined) pollGame();
  });

  const sendLeave = () => {
    if (!joined) return;
    const body = JSON.stringify({ cid: myCid, name: myName, action: "leave" });
    navigator.sendBeacon(`/api/games/${GAME_ID}/sync`, new Blob([body], { type: "application/json" }));
  };
  window.addEventListener("pagehide", sendLeave);
  window.addEventListener("beforeunload", sendLeave);
})();
</script>
</body>
</html>
"""