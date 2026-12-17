# Zubi Multiplayer Games Lobby & Playable Sync Rooms
# Games: Ludo, Chess, Carrom, Saanp Seedhi, Connect 4, Tic-Tac-Toe

GAMES_LOBBY_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
<title>Zubi • Cozy Games Arcade</title>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Quicksand:wght@600;700&family=Nunito:wght@500;600;700;800&display=swap" rel="stylesheet" />
<style>
  :root {
    --bg: #FFF9F5; --surface: #FFFFFF; --blush: #FFF0F5; --blush-2: #FFE4EE;
    --border: #F5D5E0; --border-strong: #EDB8CA; --accent: #F07CA5; --accent-hover: #E56493;
    --text: #463138; --text-2: #7D626B; --text-3: #A68D96; --ok: #3EB489; --danger: #E05D72;
    --shadow: 0 10px 28px rgba(215, 130, 158, 0.15);
  }
  body.dim-mode {
    --bg: #241B1E; --surface: #302428; --blush: #3A2B30; --blush-2: #46343A;
    --border: #4D3A40; --border-strong: #6A4E57; --accent: #F28BB0; --accent-hover: #F79DBE;
    --text: #FDF2F5; --text-2: #D4B9C1; --text-3: #9D8089;
    --shadow: 0 14px 36px rgba(0, 0, 0, 0.4);
  }
  * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
  body { background: var(--bg); color: var(--text); font-family: "Nunito", sans-serif; min-height: 100dvh; padding-bottom: 50px; transition: .28s; }
  header {
    position: sticky; top: 0; z-index: 25;
    background: color-mix(in srgb, var(--bg) 90%, transparent);
    backdrop-filter: blur(14px); border-bottom: 1px solid var(--border);
  }
  .nav-inner { max-width: 1040px; margin: 0 auto; padding: 12px 18px; display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
  .brand { display: inline-flex; align-items: center; gap: 8px; text-decoration: none; color: var(--text); font-family: "Quicksand", sans-serif; font-size: 21px; font-weight: 700; }
  .nav-links { display: flex; gap: 6px; }
  .nav-link { text-decoration: none; color: var(--text-2); font-size: 14px; font-weight: 700; padding: 7px 14px; border-radius: 999px; }
  .nav-link:hover, .nav-link.active { background: var(--blush-2); color: var(--text); }
  .btn {
    display: inline-flex; align-items: center; justify-content: center; gap: 6px;
    padding: 8px 16px; border-radius: 999px; font-size: 13px; font-weight: 700;
    font-family: inherit; cursor: pointer; text-decoration: none;
    background: var(--surface); color: var(--text); border: 1.5px solid var(--border-strong); transition: .15s;
  }
  .btn:hover { background: var(--blush); }
  .btn-pink { background: var(--accent); color: #FFF; border-color: var(--accent); box-shadow: 0 6px 16px rgba(240,124,165,0.3); }
  .btn-pink:hover { background: var(--accent-hover); }
  .btn-sm { padding: 6px 12px; font-size: 12px; }
  .btn-danger:hover { border-color: var(--danger); color: var(--danger); }

  .wrap { max-width: 1040px; margin: 22px auto 0; padding: 0 18px; display: flex; flex-direction: column; gap: 26px; }
  .banner {
    background: linear-gradient(135deg, var(--blush) 0%, var(--blush-2) 100%);
    border: 1.5px solid var(--border); border-radius: 26px; padding: 24px 26px;
    box-shadow: var(--shadow); display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap;
  }
  .banner h1 { font-family: "Quicksand", sans-serif; font-size: clamp(24px, 3.5vw, 32px); margin-bottom: 6px; }
  .banner p { font-size: 14px; color: var(--text-2); font-weight: 600; max-width: 520px; }

  .sec-title { font-family: "Quicksand", sans-serif; font-size: 19px; font-weight: 700; margin-bottom: 14px; display: flex; align-items: center; justify-content: space-between; }
  .catalog { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 14px; }
  .g-card {
    background: var(--surface); border: 1.5px solid var(--border); border-radius: 22px;
    padding: 18px; box-shadow: var(--shadow); display: flex; flex-direction: column; gap: 10px;
    transition: transform .15s, border-color .15s;
  }
  .g-card:hover { transform: translateY(-3px); border-color: var(--accent); }
  .g-top { display: flex; align-items: center; gap: 12px; }
  .g-ico { width: 52px; height: 52px; border-radius: 16px; background: var(--blush-2); border: 1.5px solid var(--border); display: grid; place-items: center; font-size: 26px; flex-shrink: 0; }
  .g-name { font-family: "Quicksand", sans-serif; font-size: 16.5px; font-weight: 700; }
  .g-cap { font-size: 12px; color: var(--accent); font-weight: 800; }
  .g-desc { font-size: 12.5px; color: var(--text-2); font-weight: 600; line-height: 1.45; flex: 1; }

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
  .empty { grid-column: 1 / -1; text-align: center; padding: 30px; background: var(--surface); border: 1.5px dashed var(--border-strong); border-radius: 20px; color: var(--text-2); font-size: 13.5px; font-weight: 600; }
</style>
</head>
<body>
  <header>
    <div class="nav-inner">
      <a href="/" class="brand">🎀 Zubi</a>
      <nav class="nav-links">
        <a href="/" class="nav-link">Home</a>
        <a href="/games" class="nav-link active">Games</a>
      </nav>
      <div style="display:flex;gap:8px;">
        <button id="dimBtn" class="btn btn-sm" type="button">🌙 Dim</button>
        <a href="/" class="btn btn-sm">← Movies</a>
      </div>
    </div>
  </header>

  <main class="wrap">
    <section class="banner">
      <div>
        <h1>🎮 Zubi Cozy Game Arcade</h1>
        <p>Movie break? Kisi bhi game par tap karke room banao, link dost ko bhejo aur real-time multiplayer khelo!</p>
      </div>
      <div style="font-size:44px;">🎲♟️🎯🐍</div>
    </section>

    <section>
      <div class="sec-title"><span>✨ Start a New Game Room</span></div>
      <div class="catalog">
        <div class="g-card">
          <div class="g-top"><div class="g-ico">🎲</div><div><div class="g-name">Ludo</div><div class="g-cap">2–4 Players</div></div></div>
          <div class="g-desc">Classic 4-goti board, roll 6 to open, safe stars aur opponent capture ke saath!</div>
          <button class="btn btn-pink" data-create="ludo" type="button">Create Ludo Room</button>
        </div>
        <div class="g-card">
          <div class="g-top"><div class="g-ico">♟️</div><div><div class="g-name">Chess</div><div class="g-cap">2 Players</div></div></div>
          <div class="g-desc">Pastel rose-cream board, legal move hints, check alert aur auto Queen promotion.</div>
          <button class="btn btn-pink" data-create="chess" type="button">Create Chess Room</button>
        </div>
        <div class="g-card">
          <div class="g-top"><div class="g-ico">🎯</div><div><div class="g-name">Carrom</div><div class="g-cap">2 Players • Physics</div></div></div>
          <div class="g-desc">Real striker aim, slider placement, Pink Queen + coins &amp; smooth live synced shots!</div>
          <button class="btn btn-pink" data-create="carrom" type="button">Create Carrom Room</button>
        </div>
        <div class="g-card">
          <div class="g-top"><div class="g-ico">🐍</div><div><div class="g-name">Saanp Seedhi</div><div class="g-cap">2–4 Players</div></div></div>
          <div class="g-desc">1 to 100 cute snakes &amp; ladders board — seedhi chadh kar 100 tak pehle pahuncho!</div>
          <button class="btn btn-pink" data-create="snakes" type="button">Create Saanp Seedhi</button>
        </div>
        <div class="g-card">
          <div class="g-top"><div class="g-ico">🔴</div><div><div class="g-name">Connect 4</div><div class="g-cap">2 Players</div></div></div>
          <div class="g-desc">4 discs ek line me jodo (horizontal, vertical ya diagonal) aur jeeto.</div>
          <button class="btn btn-pink" data-create="c4" type="button">Create Connect 4</button>
        </div>
        <div class="g-card">
          <div class="g-top"><div class="g-ico">⭕</div><div><div class="g-name">Tic-Tac-Toe</div><div class="g-cap">2 Players • Fast</div></div></div>
          <div class="g-desc">Cute Bow (🎀) vs Star (⭐) rapid match with live score tracker.</div>
          <button class="btn btn-pink" data-create="ttt" type="button">Create Tic-Tac-Toe</button>
        </div>
      </div>
    </section>

    <section>
      <div class="sec-title">
        <span>🎀 Active Game Rooms</span>
        <button id="refreshBtn" class="btn btn-sm" type="button">↻ Refresh</button>
      </div>
      <div id="activeGames" class="active-list">
        <div class="empty">Loading active game rooms...</div>
      </div>
    </section>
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

  document.querySelectorAll("[data-create]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const type = btn.dataset.create;
      const old = btn.textContent;
      btn.disabled = true; btn.textContent = "Creating...";
      try {
        const res = await fetch("/api/games/create", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ type }),
        });
        const data = await res.json();
        if (data.game_id) location.href = `/game/${data.game_id}`;
      } catch (_) { alert("Room create nahi hua!"); }
      finally { btn.disabled = false; btn.textContent = old; }
    });
  });

  const box = document.getElementById("activeGames");
  async function loadGames() {
    try {
      const res = await fetch("/api/games", { cache: "no-store" });
      if (!res.ok) return;
      const data = await res.json();
      const list = data.games || [];
      if (!list.length) {
        box.innerHTML = `<div class="empty">Abhi koi active game room nahi hai. Upar se koi bhi game start karo!</div>`;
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
          <div class="ac-sub">Room #${g.game_id} • ${g.player_names.length ? g.player_names.join(", ") : "Waiting for players"}</div>
          <div class="ac-btns">
            <a class="btn btn-pink btn-sm" href="/game/${g.game_id}">Join Game</a>
            <button class="btn btn-sm copy-b" type="button">Copy</button>
            <button class="btn btn-sm btn-danger del-b" type="button">✕</button>
          </div>
        `;
        const cb = c.querySelector(".copy-b");
        cb.onclick = async () => {
          try { await navigator.clipboard.writeText(link); cb.textContent = "Copied!"; setTimeout(() => cb.textContent = "Copy", 1400); }
          catch (_) { prompt("Share game link:", link); }
        };
        c.querySelector(".del-b").onclick = async () => {
          await fetch(`/api/games/${g.game_id}`, { method: "DELETE" });
          loadGames();
        };
        box.appendChild(c);
      });
    } catch (_) {}
  }
  document.getElementById("refreshBtn").addEventListener("click", loadGames);
  loadGames();
  setInterval(loadGames, 3500);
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
<title>__GAME_TITLE__ • Zubi Games</title>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Quicksand:wght@600;700&family=Nunito:wght@500;600;700;800&display=swap" rel="stylesheet" />
<style>
  :root {
    --bg: #FFF9F5; --surface: #FFFFFF; --blush: #FFF0F5; --blush-2: #FFE4EE;
    --border: #F5D5E0; --border-strong: #EDB8CA; --accent: #F07CA5; --accent-hover: #E56493;
    --text: #463138; --text-2: #7D626B; --text-3: #A68D96; --ok: #3EB489;
    --shadow: 0 10px 28px rgba(215, 130, 158, 0.16);
  }
  body.dim-mode {
    --bg: #241B1E; --surface: #302428; --blush: #3A2B30; --blush-2: #46343A;
    --border: #4D3A40; --border-strong: #6A4E57; --accent: #F28BB0; --accent-hover: #F79DBE;
    --text: #FDF2F5; --text-2: #D4B9C1; --text-3: #9D8089;
    --shadow: 0 14px 36px rgba(0, 0, 0, 0.42);
  }
  * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; user-select: none; }
  body { background: var(--bg); color: var(--text); font-family: "Nunito", sans-serif; min-height: 100dvh; display: flex; flex-direction: column; transition: .28s; }

  header {
    position: sticky; top: 0; z-index: 25; padding: 10px 16px;
    background: color-mix(in srgb, var(--bg) 90%, transparent); backdrop-filter: blur(14px);
    border-bottom: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap;
  }
  .h-left { display: flex; align-items: center; gap: 10px; }
  .back-btn { width: 34px; height: 34px; border-radius: 50%; background: var(--surface); border: 1.5px solid var(--border); color: var(--text); display: grid; place-items: center; text-decoration: none; font-weight: 800; }
  .g-title { font-family: "Quicksand", sans-serif; font-size: 16.5px; font-weight: 700; }
  .g-sub { font-size: 11.5px; color: var(--text-2); font-weight: 700; }
  .h-right { display: flex; gap: 6px; flex-wrap: wrap; }

  button {
    display: inline-flex; align-items: center; justify-content: center; gap: 5px;
    padding: 7px 13px; border-radius: 999px; font-size: 12.5px; font-weight: 700; font-family: inherit;
    cursor: pointer; background: var(--surface); color: var(--text); border: 1.5px solid var(--border-strong); transition: .12s;
  }
  button:hover { background: var(--blush); }
  button:active { transform: scale(0.95); }
  button.primary { background: var(--accent); color: #FFF; border-color: var(--accent); }
  button.primary:hover { background: var(--accent-hover); }
  button:disabled { opacity: 0.45; pointer-events: none; }

  main {
    flex: 1; display: grid; grid-template-columns: 1fr 320px; gap: 16px;
    padding: 16px; max-width: 1320px; width: 100%; margin: 0 auto; align-items: start;
  }
  @media (max-width: 920px) { main { grid-template-columns: 1fr; padding: 10px 12px 28px; } }

  .board-card {
    background: var(--surface); border: 1.5px solid var(--border); border-radius: 26px;
    padding: 16px; box-shadow: var(--shadow); display: flex; flex-direction: column; align-items: center; gap: 12px;
  }
  .turn-bar {
    width: 100%; display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
    background: var(--blush); border: 1.5px solid var(--border); border-radius: 16px; padding: 10px 14px;
  }
  .turn-text { font-family: "Quicksand", sans-serif; font-size: 15px; font-weight: 700; }
  .status-badge { font-size: 12px; font-weight: 800; padding: 4px 10px; border-radius: 999px; background: var(--surface); border: 1px solid var(--border); color: var(--accent); }

  .board-stage { width: 100%; display: flex; flex-direction: column; align-items: center; gap: 12px; }
  canvas.game-cv {
    width: min(92vw, 490px); height: min(92vw, 490px);
    border-radius: 18px; border: 2px solid var(--border-strong);
    touch-action: none; display: block; background: #FFFDF9;
  }

  /* Tic-Tac-Toe Grid */
  .ttt-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; width: min(86vw, 310px); }
  .ttt-cell {
    aspect-ratio: 1; border-radius: 20px; background: var(--blush); border: 2px solid var(--border-strong);
    font-size: 42px; display: grid; place-items: center; cursor: pointer; transition: .15s;
  }
  .ttt-cell:hover { background: var(--blush-2); }
  .ttt-cell.win { background: #FCE4EC; border-color: var(--accent); transform: scale(1.04); }

  /* Connect 4 Grid */
  .c4-board {
    background: #F497B8; border: 3px solid #D96B93; border-radius: 20px; padding: 10px;
    display: grid; grid-template-columns: repeat(7, 1fr); gap: 6px; width: min(92vw, 420px);
  }
  .c4-cell {
    aspect-ratio: 1; border-radius: 50%; background: var(--surface);
    border: 2px solid rgba(70,49,56,0.16); cursor: pointer; transition: transform .15s;
  }
  .c4-cell.p0 { background: #FF5C8A; border-color: #C92A5B; }
  .c4-cell.p1 { background: #FFD166; border-color: #C9971A; }
  .c4-cell.win { box-shadow: 0 0 0 3px #FFF, 0 0 12px #FFF; }

  /* Chess Grid */
  .chess-grid {
    display: grid; grid-template-columns: repeat(8, 1fr);
    width: min(92vw, 460px); aspect-ratio: 1;
    border-radius: 16px; overflow: hidden; border: 2.5px solid var(--border-strong);
  }
  .ch-sq {
    display: grid; place-items: center; font-size: clamp(22px, 6vw, 34px);
    cursor: pointer; position: relative; line-height: 1;
  }
  .ch-sq.light { background: #FFF5F8; }
  .ch-sq.dark { background: #E9B4C6; }
  body.dim-mode .ch-sq.light { background: #F5E2E8; }
  body.dim-mode .ch-sq.dark { background: #B07287; }
  .ch-sq.sel { box-shadow: inset 0 0 0 3px #F07CA5; background: #FFD6E5 !important; }
  .ch-sq.hint::after {
    content: ""; width: 30%; height: 30%; border-radius: 50%;
    background: rgba(240, 124, 165, 0.72); position: absolute;
  }
  .ch-sq.cap { box-shadow: inset 0 0 0 3px #E05D72; }
  .pc-w { color: #FFFFFF; text-shadow: 0 1px 3px #463138, 0 0 2px #463138; }
  .pc-b { color: #362228; text-shadow: 0 1px 0 rgba(255,255,255,0.45); }

  /* Dice & Carrom Controls */
  .action-strip { display: flex; align-items: center; justify-content: center; gap: 12px; flex-wrap: wrap; width: 100%; }
  .dice-box {
    width: 56px; height: 56px; border-radius: 16px; background: var(--blush);
    border: 2px solid var(--accent); font-size: 28px; font-weight: 800;
    display: grid; place-items: center; color: var(--text);
  }
  .slider-wrap { display: flex; align-items: center; gap: 10px; width: min(92vw, 460px); background: var(--blush); padding: 10px 14px; border-radius: 14px; border: 1.5px solid var(--border); }
  input[type="range"] { flex: 1; accent-color: var(--accent); }

  /* Sidebar */
  .sidebar {
    background: var(--surface); border: 1.5px solid var(--border); border-radius: 24px;
    box-shadow: var(--shadow); display: flex; flex-direction: column; max-height: 80dvh; overflow: hidden;
  }
  .side-head { padding: 12px 14px; border-bottom: 1px solid var(--border); background: var(--blush); font-family: "Quicksand", sans-serif; font-size: 14.5px; font-weight: 700; display: flex; justify-content: space-between; align-items: center; }
  .players-box { padding: 10px 12px; border-bottom: 1px solid var(--border); display: flex; flex-direction: column; gap: 6px; }
  .pl-row {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    padding: 6px 10px; border-radius: 12px; background: var(--blush); border: 1.5px solid var(--border); font-size: 12.5px; font-weight: 700;
  }
  .pl-row.turn { border-color: var(--accent); background: var(--blush-2); }
  .pl-dot { width: 11px; height: 11px; border-radius: 50%; display: inline-block; margin-right: 6px; }
  .chat-log { flex: 1; overflow-y: auto; padding: 10px 12px; display: flex; flex-direction: column; gap: 7px; min-height: 170px; user-select: text; }
  .c-msg { background: var(--blush); border: 1px solid var(--border); border-radius: 12px; padding: 6px 10px; font-size: 12.5px; word-break: break-word; }
  .c-msg b { color: var(--accent); margin-right: 5px; }
  .c-sys { text-align: center; font-size: 11.5px; color: var(--text-3); font-weight: 700; }
  .chat-form { display: flex; gap: 6px; padding: 10px; border-top: 1px solid var(--border); background: var(--blush); }
  input[type="text"] {
    flex: 1; height: 36px; background: var(--surface); border: 1.5px solid var(--border-strong);
    color: var(--text); padding: 0 13px; border-radius: 999px; font-size: 13px; font-family: inherit; font-weight: 600; outline: none; user-select: text;
  }

  .overlay {
    position: fixed; inset: 0; z-index: 60; padding: 16px;
    background: color-mix(in srgb, var(--bg) 92%, transparent); backdrop-filter: blur(18px);
    display: flex; align-items: center; justify-content: center;
  }
  .join-card {
    width: 100%; max-width: 370px; background: var(--surface); border: 2px solid var(--border-strong);
    border-radius: 26px; padding: 24px 20px; box-shadow: var(--shadow);
    display: flex; flex-direction: column; gap: 13px; text-align: center;
  }
  .join-card h2 { font-family: "Quicksand", sans-serif; font-size: 20px; }
  .join-card p { font-size: 13px; color: var(--text-2); font-weight: 600; }
  .hidden { display: none !important; }
</style>
</head>
<body>
  <div id="joinOverlay" class="overlay">
    <div class="join-card">
      <div style="font-size:12px;font-weight:800;color:var(--accent);">🎮 ZUBI MULTIPLAYER</div>
      <h2>__GAME_TITLE__</h2>
      <p>Apna naam daalo aur Join karo — dost ko Invite link bhej kar saath khelo!</p>
      <input id="nameInput" type="text" maxlength="18" placeholder="Apna naam" style="height:42px;font-size:14px;" />
      <button id="joinBtn" class="primary" style="height:42px;font-size:14px;">✦ Join Game</button>
    </div>
  </div>

  <header>
    <div class="h-left">
      <a href="/games" class="back-btn" title="All Games">←</a>
      <div>
        <div class="g-title">__GAME_TITLE__</div>
        <div class="g-sub">Room #__GAME_ID__ • Zubi Arcade</div>
      </div>
    </div>
    <div class="h-right">
      <button id="dimBtn" type="button">🌙 Dim</button>
      <button id="copyBtn" type="button">🔗 Invite</button>
      <button id="resetBtn" class="primary" type="button">↻ Rematch</button>
    </div>
  </header>

  <main>
    <section class="board-card">
      <div class="turn-bar">
        <span id="turnText" class="turn-text">Waiting for players...</span>
        <span id="seatBadge" class="status-badge">Joining...</span>
      </div>
      <div id="boardStage" class="board-stage"></div>
    </section>

    <aside class="sidebar">
      <div class="side-head">
        <span>Players &amp; Chat</span>
        <span id="plCount" style="font-size:11.5px;color:var(--accent);">0 online</span>
      </div>
      <div id="playersBox" class="players-box"></div>
      <div id="chatLog" class="chat-log"></div>
      <form id="chatForm" class="chat-form">
        <input id="chatInput" type="text" maxlength="200" placeholder="Say something cute..." autocomplete="off" />
        <button type="submit" class="primary" style="height:36px;">Send</button>
      </form>
    </aside>
  </main>

<script>
(() => {
  const GAME_ID = "__GAME_ID__";
  const GAME_TYPE = "__GAME_TYPE__";
  const PLAYER_COLORS = ["#F07CA5", "#5EC49E", "#6CA6F8", "#F4B942"];
  const COLOR_NAMES = ["Pink", "Mint", "Sky", "Honey"];

  const myCid = Math.random().toString(36).slice(2, 10);
  let myName = localStorage.getItem("zubi_name") || "";
  let myAvatar = localStorage.getItem("zubi_avatar") || "mimi";
  let joined = false;
  let mySeat = -1;
  let lastSeq = -1;
  let lastMsgId = 0;
  let lastShotId = 0;
  let polling = false;
  let currentData = null;

  const joinOverlay = document.getElementById("joinOverlay");
  const nameInput = document.getElementById("nameInput");
  const joinBtn = document.getElementById("joinBtn");
  const turnText = document.getElementById("turnText");
  const seatBadge = document.getElementById("seatBadge");
  const boardStage = document.getElementById("boardStage");
  const playersBox = document.getElementById("playersBox");
  const plCount = document.getElementById("plCount");
  const chatLog = document.getElementById("chatLog");
  const chatForm = document.getElementById("chatForm");
  const chatInput = document.getElementById("chatInput");
  const dimBtn = document.getElementById("dimBtn");

  nameInput.value = myName;

  function setDim(d) {
    document.body.classList.toggle("dim-mode", d);
    dimBtn.textContent = d ? "☀️ Light" : "🌙 Dim";
    localStorage.setItem("zubi_dim", d ? "1" : "0");
  }
  setDim(localStorage.getItem("zubi_dim") === "1");
  dimBtn.addEventListener("click", () => setDim(!document.body.classList.contains("dim-mode")));

  document.getElementById("copyBtn").addEventListener("click", async () => {
    const b = document.getElementById("copyBtn");
    try { await navigator.clipboard.writeText(location.href); b.textContent = "✓ Copied"; setTimeout(() => b.textContent = "🔗 Invite", 1500); }
    catch (_) { prompt("Share game link:", location.href); }
  });

  function addChat(m) {
    const d = document.createElement("div");
    if (m.sys) { d.className = "c-sys"; d.textContent = m.text; }
    else {
      d.className = "c-msg";
      const b = document.createElement("b"); b.textContent = m.name + ":";
      d.appendChild(b); d.appendChild(document.createTextNode(m.text));
    }
    chatLog.appendChild(d);
    chatLog.scrollTop = chatLog.scrollHeight;
  }

  async function sendGameAction(action, extra = {}) {
    try {
      const res = await fetch(`/api/games/${GAME_ID}/sync`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ cid: myCid, name: myName, avatar: myAvatar, action, since: lastMsgId, ...extra }),
      });
      if (!res.ok) return null;
      const data = await res.json();
      applyServerData(data);
      return data;
    } catch (_) { return null; }
  }

  async function pollGame() {
    if (!joined || polling) return;
    polling = true;
    try {
      const q = new URLSearchParams({ cid: myCid, name: myName, avatar: myAvatar, since: String(lastMsgId) });
      const res = await fetch(`/api/games/${GAME_ID}/sync?${q.toString()}`, { cache: "no-store" });
      if (res.ok) applyServerData(await res.json());
    } catch (_) {} finally { polling = false; }
  }

  function renderPlayers(players, turnSeat) {
    plCount.textContent = `${players.length} online`;
    playersBox.innerHTML = "";
    mySeat = players.findIndex((p) => p.cid === myCid);
    if (mySeat >= 0) {
      let label = `Seat #${mySeat + 1}`;
      if (GAME_TYPE === "chess") label = mySeat === 0 ? "White ♔" : "Black ♚";
      else if (GAME_TYPE === "ttt") label = mySeat === 0 ? "You: 🎀" : "You: ⭐";
      else if (GAME_TYPE === "c4") label = mySeat === 0 ? "You: Pink" : "You: Honey";
      else if (GAME_TYPE === "carrom") label = mySeat === 0 ? "You: White Coins" : "You: Cocoa Coins";
      else label = `You: ${COLOR_NAMES[mySeat % 4]}`;
      seatBadge.textContent = label;
    } else {
      seatBadge.textContent = "Spectator 👀";
    }

    players.forEach((p, idx) => {
      const row = document.createElement("div");
      row.className = "pl-row" + (idx === turnSeat ? " turn" : "");
      const scoreTxt = currentData?.state?.scores ? ` • ${currentData.state.scores[idx] || 0}` : "";
      row.innerHTML = `<span><span class="pl-dot" style="background:${PLAYER_COLORS[idx % 4]}"></span><span class="pn"></span></span><span>${idx === turnSeat ? "Turn ✨" : ""}${scoreTxt}</span>`;
      row.querySelector(".pn").textContent = p.name + (p.cid === myCid ? " (You)" : "");
      playersBox.appendChild(row);
    });
  }

  function applyServerData(data) {
    currentData = data;
    (data.messages || []).forEach((m) => {
      if (m.id > lastMsgId) { lastMsgId = m.id; addChat(m); }
    });
    const st = data.state || {};
    renderPlayers(data.players || [], st.turn ?? 0);

    if (st.winner !== null && st.winner !== undefined) {
      if (st.winner === -1) turnText.textContent = "🤝 It's a Draw! Tap Rematch.";
      else {
        const wName = (data.players[st.winner] && data.players[st.winner].name) || `Player ${st.winner + 1}`;
        turnText.textContent = `🏆 ${wName} Won the Match!`;
      }
    } else {
      const tIdx = st.turn ?? 0;
      const tName = (data.players[tIdx] && data.players[tIdx].name) || `Player ${tIdx + 1}`;
      turnText.textContent = (tIdx === mySeat) ? `✨ Your Turn (${tName})` : `⏳ ${tName}'s Turn`;
    }

    if (data.seq !== lastSeq) {
      lastSeq = data.seq;
      if (GAME_TYPE === "carrom" && st.lastShot && st.lastShot.id > lastShotId && st.lastShot.shooter !== myCid) {
        lastShotId = st.lastShot.id;
        animateRemoteCarromShot(st.lastShot);
      } else {
        renderBoard(st);
      }
    }
  }

  function canAct(st) {
    if (mySeat < 0) return false;
    if (st.winner !== null && st.winner !== undefined) return false;
    return st.turn === mySeat;
  }

  // ==================== 1. TIC-TAC-TOE ====================
  function renderTTT(st) {
    boardStage.innerHTML = "";
    const grid = document.createElement("div");
    grid.className = "ttt-grid";
    const winSet = new Set(st.winLine || []);
    (st.board || Array(9).fill(null)).forEach((val, idx) => {
      const cell = document.createElement("div");
      cell.className = "ttt-cell" + (winSet.has(idx) ? " win" : "");
      cell.textContent = val === 0 ? "🎀" : (val === 1 ? "⭐" : "");
      cell.onclick = () => {
        if (!canAct(st) || val !== null) return;
        const nb = [...st.board]; nb[idx] = mySeat;
        const lines = [[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]];
        let winner = null, winLine = [];
        for (const l of lines) {
          if (nb[l[0]] !== null && nb[l[0]] === nb[l[1]] && nb[l[1]] === nb[l[2]]) {
            winner = nb[l[0]]; winLine = l; break;
          }
        }
        if (winner === null && nb.every((x) => x !== null)) winner = -1;
        const scores = [...(st.scores || [0, 0])];
        if (winner === 0 || winner === 1) scores[winner] += 1;
        sendGameAction("state", { state: { ...st, board: nb, turn: 1 - mySeat, winner, winLine, scores } });
      };
      grid.appendChild(cell);
    });
    boardStage.appendChild(grid);
  }

  // ==================== 2. CONNECT 4 ====================
  function renderC4(st) {
    boardStage.innerHTML = "";
    const grid = document.createElement("div");
    grid.className = "c4-board";
    const winSet = new Set((st.winCells || []).map((c) => `${c[0]},${c[1]}`));
    const b = st.board;
    for (let r = 0; r < 6; r++) {
      for (let c = 0; c < 7; c++) {
        const cell = document.createElement("div");
        const v = b[r][c];
        cell.className = "c4-cell" + (v === 0 ? " p0" : (v === 1 ? " p1" : "")) + (winSet.has(`${r},${c}`) ? " win" : "");
        cell.onclick = () => {
          if (!canAct(st)) return;
          let dropR = -1;
          for (let rr = 5; rr >= 0; rr--) { if (b[rr][c] === null) { dropR = rr; break; } }
          if (dropR < 0) return;
          const nb = b.map((row) => [...row]);
          nb[dropR][c] = mySeat;
          let winner = null, winCells = [];
          const dirs = [[0,1],[1,0],[1,1],[1,-1]];
          for (const [dr, dc] of dirs) {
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
          sendGameAction("state", { state: { ...st, board: nb, turn: 1 - mySeat, winner, winCells, scores } });
        };
        grid.appendChild(cell);
      }
    }
    boardStage.appendChild(grid);
  }

  // ==================== 3. SAANP SEEDHI (SNAKES & LADDERS) ====================
  const LADDERS = { 4: 25, 13: 46, 33: 49, 42: 63, 50: 69, 62: 81, 74: 92 };
  const SNAKES = { 27: 5, 40: 3, 43: 18, 54: 31, 66: 45, 76: 58, 89: 53, 99: 41 };

  function tileXY(num, S) {
    const idx = num - 1;
    const rowFromBottom = Math.floor(idx / 10);
    const colRaw = idx % 10;
    const col = (rowFromBottom % 2 === 0) ? colRaw : (9 - colRaw);
    const row = 9 - rowFromBottom;
    const cell = S / 10;
    return { x: col * cell + cell / 2, y: row * cell + cell / 2 };
  }

  function renderSnakes(st) {
    boardStage.innerHTML = "";
    const cv = document.createElement("canvas");
    cv.className = "game-cv";
    cv.width = 500; cv.height = 500;
    const ctx = cv.getContext("2d");
    const S = 500, C = S / 10;

    for (let n = 1; n <= 100; n++) {
      const p = tileXY(n, S);
      const x = p.x - C / 2, y = p.y - C / 2;
      ctx.fillStyle = ((Math.floor(y / C) + Math.floor(x / C)) % 2 === 0) ? "#FFF5F8" : "#FFE4EE";
      ctx.fillRect(x, y, C, C);
      ctx.strokeStyle = "#F5D5E0"; ctx.strokeRect(x, y, C, C);
      ctx.fillStyle = "#8C6D77"; ctx.font = "700 11px Nunito, sans-serif";
      ctx.fillText(String(n), x + 4, y + 14);
    }

    // Draw Ladders
    Object.entries(LADDERS).forEach(([a, b]) => {
      const p1 = tileXY(Number(a), S), p2 = tileXY(Number(b), S);
      const dx = p2.x - p1.x, dy = p2.y - p1.y, len = Math.hypot(dx, dy);
      const nx = (-dy / len) * 6, ny = (dx / len) * 6;
      ctx.strokeStyle = "#3EB489"; ctx.lineWidth = 3.2; ctx.lineCap = "round";
      ctx.beginPath(); ctx.moveTo(p1.x + nx, p1.y + ny); ctx.lineTo(p2.x + nx, p2.y + ny);
      ctx.moveTo(p1.x - nx, p1.y - ny); ctx.lineTo(p2.x - nx, p2.y - ny); ctx.stroke();
      const steps = Math.max(3, Math.floor(len / 18));
      for (let i = 1; i < steps; i++) {
        const t = i / steps;
        const mx = p1.x + dx * t, my = p1.y + dy * t;
        ctx.beginPath(); ctx.moveTo(mx + nx, my + ny); ctx.lineTo(mx - nx, my - ny); ctx.stroke();
      }
    });

    // Draw Cute Curved Snakes
    Object.entries(SNAKES).forEach(([a, b]) => {
      const p1 = tileXY(Number(a), S), p2 = tileXY(Number(b), S);
      const mx = (p1.x + p2.x) / 2 + 24, my = (p1.y + p2.y) / 2 - 14;
      ctx.strokeStyle = "#E86F8A"; ctx.lineWidth = 5; ctx.lineCap = "round";
      ctx.beginPath(); ctx.moveTo(p1.x, p1.y); ctx.quadraticCurveTo(mx, my, p2.x, p2.y); ctx.stroke();
      ctx.fillStyle = "#E86F8A"; ctx.beginPath(); ctx.arc(p1.x, p1.y, 7, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#FFF"; ctx.beginPath(); ctx.arc(p1.x - 2, p1.y - 2, 1.8, 0, Math.PI * 2); ctx.arc(p1.x + 2, p1.y - 2, 1.8, 0, Math.PI * 2); ctx.fill();
    });

    // Draw Player Tokens
    const pos = st.positions || [1, 1, 1, 1];
    const pCount = Math.max(2, (currentData?.players?.length || 2));
    for (let i = 0; i < Math.min(4, pCount); i++) {
      const pt = tileXY(Math.max(1, pos[i] || 1), S);
      const off = [[-9,-7],[9,-7],[-9,9],[9,9]][i];
      ctx.fillStyle = PLAYER_COLORS[i];
      ctx.strokeStyle = "#463138"; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(pt.x + off[0], pt.y + off[1], 9, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      ctx.fillStyle = "#FFF"; ctx.font = "800 9px Nunito"; ctx.textAlign = "center";
      ctx.fillText(String(i + 1), pt.x + off[0], pt.y + off[1] + 3);
    }
    boardStage.appendChild(cv);

    const strip = document.createElement("div");
    strip.className = "action-strip";
    const dice = document.createElement("div");
    dice.className = "dice-box";
    dice.textContent = st.dice ? ["","⚀","⚁","⚂","⚃","⚄","⚅"][st.dice] : "🎲";
    const rollBtn = document.createElement("button");
    rollBtn.className = "primary";
    rollBtn.textContent = "Roll Dice 🎲";
    rollBtn.disabled = !canAct(st);
    rollBtn.onclick = () => {
      const pTotal = Math.max(2, Math.min(4, currentData.players.length));
      const d = 1 + Math.floor(Math.random() * 6);
      const npos = [...pos];
      let nextPos = (npos[mySeat] || 1) + d;
      let note = `${myName} rolled ${d}`;
      if (nextPos <= 100) {
        if (LADDERS[nextPos]) { note += ` • Ladder to ${LADDERS[nextPos]}! 🪜`; nextPos = LADDERS[nextPos]; }
        else if (SNAKES[nextPos]) { note += ` • Snake to ${SNAKES[nextPos]}! 🐍`; nextPos = SNAKES[nextPos]; }
        npos[mySeat] = nextPos;
      } else {
        note += " (need exact 100!)";
      }
      const winner = npos[mySeat] === 100 ? mySeat : null;
      const nextTurn = (d === 6 && winner === null) ? mySeat : ((mySeat + 1) % pTotal);
      sendGameAction("state", { state: { ...st, positions: npos, dice: d, turn: nextTurn, winner, note } });
    };
    const info = document.createElement("span");
    info.style.cssText = "font-size:13px;font-weight:700;color:var(--text-2);";
    info.textContent = st.note || "Roll 6 for a bonus turn!";
    strip.append(dice, rollBtn, info);
    boardStage.appendChild(strip);
  }

  // ==================== 4. LUDO (FULL 15x15 BOARD) ====================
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
    [[1.6,1.6],[1.6,3.4],[3.4,1.6],[3.4,3.4]],
    [[1.6,10.6],[1.6,12.4],[3.4,10.6],[3.4,12.4]],
    [[10.6,10.6],[10.6,12.4],[12.4,10.6],[12.4,12.4]],
    [[10.6,1.6],[10.6,3.4],[12.4,1.6],[12.4,3.4]]
  ];
  const LUDO_SAFE = new Set([0, 8, 13, 21, 26, 34, 39, 47]);

  function ludoTokenCoord(pIdx, tIdx, val) {
    if (val === -1) return LUDO_BASES[pIdx][tIdx];
    if (val >= 0 && val <= 50) return LUDO_TRACK[(LUDO_START[pIdx] + val) % 52];
    const h = Math.min(5, val - 51);
    return LUDO_HOME_PATH[pIdx][h];
  }

  function ludoMovable(tokens, pIdx, dice) {
    const res = [];
    tokens[pIdx].forEach((v, ti) => {
      if (v === -1 && dice === 6) res.push(ti);
      else if (v >= 0 && v + dice <= 56) res.push(ti);
    });
    return res;
  }

  function renderLudo(st) {
    boardStage.innerHTML = "";
    const cv = document.createElement("canvas");
    cv.className = "game-cv";
    cv.width = 480; cv.height = 480;
    const ctx = cv.getContext("2d");
    const C = 480 / 15;

    ctx.fillStyle = "#FFFDF9"; ctx.fillRect(0, 0, 480, 480);

    // 4 Corner Yards
    const yards = [[0,0,PLAYER_COLORS[0]],[0,9,PLAYER_COLORS[1]],[9,9,PLAYER_COLORS[2]],[9,0,PLAYER_COLORS[3]]];
    yards.forEach(([r, c, col]) => {
      ctx.fillStyle = col; ctx.fillRect(c * C, r * C, 6 * C, 6 * C);
      ctx.fillStyle = "#FFFDF9"; ctx.fillRect((c + 0.8) * C, (r + 0.8) * C, 4.4 * C, 4.4 * C);
    });

    // Track & Home Paths
    LUDO_TRACK.forEach(([r, c], idx) => {
      ctx.fillStyle = LUDO_SAFE.has(idx) ? "#FFE4EE" : "#FFFFFF";
      const sIdx = LUDO_START.indexOf(idx);
      if (sIdx >= 0) ctx.fillStyle = PLAYER_COLORS[sIdx];
      ctx.fillRect(c * C, r * C, C, C);
      ctx.strokeStyle = "#E5C6D2"; ctx.strokeRect(c * C, r * C, C, C);
      if (LUDO_SAFE.has(idx)) {
        ctx.fillStyle = sIdx >= 0 ? "#FFF" : "#F07CA5";
        ctx.font = "14px sans-serif"; ctx.textAlign = "center";
        ctx.fillText("★", c * C + C / 2, r * C + C / 2 + 5);
      }
    });

    LUDO_HOME_PATH.forEach((path, pIdx) => {
      path.forEach(([r, c], i) => {
        if (i < 5) {
          ctx.fillStyle = PLAYER_COLORS[pIdx];
          ctx.fillRect(c * C, r * C, C, C);
          ctx.strokeStyle = "#FFF"; ctx.strokeRect(c * C, r * C, C, C);
        }
      });
    });

    // Center Home Triangle Box
    ctx.fillStyle = "#FFF0F5"; ctx.fillRect(6 * C, 6 * C, 3 * C, 3 * C);
    ctx.strokeStyle = "#F07CA5"; ctx.lineWidth = 2; ctx.strokeRect(6 * C, 6 * C, 3 * C, 3 * C);
    ctx.fillStyle = "#F07CA5"; ctx.font = "700 13px Quicksand"; ctx.textAlign = "center";
    ctx.fillText("HOME", 7.5 * C, 7.5 * C + 5);

    const pTotal = Math.max(2, Math.min(4, currentData?.players?.length || 2));
    const movable = (canAct(st) && st.phase === "move") ? ludoMovable(st.tokens, mySeat, st.dice) : [];
    const hitSpots = [];

    for (let p = 0; p < pTotal; p++) {
      st.tokens[p].forEach((val, ti) => {
        const [r, c] = ludoTokenCoord(p, ti, val);
        const cx = (val === -1 ? c * C : c * C + C / 2) + ((ti % 2) * 4 - 2);
        const cy = (val === -1 ? r * C : r * C + C / 2) + (Math.floor(ti / 2) * 4 - 2);
        const isMov = (p === mySeat && movable.includes(ti));
        ctx.fillStyle = PLAYER_COLORS[p];
        ctx.strokeStyle = isMov ? "#463138" : "#FFF";
        ctx.lineWidth = isMov ? 3.5 : 2;
        ctx.beginPath(); ctx.arc(cx, cy, isMov ? 12 : 9.5, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
        if (isMov) hitSpots.push({ ti, cx, cy });
      });
    }

    function executeLudoMove(ti) {
      const ntok = st.tokens.map((arr) => [...arr]);
      let v = ntok[mySeat][ti];
      const nextV = (v === -1) ? 0 : (v + st.dice);
      ntok[mySeat][ti] = nextV;
      let captured = false;
      if (nextV >= 0 && nextV <= 50) {
        const gCell = (LUDO_START[mySeat] + nextV) % 52;
        if (!LUDO_SAFE.has(gCell)) {
          for (let op = 0; op < pTotal; op++) {
            if (op === mySeat) continue;
            ntok[op].forEach((ov, oti) => {
              if (ov >= 0 && ov <= 50 && ((LUDO_START[op] + ov) % 52) === gCell) {
                ntok[op][oti] = -1; captured = true;
              }
            });
          }
        }
      }
      const winner = ntok[mySeat].every((x) => x === 56) ? mySeat : null;
      const bonus = (st.dice === 6 || captured || nextV === 56) && winner === null;
      const nextTurn = bonus ? mySeat : ((mySeat + 1) % pTotal);
      const note = captured ? `${myName} captured a token! 💥 Bonus turn!` : (bonus ? `${myName} gets a bonus roll! ✨` : `${myName} moved`);
      sendGameAction("state", { state: { ...st, tokens: ntok, phase: "roll", turn: nextTurn, winner, note } });
    }

    cv.onclick = (e) => {
      if (!hitSpots.length) return;
      const rect = cv.getBoundingClientRect();
      const x = (e.clientX - rect.left) * (480 / rect.width);
      const y = (e.clientY - rect.top) * (480 / rect.height);
      let best = null, bestD = 32;
      hitSpots.forEach((h) => {
        const d = Math.hypot(h.cx - x, h.cy - y);
        if (d < bestD) { bestD = d; best = h.ti; }
      });
      if (best !== null) executeLudoMove(best);
    };
    boardStage.appendChild(cv);

    const strip = document.createElement("div");
    strip.className = "action-strip";
    const dice = document.createElement("div");
    dice.className = "dice-box";
    dice.textContent = st.dice ? ["","⚀","⚁","⚂","⚃","⚄","⚅"][st.dice] : "🎲";
    const rollBtn = document.createElement("button");
    rollBtn.className = "primary";
    rollBtn.textContent = st.phase === "move" && canAct(st) ? "Tap a Glowing Token" : "Roll Dice 🎲";
    rollBtn.disabled = !canAct(st) || st.phase !== "roll";
    rollBtn.onclick = () => {
      const d = 1 + Math.floor(Math.random() * 6);
      const mov = ludoMovable(st.tokens, mySeat, d);
      if (mov.length === 0) {
        sendGameAction("state", {
          state: { ...st, dice: d, phase: "roll", turn: (mySeat + 1) % pTotal, note: `${myName} rolled ${d} (no move)` }
        });
      } else if (mov.length === 1) {
        st.dice = d;
        executeLudoMove(mov[0]);
      } else {
        sendGameAction("state", {
          state: { ...st, dice: d, phase: "move", note: `${myName} rolled ${d} — pick a token!` }
        });
      }
    };
    const info = document.createElement("span");
    info.style.cssText = "font-size:13px;font-weight:700;color:var(--text-2);";
    info.textContent = st.note || "Roll 6 to bring a token out!";
    strip.append(dice, rollBtn, info);
    boardStage.appendChild(strip);
  }

  // ==================== 5. CHESS (FULL LEGAL MOVES) ====================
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
        if ((w && r === 6) || (!w && r === 1)) {
          if (!b[r + dir * 2][c]) res.push([r + dir * 2, c]);
        }
      }
      for (const dc of [-1, 1]) {
        if (inB(r + dir, c + dc) && isEnemy(r + dir, c + dc)) res.push([r + dir, c + dc]);
      }
    } else if (low === "n") {
      for (const [dr, dc] of [[-2,-1],[-2,1],[-1,-2],[-1,2],[1,-2],[1,2],[2,-1],[2,1]]) {
        const rr = r + dr, cc = c + dc;
        if (inB(rr, cc) && (!b[rr][cc] || isEnemy(rr, cc))) res.push([rr, cc]);
      }
    } else if (low === "k") {
      for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) {
        if (!dr && !dc) continue;
        const rr = r + dr, cc = c + dc;
        if (inB(rr, cc) && (!b[rr][cc] || isEnemy(rr, cc))) res.push([rr, cc]);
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
    let kr = -1, kc = -1;
    const target = whiteKing ? "K" : "k";
    for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) if (b[r][c] === target) { kr = r; kc = c; }
    if (kr < 0) return true;
    for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) {
      if (b[r][c] && isWhiteP(b[r][c]) !== whiteKing) {
        if (chessRawMoves(b, r, c).some(([mr, mc]) => mr === kr && mc === kc)) return true;
      }
    }
    return false;
  }

  function chessLegalMoves(b, r, c) {
    const p = b[r][c]; if (!p) return [];
    const w = isWhiteP(p);
    return chessRawMoves(b, r, c).filter(([tr, tc]) => {
      const nb = b.map((row) => [...row]);
      nb[tr][tc] = nb[r][c]; nb[r][c] = "";
      return !isKingInCheck(nb, w);
    });
  }

  function renderChess(st) {
    boardStage.innerHTML = "";
    const grid = document.createElement("div");
    grid.className = "chess-grid";
    const b = st.board;
    const flip = (mySeat === 1);
    const legal = chessSel ? chessLegalMoves(b, chessSel[0], chessSel[1]) : [];
    const legalMap = new Set(legal.map(([r, c]) => `${r},${c}`));

    for (let vi = 0; vi < 8; vi++) {
      for (let vj = 0; vj < 8; vj++) {
        const r = flip ? 7 - vi : vi;
        const c = flip ? 7 - vj : vj;
        const sq = document.createElement("div");
        const p = b[r][c];
        const isSel = chessSel && chessSel[0] === r && chessSel[1] === c;
        const isLeg = legalMap.has(`${r},${c}`);
        sq.className = "ch-sq " + ((r + c) % 2 === 0 ? "light" : "dark")
          + (isSel ? " sel" : "") + (isLeg ? (p ? " cap" : " hint") : "");
        if (p) {
          const sp = document.createElement("span");
          sp.className = isWhiteP(p) ? "pc-w" : "pc-b";
          sp.textContent = CHESS_GLYPH[p];
          sq.appendChild(sp);
        }
        sq.onclick = () => {
          if (!canAct(st)) return;
          const myWhite = (mySeat === 0);
          if (chessSel && legalMap.has(`${r},${c}`)) {
            const nb = b.map((row) => [...row]);
            let movedP = nb[chessSel[0]][chessSel[1]];
            if (movedP === "P" && r === 0) movedP = "Q";
            if (movedP === "p" && r === 7) movedP = "q";
            nb[r][c] = movedP; nb[chessSel[0]][chessSel[1]] = "";
            chessSel = null;
            const oppWhite = !myWhite;
            let oppHasMove = false;
            for (let rr = 0; rr < 8; rr++) for (let cc = 0; cc < 8; cc++) {
              if (nb[rr][cc] && isWhiteP(nb[rr][cc]) === oppWhite && chessLegalMoves(nb, rr, cc).length) oppHasMove = true;
            }
            const inChk = isKingInCheck(nb, oppWhite);
            let winner = null, note = inChk ? "Check! 👑" : "";
            if (!oppHasMove) { winner = inChk ? mySeat : -1; note = inChk ? "Checkmate! 🏆" : "Stalemate!"; }
            sendGameAction("state", { state: { ...st, board: nb, turn: 1 - mySeat, winner, note } });
          } else if (p && isWhiteP(p) === myWhite) {
            chessSel = [r, c]; renderChess(st);
          } else {
            chessSel = null; renderChess(st);
          }
        };
        grid.appendChild(sq);
      }
    }
    boardStage.appendChild(grid);
    if (st.note) {
      const n = document.createElement("div");
      n.style.cssText = "font-size:13px;font-weight:800;color:var(--accent);";
      n.textContent = st.note;
      boardStage.appendChild(n);
    }
  }

  // ==================== 6. CARROM (2D PHYSICS STRIKER BOARD) ====================
  let carromAnim = null;
  let carromSimCoins = null;
  let carromStriker = null;
  let carromDragging = false;
  let carromDragPt = null;
  let carromSliderX = 240;

  function drawCarromBoard(ctx, coins, striker, dragPt) {
    const S = 480;
    ctx.fillStyle = "#C99679"; ctx.fillRect(0, 0, S, S);
    ctx.fillStyle = "#FFF5E6"; ctx.fillRect(22, 22, S - 44, S - 44);
    ctx.strokeStyle = "#8C5E46"; ctx.lineWidth = 3; ctx.strokeRect(22, 22, S - 44, S - 44);

    // 4 Corner Pockets
    const pockets = [[38,38],[S-38,38],[38,S-38],[S-38,S-38]];
    pockets.forEach(([px, py]) => {
      ctx.fillStyle = "#362228"; ctx.beginPath(); ctx.arc(px, py, 19, 0, Math.PI * 2); ctx.fill();
    });

    // Center Design
    ctx.strokeStyle = "#F07CA5"; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(S/2, S/2, 56, 0, Math.PI * 2); ctx.stroke();
    ctx.beginPath(); ctx.arc(S/2, S/2, 16, 0, Math.PI * 2); ctx.stroke();

    // Baselines
    ctx.strokeStyle = "#D4A387"; ctx.lineWidth = 2;
    ctx.strokeRect(92, 74, S - 184, 24);
    ctx.strokeRect(92, S - 98, S - 184, 24);
    [[92,86],[S-92,86],[92,S-86],[S-92,S-86]].forEach(([x,y]) => {
      ctx.fillStyle = "#F07CA5"; ctx.beginPath(); ctx.arc(x, y, 7, 0, Math.PI * 2); ctx.fill();
    });

    // Aim line while dragging striker
    if (dragPt && striker) {
      const dx = striker.x - dragPt.x, dy = striker.y - dragPt.y;
      ctx.strokeStyle = "rgba(240,124,165,0.85)"; ctx.lineWidth = 3; ctx.setLineDash([6, 6]);
      ctx.beginPath(); ctx.moveTo(striker.x, striker.y); ctx.lineTo(striker.x + dx * 1.6, striker.y + dy * 1.6); ctx.stroke();
      ctx.setLineDash([]);
    }

    // Draw Coins
    coins.forEach((c) => {
      if (c.pocketed) return;
      ctx.fillStyle = c.t === "q" ? "#F07CA5" : (c.t === "w" ? "#FFFDF9" : "#463138");
      ctx.strokeStyle = c.t === "w" ? "#C4A8B2" : "#FFF";
      ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(c.x, c.y, c.r, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    });

    // Draw Striker
    if (striker) {
      ctx.fillStyle = "#7CC6FE"; ctx.strokeStyle = "#463138"; ctx.lineWidth = 2.5;
      ctx.beginPath(); ctx.arc(striker.x, striker.y, striker.r, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      ctx.fillStyle = "#FFF"; ctx.beginPath(); ctx.arc(striker.x, striker.y, 6, 0, Math.PI * 2); ctx.fill();
    }
  }

  function runCarromPhysics(cv, startCoins, strikerObj, onSettled) {
    cancelAnimationFrame(carromAnim);
    const ctx = cv.getContext("2d");
    const S = 480, minB = 22, maxB = S - 22;
    const pockets = [[38,38],[S-38,38],[38,S-38],[S-38,S-38]];
    const bodies = startCoins.map((c) => ({ ...c, vx: 0, vy: 0 }));
    const st = { ...strikerObj, isStriker: true, pocketed: false };
    const all = [...bodies, st];
    const newlyPocketed = [];

    function step() {
      let moving = false;
      for (const b of all) {
        if (b.pocketed) continue;
        b.x += b.vx; b.y += b.vy;
        b.vx *= 0.978; b.vy *= 0.978;
        if (Math.hypot(b.vx, b.vy) < 0.09) { b.vx = 0; b.vy = 0; }
        else moving = true;

        if (b.x - b.r < minB) { b.x = minB + b.r; b.vx = -b.vx * 0.85; }
        if (b.x + b.r > maxB) { b.x = maxB - b.r; b.vx = -b.vx * 0.85; }
        if (b.y - b.r < minB) { b.y = minB + b.r; b.vy = -b.vy * 0.85; }
        if (b.y + b.r > maxB) { b.y = maxB - b.r; b.vy = -b.vy * 0.85; }

        for (const [px, py] of pockets) {
          if (Math.hypot(b.x - px, b.y - py) < 20) {
            b.pocketed = true; b.vx = 0; b.vy = 0;
            newlyPocketed.push(b.isStriker ? "striker" : b.t);
          }
        }
      }

      // Elastic collisions
      for (let i = 0; i < all.length; i++) {
        for (let j = i + 1; j < all.length; j++) {
          const a = all[i], b = all[j];
          if (a.pocketed || b.pocketed) continue;
          const dx = b.x - a.x, dy = b.y - a.y, dist = Math.hypot(dx, dy), minD = a.r + b.r;
          if (dist > 0 && dist < minD) {
            const nx = dx / dist, ny = dy / dist;
            const overlap = (minD - dist) / 2;
            a.x -= nx * overlap; a.y -= ny * overlap;
            b.x += nx * overlap; b.y += ny * overlap;
            const dvx = a.vx - b.vx, dvy = a.vy - b.vy;
            const dot = dvx * nx + dvy * ny;
            if (dot > 0) {
              const imp = dot * 0.92;
              a.vx -= imp * nx; a.vy -= imp * ny;
              b.vx += imp * nx; b.vy += imp * ny;
            }
          }
        }
      }

      drawCarromBoard(ctx, bodies, st.pocketed ? null : st, null);
      if (moving) carromAnim = requestAnimationFrame(step);
      else onSettled(bodies.map(({vx, vy, ...rest}) => rest), newlyPocketed);
    }
    step();
  }

  function animateRemoteCarromShot(shot) {
    const cv = boardStage.querySelector("canvas.game-cv");
    if (!cv) { renderBoard(currentData.state); return; }
    runCarromPhysics(cv, shot.beforeCoins, { x: shot.sx, y: shot.sy, r: 15, vx: shot.vx, vy: shot.vy }, () => {
      renderBoard(currentData.state);
    });
  }

  function renderCarrom(st) {
    boardStage.innerHTML = "";
    const cv = document.createElement("canvas");
    cv.className = "game-cv";
    cv.width = 480; cv.height = 480;
    const ctx = cv.getContext("2d");

    const myTurn = canAct(st);
    const strikerY = (st.turn === 0) ? (480 - 86) : 86;
    carromStriker = { x: carromSliderX, y: strikerY, r: 15 };
    drawCarromBoard(ctx, st.coins, myTurn ? carromStriker : null, null);

    function ptFromEv(e) {
      const rect = cv.getBoundingClientRect();
      const t = e.touches ? e.touches[0] : e;
      return { x: (t.clientX - rect.left) * (480 / rect.width), y: (t.clientY - rect.top) * (480 / rect.height) };
    }

    function onStart(e) {
      if (!myTurn) return;
      const p = ptFromEv(e);
      if (Math.hypot(p.x - carromStriker.x, p.y - carromStriker.y) < 34) {
        carromDragging = true; carromDragPt = p;
      }
    }
    function onMove(e) {
      if (!carromDragging) return;
      e.preventDefault();
      carromDragPt = ptFromEv(e);
      drawCarromBoard(ctx, st.coins, carromStriker, carromDragPt);
    }
    function onEnd() {
      if (!carromDragging) return;
      carromDragging = false;
      const dx = carromStriker.x - carromDragPt.x, dy = carromStriker.y - carromDragPt.y;
      carromDragPt = null;
      const power = Math.min(20, Math.hypot(dx, dy) * 0.19);
      if (power < 1.5) { drawCarromBoard(ctx, st.coins, carromStriker, null); return; }
      const ang = Math.atan2(dy, dx);
      const vx = Math.cos(ang) * power, vy = Math.sin(ang) * power;
      const beforeCoins = st.coins.map((c) => ({ ...c }));
      const shotObj = { id: Date.now(), shooter: myCid, sx: carromStriker.x, sy: carromStriker.y, vx, vy, beforeCoins };
      lastShotId = shotObj.id;

      runCarromPhysics(cv, beforeCoins, { x: carromStriker.x, y: carromStriker.y, r: 15, vx, vy }, (finalCoins, pock) => {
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

    cv.addEventListener("mousedown", onStart);
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onEnd);
    cv.addEventListener("touchstart", onStart, { passive: true });
    cv.addEventListener("touchmove", onMove, { passive: false });
    cv.addEventListener("touchend", onEnd);
    boardStage.appendChild(cv);

    const sw = document.createElement("div");
    sw.className = "slider-wrap";
    sw.innerHTML = `<span style="font-size:12px;font-weight:800;">Striker</span><input type="range" min="100" max="380" value="${carromSliderX}" ${myTurn ? "" : "disabled"} /><span style="font-size:11.5px;color:var(--text-2);font-weight:700;">Drag striker back to shoot!</span>`;
    sw.querySelector("input").addEventListener("input", (e) => {
      carromSliderX = Number(e.target.value);
      carromStriker.x = carromSliderX;
      drawCarromBoard(ctx, st.coins, myTurn ? carromStriker : null, null);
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
    chessSel = null;
    sendGameAction("reset");
  });

  chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const txt = chatInput.value.trim();
    if (!txt) return;
    chatInput.value = "";
    sendGameAction("chat", { text: txt });
  });

  joinBtn.addEventListener("click", async () => {
    myName = (nameInput.value.trim() || "Bestie").slice(0, 18);
    localStorage.setItem("zubi_name", myName);
    joined = true;
    joinOverlay.classList.add("hidden");
    await sendGameAction("join");
    setInterval(pollGame, 1000);
  });

  nameInput.addEventListener("keydown", (e) => { if (e.key === "Enter") joinBtn.click(); });
})();
</script>
</body>
</html>
"""