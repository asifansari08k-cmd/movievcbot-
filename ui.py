# Zubi — Neo-Brutalist Cozy UI + Full Real Backend Working (Zero Dummy Data)

APP_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>Zubi - Cozy Movie Night &amp; Multiplayer Games</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600;700&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap" rel="stylesheet" />
  <style>
    :root {
      --bg: #FFFDF5;
      --dot: #E6DEC9;
      --surface: #FFFFFF;
      --paper: #FFF9EB;
      --ink: #141414;
      --muted: #5C524A;
      --pink: #FF85B3;
      --pink-soft: #FFD6E7;
      --yellow: #FFE169;
      --yellow-soft: #FFF4BD;
      --mint: #8CE99A;
      --mint-soft: #D3F9D8;
      --lilac: #C9A9FF;
      --lilac-soft: #EAE0FF;
      --peach: #FFB07C;
      --peach-soft: #FFE2CC;
      --sky: #89D4FF;
      --sky-soft: #D6F2FF;
      --danger: #FF6B8A;
      --theater: #191624;
      --bw: 2.5px;
      --sh: 3px 3px 0 #141414;
      --sh-lg: 4px 4px 0 #141414;
      --sh-sm: 2px 2px 0 #141414;
      --r-xl: 22px;
      --r-lg: 18px;
      --r-md: 13px;
      --r-sm: 9px;
    }

    [data-theme="dim"] {
      --bg: #191624;
      --dot: #2A253C;
      --surface: #242034;
      --paper: #2E2842;
      --muted: #C9C0DE;
    }

    * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }

    html, body {
      margin: 0;
      padding: 0;
      min-height: 100vh;
      background-color: #FFFDF5;
      background-image: radial-gradient(#E6DEC9 1.5px, transparent 1.5px);
      background-size: 18px 18px;
      color: var(--ink);
      font-family: 'Plus Jakarta Sans', sans-serif;
      overflow-x: hidden;
    }

    h1, h2, h3, h4, .font-display {
      font-family: 'Fredoka', sans-serif;
      letter-spacing: 0.01em;
      margin: 0;
    }

    .app-shell {
      max-width: 440px;
      min-height: 100vh;
      margin: 0 auto;
      position: relative;
      display: flex;
      flex-direction: column;
      background-color: var(--bg);
      background-image: radial-gradient(var(--dot) 1.5px, transparent 1.5px);
      background-size: 18px 18px;
      padding-bottom: 88px;
      transition: background-color 0.2s ease;
    }

    [data-theme="dim"] .app-shell { color: #FFFDF5; }

    @media (min-width: 460px) {
      .app-shell {
        border-left: var(--bw) solid #141414;
        border-right: var(--bw) solid #141414;
      }
    }

    .nb-card {
      background: var(--surface);
      border: var(--bw) solid #141414;
      border-radius: var(--r-lg);
      box-shadow: var(--sh);
      color: #141414;
    }
    [data-theme="dim"] .nb-card { color: #FFFDF5; }
    .nb-card.ink-dark { color: #141414; }

    .nb-btn {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      font-family: 'Fredoka', sans-serif;
      font-weight: 700;
      font-size: 13.5px;
      padding: 8px 13px;
      color: #141414;
      background: #FFFDF5;
      border: var(--bw) solid #141414;
      border-radius: var(--r-md);
      box-shadow: var(--sh);
      cursor: pointer;
      user-select: none;
      transition: transform 0.08s ease, box-shadow 0.08s ease;
    }
    .nb-btn:active {
      transform: translate(2px, 2px);
      box-shadow: 1px 1px 0 #141414;
    }
    .nb-btn:disabled { opacity: 0.5; pointer-events: none; }
    .nb-btn.sq {
      width: 34px;
      height: 34px;
      padding: 0;
      border-radius: 10px;
      box-shadow: var(--sh-sm);
    }
    .nb-btn.voice-live {
      background: #8CE99A !important;
      animation: voiceGlow 1.15s ease-in-out infinite;
    }
    @keyframes voiceGlow {
      0%, 100% { box-shadow: 0 0 0 0 rgba(140, 233, 154, 0.85), 2px 2px 0 #141414; }
      50% { box-shadow: 0 0 0 7px rgba(140, 233, 154, 0), 2px 2px 0 #141414; }
    }

    .nb-pill {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 3px 9px;
      border: 2px solid #141414;
      border-radius: 999px;
      box-shadow: var(--sh-sm);
      background: #FFFDF5;
      color: #141414;
      font-family: 'Fredoka', sans-serif;
      font-weight: 700;
      font-size: 11px;
      white-space: nowrap;
    }

    .nb-input {
      width: 100%;
      padding: 9px 12px;
      background: #FFFFFF;
      color: #141414;
      border: var(--bw) solid #141414;
      border-radius: var(--r-md);
      box-shadow: var(--sh-sm);
      outline: none;
      font-family: 'Plus Jakarta Sans', sans-serif;
      font-weight: 700;
      font-size: 13.5px;
    }

    .nb-select {
      padding: 5px 8px;
      background: #FFE169;
      color: #141414;
      border: 2px solid #141414;
      border-radius: 8px;
      box-shadow: 2px 2px 0 #141414;
      font-family: 'Fredoka', sans-serif;
      font-weight: 700;
      font-size: 11px;
      max-width: 122px;
      outline: none;
      cursor: pointer;
    }

    .bg-pink { background: var(--pink) !important; color: #141414 !important; }
    .bg-yellow { background: var(--yellow) !important; color: #141414 !important; }
    .bg-mint { background: var(--mint) !important; color: #141414 !important; }
    .bg-lilac { background: var(--lilac) !important; color: #141414 !important; }
    .bg-peach { background: var(--peach) !important; color: #141414 !important; }
    .bg-sky { background: var(--sky) !important; color: #141414 !important; }
    .bg-cream { background: #FFFDF5 !important; color: #141414 !important; }
    .bg-paper { background: #FFF9EB !important; color: #141414 !important; }
    .bg-danger { background: #FFD6E0 !important; color: #141414 !important; }

    .prog-track {
      width: 100%;
      height: 11px;
      background: #FFFFFF;
      border: 2px solid #141414;
      border-radius: 999px;
      overflow: hidden;
      margin: 6px 0;
    }
    .prog-fill {
      height: 100%;
      width: 0%;
      background: linear-gradient(90deg, #FF85B3, #FFE169);
      transition: width 0.25s ease;
    }

    .buddy-svg {
      display: inline-block;
      transform-origin: bottom center;
      animation: bBreathe 3s ease-in-out infinite;
      cursor: pointer;
    }
    .buddy-svg .blink {
      transform-box: fill-box;
      transform-origin: center;
      animation: bBlink 4.2s infinite;
    }
    .buddy-svg.boop { animation: bBoop 0.42s cubic-bezier(0.3, 1.5, 0.5, 1) !important; }
    .buddy-svg.happy { animation: bHappy 0.52s ease-in-out infinite !important; }
    .buddy-svg.think { animation: bThink 1.1s ease-in-out infinite !important; }
    .buddy-speaking {
      outline: 3px solid #8CE99A !important;
      box-shadow: 0 0 0 4px rgba(140, 233, 154, 0.55), 2px 2px 0 #141414 !important;
    }

    @keyframes bBreathe { 0%, 100% { transform: scale(1); } 50% { transform: scale(1.03, 0.95); } }
    @keyframes bBlink { 0%, 92%, 100% { transform: scaleY(1); } 96% { transform: scaleY(0.08); } }
    @keyframes bBoop { 0% { transform: scale(1); } 35% { transform: scale(1.2, 0.8); } 70% { transform: scale(0.92, 1.12) translateY(-6px); } 100% { transform: scale(1); } }
    @keyframes bHappy { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-7px) scale(1.06, 0.96); } }
    @keyframes bThink { 0%, 100% { transform: rotate(-4deg); } 50% { transform: rotate(5deg); } }
    @keyframes starBob { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-4px); } }
    @keyframes pulseDot { 0%, 100% { opacity: 1; transform: scale(1); } 50% { opacity: 0.4; transform: scale(0.8); } }
    @keyframes shakeX { 0%, 100% { transform: translateX(0); } 20% { transform: translateX(-8px); } 40% { transform: translateX(8px); } 60% { transform: translateX(-5px); } 80% { transform: translateX(5px); } }
    @keyframes tongueFlick { 0%, 70%, 100% { transform: scaleY(0.2); opacity: 0.3; } 80%, 90% { transform: scaleY(1.15); opacity: 1; } }
    @keyframes twinkle { 0%, 100% { opacity: 1; transform: scale(1); } 50% { opacity: 0.45; transform: scale(0.82); } }

    .shake-x { animation: shakeX 0.36s ease; }
    .snl-tongue { transform-box: fill-box; transform-origin: top center; animation: tongueFlick 2.8s infinite; }
    .twinkle { animation: twinkle 1.9s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }

    .status-dot {
      display: inline-block;
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: #16A34A;
      border: 1.5px solid #141414;
    }
    .status-dot.thinking { background: #E8590C; animation: pulseDot 0.7s infinite; }
    .status-dot.off { background: #E03131; }

    .top-header {
      position: sticky;
      top: 0;
      z-index: 40;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
      padding: 9px 12px;
      background: var(--bg);
      border-bottom: var(--bw) solid #141414;
    }
    .brand { display: flex; align-items: center; gap: 6px; cursor: pointer; }
    .brand-title { font-family: 'Fredoka', sans-serif; font-size: 22px; font-weight: 700; line-height: 1; }
    .hdr-right { display: flex; align-items: center; gap: 5px; }

    .screen { display: none; padding: 12px; }
    .screen.active { display: block; }

    .bottom-nav {
      position: fixed;
      bottom: 0;
      left: 50%;
      transform: translateX(-50%);
      width: 100%;
      max-width: 440px;
      z-index: 45;
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      background: #FFFFFF;
      border-top: var(--bw) solid #141414;
    }
    @media (min-width: 460px) {
      .bottom-nav { border-left: var(--bw) solid #141414; border-right: var(--bw) solid #141414; }
    }
    .nav-btn {
      border: none;
      border-right: 2px solid #141414;
      background: #FFFFFF;
      padding: 8px 4px 10px;
      cursor: pointer;
      color: #5C524A;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 2px;
      font-family: 'Fredoka', sans-serif;
      font-weight: 700;
      font-size: 11.5px;
    }
    .nav-btn:last-child { border-right: none; }
    .nav-btn.active { background: var(--pink); color: #141414; }

    .sec-head { display: flex; align-items: center; justify-content: space-between; margin: 14px 0 9px; }
    .sec-title { font-size: 17px; font-weight: 700; display: flex; align-items: center; gap: 6px; }

    .hero-card {
      background: #FFE169;
      border: var(--bw) solid #141414;
      border-radius: var(--r-xl);
      box-shadow: var(--sh-lg);
      overflow: hidden;
      color: #141414;
    }
    .hero-top-bar {
      background: #FF85B3;
      border-bottom: var(--bw) solid #141414;
      padding: 5px 12px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-family: 'Fredoka', sans-serif;
      font-size: 11.5px;
      font-weight: 700;
    }
    .hero-scene-wrap {
      position: relative;
      margin: 10px 10px 0;
      border-radius: 14px;
      border: var(--bw) solid #141414;
      background: #191624;
      box-shadow: 2.5px 2.5px 0 #141414;
      overflow: hidden;
      aspect-ratio: 16 / 9;
    }
    .hero-scene-wrap video, .hero-scene-wrap img { width: 100%; height: 100%; object-fit: cover; display: block; }
    .hero-vid-mute {
      position: absolute; bottom: 8px; right: 8px; z-index: 6;
      width: 32px; height: 32px; border-radius: 999px; border: 2px solid #141414;
      background: rgba(255, 253, 245, 0.92); color: #141414; box-shadow: 2px 2px 0 #141414;
      cursor: pointer; display: inline-flex; align-items: center; justify-content: center; padding: 0;
    }
    .hero-body { padding: 10px 12px 12px; text-align: center; }
    .hero-body h1 { font-size: 24px; line-height: 1.06; margin-bottom: 4px; }
    .hero-body p { margin: 0 0 10px; font-size: 12px; font-weight: 700; color: #3D322D; }
    .hero-btns { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
    .hero-foot {
      background: #FFF9EB; border-top: var(--bw) solid #141414; padding: 6px 10px;
      font-family: 'Fredoka', sans-serif; font-size: 11.5px; font-weight: 700;
      display: flex; align-items: center; justify-content: center; gap: 6px;
    }

    .ticket-card {
      position: relative; background: #FFFFFF; color: #141414;
      border: var(--bw) solid #141414; border-radius: var(--r-lg); box-shadow: var(--sh);
      padding: 9px; margin-bottom: 10px; overflow: hidden;
    }
    .ticket-notch {
      position: absolute; top: 50%; width: 18px; height: 18px;
      background: var(--bg); border: var(--bw) solid #141414; border-radius: 50%;
      transform: translateY(-50%); z-index: 2;
    }
    .ticket-notch.l { left: -11px; }
    .ticket-notch.r { right: -11px; }
    .ticket-inner { border: 2px dashed #141414; border-radius: 12px; padding: 9px; background: #FFF9EB; }
    .ticket-row { display: flex; gap: 10px; align-items: center; }
    .ticket-thumb {
      width: 64px; height: 80px; flex-shrink: 0; border-radius: 10px;
      border: 2px solid #141414; overflow: hidden; background: #2D2345;
    }
    .ticket-info { flex: 1; min-width: 0; }
    .ticket-title { font-size: 14.5px; font-weight: 700; line-height: 1.2; margin-bottom: 5px; overflow-wrap: anywhere; }
    .ticket-pills { display: flex; flex-wrap: wrap; gap: 5px; margin-bottom: 6px; }
    .empty-box {
      background: #FFF9EB; color: #141414; border: 2.5px dashed #141414;
      border-radius: 16px; padding: 22px 14px; text-align: center;
      font-weight: 700; font-size: 13px;
    }

    .join-ticket-outer {
      position: relative; background: #FFFDF5; color: #141414;
      border: var(--bw) solid #141414; border-radius: 22px; box-shadow: var(--sh-lg);
      padding: 14px 12px; overflow: hidden;
    }
    .join-notch {
      position: absolute; top: 38%; width: 22px; height: 22px;
      background: var(--bg); border: var(--bw) solid #141414; border-radius: 50%; z-index: 3;
    }
    .join-notch.l { left: -13px; }
    .join-notch.r { right: -13px; }
    .buddy-2x2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 9px; margin: 10px 0 12px; }
    .buddy-tile {
      position: relative; border: var(--bw) solid #141414; border-radius: 14px;
      box-shadow: var(--sh); padding: 9px 6px; text-align: center; cursor: pointer;
      color: #141414; font-family: 'Fredoka', sans-serif; font-weight: 700; font-size: 13.5px;
      transition: transform 0.1s ease;
    }
    .buddy-tile.selected { outline: 3px solid #141414; transform: translateY(-2px); }
    .buddy-corner-star { display: none; position: absolute; top: -11px; right: -8px; z-index: 2; animation: starBob 1s ease-in-out infinite; }
    .buddy-tile.selected .buddy-corner-star { display: block; }

    .watch-wrap {
      background: var(--theater); color: #FFFDF5; margin: -12px; padding: 11px 12px 22px;
      min-height: calc(100vh - 122px);
    }
    .rm-topbar { display: flex; align-items: center; justify-content: space-between; gap: 6px; margin-bottom: 10px; }
    .rm-title-grp { display: flex; align-items: center; gap: 7px; min-width: 0; flex: 1; }
    .rm-title { font-family: 'Fredoka', sans-serif; font-size: 15px; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

    .video-shell { border: 3px solid #FFFFFF; border-radius: 16px; box-shadow: 4px 4px 0 #0B0912; overflow: hidden; background: #000000; }
    .video-stage { position: relative; width: 100%; aspect-ratio: 16 / 9; background: #000000; overflow: hidden; }
    .video-stage video { width: 100%; height: 100%; display: block; object-fit: contain; background: #000; }
    .prep-overlay {
      position: absolute; inset: 0; z-index: 12;
      background: #1C172B; color: #FFFDF5;
      display: none; flex-direction: column; align-items: center; justify-content: center;
      padding: 18px; text-align: center; gap: 8px;
    }
    .prep-overlay.show { display: flex; }

    .player-bar { background: #FFFFFF; color: #141414; border-top: var(--bw) solid #141414; padding: 8px 9px 9px; }
    .ctrl-row { display: flex; align-items: center; justify-content: space-between; gap: 4px; flex-wrap: wrap; }
    .ctrl-b { padding: 5px 8px; font-size: 11px; border-radius: 8px; box-shadow: 2px 2px 0 #141414; }

    .sticker-dock-wrap { position: relative; margin: 9px 0; }
    .sticker-dock {
      display: flex; align-items: center; justify-content: space-between; gap: 4px;
      background: #FFE169; border: var(--bw) solid #141414; border-radius: 14px;
      box-shadow: var(--sh); padding: 5px 6px;
    }
    .stk-btn {
      width: 38px; height: 38px; padding: 3px; border-radius: 9px; border: 2px solid transparent;
      background: transparent; cursor: pointer; display: flex; align-items: center; justify-content: center;
      transition: transform 0.1s ease;
    }
    .stk-btn:active { background: #FFFDF5; border-color: #141414; transform: scale(1.16); }
    .stk-plus {
      width: 34px; height: 34px; border-radius: 9px; border: 2px solid #141414;
      background: #FFFDF5; color: #141414; font-family: 'Fredoka', sans-serif; font-size: 20px; font-weight: 700;
      cursor: pointer; box-shadow: 1.5px 1.5px 0 #141414; display: flex; align-items: center; justify-content: center;
    }
    .stk-popover {
      display: none; position: absolute; bottom: calc(100% + 7px); left: 0; right: 0; z-index: 35;
      background: #FFFDF5; border: var(--bw) solid #141414; border-radius: 16px; box-shadow: var(--sh-lg);
      padding: 9px; grid-template-columns: repeat(6, 1fr); gap: 6px;
    }
    .stk-popover.open { display: grid; }
    .stk-popover .stk-btn { border: 1.5px solid #E6DEC9; background: #FFF9EB; width: 100%; height: 42px; }

    .stickers-layer { position: absolute; inset: 0; pointer-events: none; overflow: hidden; z-index: 18; }
    .float-stk { position: absolute; bottom: 8px; animation: stkRise 1.75s ease-out forwards; }
    @keyframes stkRise {
      0% { transform: translateY(0) scale(0.6) rotate(-8deg); opacity: 0; }
      18% { opacity: 1; transform: translateY(-22px) scale(1.1) rotate(8deg); }
      100% { transform: translateY(-165px) scale(0.92) rotate(-10deg); opacity: 0; }
    }

    .couch-banner {
      background: var(--lilac); color: #141414; border: var(--bw) solid #141414;
      border-radius: 14px; box-shadow: var(--sh); padding: 8px 10px;
      margin-bottom: 9px;
    }
    .couch-head { display: flex; align-items: center; justify-content: space-between; gap: 6px; margin-bottom: 6px; }
    .watch-buddies-row { display: flex; flex-wrap: wrap; gap: 6px; }
    .wb-chip {
      display: inline-flex; align-items: center; gap: 5px;
      background: #FFFDF5; border: 2px solid #141414; border-radius: 999px;
      padding: 3px 8px 3px 4px; font-family: 'Fredoka', sans-serif; font-weight: 700; font-size: 11.5px;
      box-shadow: 1.5px 1.5px 0 #141414;
    }

    .chat-box { background: #FFFDF5; border: var(--bw) solid #141414; border-radius: 16px; box-shadow: var(--sh); overflow: hidden; }
    .watch-wrap .chat-box { background: #231E33; box-shadow: 3px 3px 0 #0B0912; }
    .chat-msgs { height: 120px; overflow-y: auto; padding: 8px; display: flex; flex-direction: column; gap: 6px; }
    .c-bub {
      align-self: flex-start; max-width: 88%; padding: 5px 9px;
      border: 2px solid #141414; border-radius: 10px; box-shadow: 2px 2px 0 #141414;
      font-size: 12px; font-weight: 700; color: #141414;
      display: inline-flex; align-items: center; gap: 5px; flex-wrap: wrap;
      word-break: break-word;
    }
    .c-bub.me { align-self: flex-end; background: #FF85B3; }
    .c-sys {
      align-self: center; background: #FFFDF5; color: #141414; border: 2px solid #141414;
      border-radius: 999px; padding: 2px 10px; font-size: 10.5px; font-weight: 700; box-shadow: 1.5px 1.5px 0 #141414;
    }
    .chat-in-row { display: flex; align-items: center; gap: 5px; padding: 7px; background: #FFF9EB; border-top: var(--bw) solid #141414; }
    .watch-wrap .chat-in-row { background: #2D2742; }

    .arcade-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 11px; }
    .arcade-card {
      border: var(--bw) solid #141414; border-radius: var(--r-lg); box-shadow: var(--sh);
      padding: 10px; color: #141414; display: flex; flex-direction: column; justify-content: space-between;
      cursor: pointer; transition: transform 0.08s ease, box-shadow 0.08s ease;
    }
    .arcade-card:active { transform: translate(2px, 2px); box-shadow: 1px 1px 0 #141414; }
    .arcade-card h3 { font-size: 15.5px; }
    .arcade-meta { font-size: 10.5px; font-weight: 700; opacity: 0.85; }
    .arcade-art { height: 86px; display: flex; align-items: center; justify-content: center; gap: 4px; margin: 5px 0 8px; }
    .arcade-play { width: 100%; padding: 6px; font-size: 12.5px; box-shadow: 2px 2px 0 #141414; }

    .code-join-card {
      background: #FFF9EB; color: #141414; border: var(--bw) solid #141414;
      border-radius: 16px; box-shadow: var(--sh); padding: 10px; margin-bottom: 12px;
      display: flex; gap: 7px; align-items: center;
    }
    .active-g-row {
      background: #FFF9EB; color: #141414; border: var(--bw) solid #141414;
      border-radius: 14px; box-shadow: var(--sh-sm); padding: 9px 10px; margin-bottom: 8px;
      display: flex; align-items: center; justify-content: space-between; gap: 8px;
    }

    .players-strip { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; margin-bottom: 9px; }
    .players-strip.four-p { grid-template-columns: repeat(4, 1fr); gap: 5px; }
    .p-card {
      border: var(--bw) solid #141414; border-radius: 13px; box-shadow: var(--sh);
      padding: 7px 9px; display: flex; align-items: center; gap: 8px; color: #141414;
      position: relative; transition: transform 0.14s ease; min-width: 0;
    }
    .p-card.offline { opacity: 0.55; }
    .p-avatar {
      flex-shrink: 0; width: 42px; height: 42px; display: flex; align-items: center; justify-content: center;
      background: rgba(255,253,245,0.65); border: 2px solid #141414; border-radius: 11px;
    }
    .players-strip.four-p .p-card { flex-direction: column; text-align: center; padding: 5px 2px; gap: 2px; }
    .players-strip.four-p .p-avatar { width: 34px; height: 34px; border-radius: 9px; }
    .p-card.active-turn { outline: 3px solid #FFE169; transform: translateY(-2px); }
    .turn-star-pos { position: absolute; top: -11px; right: -7px; z-index: 3; animation: starBob 0.9s infinite; }

    .game-stage-card {
      position: relative; background: #FFFDF5; border: var(--bw) solid #141414;
      border-radius: var(--r-lg); box-shadow: var(--sh); padding: 9px; margin-bottom: 8px; color: #141414;
    }
    .hi-canvas {
      width: 100%; aspect-ratio: 1 / 1; display: block; border-radius: 13px;
      border: var(--bw) solid #141414; box-shadow: 2.5px 2.5px 0 #141414; touch-action: none;
    }

    .snl-board-shell {
      position: relative; width: 100%; aspect-ratio: 1 / 1; border: var(--bw) solid #141414;
      border-radius: 14px; box-shadow: 3px 3px 0 #141414; overflow: hidden; background: #FFFDF5;
    }
    .snl-grid { position: absolute; inset: 0; display: grid; grid-template-columns: repeat(10, 1fr); grid-template-rows: repeat(10, 1fr); }
    .snl-tile { position: relative; border-right: 1px solid rgba(20,20,20,0.14); border-bottom: 1px solid rgba(20,20,20,0.14); padding: 2px 3px; font-family: 'Fredoka', sans-serif; font-weight: 700; font-size: 9px; color: #3A2A2E; line-height: 1; }
    .snl-tile .go-pill { position: absolute; bottom: 2px; right: 2px; background: #8CE99A; border: 1.5px solid #141414; border-radius: 4px; font-size: 7px; padding: 1px 2px; color: #141414; }
    .snl-art-svg { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; z-index: 2; }
    .snl-pawns-layer { position: absolute; inset: 0; pointer-events: none; z-index: 4; }
    .snl-pawn {
      position: absolute; width: 7.4%; height: 7.4%; transform: translate(-50%, -50%);
      border-radius: 50%; border: 2px solid #141414; box-shadow: 1.5px 2px 0 #141414;
      display: flex; align-items: center; justify-content: center; background: #FFFDF5;
      overflow: hidden; transition: left 0.14s ease-out, top 0.14s ease-out;
    }
    .snl-pawn.hopping { transform: translate(-50%, -82%) scale(1.16); }
    .snl-pawn.dizzy { animation: shakeX 0.35s ease 2; }

    .pov-bar { display: flex; justify-content: center; gap: 8px; margin-bottom: 8px; }
    .pov-pill {
      flex: 1; padding: 6px 10px; font-size: 12px; border-radius: 999px; border: 2px solid #141414;
      background: #FFF9EB; color: #141414; font-family: 'Fredoka', sans-serif; font-weight: 700;
      cursor: pointer; box-shadow: 1.5px 1.5px 0 #141414; text-align: center;
    }
    .pov-pill.active { background: #FFE169; }
    .carrom-board-box { position: relative; width: 100%; transition: transform 0.55s cubic-bezier(0.25, 0.9, 0.35, 1); }
    .carrom-board-box.rotated { transform: rotate(180deg); }

    .dice-svg-wrap { width: 48px; height: 48px; flex-shrink: 0; display: flex; align-items: center; justify-content: center; }
    .dice-svg-wrap.tumbling { animation: dTumble 0.4s cubic-bezier(0.3, 1.3, 0.5, 1); }
    @keyframes dTumble { 0% { transform: rotate(0deg) scale(1); } 35% { transform: rotate(180deg) scale(1.22) translateY(-7px); } 100% { transform: rotate(360deg) scale(1); } }

    .chess-outer { display: grid; grid-template-columns: 18px 1fr 18px; grid-template-rows: 18px auto 18px; background: #FFF9EB; border: var(--bw) solid #141414; border-radius: 14px; box-shadow: 2.5px 2.5px 0 #141414; padding: 2px; align-items: center; justify-items: center; }
    .chess-files { display: grid; grid-template-columns: repeat(8, 1fr); width: 100%; text-align: center; font-family: 'Fredoka', sans-serif; font-size: 9.5px; font-weight: 700; color: #5C524A; }
    .chess-ranks { display: grid; grid-template-rows: repeat(8, 1fr); height: 100%; width: 100%; text-align: center; align-items: center; font-family: 'Fredoka', sans-serif; font-size: 9.5px; font-weight: 700; color: #5C524A; }
    .c-board-wrap { position: relative; width: 100%; aspect-ratio: 1 / 1; }
    .c-board-frame { width: 100%; height: 100%; display: grid; grid-template-columns: repeat(8, 1fr); grid-template-rows: repeat(8, 1fr); border: 2.5px solid #141414; border-radius: 6px; overflow: hidden; }
    .c-anim-layer { position: absolute; inset: 0; pointer-events: none; z-index: 15; }
    .c-flying-piece { position: absolute; width: 12.5%; height: 12.5%; display: flex; align-items: center; justify-content: center; will-change: transform; filter: drop-shadow(0 8px 6px rgba(20, 20, 20, 0.34)); }
    .c-cap-burst { position: absolute; width: 12.5%; height: 12.5%; display: flex; align-items: center; justify-content: center; pointer-events: none; }
    .c-cap-ring { width: 82%; height: 82%; border-radius: 50%; border: 3.5px solid #FF4F9A; background: rgba(255, 225, 105, 0.45); animation: capRingPop 0.38s ease-out forwards; }
    @keyframes capRingPop { 0% { transform: scale(0.45); opacity: 1; } 100% { transform: scale(1.75); opacity: 0; } }
    .c-land-pop svg { animation: cLandPop 0.24s cubic-bezier(0.3, 1.5, 0.5, 1); }
    @keyframes cLandPop { 0% { transform: scale(1.22, 0.82); } 55% { transform: scale(0.92, 1.1); } 100% { transform: scale(1, 1); } }
    .c-sq { display: flex; align-items: center; justify-content: center; cursor: pointer; position: relative; user-select: none; transition: background-color 0.14s ease; }
    .c-sq svg { transition: transform 0.14s ease; }
    .c-sq.sel svg { transform: translateY(-3px) scale(1.09); filter: drop-shadow(0 4px 3px rgba(20, 20, 20, 0.25)); }
    .c-sq.light { background: #FFFDF5; }
    .c-sq.dark { background: #FFCEE2; }
    .c-sq.last { background: #FFF4BD !important; }
    .c-sq.sel { background: #FFE169 !important; box-shadow: inset 0 0 0 2.5px #141414; }
    .c-sq.chk { background: #FF8787 !important; box-shadow: inset 0 0 0 3px #C92A2A; animation: shakeX 0.36s ease; }
    .c-sq.v-move::after { content: ''; width: 30%; height: 30%; border-radius: 50%; background: #8CE99A; border: 2px solid #141414; position: absolute; }
    .c-sq.v-cap::after { content: ''; width: 82%; height: 82%; border-radius: 50%; border: 3.5px solid #FF4F9A; position: absolute; }

    .mem-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 7px; perspective: 900px; padding: 4px 0; }
    .mem-card { aspect-ratio: 1 / 1; position: relative; cursor: pointer; }
    .mem-inner { position: relative; width: 100%; height: 100%; transform-style: preserve-3d; transition: transform 0.42s cubic-bezier(0.3, 1.3, 0.5, 1); }
    .mem-card.flipped .mem-inner, .mem-card.matched .mem-inner { transform: rotateY(180deg); }
    .mem-card.shake .mem-inner { animation: memShake 0.35s ease; }
    @keyframes memShake { 0%, 100% { transform: rotateY(180deg) translateX(0); } 25% { transform: rotateY(180deg) translateX(-4px); } 75% { transform: rotateY(180deg) translateX(4px); } }
    .mem-face { position: absolute; inset: 0; backface-visibility: hidden; -webkit-backface-visibility: hidden; border: 2.5px solid #141414; border-radius: 12px; box-shadow: 2.5px 2.5px 0 #141414; display: flex; align-items: center; justify-content: center; }
    .mem-back { background-color: #89D4FF; background-image: radial-gradient(#FFFFFF 2px, transparent 2px); background-size: 12px 12px; }
    .mem-front { background: #FFFDF5; transform: rotateY(180deg); }
    .mem-card.matched .mem-front { background: #D3F9D8; border-color: #141414; }

    .ttt-wrap { position: relative; max-width: 266px; margin: 6px auto; }
    .ttt-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 3px; background: #141414; border: 3px solid #141414; border-radius: 16px; overflow: hidden; box-shadow: 4px 4px 0 #141414; }
    .ttt-cell { aspect-ratio: 1 / 1; background: #FFF9EB; display: flex; align-items: center; justify-content: center; cursor: pointer; }
    .ttt-pop { animation: tPop 0.32s cubic-bezier(0.3, 1.5, 0.5, 1); }
    @keyframes tPop { from { transform: scale(0.2) rotate(-18deg); opacity: 0; } to { transform: scale(1) rotate(0deg); opacity: 1; } }
    .ttt-strike { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; }
    .ttt-line { stroke: #FF4F9A; stroke-width: 11; stroke-linecap: round; stroke-dasharray: 420; stroke-dashoffset: 420; animation: drawL 0.35s ease forwards; }
    @keyframes drawL { to { stroke-dashoffset: 0; } }

    .modal-bg { position: fixed; inset: 0; background: rgba(20, 16, 28, 0.72); z-index: 80; display: none; align-items: center; justify-content: center; padding: 14px; }
    .modal-bg.open { display: flex; }
    .modal-box { width: min(94vw, 390px); max-height: 90vh; overflow-y: auto; background: #FFFDF5; color: #141414; border: var(--bw) solid #141414; border-radius: 20px; box-shadow: 4px 4px 0 #141414; padding: 14px; }
    .confetti { position: fixed; width: 11px; height: 11px; border: 2px solid #141414; z-index: 95; pointer-events: none; animation: cFall 1.8s ease-out forwards; }
    @keyframes cFall { 0% { transform: translateY(-20px) rotate(0deg); opacity: 1; } 100% { transform: translateY(100vh) rotate(520deg); opacity: 0; } }
    .toast {
      position: fixed; bottom: 84px; left: 50%; transform: translateX(-50%) translateY(14px);
      background: #FFE169; color: #141414; border: var(--bw) solid #141414; border-radius: 999px;
      box-shadow: var(--sh); padding: 6px 14px; font-family: 'Fredoka', sans-serif; font-weight: 700;
      font-size: 12.5px; z-index: 100; opacity: 0; pointer-events: none; transition: all 0.18s ease; white-space: nowrap;
    }
    .toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }
    .hidden { display: none !important; }
  </style>
</head>
<body>
  <div class="app-shell">
    <header class="top-header">
      <div class="brand" onclick="switchTab('home')">
        <span id="hdrBow"></span>
        <span class="brand-title">Zubi</span>
      </div>
      <div class="hdr-right">
        <span class="nb-pill bg-mint" id="diskBadge">SSD...</span>
        <button class="nb-btn sq bg-cream" id="sndBtn" onclick="toggleSound()" title="Mute / Unmute SFX"></button>
        <button class="nb-btn sq bg-yellow" id="lampBtn" onclick="toggleTheme()" title="Cozy Light / Dim"></button>
        <button class="nb-btn bg-pink" style="padding:6px 10px; font-size:12.5px; box-shadow:2px 2px 0 #141414;" onclick="openModal('addModal')">+ Add</button>
      </div>
    </header>

    <!-- 1. HOME VIEW -->
    <main id="screen-home" class="screen active">
      <section class="hero-card">
        <div class="hero-top-bar">
          <span style="display:flex;align-items:center;gap:4px;"><span id="heroStarMini"></span> NOW STREAMING</span>
          <span>COZY SYNC</span>
        </div>
        <div class="hero-scene-wrap">
          <div id="heroSceneBox" style="width:100%;height:100%;"></div>
          <button class="hero-vid-mute" id="heroMuteBtn" onclick="toggleHeroVideoMute()" title="Toggle Banner Sound"></button>
        </div>
        <div class="hero-body">
          <h1>MOVIE NIGHT, BESTIES!</h1>
          <p>Sync real movies, switch dual-audio, talk on live mic &amp; play 6 multiplayer games.</p>
          <div class="hero-btns">
            <button class="nb-btn bg-pink" onclick="openModal('addModal')">Upload Movie</button>
            <button class="nb-btn bg-yellow" onclick="switchTab('games')">Game Arcade</button>
          </div>
        </div>
        <div class="hero-foot" id="heroFoot"></div>
      </section>

      <div class="sec-head">
        <h2 class="sec-title"><span id="secTicketIcon"></span> Active Cozy Rooms</h2>
        <div style="display:flex; gap:5px;">
          <button class="nb-pill bg-cream" style="cursor:pointer;" onclick="fetchBackendRooms(true)">&#8635; Refresh</button>
          <button class="nb-pill bg-yellow" style="cursor:pointer;" onclick="openModal('addModal')">+ New</button>
        </div>
      </div>
      <div id="homeRoomsList"></div>
    </main>

    <!-- 2. ROOMS VIEW -->
    <main id="screen-rooms" class="screen">
      <div class="nb-card ink-dark" style="padding:13px; margin-bottom:12px; background:#FFF9EB;">
        <h3 style="font-size:17px; margin-bottom:9px; display:flex; align-items:center; gap:6px;"><span id="rmBowIcon"></span> Upload Movie to Zubi</h3>
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:7px; margin-bottom:9px;">
          <button class="nb-btn bg-pink" id="rmTabFile" onclick="setRmMode('file')">Upload File</button>
          <button class="nb-btn bg-cream" id="rmTabUrl" onclick="setRmMode('url')">Direct URL</button>
        </div>
        <div id="rmFilePane">
          <label style="display:block; border:2.5px dashed #141414; border-radius:12px; padding:16px 10px; text-align:center; background:#FFFFFF; cursor:pointer;">
            <div id="rmFileLabel" style="font-family:'Fredoka',sans-serif; font-weight:700; font-size:13.5px;">Tap to pick MP4 / MKV / MOV / WEBM</div>
            <input type="file" accept="video/*,.mkv,.mp4,.mov,.webm" style="display:none;" onchange="pickRmFile(this)" />
          </label>
        </div>
        <div id="rmUrlPane" style="display:none;">
          <input type="url" id="rmUrlIn" class="nb-input" placeholder="Paste direct .mp4 / .mkv / Pixeldrain URL..." />
        </div>
        <div id="rmUpProg" style="display:none; margin-top:9px;">
          <div id="rmUpTxt" style="font-size:11.5px; font-weight:800; color:#141414;">Uploading...</div>
          <div class="prog-track"><div class="prog-fill" id="rmUpBar"></div></div>
        </div>
        <button class="nb-btn bg-yellow" id="rmCreateBtn" style="width:100%; margin-top:9px;" onclick="createFromRm()">CREATE COZY ROOM</button>
      </div>
      <div class="sec-head">
        <h2 class="sec-title">Saved Rooms</h2>
        <button class="nb-pill bg-cream" style="cursor:pointer;" onclick="fetchBackendRooms(true)">&#8635; Refresh</button>
      </div>
      <div id="allRoomsList"></div>
    </main>

    <!-- 3. JOIN TICKET VIEW -->
    <main id="screen-join" class="screen">
      <div class="join-ticket-outer">
        <div class="join-notch l"></div>
        <div class="join-notch r"></div>
        <div style="text-align:center; margin-bottom:8px;">
          <span class="nb-pill bg-yellow">COZY CINEMA TICKET</span>
          <h2 id="joinTitle" style="font-size:20px; margin:8px 0 6px; line-height:1.18; overflow-wrap:anywhere;">Loading room...</h2>
          <div style="display:flex; justify-content:center; gap:6px; flex-wrap:wrap;">
            <span id="joinQual" class="nb-pill bg-mint">Ready</span>
            <span id="joinSize" class="nb-pill bg-yellow">0 MB</span>
          </div>
        </div>
        <div style="text-align:center; background:#FF85B3; border:2px solid #141414; border-radius:9px; padding:4px; font-family:'Fredoka',sans-serif; font-weight:700; font-size:12px; margin-top:8px;">
          PICK YOUR WATCH BUDDY!
        </div>
        <div class="buddy-2x2" id="joinBuddyGrid"></div>
        <label style="font-size:11px; font-weight:800; display:block; margin-bottom:4px;">YOUR NICKNAME</label>
        <input type="text" id="joinNick" class="nb-input" placeholder="Apna naam (e.g. Asif)" maxlength="18" onkeydown="if(event.key==='Enter') enterWatchRoom()" />
        <button class="nb-btn bg-pink" style="width:100%; margin-top:10px; font-size:15px;" onclick="enterWatchRoom()">ENTER THEATER</button>
      </div>
    </main>

    <!-- 4. DARK WATCH ROOM (100% REAL VIDEO + REAL SYNC + LIVE MIC) -->
    <main id="screen-watch" class="screen">
      <div class="watch-wrap">
        <div class="rm-topbar">
          <div class="rm-title-grp">
            <button class="nb-btn sq bg-cream" id="wBackBtn" onclick="leaveWatchRoom()"></button>
            <div style="min-width:0;">
              <div id="wTitle" class="rm-title">Loading...</div>
              <span class="nb-pill bg-mint" id="wSyncPill" style="padding:1px 7px; font-size:9.5px;"><span class="status-dot"></span> CONNECTING</span>
            </div>
          </div>
          <div style="display:flex; gap:4px;">
            <button class="nb-btn sq bg-yellow" id="wLampBtn" onclick="toggleTheme()" title="Dim / Light"></button>
            <button class="nb-btn sq bg-mint" id="wMicBtn" onclick="toggleVoiceMic('watch')" title="Live Voice Mic"></button>
            <button class="nb-btn sq bg-lilac" id="wInvBtn" onclick="copyInvite(currentRoom ? currentRoom.id : '')" title="Copy Room Link"></button>
            <button class="nb-btn sq bg-peach" id="wSyncBtn" onclick="pollWatchSync(true)" title="Force Resync"></button>
          </div>
        </div>

        <div class="video-shell" id="videoShell">
          <div class="video-stage">
            <video id="realVideo" controls playsinline preload="auto"></video>
            <div id="watchPrepOverlay" class="prep-overlay">
              <span class="nb-pill bg-yellow">PREPARING MOVIE</span>
              <div id="watchPrepTitle" style="font-family:'Fredoka',sans-serif; font-size:15px; font-weight:700; max-width:92%; overflow-wrap:anywhere;"></div>
              <div class="prog-track" style="max-width:260px;"><div class="prog-fill" id="watchPrepBar"></div></div>
              <div id="watchPrepTxt" style="font-size:12px; font-weight:700; color:#FFE169;">Downloading...</div>
            </div>
            <div class="stickers-layer" id="watchStickersLayer"></div>
          </div>
          <div class="player-bar">
            <div class="ctrl-row" style="margin-bottom:6px;">
              <div style="display:flex; gap:4px; flex-wrap:wrap;">
                <button class="nb-btn ctrl-b bg-cream" onclick="jumpVid(-30)">&laquo; 30s</button>
                <button class="nb-btn ctrl-b bg-cream" onclick="jumpVid(-10)">&laquo; 10s</button>
                <button class="nb-btn ctrl-b bg-pink" id="playBtn" onclick="togglePlay()">PLAY</button>
                <button class="nb-btn ctrl-b bg-cream" onclick="jumpVid(10)">10s &raquo;</button>
                <button class="nb-btn ctrl-b bg-cream" onclick="jumpVid(30)">30s &raquo;</button>
              </div>
              <span id="vidTime" style="font-size:10.5px; font-weight:800; white-space:nowrap;">00:00 / 00:00</span>
            </div>
            <div class="ctrl-row">
              <select id="audioSelect" class="nb-select hidden" title="Switch Audio Track"></select>
              <div style="display:flex; gap:4px; margin-left:auto;">
                <button class="nb-btn ctrl-b bg-yellow" onclick="pollWatchSync(true)">Sync Now</button>
                <button class="nb-btn ctrl-b bg-cream" onclick="toggleFS()">Fullscreen</button>
              </div>
            </div>
          </div>
        </div>

        <div class="sticker-dock-wrap" id="watchDockWrap"></div>

        <div class="couch-banner">
          <div class="couch-head">
            <div>
              <div style="font-family:'Fredoka',sans-serif; font-weight:700; font-size:13px;">WATCH BUDDIES &amp; LIVE MIC</div>
              <div id="watchVoiceSub" style="font-size:10.5px; font-weight:700;">Tap Mic button to talk live</div>
            </div>
            <span class="nb-pill bg-yellow" id="watchOnlineBadge">0 online</span>
          </div>
          <div id="watchBuddiesStrip" class="watch-buddies-row"></div>
        </div>

        <div class="chat-box">
          <div class="chat-msgs" id="watchChatMsgs"></div>
          <div class="chat-in-row">
            <input type="text" id="watchChatIn" class="nb-input" placeholder="Type a message..." onkeydown="if(event.key==='Enter') sendWatchChat()" />
            <button class="nb-btn sq bg-yellow" id="wChatStkBtn" onclick="toggleDockPopover('watchDockWrap')"></button>
            <button class="nb-btn sq bg-mint" id="wChatMicBtn" onclick="toggleVoiceMic('watch')"></button>
            <button class="nb-btn sq bg-pink" id="wChatSendBtn" onclick="sendWatchChat()"></button>
          </div>
        </div>
      </div>
    </main>

    <!-- 5. GAMES ARCADE -->
    <main id="screen-games" class="screen">
      <div style="margin:2px 0 10px;">
        <h2 style="font-size:23px; font-weight:700;">GAMES ARCADE</h2>
        <div style="font-size:12px; font-weight:700; color:var(--muted);">Play live with besties + live voice mic! &bull; 6 Games</div>
      </div>
      <div class="code-join-card">
        <input type="text" id="gameCodeIn" class="nb-input" placeholder="Room code ya link paste karo..." onkeydown="if(event.key==='Enter') joinGameByCode()" />
        <button class="nb-btn bg-pink" style="padding:8px 12px; font-size:12px;" onclick="joinGameByCode()">Join</button>
      </div>
      <div class="arcade-grid">
        <div class="arcade-card bg-mint" onclick="openGame('ludo')">
          <div><h3>Ludo</h3><div class="arcade-meta">2&ndash;4P &bull; Hop &amp; Capture</div></div>
          <div class="arcade-art" id="art-ludo"></div>
          <button class="nb-btn bg-pink arcade-play">PLAY</button>
        </div>
        <div class="arcade-card bg-lilac" onclick="openGame('chess')">
          <div><h3>Chess</h3><div class="arcade-meta">2P &bull; Glide &amp; Check</div></div>
          <div class="arcade-art" id="art-chess"></div>
          <button class="nb-btn bg-pink arcade-play">PLAY</button>
        </div>
        <div class="arcade-card bg-peach" onclick="openGame('carrom')">
          <div><h3>Carrom</h3><div class="arcade-meta">Striker Physics &bull; POV</div></div>
          <div class="arcade-art" id="art-carrom"></div>
          <button class="nb-btn bg-pink arcade-play">PLAY</button>
        </div>
        <div class="arcade-card bg-yellow" onclick="openGame('snakes')">
          <div><h3>Saanp Seedhi</h3><div class="arcade-meta">2&ndash;4P &bull; Kawaii Snakes</div></div>
          <div class="arcade-art" id="art-snakes"></div>
          <button class="nb-btn bg-pink arcade-play">PLAY</button>
        </div>
        <div class="arcade-card bg-sky" onclick="openGame('memory')">
          <div><h3>Memory Match</h3><div class="arcade-meta">2P &bull; 3D Flip Pairs</div></div>
          <div class="arcade-art" id="art-memory"></div>
          <button class="nb-btn bg-pink arcade-play">PLAY</button>
        </div>
        <div class="arcade-card bg-pink" onclick="openGame('ttt')">
          <div><h3>Tic-Tac-Toe</h3><div class="arcade-meta">2P &bull; Bows &amp; Hearts</div></div>
          <div class="arcade-art" id="art-ttt"></div>
          <button class="nb-btn bg-yellow arcade-play">PLAY</button>
        </div>
      </div>

      <div class="sec-head">
        <h2 class="sec-title">Active Game Tables</h2>
        <button class="nb-pill bg-cream" style="cursor:pointer;" onclick="fetchActiveGames(true)">&#8635; Refresh</button>
      </div>
      <div id="activeGamesList"></div>
    </main>

    <!-- 6. SHARED GAME ROOM -->
    <main id="screen-gameroom" class="screen">
      <div class="rm-topbar">
        <div class="rm-title-grp">
          <button class="nb-btn sq bg-cream" id="gBackBtn" onclick="leaveGameRoom()"></button>
          <span id="gBowIcon"></span>
          <div style="min-width:0;">
            <div id="gTitle" class="rm-title">GAME</div>
            <div style="display:flex; gap:4px; align-items:center; flex-wrap:wrap;">
              <span id="gTurnPill" class="nb-pill bg-mint" style="padding:1px 7px; font-size:9.5px;"><span class="status-dot"></span> LOADING</span>
              <span id="gSeatPill" class="nb-pill bg-cream" style="padding:1px 7px; font-size:9.5px;">Seat</span>
            </div>
          </div>
        </div>
        <div style="display:flex; gap:4px;">
          <button class="nb-btn sq bg-mint" id="gMicBtn" onclick="toggleVoiceMic('game')" title="Live Voice Mic"></button>
          <button class="nb-btn bg-lilac" id="gModeBtn" style="padding:5px 8px; font-size:10.5px; box-shadow:2px 2px 0 #141414;" onclick="cycleGameMode()">Online</button>
          <button class="nb-btn bg-yellow" style="padding:5px 8px; font-size:10.5px; box-shadow:2px 2px 0 #141414;" onclick="copyGameInvite()">Invite</button>
        </div>
      </div>
      <div id="gPlayersStrip" class="players-strip"></div>
      <div class="game-stage-card">
        <div id="gStage"></div>
        <div class="stickers-layer" id="gameStickersLayer"></div>
      </div>
      <div class="sticker-dock-wrap" id="gameDockWrap"></div>
      <div class="chat-box">
        <div class="chat-msgs" id="gameChatMsgs" style="height:96px;"></div>
        <div class="chat-in-row">
          <input type="text" id="gameChatIn" class="nb-input" placeholder="Cheer for your bestie..." onkeydown="if(event.key==='Enter') sendGameChat()" />
          <button class="nb-btn sq bg-pink" id="gChatSendBtn" onclick="sendGameChat()"></button>
        </div>
      </div>
    </main>

    <nav class="bottom-nav">
      <button class="nav-btn active" id="nav-home" onclick="switchTab('home')"><span id="icoNavHome"></span><span>Home</span></button>
      <button class="nav-btn" id="nav-rooms" onclick="switchTab('rooms')"><span id="icoNavRooms"></span><span>Rooms</span></button>
      <button class="nav-btn" id="nav-games" onclick="switchTab('games')"><span id="icoNavGames"></span><span>Games</span></button>
    </nav>
  </div>

  <!-- MODAL: ADD MOVIE -->
  <div class="modal-bg" id="addModal" onclick="if(event.target===this) closeModal('addModal')">
    <div class="modal-box">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
        <h3 style="font-size:18px;">Add Movie to Zubi</h3>
        <button class="nb-btn sq bg-cream" style="width:30px;height:30px;" onclick="closeModal('addModal')">&#10005;</button>
      </div>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:7px; margin-bottom:9px;">
        <button class="nb-btn bg-pink" id="modTabFile" onclick="setModMode('file')">Upload File</button>
        <button class="nb-btn bg-cream" id="modTabUrl" onclick="setModMode('url')">Direct URL</button>
      </div>
      <div id="modFilePane">
        <label style="display:block; border:2.5px dashed #141414; border-radius:12px; padding:18px 10px; text-align:center; background:#FFF9EB; cursor:pointer;">
          <div id="modFileLabel" style="font-family:'Fredoka',sans-serif; font-weight:700; font-size:13.5px;">Tap to pick MP4 / MKV / MOV / WEBM</div>
          <input type="file" accept="video/*,.mkv,.mp4,.mov,.webm" style="display:none;" onchange="pickModFile(this)" />
        </label>
      </div>
      <div id="modUrlPane" style="display:none;">
        <input type="url" id="modUrlIn" class="nb-input" placeholder="Paste direct .mp4 / .mkv / Pixeldrain URL..." />
      </div>
      <div id="modUpProg" style="display:none; margin-top:9px;">
        <div id="modUpTxt" style="font-size:11.5px; font-weight:800; color:#141414;">Uploading...</div>
        <div class="prog-track"><div class="prog-fill" id="modUpBar"></div></div>
      </div>
      <button class="nb-btn bg-yellow" id="modCreateBtn" style="width:100%; margin-top:11px;" onclick="createFromMod()">CREATE COZY ROOM</button>
    </div>
  </div>

  <!-- MODAL: VICTORY -->
  <div class="modal-bg" id="victoryModal" onclick="if(event.target===this) closeModal('victoryModal')">
    <div class="modal-box" style="text-align:center; background:#FFE169;">
      <span class="nb-pill bg-pink" style="font-size:12px;">VICTORY</span>
      <div id="vicMascot" style="margin:12px 0 6px;"></div>
      <h2 id="vicTitle" style="font-size:23px; margin-bottom:5px;">Winner!</h2>
      <p id="vicSub" style="margin:0 0 13px; font-size:12.5px; font-weight:700;">So cozy &amp; well played!</p>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px;">
        <button class="nb-btn bg-pink" onclick="closeModal('victoryModal'); resetCurrentGame();">Play Again</button>
        <button class="nb-btn bg-cream" onclick="closeModal('victoryModal'); leaveGameRoom();">All Games</button>
      </div>
    </div>
  </div>

  <div class="toast" id="toastEl">Done!</div>
  <div id="rtcAudioSink" style="display:none;"></div>

  <script>
    const INIT_MODE = "__INIT_MODE__";
    const INIT_ID = "__INIT_ID__";

    // ==================== WEB AUDIO SFX ENGINE ====================
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    let audioCtx = null, muted = localStorage.getItem('zubi_sfx') === '0';

    function playSfx(kind) {
      if (muted) return;
      try {
        if (!audioCtx) audioCtx = new AudioCtx();
        if (audioCtx.state === 'suspended') audioCtx.resume();
        const now = audioCtx.currentTime;
        const tone = (f1, f2, dur, wave, vol, delay) => {
          const o = audioCtx.createOscillator(), g = audioCtx.createGain();
          o.type = wave || 'triangle';
          o.frequency.setValueAtTime(f1, now + (delay || 0));
          if (f2) o.frequency.exponentialRampToValueAtTime(f2, now + (delay || 0) + dur);
          g.gain.setValueAtTime(vol || 0.13, now + (delay || 0));
          g.gain.exponentialRampToValueAtTime(0.001, now + (delay || 0) + dur);
          o.connect(g); g.connect(audioCtx.destination);
          o.start(now + (delay || 0)); o.stop(now + (delay || 0) + dur);
        };
        const woodClick = (pitch, vol, delay) => {
          const bufLen = Math.floor(audioCtx.sampleRate * 0.032);
          const buf = audioCtx.createBuffer(1, bufLen, audioCtx.sampleRate);
          const data = buf.getChannelData(0);
          for (let i = 0; i < bufLen; i++) data[i] = (Math.random() * 2 - 1) * Math.exp(-i / (bufLen * 0.28));
          const src = audioCtx.createBufferSource(); src.buffer = buf;
          const filter = audioCtx.createBiquadFilter(); filter.type = 'bandpass';
          filter.frequency.setValueAtTime(pitch || 900, now + (delay || 0)); filter.Q.setValueAtTime(2.6, now + (delay || 0));
          const g = audioCtx.createGain(); g.gain.setValueAtTime(vol || 0.28, now + (delay || 0));
          g.gain.exponentialRampToValueAtTime(0.001, now + (delay || 0) + 0.034);
          src.connect(filter); filter.connect(g); g.connect(audioCtx.destination); src.start(now + (delay || 0));
        };

        if (kind === 'pop') tone(420, 620, 0.06, 'sine', 0.11);
        else if (kind === 'squeak') { tone(660, 1080, 0.08, 'sine', 0.12); tone(920, 1300, 0.07, 'sine', 0.09, 0.06); }
        else if (kind === 'clack') tone(560, 190, 0.048, 'sine', 0.16);
        else if (kind === 'dice') { tone(240, 340, 0.04, 'square', 0.05, 0); tone(390, 270, 0.04, 'square', 0.05, 0.05); tone(320, 440, 0.05, 'square', 0.05, 0.1); }
        else if (kind === 'hop') tone(380, 520, 0.06, 'triangle', 0.11);
        else if (kind === 'ladder') [523,659,784,1046].forEach((f,i) => tone(f, f*1.03, 0.1, 'triangle', 0.12, i*0.06));
        else if (kind === 'snake') tone(460, 135, 0.34, 'sawtooth', 0.08);
        else if (kind === 'flip') tone(360, 540, 0.06, 'sine', 0.09);
        else if (kind === 'match') { tone(523, 659, 0.1, 'triangle', 0.12, 0); tone(659, 880, 0.14, 'triangle', 0.12, 0.08); }
        else if (kind === 'drop') tone(490, 180, 0.1, 'sine', 0.14);
        else if (kind === 'chessSelect') { woodClick(1400, 0.16, 0); tone(520, 680, 0.045, 'triangle', 0.07, 0); }
        else if (kind === 'chessMove') { woodClick(950, 0.3, 0); tone(235, 92, 0.075, 'triangle', 0.18, 0); }
        else if (kind === 'chessCapture') { woodClick(1250, 0.36, 0); tone(310, 82, 0.11, 'triangle', 0.22, 0); }
        else if (kind === 'chessCheck') { tone(660, 660, 0.09, 'triangle', 0.14, 0); tone(880, 920, 0.16, 'triangle', 0.15, 0.09); }
        else if (kind === 'chessPromote') [523,659,784,1046].forEach((f,i) => tone(f, f*1.04, 0.11, 'triangle', 0.13, i*0.055));
        else if (kind === 'chessUndo') { tone(460, 290, 0.075, 'sine', 0.11, 0); woodClick(820, 0.15, 0.02); }
        else if (kind === 'win') [523,659,784,1046].forEach((f,i) => tone(f, f, 0.15, 'triangle', 0.14, i*0.09));
      } catch (e) {}
    }

    function toggleSound() {
      muted = !muted;
      localStorage.setItem('zubi_sfx', muted ? '0' : '1');
      document.getElementById('sndBtn').innerHTML = muted ? ICONS.soundOff : ICONS.soundOn;
      showToast(muted ? 'SFX Muted' : 'SFX On');
    }

    // ==================== SVG ICONS, STICKERS & BUDDIES ====================
    const ICONS = {
      home: '<svg width="19" height="19" viewBox="0 0 24 24" fill="none"><path d="M4 11L12 4L20 11V20H14.5V14H9.5V20H4V11Z" fill="#FFFDF5" stroke="#141414" stroke-width="2.2" stroke-linejoin="round"/></svg>',
      rooms: '<svg width="19" height="19" viewBox="0 0 24 24" fill="none"><rect x="3" y="3" width="7" height="7" rx="1.8" fill="#FFFDF5" stroke="#141414" stroke-width="2.2"/><rect x="14" y="3" width="7" height="7" rx="1.8" fill="#FFFDF5" stroke="#141414" stroke-width="2.2"/><rect x="3" y="14" width="7" height="7" rx="1.8" fill="#FFFDF5" stroke="#141414" stroke-width="2.2"/><rect x="14" y="14" width="7" height="7" rx="1.8" fill="#FFFDF5" stroke="#141414" stroke-width="2.2"/></svg>',
      games: '<svg width="19" height="19" viewBox="0 0 24 24" fill="none"><rect x="2.5" y="7" width="19" height="11" rx="5.5" fill="#FFFDF5" stroke="#141414" stroke-width="2.2"/><path d="M7.5 10.5V14.5M5.5 12.5H9.5" stroke="#141414" stroke-width="2.2" stroke-linecap="round"/><circle cx="15.5" cy="11.2" r="1.2" fill="#141414"/><circle cx="18" cy="13.5" r="1.2" fill="#141414"/></svg>',
      lamp: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none"><path d="M7 11L9 4H15L17 11H7Z" fill="#FFF9EB" stroke="#141414" stroke-width="2.2" stroke-linejoin="round"/><path d="M12 11V19M8.5 19H15.5" stroke="#141414" stroke-width="2.2" stroke-linecap="round"/></svg>',
      soundOn: '<svg width="17" height="17" viewBox="0 0 24 24" fill="none"><path d="M4 9H8L13 5V19L8 15H4V9Z" fill="#FF85B3" stroke="#141414" stroke-width="2.2" stroke-linejoin="round"/><path d="M16.5 9.5C17.8 11 17.8 13 16.5 14.5M19 7C21.6 9.8 21.6 14.2 19 17" stroke="#141414" stroke-width="2.2" stroke-linecap="round"/></svg>',
      soundOff: '<svg width="17" height="17" viewBox="0 0 24 24" fill="none"><path d="M4 9H8L13 5V19L8 15H4V9Z" fill="#E6DEC9" stroke="#141414" stroke-width="2.2" stroke-linejoin="round"/><path d="M16.5 9.5L21 14.5M21 9.5L16.5 14.5" stroke="#141414" stroke-width="2.2" stroke-linecap="round"/></svg>',
      back: '<svg width="17" height="17" viewBox="0 0 24 24" fill="none"><path d="M15 5L8 12L15 19" stroke="#141414" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
      micOn: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none"><rect x="9" y="3" width="6" height="11" rx="3" fill="#FFFDF5" stroke="#141414" stroke-width="2.2"/><path d="M5 11C5 15 8 18 12 18C16 18 19 15 19 11M12 18V21" stroke="#141414" stroke-width="2.2" stroke-linecap="round"/></svg>',
      micOff: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none"><rect x="9" y="3" width="6" height="11" rx="3" fill="#E6DEC9" stroke="#141414" stroke-width="2.2"/><path d="M4 4L20 20" stroke="#141414" stroke-width="2.4" stroke-linecap="round"/></svg>',
      invite: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none"><circle cx="9" cy="8" r="3.5" fill="#FFFDF5" stroke="#141414" stroke-width="2.2"/><path d="M3 19C3 15.5 5.5 14 9 14C12.5 14 15 15.5 15 19" stroke="#141414" stroke-width="2.2" stroke-linecap="round"/><path d="M19 8V14M16 11H22" stroke="#141414" stroke-width="2.2" stroke-linecap="round"/></svg>',
      sync: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none"><path d="M4 12A8 8 0 0 1 18 6.5L20 9M20 12A8 8 0 0 1 6 17.5L4 15" stroke="#141414" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/></svg>',
      send: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none"><path d="M4 12L20 4L14 20L11 13L4 12Z" fill="#FFFDF5" stroke="#141414" stroke-width="2.2" stroke-linejoin="round"/></svg>',
      ticket: '<svg width="19" height="19" viewBox="0 0 24 24" fill="none"><path d="M3 7H21V10.5A1.5 1.5 0 0 0 21 13.5V17H3V13.5A1.5 1.5 0 0 0 3 10.5V7Z" fill="#FFE169" stroke="#141414" stroke-width="2.2" stroke-linejoin="round"/><path d="M14 7V17" stroke="#141414" stroke-width="2" stroke-dasharray="2 2"/></svg>'
    };

    const STICKERS = {
      popcorn: (s = 30) => `<svg width="${s}" height="${s}" viewBox="0 0 40 40" fill="none"><circle cx="13" cy="12" r="5" fill="#FFE169" stroke="#141414" stroke-width="2.2"/><circle cx="20" cy="9" r="5.5" fill="#FFFDF5" stroke="#141414" stroke-width="2.2"/><circle cx="27" cy="12" r="5" fill="#FFE169" stroke="#141414" stroke-width="2.2"/><polygon points="8,15 32,15 28,35 12,35" fill="#FFFDF5" stroke="#141414" stroke-width="2.4" stroke-linejoin="round"/><line x1="16" y1="15" x2="17" y2="35" stroke="#FF6B8A" stroke-width="4"/><line x1="24" y1="15" x2="23" y2="35" stroke="#FF6B8A" stroke-width="4"/><circle cx="17" cy="24" r="1.4" fill="#141414"/><circle cx="23" cy="24" r="1.4" fill="#141414"/><path d="M18.5 27Q20 28.5 21.5 27" stroke="#141414" stroke-width="1.6" stroke-linecap="round"/></svg>`,
      bow: (s = 30) => `<svg width="${s}" height="${s}" viewBox="0 0 40 34" fill="none"><path d="M20 16C11 4 2 4 3 16C2 28 11 28 20 16Z" fill="#FF85B3" stroke="#141414" stroke-width="2.5" stroke-linejoin="round"/><path d="M20 16C29 4 38 4 37 16C38 28 29 28 20 16Z" fill="#FF85B3" stroke="#141414" stroke-width="2.5" stroke-linejoin="round"/><path d="M15 19L9 31L16 27Z" fill="#FF85B3" stroke="#141414" stroke-width="2.2" stroke-linejoin="round"/><path d="M25 19L31 31L24 27Z" fill="#FF85B3" stroke="#141414" stroke-width="2.2" stroke-linejoin="round"/><circle cx="20" cy="16" r="4.8" fill="#FFE169" stroke="#141414" stroke-width="2.3"/></svg>`,
      bunny: (s = 30) => renderBuddySVG('mimi', { size: s, faceOnly: true }),
      cat: (s = 30) => renderBuddySVG('yuki', { size: s, faceOnly: true }),
      bear: (s = 30) => renderBuddySVG('bunbun', { size: s, faceOnly: true }),
      duck: (s = 30) => renderBuddySVG('pippin', { size: s, faceOnly: true }),
      cryingHappy: (s = 30) => `<svg width="${s}" height="${s}" viewBox="0 0 40 40" fill="none"><circle cx="20" cy="20" r="15" fill="#FFE169" stroke="#141414" stroke-width="2.5"/><path d="M10 18L13 33H16L14 18Z" fill="#89D4FF" stroke="#141414" stroke-width="1.5"/><path d="M30 18L27 33H24L26 18Z" fill="#89D4FF" stroke="#141414" stroke-width="1.5"/><path d="M11 16Q14 12 17 16M23 16Q26 12 29 16" stroke="#141414" stroke-width="2.3" stroke-linecap="round"/><path d="M15 23Q20 29 25 23Z" fill="#FF85B3" stroke="#141414" stroke-width="2"/></svg>`,
      sparkleHeart: (s = 30) => `<svg width="${s}" height="${s}" viewBox="0 0 40 38" fill="none"><path d="M20 33C20 33 5 23 5 12.5C5 7 9.5 4 14 4C17 4 19 6 20 8C21 6 23 4 26 4C30.5 4 35 7 35 12.5C35 23 20 33 20 33Z" fill="#FF5C9E" stroke="#141414" stroke-width="2.5" stroke-linejoin="round"/><ellipse cx="12.5" cy="11.5" rx="3.2" ry="1.8" transform="rotate(-30 12.5 11.5)" fill="#FFD6E7"/><path d="M32 6L33 9L36 10L33 11L32 14L31 11L28 10L31 9Z" fill="#FFE169" stroke="#141414" stroke-width="1.2"/></svg>`,
      star: (s = 30) => `<svg width="${s}" height="${s}" viewBox="0 0 40 40" fill="none"><path d="M20 4L24.8 14L35.8 15.5L27.8 23.2L29.8 34.2L20 29L10.2 34.2L12.2 23.2L4.2 15.5L15.2 14Z" fill="#FFE169" stroke="#141414" stroke-width="2.4" stroke-linejoin="round"/><circle cx="16.5" cy="20" r="1.6" fill="#141414"/><circle cx="23.5" cy="20" r="1.6" fill="#141414"/><path d="M18.2 23.2Q20 25 21.8 23.2" stroke="#141414" stroke-width="1.6" stroke-linecap="round"/></svg>`,
      fire: (s = 30) => `<svg width="${s}" height="${s}" viewBox="0 0 40 40" fill="none"><path d="M20 4C20 4 33 15 33 25A13 13 0 0 1 7 25C7 17 13 12 13 12C13 12 14 17 16 17C18 17 16 9 20 4Z" fill="#FF922B" stroke="#141414" stroke-width="2.4" stroke-linejoin="round"/><path d="M20 17C20 17 26 22 26 27A6 6 0 0 1 14 27C14 22 20 17 20 17Z" fill="#FFE169" stroke="#141414" stroke-width="1.8"/></svg>`,
      clap: (s = 30) => `<svg width="${s}" height="${s}" viewBox="0 0 40 40" fill="none"><ellipse cx="15" cy="23" rx="7" ry="10" transform="rotate(-18 15 23)" fill="#FFF9EB" stroke="#141414" stroke-width="2.3"/><ellipse cx="25" cy="23" rx="7" ry="10" transform="rotate(18 25 23)" fill="#FFD6E7" stroke="#141414" stroke-width="2.3"/><path d="M20 6V10M12 9L14 12M28 9L26 12" stroke="#141414" stroke-width="2.2" stroke-linecap="round"/></svg>`,
      trophy: (s = 30) => `<svg width="${s}" height="${s}" viewBox="0 0 40 40" fill="none"><path d="M10 10H6A4 4 0 0 0 10 18M30 10H34A4 4 0 0 1 30 18" stroke="#141414" stroke-width="2.4" stroke-linecap="round"/><path d="M10 7H30V18A10 10 0 0 1 10 18Z" fill="#FFE169" stroke="#141414" stroke-width="2.4"/><rect x="17" y="27" width="6" height="5" fill="#FFB07C" stroke="#141414" stroke-width="2"/><rect x="12" y="31" width="16" height="5" rx="2" fill="#FF85B3" stroke="#141414" stroke-width="2.2"/></svg>`,
      chocoheart: (s = 30) => `<svg width="${s}" height="${s}" viewBox="0 0 40 38" fill="none"><path d="M20 34C20 34 4 23 4 12.5C4 6.5 9 3.5 14 3.5C17 3.5 19 5.5 20 7.5C21 5.5 23 3.5 26 3.5C31 3.5 36 6.5 36 12.5C36 23 20 34 20 34Z" fill="#8D5B4C" stroke="#141414" stroke-width="2.5" stroke-linejoin="round"/><circle cx="15" cy="14.5" r="1.9" fill="#141414"/><circle cx="25" cy="14.5" r="1.9" fill="#141414"/><path d="M18 18.5Q20 21 22 18.5" stroke="#141414" stroke-width="1.9" stroke-linecap="round"/><ellipse cx="11" cy="17.5" rx="2.4" ry="1.4" fill="#FF85B3"/><ellipse cx="29" cy="17.5" rx="2.4" ry="1.4" fill="#FF85B3"/></svg>`
    };

    const DOCK_SIX = ['popcorn', 'bow', 'bunny', 'cat', 'cryingHappy', 'sparkleHeart'];
    const ALL_TWELVE = ['popcorn', 'bow', 'bunny', 'cat', 'bear', 'duck', 'cryingHappy', 'sparkleHeart', 'star', 'fire', 'clap', 'trophy'];

    function renderBuddySVG(id, opts) {
      opts = opts || {};
      const size = opts.size || 46, mood = opts.mood || '', hp = opts.headphones !== false && !opts.faceOnly, crown = !!opts.crown;
      const cls = opts.faceOnly ? '' : ('buddy-svg ' + mood), clk = opts.faceOnly ? '' : 'onclick="boopEl(this)"';
      if (id === 'bubu') return `<svg class="${cls}" width="${size}" height="${size}" viewBox="0 0 80 80" fill="none" ${clk}><circle cx="20" cy="22" r="10" fill="#43302A" stroke="#141414" stroke-width="2.8"/><circle cx="60" cy="22" r="10" fill="#43302A" stroke="#141414" stroke-width="2.8"/><path d="M22 52C22 65 58 65 58 52V68H22Z" fill="#FFFDF8" stroke="#141414" stroke-width="2.8"/><path d="M26 52L40 60L54 52" fill="#43302A" stroke="#141414" stroke-width="2.4" stroke-linejoin="round"/><ellipse cx="40" cy="40" rx="26" ry="22" fill="#FFFDF8" stroke="#141414" stroke-width="3"/><g class="blink"><circle cx="30" cy="39" r="3.8" fill="#43302A"/><circle cx="50" cy="39" r="3.8" fill="#43302A"/></g><ellipse cx="21" cy="46" rx="6" ry="4" fill="#FFA8C5" opacity="0.9"/><ellipse cx="59" cy="46" rx="6" ry="4" fill="#FFA8C5" opacity="0.9"/><path d="M36 44Q38 47 40 44Q42 47 44 44" stroke="#43302A" stroke-width="2.2" stroke-linecap="round"/><circle cx="22" cy="56" r="7" fill="#FFFDF8" stroke="#141414" stroke-width="2.6"/><circle cx="58" cy="56" r="7" fill="#FFFDF8" stroke="#141414" stroke-width="2.6"/></svg>`;
      if (id === 'mimi') return `<svg class="${cls}" width="${size}" height="${size}" viewBox="0 0 64 64" fill="none" ${clk}><ellipse cx="22" cy="16" rx="6.2" ry="13.5" fill="#FFFDF8" stroke="#141414" stroke-width="2.7"/><ellipse cx="22" cy="16" rx="2.8" ry="8" fill="#FFA6C9"/><ellipse cx="42" cy="16" rx="6.2" ry="13.5" fill="#FFFDF8" stroke="#141414" stroke-width="2.7"/><ellipse cx="42" cy="16" rx="2.8" ry="8" fill="#FFA6C9"/>${hp?'<path d="M13 38C13 24 51 24 51 38" stroke="#141414" stroke-width="4.5" stroke-linecap="round"/><rect x="7" y="34" width="9" height="14" rx="4.5" fill="#FF85B3" stroke="#141414" stroke-width="2.4"/><rect x="48" y="34" width="9" height="14" rx="4.5" fill="#FF85B3" stroke="#141414" stroke-width="2.4"/>':''}<ellipse cx="32" cy="40" rx="19" ry="16" fill="#FFFDF8" stroke="#141414" stroke-width="2.7"/><g class="blink"><circle cx="24.5" cy="39" r="3.4" fill="#141414"/><circle cx="23.4" cy="37.8" r="1.2" fill="#FFF"/><circle cx="39.5" cy="39" r="3.4" fill="#141414"/><circle cx="38.4" cy="37.8" r="1.2" fill="#FFF"/></g><ellipse cx="18.5" cy="44" rx="3.8" ry="2.2" fill="#FFA6C9"/><ellipse cx="45.5" cy="44" rx="3.8" ry="2.2" fill="#FFA6C9"/><path d="M29 43Q30.5 45.2 32 43Q33.5 45.2 35 43" stroke="#141414" stroke-width="2" stroke-linecap="round"/></svg>`;
      if (id === 'yuki') return `<svg class="${cls}" width="${size}" height="${size}" viewBox="0 0 64 64" fill="none" ${clk}>${crown?'<polygon points="23,19 26,8 32,14 38,8 41,19" fill="#FFE169" stroke="#141414" stroke-width="2.3" stroke-linejoin="round"/>':''}<polygon points="15,28 16,12 29,22" fill="#F29E4C" stroke="#141414" stroke-width="2.6" stroke-linejoin="round"/><polygon points="49,28 48,12 35,22" fill="#595763" stroke="#141414" stroke-width="2.6" stroke-linejoin="round"/>${hp?'<path d="M12 39C12 24 52 24 52 39" stroke="#141414" stroke-width="4.5" stroke-linecap="round"/><rect x="6.5" y="35" width="9" height="14" rx="4.5" fill="#FF85B3" stroke="#141414" stroke-width="2.4"/><rect x="48.5" y="35" width="9" height="14" rx="4.5" fill="#FF85B3" stroke="#141414" stroke-width="2.4"/>':''}<ellipse cx="32" cy="40" rx="19.5" ry="16" fill="#FFF9EB" stroke="#141414" stroke-width="2.7"/><g class="blink"><circle cx="24.5" cy="40" r="3.4" fill="#141414"/><circle cx="23.4" cy="38.8" r="1.2" fill="#FFF"/><circle cx="39.5" cy="40" r="3.4" fill="#141414"/><circle cx="38.4" cy="38.8" r="1.2" fill="#FFF"/></g><polygon points="30.2,42.5 33.8,42.5 32,44.8" fill="#FF85B3"/><path d="M29 45.5Q32 48 35 45.5" stroke="#141414" stroke-width="1.9" stroke-linecap="round"/></svg>`;
      if (id === 'bunbun') return `<svg class="${cls}" width="${size}" height="${size}" viewBox="0 0 64 64" fill="none" ${clk}><circle cx="17" cy="21" r="7.5" fill="#B57B56" stroke="#141414" stroke-width="2.6"/><circle cx="47" cy="21" r="7.5" fill="#B57B56" stroke="#141414" stroke-width="2.6"/><ellipse cx="32" cy="39" rx="19.5" ry="16.5" fill="#D4956A" stroke="#141414" stroke-width="2.7"/><ellipse cx="32" cy="44" rx="8.5" ry="6.2" fill="#F2D7B6" stroke="#141414" stroke-width="2"/><g class="blink"><path d="M21 35Q24 32 27 35" stroke="#141414" stroke-width="2.4" stroke-linecap="round"/><circle cx="40" cy="35" r="3.2" fill="#141414"/></g><ellipse cx="32" cy="41.5" rx="2.6" ry="1.8" fill="#141414"/><path d="M29.5 45Q32 47.5 34.5 45" stroke="#141414" stroke-width="1.9" stroke-linecap="round"/></svg>`;
      return `<svg class="${cls}" width="${size}" height="${size}" viewBox="0 0 64 64" fill="none" ${clk}><path d="M28 21Q26 11 32 14Q35 9 36 21" fill="#FFE169" stroke="#141414" stroke-width="2.4" stroke-linejoin="round"/>${hp?'<path d="M12 38C12 24 52 24 52 38" stroke="#141414" stroke-width="4.5" stroke-linecap="round"/><rect x="6.5" y="34" width="9" height="14" rx="4.5" fill="#89D4FF" stroke="#141414" stroke-width="2.4"/><rect x="48.5" y="34" width="9" height="14" rx="4.5" fill="#89D4FF" stroke="#141414" stroke-width="2.4"/>':''}<ellipse cx="32" cy="39" rx="19" ry="16.5" fill="#FFE169" stroke="#141414" stroke-width="2.7"/><g class="blink"><circle cx="24" cy="36" r="3.2" fill="#141414"/><circle cx="40" cy="36" r="3.2" fill="#141414"/></g><ellipse cx="17.5" cy="41.5" rx="3.8" ry="2.2" fill="#FF85B3"/><ellipse cx="46.5" cy="41.5" rx="3.8" ry="2.2" fill="#FF85B3"/><ellipse cx="32" cy="43" rx="6.5" ry="4" fill="#FF9F43" stroke="#141414" stroke-width="2.2"/></svg>`;
    }

    const DEFAULT_HERO_SVG = `<svg viewBox="0 0 400 225" width="100%" height="100%" fill="none"><rect width="400" height="225" fill="#FFF4BD"/><path d="M0 24 Q100 54 200 24 T400 24" stroke="#141414" stroke-width="2.5" fill="none"/><circle cx="50" cy="36" r="6" fill="#FFE169" stroke="#141414" stroke-width="2" class="twinkle"/><circle cx="200" cy="24" r="6" fill="#8CE99A" stroke="#141414" stroke-width="2" class="twinkle"/><rect x="26" y="64" width="110" height="68" rx="10" fill="#2A2142" stroke="#141414" stroke-width="3"/><rect x="36" y="74" width="90" height="48" rx="6" fill="#89D4FF" opacity="0.88"/><ellipse cx="220" cy="186" rx="126" ry="30" fill="#FF85B3" stroke="#141414" stroke-width="3"/><g transform="translate(152,66)">${renderBuddySVG('bubu', { size: 128 })}</g><g transform="translate(284,132)">${STICKERS.popcorn(54)}</g></svg>`;
    const MOVIE_POSTER_SVG = `<svg viewBox="0 0 70 86" width="100%" height="100%" fill="none"><rect width="70" height="86" fill="#2A2142"/><circle cx="16" cy="18" r="8" fill="#FFE169" opacity="0.88"/><path d="M12 48A23 22 0 0 1 58 48Z" fill="#FF85B3" stroke="#141414" stroke-width="2.2"/><line x1="35" y1="48" x2="35" y2="76" stroke="#141414" stroke-width="2.2"/><circle cx="26" cy="60" r="7" fill="#FFFDF5" stroke="#141414" stroke-width="1.8"/><circle cx="44" cy="59" r="7.5" fill="#FFFDF5" stroke="#141414" stroke-width="1.8"/></svg>`;

    function chessPieceSVG(code) {
      const isW = code[0] === 'w', fill = isW ? '#FFFDF5' : '#3B3646', jewel = isW ? '#FF85B3' : '#FFE169', t = code[1];
      const map = {
        p: `<path d="M11 32C12 22 28 22 29 32Z" fill="${fill}" stroke="#141414" stroke-width="2.5"/><circle cx="20" cy="14" r="7" fill="${fill}" stroke="#141414" stroke-width="2.5"/><rect x="9" y="31" width="22" height="5" rx="2.5" fill="${fill}" stroke="#141414" stroke-width="2.4"/>`,
        r: `<path d="M10 8H14.5V12H18V8H22V12H25.5V8H30V17H10Z" fill="${fill}" stroke="#141414" stroke-width="2.4" stroke-linejoin="round"/><rect x="12.5" y="17" width="15" height="14" fill="${fill}" stroke="#141414" stroke-width="2.4"/><rect x="9" y="31" width="22" height="5" rx="2.5" fill="${fill}" stroke="#141414" stroke-width="2.4"/>`,
        n: `<path d="M11 31L13 15C13 9 22 6 27.5 10.5L31 15.5L25 19L28 31Z" fill="${fill}" stroke="#141414" stroke-width="2.5" stroke-linejoin="round"/><circle cx="22.5" cy="13.5" r="2" fill="#141414"/><rect x="9" y="31" width="22" height="5" rx="2.5" fill="${fill}" stroke="#141414" stroke-width="2.4"/>`,
        b: `<circle cx="20" cy="7.5" r="3.2" fill="${jewel}" stroke="#141414" stroke-width="2.2"/><path d="M20 10.5C12.5 15 12.5 24 14.5 31H25.5C27.5 24 27.5 15 20 10.5Z" fill="${fill}" stroke="#141414" stroke-width="2.4"/><rect x="9" y="31" width="22" height="5" rx="2.5" fill="${fill}" stroke="#141414" stroke-width="2.4"/>`,
        q: `<polygon points="8.5,13 15,21 20,9 25,21 31.5,13 28,31 12,31" fill="${fill}" stroke="#141414" stroke-width="2.4" stroke-linejoin="round"/><circle cx="20" cy="7.5" r="2.8" fill="${jewel}" stroke="#141414" stroke-width="2"/><rect x="9" y="31" width="22" height="5" rx="2.5" fill="${fill}" stroke="#141414" stroke-width="2.4"/>`,
        k: `<line x1="20" y1="3.5" x2="20" y2="11.5" stroke="#141414" stroke-width="3" stroke-linecap="round"/><line x1="16" y1="7.5" x2="24" y2="7.5" stroke="#141414" stroke-width="3" stroke-linecap="round"/><path d="M11.5 31L9.5 16.5C9.5 11.5 30.5 11.5 30.5 16.5L28.5 31Z" fill="${fill}" stroke="#141414" stroke-width="2.5"/><circle cx="20" cy="22" r="2.8" fill="${jewel}" stroke="#141414" stroke-width="1.8"/><rect x="9" y="31" width="22" height="5" rx="2.5" fill="${fill}" stroke="#141414" stroke-width="2.4"/>`
      };
      return `<svg viewBox="0 0 40 40" width="88%" height="88%">${map[t]}</svg>`;
    }

    function renderDieSVG(val) {
      val = val || 5;
      const pips = {1:[[24,24]],2:[[15,15],[33,33]],3:[[15,15],[24,24],[33,33]],4:[[15,15],[33,15],[15,33],[33,33]],5:[[15,15],[33,15],[24,24],[15,33],[33,33]],6:[[15,13],[33,13],[15,24],[33,24],[15,35],[33,35]]};
      return `<svg width="46" height="46" viewBox="0 0 48 48" style="transform:rotate(-8deg);"><rect x="6" y="6" width="36" height="36" rx="9" fill="#FFFDF5" stroke="#141414" stroke-width="2.8"/>${(pips[val]||pips[5]).map(p=>`<circle cx="${p[0]}" cy="${p[1]}" r="3.4" fill="#141414"/>`).join('')}</svg>`;
    }

    const BUDDIES = [
      { id: 'mimi', name: 'Mimi', bg: 'bg-pink', hex: '#FF85B3' },
      { id: 'yuki', name: 'Yuki', bg: 'bg-yellow', hex: '#FFE169' },
      { id: 'bunbun', name: 'BunBun', bg: 'bg-lilac', hex: '#C9A9FF' },
      { id: 'pippin', name: 'Pippin', bg: 'bg-sky', hex: '#89D4FF' }
    ];

    function boopEl(el) { playSfx('squeak'); el.classList.remove('boop'); void el.offsetWidth; el.classList.add('boop'); }
    function escHtml(s) { return String(s || '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }

    const HERO_VIDEO_SOURCES = [
      'https://raw.githubusercontent.com/asifansari08k-cmd/movievcbot-/main/VID_20261219_120403_386.mp4',
      'https://github.com/asifansari08k-cmd/movievcbot-/raw/main/VID_20261219_120403_386.mp4'
    ];
    let heroVidMuted = true;
    function renderHeroBanner() {
      const box = document.getElementById('heroSceneBox'), muteBtn = document.getElementById('heroMuteBtn');
      box.innerHTML = `<video id="heroBannerVideo" autoplay loop muted playsinline preload="auto" onclick="toggleHeroVideoMute()"><source src="${HERO_VIDEO_SOURCES[0]}" type="video/mp4" /><source src="${HERO_VIDEO_SOURCES[1]}" type="video/mp4" /></video>`;
      const vid = document.getElementById('heroBannerVideo');
      muteBtn.style.display = 'inline-flex'; muteBtn.innerHTML = ICONS.soundOff;
      let errCount = 0;
      vid.querySelectorAll('source').forEach(src => src.addEventListener('error', () => {
        errCount++;
        if (errCount >= HERO_VIDEO_SOURCES.length) { box.innerHTML = DEFAULT_HERO_SVG; muteBtn.style.display = 'none'; }
      }));
      vid.play().catch(() => {});
    }
    function toggleHeroVideoMute() {
      const vid = document.getElementById('heroBannerVideo'), btn = document.getElementById('heroMuteBtn');
      if (!vid) return;
      heroVidMuted = !heroVidMuted; vid.muted = heroVidMuted;
      if (vid.paused) vid.play().catch(() => {});
      btn.innerHTML = heroVidMuted ? ICONS.soundOff : ICONS.soundOn;
      showToast(heroVidMuted ? 'Banner Muted' : 'Banner Sound On');
    }

    // ==================== REAL-TIME WEBRTC VOICE CHAT ENGINE ====================
    const RTC_CFG = {
      iceServers: [
        { urls: 'stun:stun.l.google.com:19302' },
        { urls: 'stun:stun1.l.google.com:19302' },
        { urls: 'stun:stun.cloudflare.com:3478' }
      ]
    };

    const myCid = (() => {
      let c = sessionStorage.getItem('zubi_cid');
      if (!c) { c = Math.random().toString(36).slice(2, 10); sessionStorage.setItem('zubi_cid', c); }
      return c;
    })();

    let userBuddy = localStorage.getItem('zubi_avatar') || 'yuki';
    let userName = localStorage.getItem('zubi_name') || '';

    const voice = {
      channel: null,
      context: null,
      micEnabled: false,
      localStream: null,
      pcs: new Map(),
      analysers: new Map(),
      myAnalyser: null,
      myData: null,
      pollTimer: null,
      speakingSet: new Set(),
      peers: []
    };

    function updateVoiceButtons() {
      const live = voice.micEnabled;
      ['wMicBtn', 'wChatMicBtn', 'gMicBtn'].forEach(id => {
        const el = document.getElementById(id);
        if (!el) return;
        el.innerHTML = live ? ICONS.micOn : ICONS.micOff;
        el.classList.toggle('voice-live', live);
      });
      const sub = document.getElementById('watchVoiceSub');
      if (sub) {
        const talking = voice.peers.filter(p => p.mic_on).map(p => p.name);
        if (live) sub.textContent = 'Live Mic ON • ' + (talking.length ? talking.join(', ') : 'Connected');
        else if (talking.length) sub.textContent = 'Speaking: ' + talking.join(', ') + ' (Tap Mic to join)';
        else sub.textContent = 'Tap Mic button to talk live';
      }
    }

    async function rtcPost(chId, payload) {
      try {
        const res = await fetch('/api/rtc/' + encodeURIComponent(chId), {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload)
        });
        if (res.ok) return await res.json();
      } catch (e) {}
      return null;
    }

    function attachMeter(cid, stream) {
      try {
        const AC = window.AudioContext || window.webkitAudioContext;
        if (!voice.context) voice.context = new AC();
        if (voice.context.state === 'suspended') voice.context.resume().catch(() => {});
        const src = voice.context.createMediaStreamSource(stream);
        const an = voice.context.createAnalyser();
        an.fftSize = 256; src.connect(an);
        const data = new Uint8Array(an.frequencyBinCount);
        if (cid === 'me') { voice.myAnalyser = an; voice.myData = data; }
        else voice.analysers.set(cid, { analyser: an, data });
      } catch (e) {}
    }

    function createPeerConn(peerCid, isPolite) {
      let pc = voice.pcs.get(peerCid);
      if (pc) return pc;
      pc = new RTCPeerConnection(RTC_CFG);
      voice.pcs.set(peerCid, pc);

      if (voice.localStream) {
        voice.localStream.getTracks().forEach(t => pc.addTrack(t, voice.localStream));
      }

      pc.onicecandidate = (ev) => {
        if (ev.candidate && voice.channel) {
          rtcPost(voice.channel, {
            cid: myCid, name: userName || 'Bestie', avatar: userBuddy, mic_on: voice.micEnabled,
            action: 'signal', to: peerCid, sig_type: 'ice', data: ev.candidate
          });
        }
      };

      pc.ontrack = (ev) => {
        const stream = ev.streams && ev.streams[0];
        if (!stream) return;
        let audio = document.getElementById('rtc-aud-' + peerCid);
        if (!audio) {
          audio = document.createElement('audio');
          audio.id = 'rtc-aud-' + peerCid;
          audio.autoplay = true;
          audio.playsInline = true;
          document.getElementById('rtcAudioSink').appendChild(audio);
        }
        audio.srcObject = stream;
        audio.play().catch(() => {});
        attachMeter(peerCid, stream);
      };

      pc.onnegotiationneeded = async () => {
        if (!voice.channel) return;
        try {
          const offer = await pc.createOffer();
          await pc.setLocalDescription(offer);
          await rtcPost(voice.channel, {
            cid: myCid, name: userName || 'Bestie', avatar: userBuddy, mic_on: voice.micEnabled,
            action: 'signal', to: peerCid, sig_type: 'offer', data: pc.localDescription
          });
        } catch (e) {}
      };

      pc.onconnectionstatechange = () => {
        if (pc.connectionState === 'failed' || pc.connectionState === 'closed') closePeerConn(peerCid);
      };
      pc._polite = isPolite;
      return pc;
    }

    function closePeerConn(peerCid) {
      const pc = voice.pcs.get(peerCid);
      if (pc) { try { pc.close(); } catch (e) {} voice.pcs.delete(peerCid); }
      voice.analysers.delete(peerCid);
      const aud = document.getElementById('rtc-aud-' + peerCid);
      if (aud) aud.remove();
    }

    async function handleRtcSignals(signals) {
      for (const s of (signals || [])) {
        const from = s.from;
        if (!from || from === myCid) continue;
        if (s.type === 'bye') { closePeerConn(from); continue; }
        const polite = myCid > from;
        const pc = createPeerConn(from, polite);
        try {
          if (s.type === 'offer') {
            if (pc.signalingState !== 'stable' && !polite) continue;
            await pc.setRemoteDescription(new RTCSessionDescription(s.data));
            const answer = await pc.createAnswer();
            await pc.setLocalDescription(answer);
            await rtcPost(voice.channel, {
              cid: myCid, name: userName || 'Bestie', avatar: userBuddy, mic_on: voice.micEnabled,
              action: 'signal', to: from, sig_type: 'answer', data: pc.localDescription
            });
          } else if (s.type === 'answer') {
            if (pc.signalingState === 'have-local-offer') {
              await pc.setRemoteDescription(new RTCSessionDescription(s.data));
            }
          } else if (s.type === 'ice' && s.data) {
            await pc.addIceCandidate(new RTCIceCandidate(s.data)).catch(() => {});
          }
        } catch (e) {}
      }
    }

    async function startVoiceChannel(chId) {
      if (voice.channel === chId) return;
      stopVoiceChannel();
      voice.channel = chId;
      const tick = async () => {
        if (!voice.channel || document.hidden) return;
        try {
          const q = new URLSearchParams({ cid: myCid, name: userName || 'Bestie', avatar: userBuddy, mic_on: voice.micEnabled ? '1' : '0' });
          const res = await fetch('/api/rtc/' + encodeURIComponent(voice.channel) + '?' + q.toString(), { cache: 'no-store' });
          if (!res.ok) return;
          const d = await res.json();
          voice.peers = d.peers || [];
          updateVoiceButtons();
          for (const p of voice.peers) {
            if (p.cid === myCid) continue;
            if (!voice.pcs.has(p.cid) && myCid < p.cid) {
              const pc = createPeerConn(p.cid, false);
              if (voice.localStream) {
                const offer = await pc.createOffer();
                await pc.setLocalDescription(offer);
                await rtcPost(voice.channel, {
                  cid: myCid, name: userName || 'Bestie', avatar: userBuddy, mic_on: voice.micEnabled,
                  action: 'signal', to: p.cid, sig_type: 'offer', data: pc.localDescription
                });
              }
            }
          }
          await handleRtcSignals(d.signals);
        } catch (e) {}
      };
      await tick();
      voice.pollTimer = setInterval(tick, 1800);
    }

    function stopVoiceChannel() {
      clearInterval(voice.pollTimer); voice.pollTimer = null;
      if (voice.localStream) {
        voice.localStream.getTracks().forEach(t => t.stop());
        voice.localStream = null;
      }
      voice.micEnabled = false;
      if (voice.channel) {
        const body = JSON.stringify({ cid: myCid, name: userName || 'Bestie', avatar: userBuddy, action: 'leave' });
        navigator.sendBeacon('/api/rtc/' + encodeURIComponent(voice.channel), new Blob([body], { type: 'application/json' }));
      }
      voice.pcs.forEach((_, k) => closePeerConn(k));
      voice.channel = null; voice.peers = [];
      updateVoiceButtons();
    }

    async function toggleVoiceMic(scope) {
      if (!voice.channel) {
        const ch = scope === 'game' ? ('g_' + (activeGameRoomId || activeGame || 'lobby')) : ('m_' + (currentRoom ? currentRoom.id : 'main'));
        await startVoiceChannel(ch);
      }
      if (!voice.micEnabled) {
        try {
          if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            return showToast('Live mic sirf HTTPS par chalega');
          }
          voice.localStream = await navigator.mediaDevices.getUserMedia({
            audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true }
          });
          voice.micEnabled = true;
          attachMeter('me', voice.localStream);
          voice.pcs.forEach((pc, peerCid) => {
            voice.localStream.getTracks().forEach(t => pc.addTrack(t, voice.localStream));
            pc.createOffer().then(o => pc.setLocalDescription(o).then(() => rtcPost(voice.channel, {
              cid: myCid, name: userName || 'Bestie', avatar: userBuddy, mic_on: true,
              action: 'signal', to: peerCid, sig_type: 'offer', data: pc.localDescription
            }))).catch(() => {});
          });
          await rtcPost(voice.channel, { cid: myCid, name: userName || 'Bestie', avatar: userBuddy, mic_on: true, action: 'heartbeat' });
          playSfx('squeak');
          showToast('Live Mic ON — baat karo!');
        } catch (err) {
          showToast('Mic permission allow karo!');
        }
      } else {
        voice.micEnabled = false;
        if (voice.localStream) {
          voice.localStream.getTracks().forEach(t => t.stop());
          voice.localStream = null;
        }
        await rtcPost(voice.channel, { cid: myCid, name: userName || 'Bestie', avatar: userBuddy, mic_on: false, action: 'heartbeat' });
        playSfx('pop');
        showToast('Mic Muted');
      }
      updateVoiceButtons();
    }

    setInterval(() => {
      voice.speakingSet.clear();
      if (voice.micEnabled && voice.myAnalyser && voice.myData) {
        voice.myAnalyser.getByteFrequencyData(voice.myData);
        const avg = voice.myData.reduce((a, b) => a + b, 0) / voice.myData.length;
        if (avg > 14) voice.speakingSet.add(myCid);
      }
      voice.analysers.forEach((obj, cid) => {
        obj.analyser.getByteFrequencyData(obj.data);
        const avg = obj.data.reduce((a, b) => a + b, 0) / obj.data.length;
        if (avg > 12) voice.speakingSet.add(cid);
      });
      document.querySelectorAll('[data-vcid]').forEach(el => {
        const cid = el.getAttribute('data-vcid');
        el.classList.toggle('buddy-speaking', !!(cid && voice.speakingSet.has(cid)));
      });
    }, 180);

    // === PART 2 YAHAN PASTE KARNA ===
// ==================== APP STATE, LIVE ROOMS & UPLOAD ====================
    let rooms = [];
    let lastRoomsHash = '';
    let activeGamesCache = [];
    let lastGamesHash = '';
    let pendingRoomId = null, currentRoom = null;
    let activeGame = null, activeGameRoomId = null;
    let gameMode = 'online'; // 'online' | 'bot' | 'local'
    let modMode = 'file', rmMode = 'file', modFile = null, rmFile = null, isUploading = false;

    function parseMovieTitle(raw) {
      const clean = (raw || '').replace(/\.(mp4|mkv|mov|webm)$/i, '').replace(/[._-]+/g, ' ').trim();
      const q = clean.match(/\b(2160p|4K|1080p|720p|480p)\b/i);
      return { displayTitle: raw || 'Cozy Movie', quality: q ? q[0].toUpperCase() : 'HD' };
    }

    function fmtTime(sec) {
      if (!isFinite(sec) || sec < 0) return '00:00';
      const s = Math.floor(sec), h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), r = s % 60;
      const p = n => String(n).padStart(2, '0');
      return h > 0 ? (h + ':' + p(m) + ':' + p(r)) : (p(m) + ':' + p(r));
    }

    function fmtMB(bytes) { return (bytes / (1024 * 1024)).toFixed(1) + ' MB'; }

    function showToast(msg) {
      const t = document.getElementById('toastEl');
      t.textContent = msg; t.classList.add('show');
      clearTimeout(window._tt);
      window._tt = setTimeout(() => t.classList.remove('show'), 2300);
    }
    function closeModal(id) { document.getElementById(id).classList.remove('open'); }
    function openModal(id) { document.getElementById(id).classList.add('open'); }

    function toggleTheme() {
      playSfx('pop');
      const dim = document.documentElement.getAttribute('data-theme') === 'dim';
      if (dim) {
        document.documentElement.removeAttribute('data-theme');
        localStorage.setItem('zubi_dim', '0');
        showToast('Cozy Light Mode');
      } else {
        document.documentElement.setAttribute('data-theme', 'dim');
        localStorage.setItem('zubi_dim', '1');
        showToast('Cozy Dim Mode');
      }
    }

    function copyText(txt, toastMsg) {
      playSfx('pop');
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(txt).then(() => showToast(toastMsg)).catch(() => fallbackCopy(txt, toastMsg));
      } else fallbackCopy(txt, toastMsg);
    }
    function fallbackCopy(txt, toastMsg) {
      const ta = document.createElement('textarea'); ta.value = txt; document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy'); showToast(toastMsg); } catch (e) { prompt('Copy link:', txt); }
      document.body.removeChild(ta);
    }
    function copyInvite(id) { copyText(location.origin + '/room/' + encodeURIComponent(id || ''), 'Room link copied!'); }
    function copyGameInvite() { copyText(location.origin + '/game/' + encodeURIComponent(activeGameRoomId || ''), 'Game Invite copied!'); }

    function buildStickerDock(wrapId, layerId, chatFnName) {
      const wrap = document.getElementById(wrapId);
      wrap.innerHTML = `<div class="stk-popover">${ALL_TWELVE.map(k => `<button class="stk-btn" onclick="sendSticker('${k}','${layerId}','${chatFnName}'); document.querySelector('#${wrapId} .stk-popover').classList.remove('open');">${STICKERS[k](28)}</button>`).join('')}</div><div class="sticker-dock">${DOCK_SIX.map(k => `<button class="stk-btn" onclick="sendSticker('${k}','${layerId}','${chatFnName}')">${STICKERS[k](30)}</button>`).join('')}<button class="stk-plus" onclick="toggleDockPopover('${wrapId}')">+</button></div>`;
    }
    function toggleDockPopover(wrapId) {
      playSfx('pop');
      const pop = document.querySelector('#' + wrapId + ' .stk-popover');
      if (pop) pop.classList.toggle('open');
    }

    function spawnStickerNode(layerId, key) {
      const layer = document.getElementById(layerId);
      if (!layer || !STICKERS[key]) return;
      for (let i = 0; i < 3; i++) {
        const el = document.createElement('div');
        el.className = 'float-stk'; el.innerHTML = STICKERS[key](34);
        el.style.left = (12 + Math.random() * 72) + '%';
        el.style.animationDelay = (i * 0.08) + 's';
        layer.appendChild(el);
        setTimeout(() => el.remove(), 1900);
      }
    }

    function sendSticker(key, layerId, chatFnName) {
      playSfx('squeak');
      spawnStickerNode(layerId, key);
      if (chatFnName === 'watch') {
        addWatchMsg(userName || 'Bestie', STICKERS[key](22), 'bg-pink', true);
        if (currentRoom) postWatchAction('react', { sticker: key });
      } else if (chatFnName === 'game') {
        addGameMsg(userName || 'Bestie', STICKERS[key](22), 'bg-pink', true);
        if (activeGameRoomId) sendGameApi('react', { sticker: key });
      }
    }

    function showVictory(buddyId, title, sub) {
      playSfx('win');
      document.getElementById('vicMascot').innerHTML = renderBuddySVG(buddyId || 'mimi', { size: 84, mood: 'happy' });
      document.getElementById('vicTitle').textContent = title;
      document.getElementById('vicSub').textContent = sub;
      openModal('victoryModal');
      const cols = ['#FF85B3', '#FFE169', '#8CE99A', '#C9A9FF', '#89D4FF', '#FFB07C'];
      for (let i = 0; i < 28; i++) {
        const c = document.createElement('div'); c.className = 'confetti';
        c.style.left = (Math.random() * 100) + 'vw'; c.style.top = '-15px';
        c.style.background = cols[i % cols.length]; c.style.animationDelay = (Math.random() * 0.4) + 's';
        document.body.appendChild(c); setTimeout(() => c.remove(), 2200);
      }
    }

    function stopGameLoops() {
      cancelAnimationFrame(carromRaf);
      cancelAnimationFrame(ludoRaf);
      clearInterval(chessInt);
      clearTimeout(chessBotTo);
      clearInterval(carromBotIv);
      clearInterval(gamePollTimer);
      gamePollTimer = null;
      activeCarromDrag = null;
    }

    function stopWatchLoops() {
      clearInterval(watchPollTimer); watchPollTimer = null;
      clearInterval(watchUnstickTimer); watchUnstickTimer = null;
      clearTimeout(wPauseTimer); wPauseTimer = null;
      clearTimeout(wSeekTimer); wSeekTimer = null;
    }

    function switchTab(tab) {
      playSfx('pop');
      document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));
      document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
      const scr = document.getElementById('screen-' + tab);
      if (scr) scr.classList.add('active');
      if (tab === 'home' || tab === 'rooms' || tab === 'games') {
        const nb = document.getElementById('nav-' + tab);
        if (nb) nb.classList.add('active');
      }
      const hv = document.getElementById('heroBannerVideo');
      if (hv) { if (tab === 'home') hv.play().catch(() => {}); else hv.pause(); }
      if (tab !== 'watch') {
        const v = document.getElementById('realVideo');
        if (v) v.pause();
        stopWatchLoops();
      }
      if (tab !== 'gameroom') stopGameLoops();
      if (tab === 'home' || tab === 'rooms') fetchBackendRooms(false);
      if (tab === 'games') fetchActiveGames(false);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }

    // ==================== LIVE BACKEND MOVIE ROOMS (ZERO DUMMY) ====================
    async function fetchBackendRooms(force) {
      if (!force && document.hidden) return;
      try {
        const res = await fetch('/api/rooms', { cache: 'no-store' });
        if (!res.ok) return;
        const data = await res.json();
        if (data.free_disk) document.getElementById('diskBadge').textContent = data.free_disk;
        const list = (data.rooms || []).map(r => ({
          id: r.room_id,
          title: r.title,
          status: r.status,
          status_text: r.status_text || (r.status === 'ready' ? 'Ready' : 'Preparing...'),
          progress: Number(r.progress || 0),
          size: r.size_str || '0 MB',
          viewers: r.viewers || 0,
          audioTracks: r.audio_tracks || 0,
          audioLabel: r.audio_label || 'Default'
        }));
        rooms = list;
        const h = JSON.stringify(list);
        if (force || h !== lastRoomsHash) {
          lastRoomsHash = h;
          renderRooms();
        }
        // Agar Join Ticket khula hai toh us par bhi live status update karo
        if (pendingRoomId && document.getElementById('screen-join').classList.contains('active')) {
          const pr = rooms.find(x => x.id === pendingRoomId);
          if (pr) {
            document.getElementById('joinTitle').textContent = pr.title;
            document.getElementById('joinQual').textContent = pr.status === 'ready' ? 'Ready' : pr.status_text;
            document.getElementById('joinSize').textContent = pr.size;
          }
        }
      } catch (e) {}
    }

    async function deleteMovieRoom(rid, title) {
      if (!confirm('"' + title + '" ko Zubi storage se delete karein?')) return;
      playSfx('pop');
      try {
        await fetch('/api/rooms/' + encodeURIComponent(rid), { method: 'DELETE' });
        showToast('Room deleted');
        lastRoomsHash = '';
        await fetchBackendRooms(true);
      } catch (e) { showToast('Delete failed'); }
    }

    function renderRooms() {
      const hList = document.getElementById('homeRoomsList');
      const aList = document.getElementById('allRoomsList');
      if (!rooms.length) {
        const emptyHtml = `<div class="empty-box">Abhi storage khaali hai!<br/><span style="font-size:11.5px; color:#5C524A;">Upar se movie upload karo, URL paste karo, ya Telegram bot DM me movie forward kar do.</span></div>`;
        hList.innerHTML = emptyHtml;
        aList.innerHTML = emptyHtml;
        return;
      }
      const html = rooms.map(r => {
        const isReady = r.status === 'ready';
        const isErr = r.status === 'error';
        const pillBg = isReady ? 'bg-mint' : (isErr ? 'bg-danger' : 'bg-yellow');
        const showBar = !isReady && !isErr;
        const safeTitle = escHtml(r.title);
        const safeJsTitle = r.title.replace(/\\/g, '\\\\').replace(/'/g, "\\'");
        return `<div class="ticket-card">
          <div class="ticket-notch l"></div><div class="ticket-notch r"></div>
          <div class="ticket-inner">
            <div class="ticket-row">
              <div class="ticket-thumb">${MOVIE_POSTER_SVG}</div>
              <div class="ticket-info">
                <div class="ticket-title">${safeTitle}</div>
                <div class="ticket-pills">
                  <span class="nb-pill ${pillBg}">${escHtml(isReady ? 'Ready' : r.status_text)}</span>
                  <span class="nb-pill bg-cream">${escHtml(r.size)}</span>
                  <span class="nb-pill bg-sky">${r.viewers} watching</span>
                  ${r.audioTracks > 1 ? `<span class="nb-pill bg-lilac">${r.audioTracks} Audio</span>` : ''}
                </div>
                ${showBar ? `<div class="prog-track"><div class="prog-fill" style="width:${Math.max(4, Math.min(100, r.progress))}%;"></div></div>` : ''}
                <div style="display:flex; gap:5px;">
                  <button class="nb-btn bg-pink" style="flex:1; padding:6px 8px; font-size:12px;" onclick="openJoinView('${r.id}')">${isReady ? 'Join Room' : 'Open Status'}</button>
                  <button class="nb-btn bg-cream" style="padding:6px 9px; font-size:12px;" onclick="copyInvite('${r.id}')">Copy</button>
                  <button class="nb-btn bg-danger" style="padding:6px 9px; font-size:12px;" onclick="deleteMovieRoom('${r.id}','${safeJsTitle}')" title="Delete">&#10005;</button>
                </div>
              </div>
            </div>
          </div>
        </div>`;
      }).join('');
      hList.innerHTML = html;
      aList.innerHTML = html;
    }

    // ==================== CHUNKED UPLOAD & URL IMPORT ====================
    function setModMode(m) {
      modMode = m;
      document.getElementById('modFilePane').style.display = m === 'file' ? 'block' : 'none';
      document.getElementById('modUrlPane').style.display = m === 'url' ? 'block' : 'none';
      document.getElementById('modTabFile').className = 'nb-btn ' + (m === 'file' ? 'bg-pink' : 'bg-cream');
      document.getElementById('modTabUrl').className = 'nb-btn ' + (m === 'url' ? 'bg-pink' : 'bg-cream');
    }
    function setRmMode(m) {
      rmMode = m;
      document.getElementById('rmFilePane').style.display = m === 'file' ? 'block' : 'none';
      document.getElementById('rmUrlPane').style.display = m === 'url' ? 'block' : 'none';
      document.getElementById('rmTabFile').className = 'nb-btn ' + (m === 'file' ? 'bg-pink' : 'bg-cream');
      document.getElementById('rmTabUrl').className = 'nb-btn ' + (m === 'url' ? 'bg-pink' : 'bg-cream');
    }
    function pickModFile(inp) { if (inp.files[0]) { modFile = inp.files[0]; document.getElementById('modFileLabel').textContent = modFile.name + ' (' + fmtMB(modFile.size) + ')'; } }
    function pickRmFile(inp) { if (inp.files[0]) { rmFile = inp.files[0]; document.getElementById('rmFileLabel').textContent = rmFile.name + ' (' + fmtMB(rmFile.size) + ')'; } }

    function sendUploadChunk(url, blob, onProg) {
      return new Promise((res, rej) => {
        const xhr = new XMLHttpRequest();
        xhr.open('POST', url, true);
        xhr.timeout = 60000;
        xhr.upload.onprogress = e => { if (e.lengthComputable && onProg) onProg(e.loaded); };
        xhr.onload = () => (xhr.status >= 200 && xhr.status < 300) ? res() : rej(new Error(xhr.responseText || ('HTTP ' + xhr.status)));
        xhr.onerror = () => rej(new Error('Network error'));
        xhr.ontimeout = () => rej(new Error('Chunk timeout'));
        xhr.send(blob);
      });
    }

    async function uploadFileToBackend(file, boxId, txtId, barId, btnId) {
      if (isUploading) throw new Error('Ek upload pehle se chal raha hai!');
      if (!file.size) throw new Error('Empty file');
      isUploading = true;
      const box = document.getElementById(boxId), txt = document.getElementById(txtId), bar = document.getElementById(barId), btn = document.getElementById(btnId);
      box.style.display = 'block'; bar.style.width = '2%'; txt.textContent = 'Starting upload...';
      if (btn) btn.disabled = true;

      let roomId = null;
      try {
        const initRes = await fetch('/api/upload/init', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ filename: file.name, size: file.size })
        });
        if (!initRes.ok) throw new Error(await initRes.text());
        const initData = await initRes.json();
        roomId = initData.room_id;

        const CHUNK = 3 * 1024 * 1024;
        const t0 = Date.now();
        let offset = 0;
        while (offset < file.size) {
          const end = Math.min(offset + CHUNK, file.size);
          const slice = file.slice(offset, end);
          for (let attempt = 1; attempt <= 4; attempt++) {
            try {
              await sendUploadChunk('/api/upload/chunk/' + roomId + '?offset=' + offset, slice, (loaded) => {
                const done = offset + loaded;
                const pct = Math.min(99.9, (done / file.size) * 100);
                const spd = (done / Math.max(0.5, (Date.now() - t0) / 1000)) / (1024 * 1024);
                bar.style.width = pct.toFixed(1) + '%';
                txt.textContent = `Uploading ${pct.toFixed(1)}% (${fmtMB(done)} / ${fmtMB(file.size)}) • ${spd.toFixed(1)} MB/s`;
              });
              break;
            } catch (err) {
              if (attempt === 4) throw err;
              txt.textContent = 'Retrying chunk (' + attempt + '/3)...';
              await new Promise(r => setTimeout(r, 1200 * attempt));
            }
          }
          offset = end;
        }
        bar.style.width = '100%'; txt.textContent = 'Saved! Preparing browser MP4...';
        const fin = await fetch('/api/upload/finish/' + roomId, { method: 'POST' });
        if (!fin.ok) throw new Error(await fin.text());
        setTimeout(() => { box.style.display = 'none'; }, 2000);
        return roomId;
      } catch (err) {
        if (roomId) fetch('/api/rooms/' + roomId, { method: 'DELETE' }).catch(() => {});
        box.style.display = 'none';
        throw err;
      } finally {
        isUploading = false;
        if (btn) btn.disabled = false;
      }
    }

    async function createFromMod() {
      try {
        if (modMode === 'file') {
          if (!modFile) return showToast('Pick a video file first!');
          const rid = await uploadFileToBackend(modFile, 'modUpProg', 'modUpTxt', 'modUpBar', 'modCreateBtn');
          modFile = null; document.getElementById('modFileLabel').textContent = 'Tap to pick MP4 / MKV / MOV / WEBM';
          closeModal('addModal'); await fetchBackendRooms(true); openJoinView(rid);
        } else {
          const u = document.getElementById('modUrlIn').value.trim();
          if (!u.startsWith('http://') && !u.startsWith('https://')) return showToast('Valid http/https URL paste karo!');
          const r = await fetch('/api/import_url', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ url: u }) });
          if (!r.ok) throw new Error(await r.text());
          const d = await r.json(); document.getElementById('modUrlIn').value = '';
          closeModal('addModal'); await fetchBackendRooms(true); openJoinView(d.room_id);
        }
      } catch (e) { showToast('Error: ' + e.message); }
    }

    async function createFromRm() {
      try {
        if (rmMode === 'file') {
          if (!rmFile) return showToast('Pick a video file first!');
          const rid = await uploadFileToBackend(rmFile, 'rmUpProg', 'rmUpTxt', 'rmUpBar', 'rmCreateBtn');
          rmFile = null; document.getElementById('rmFileLabel').textContent = 'Tap to pick MP4 / MKV / MOV / WEBM';
          await fetchBackendRooms(true); openJoinView(rid);
        } else {
          const u = document.getElementById('rmUrlIn').value.trim();
          if (!u.startsWith('http://') && !u.startsWith('https://')) return showToast('Valid http/https URL paste karo!');
          const r = await fetch('/api/import_url', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ url: u }) });
          if (!r.ok) throw new Error(await r.text());
          const d = await r.json(); document.getElementById('rmUrlIn').value = '';
          await fetchBackendRooms(true); openJoinView(d.room_id);
        }
      } catch (e) { showToast('Error: ' + e.message); }
    }

    // ==================== JOIN TICKET & FULL SOLID 2-WAY MOVIE SYNC ====================
    let watchJoined = false, watchRoomGone = false, watchPollTimer = null, watchUnstickTimer = null;
    let wLastSeq = -1, wLastMsg = 0, wLastReact = 0, wLastBuddiesHash = '';
    let wPendingPosts = 0, wLastLocalAt = 0, wRemoteLockUntil = 0, wRemoteSeekActive = false, wMismatchTicks = 0;
    let wPauseTimer = null, wSeekTimer = null, wLocalScrub = false, wIntendedPlay = false, wPolling = false;
    let wAudioIdx = 0, wAudioVer = 0, wAudioLoaded = false, wAudioReloading = false, wVideoReady = false;

    function openJoinView(id) {
      pendingRoomId = id;
      const r = rooms.find(x => x.id === id);
      document.getElementById('joinTitle').textContent = r ? r.title : ('Room #' + id);
      document.getElementById('joinQual').textContent = r ? (r.status === 'ready' ? 'Ready' : r.status_text) : 'Checking...';
      document.getElementById('joinSize').textContent = r ? r.size : '...';
      document.getElementById('joinNick').value = userName || '';
      renderJoinBuddies();
      switchTab('join');
      fetchBackendRooms(true);
    }

    function renderJoinBuddies() {
      document.getElementById('joinBuddyGrid').innerHTML = BUDDIES.map(b =>
        `<div class="buddy-tile ${b.bg} ${userBuddy === b.id ? 'selected' : ''}" onclick="userBuddy='${b.id}'; localStorage.setItem('zubi_avatar','${b.id}'); renderJoinBuddies(); playSfx('pop');">
          <span class="buddy-corner-star">${STICKERS.star(24)}</span>
          <div>${renderBuddySVG(b.id, { size: 54 })}</div>
          <div style="margin-top:2px;">${b.name}</div>
        </div>`
      ).join('');
    }

    function lockWatchRemote(ms) { wRemoteLockUntil = Math.max(wRemoteLockUntil, Date.now() + (ms || 1200)); }
    function isWatchRemoteLocked() { return wAudioReloading || wRemoteSeekActive || Date.now() < wRemoteLockUntil; }
    function markWatchLocal() { wLastLocalAt = Date.now(); wMismatchTicks = 0; }

    function populateWatchAudio(tracks, activeIdx) {
      const sel = document.getElementById('audioSelect');
      if (!tracks || tracks.length <= 1) { sel.classList.add('hidden'); return; }
      if (!wAudioLoaded) {
        wAudioLoaded = true;
        sel.innerHTML = '';
        tracks.forEach(tr => {
          const opt = document.createElement('option');
          opt.value = String(tr.index);
          opt.textContent = 'Audio: ' + tr.label;
          sel.appendChild(opt);
        });
        sel.classList.remove('hidden');
      }
      if (!wAudioReloading) sel.value = String(activeIdx || 0);
    }

    function reloadWatchAudio(newIdx, newVer, targetPos, shouldPlay, label) {
      const vid = document.getElementById('realVideo');
      const sel = document.getElementById('audioSelect');
      wAudioReloading = true; wAudioIdx = newIdx; wAudioVer = newVer;
      if (sel) sel.value = String(newIdx);
      clearTimeout(wPauseTimer); clearTimeout(wSeekTimer);
      wPauseTimer = null; wSeekTimer = null; wLocalScrub = false;
      lockWatchRemote(3000);

      const safePos = Math.max(0, Number(targetPos) || vid.currentTime || 0);
      vid.src = '/media/' + encodeURIComponent(currentRoom.id) + '?a=' + newIdx + '&v=' + newVer;
      const done = () => {
        lockWatchRemote(1600);
        try { vid.currentTime = safePos; } catch (e) {}
        if (shouldPlay) vid.play().catch(() => showToast('Tap PLAY to resume'));
        else vid.pause();
        document.getElementById('playBtn').textContent = shouldPlay ? 'PAUSE' : 'PLAY';
        showToast('Audio: ' + (label || 'Updated'));
        setTimeout(() => { wAudioReloading = false; }, 1000);
      };
      vid.addEventListener('loadedmetadata', done, { once: true });
      setTimeout(() => { wAudioReloading = false; }, 8000);
      vid.load();
    }

    function renderWatchBuddies(list) {
      const h = JSON.stringify(list);
      if (h === wLastBuddiesHash) return;
      wLastBuddiesHash = h;
      document.getElementById('watchOnlineBadge').textContent = list.length + ' online';
      document.getElementById('watchBuddiesStrip').innerHTML = list.map(v =>
        `<span class="wb-chip ${v.speaking ? 'buddy-speaking' : ''}" data-vcid="${escHtml(v.cid || '')}">
          ${renderBuddySVG(v.avatar || 'mimi', { size: 22, faceOnly: true })}
          <span>${escHtml(v.name || 'Bestie')}${v.speaking ? ' 🎙' : ''}</span>
        </span>`
      ).join('');
    }

    function applyWatchRemoteState(st, reason) {
      const vid = document.getElementById('realVideo');
      if (!watchJoined || wAudioReloading || !wVideoReady) return;
      clearTimeout(wPauseTimer); clearTimeout(wSeekTimer);
      wPauseTimer = null; wSeekTimer = null; wLocalScrub = false; wMismatchTicks = 0;
      lockWatchRemote(1500);

      const target = Math.max(0, Number(st.position) || 0);
      if (Math.abs((vid.currentTime || 0) - target) > 0.8) {
        wRemoteSeekActive = true;
        try { vid.currentTime = target; } catch (e) { wRemoteSeekActive = false; }
        setTimeout(() => { wRemoteSeekActive = false; }, 4000);
      }
      if (st.playing) {
        if (vid.paused) vid.play().catch(() => showToast('Tap PLAY to resume'));
      } else {
        if (!vid.paused) vid.pause();
      }
      document.getElementById('playBtn').textContent = st.playing ? 'PAUSE' : 'PLAY';
      if (reason) showToast(reason);
    }

    function handleWatchSyncData(d, forceApply, reqStartedAt) {
      document.getElementById('wTitle').textContent = d.title || currentRoom.title;
      document.getElementById('wSyncPill').innerHTML = '<span class="status-dot"></span> ' + (d.status === 'ready' ? 'SYNCED' : escHtml((d.status_text || 'PREPARING').slice(0, 18)));
      renderWatchBuddies(d.viewers || []);
      populateWatchAudio(d.audio_tracks || [], d.audio_index || 0);

      // Agar movie abhi downloading / optimizing hai -> real progress dikhao, fake umbrella nahi!
      const prepEl = document.getElementById('watchPrepOverlay');
      const vid = document.getElementById('realVideo');
      if (d.status !== 'ready') {
        wVideoReady = false;
        prepEl.classList.add('show');
        document.getElementById('watchPrepTitle').textContent = d.title || 'Movie';
        document.getElementById('watchPrepTxt').textContent = d.status_text || 'Preparing...';
        const pctMatch = String(d.status_text || '').match(/(\d+(?:\.\d+)?)%/);
        document.getElementById('watchPrepBar').style.width = (pctMatch ? pctMatch[1] : (d.status === 'optimizing' ? '92' : '15')) + '%';
        return;
      }

      if (!wVideoReady) {
        wVideoReady = true;
        prepEl.classList.remove('show');
        wAudioVer = d.audio_ver || 1;
        wAudioIdx = d.audio_index || 0;
        vid.src = '/media/' + encodeURIComponent(currentRoom.id) + '?a=' + wAudioIdx + '&v=' + wAudioVer;
        vid.load();
        vid.addEventListener('loadedmetadata', () => applyWatchRemoteState(d, 'Synced at ' + fmtTime(d.position)), { once: true });
      }

      (d.messages || []).forEach(m => {
        if (m.id > wLastMsg) {
          wLastMsg = m.id;
          if (m.sys) addWatchSys(m.text);
          else addWatchMsg(m.name, escHtml(m.text), m.name === userName ? 'bg-pink' : 'bg-cream', m.name === userName);
        }
      });
      (d.reactions || []).forEach(r => {
        if (r.id > wLastReact) {
          wLastReact = r.id;
          if (!forceApply && r.sender !== myCid) { playSfx('squeak'); spawnStickerNode('watchStickersLayer', r.sticker); }
        }
      });

      if (!wAudioReloading && d.audio_ver && d.audio_ver > wAudioVer) {
        wLastSeq = Math.max(wLastSeq, d.seq);
        reloadWatchAudio(d.audio_index || 0, d.audio_ver, d.position, d.playing, d.audio_label);
        return;
      }

      if (forceApply) {
        wLastSeq = Math.max(wLastSeq, d.seq);
        applyWatchRemoteState(d, 'Synced at ' + fmtTime(d.position));
        return;
      }

      if (d.seq < wLastSeq || wPendingPosts > 0 || wAudioReloading) return;
      if (reqStartedAt && reqStartedAt < wLastLocalAt) return;

      if (d.seq > wLastSeq) {
        wLastSeq = d.seq;
        if (d.last_sender !== myCid && d.last_action !== 'audio') {
          let lbl = '';
          if (d.last_action === 'play') lbl = d.last_actor + ' played • ' + fmtTime(d.position);
          else if (d.last_action === 'pause') lbl = d.last_actor + ' paused • ' + fmtTime(d.position);
          else if (d.last_action === 'seek') lbl = d.last_actor + ' jumped to ' + fmtTime(d.position);
          applyWatchRemoteState(d, lbl);
        }
        return;
      }

      // Passive drift guard: sirf 2+ viewers hone par jab playback smooth ho
      if ((d.viewers || []).length > 1 && !isWatchRemoteLocked() && !wLocalScrub && !vid.seeking && vid.readyState >= 4 && (Date.now() - wLastLocalAt) > 3500) {
        const drift = Math.abs((vid.currentTime || 0) - d.position);
        const mismatch = d.playing ? vid.paused : !vid.paused;
        if (drift > 4.5 || mismatch) {
          wMismatchTicks += 1;
          if (wMismatchTicks >= 3) applyWatchRemoteState(d);
        } else wMismatchTicks = 0;
      }
    }

    async function postWatchAction(action, extra) {
      if (!currentRoom || watchRoomGone) return null;
      const isPb = (action === 'play' || action === 'pause' || action === 'seek');
      if (isPb) { markWatchLocal(); wPendingPosts += 1; }
      try {
        const res = await fetch('/api/sync/' + encodeURIComponent(currentRoom.id), {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(Object.assign({
            cid: myCid, name: userName || 'Bestie', avatar: userBuddy, speaking: voice.micEnabled,
            action: action, since: wLastMsg, since_react: wLastReact
          }, extra || {}))
        });
        if (res.status === 404) {
          watchRoomGone = true;
          document.getElementById('wSyncPill').innerHTML = '<span class="status-dot off"></span> ROOM ENDED';
          showToast('Room delete ho gaya ya server restart hua');
          return null;
        }
        if (!res.ok) return null;
        const data = await res.json();
        if (isPb) wLastSeq = Math.max(wLastSeq, data.seq);
        return data;
      } catch (e) {
        document.getElementById('wSyncPill').innerHTML = '<span class="status-dot thinking"></span> RECONNECTING';
        return null;
      } finally {
        if (isPb) wPendingPosts = Math.max(0, wPendingPosts - 1);
      }
    }

    async function pollWatchSync(force) {
      if (!watchJoined || !currentRoom || watchRoomGone || wPolling || wPendingPosts > 0) return;
      if (!force && document.hidden) return;
      wPolling = true;
      const startedAt = Date.now();
      try {
        const q = new URLSearchParams({
          cid: myCid, name: userName || 'Bestie', avatar: userBuddy,
          speaking: voice.micEnabled ? '1' : '0',
          since: String(wLastMsg), since_react: String(wLastReact)
        });
        const res = await fetch('/api/sync/' + encodeURIComponent(currentRoom.id) + '?' + q.toString(), { cache: 'no-store' });
        if (res.status === 404) {
          watchRoomGone = true;
          document.getElementById('wSyncPill').innerHTML = '<span class="status-dot off"></span> ROOM ENDED';
        } else if (res.ok) {
          handleWatchSyncData(await res.json(), !!force, startedAt);
        }
      } catch (e) {
        document.getElementById('wSyncPill').innerHTML = '<span class="status-dot thinking"></span> RECONNECTING';
      } finally { wPolling = false; }
    }

    async function enterWatchRoom() {
      if (!pendingRoomId) return showToast('Room select karo');
      userName = (document.getElementById('joinNick').value.trim() || 'Bestie').slice(0, 18);
      localStorage.setItem('zubi_name', userName);
      const found = rooms.find(x => x.id === pendingRoomId);
      currentRoom = found || { id: pendingRoomId, title: 'Loading...' };

      // Reset sync state
      stopWatchLoops();
      watchJoined = true; watchRoomGone = false; wVideoReady = false;
      wLastSeq = -1; wLastMsg = 0; wLastReact = 0; wLastBuddiesHash = '';
      wAudioIdx = 0; wAudioVer = 0; wAudioLoaded = false; wAudioReloading = false;
      document.getElementById('audioSelect').classList.add('hidden');
      document.getElementById('watchChatMsgs').innerHTML = '';
      document.getElementById('watchBuddiesStrip').innerHTML = '';
      document.getElementById('wTitle').textContent = currentRoom.title;

      const vid = document.getElementById('realVideo');
      vid.pause(); vid.removeAttribute('src'); vid.load();
      switchTab('watch');
      startVoiceChannel('m_' + currentRoom.id);

      lockWatchRemote(1800);
      const initData = await postWatchAction('join');
      if (initData) handleWatchSyncData(initData, true, 0);

      watchPollTimer = setInterval(() => pollWatchSync(false), 1000);

      // Auto-Unstick Watchdog (7s corrupt frame freeze -> +2s nudge)
      let lastWatchT = -1, stuckSec = 0;
      watchUnstickTimer = setInterval(() => {
        if (!watchJoined || !wVideoReady || wAudioReloading || vid.paused || vid.seeking || wLocalScrub) {
          stuckSec = 0; lastWatchT = vid.currentTime; return;
        }
        if (Math.abs(vid.currentTime - lastWatchT) < 0.05) {
          stuckSec += 1;
          if (stuckSec >= 7 && vid.readyState >= 2) {
            stuckSec = 0;
            lockWatchRemote(1200);
            try { vid.currentTime = Math.min(vid.duration || 1e9, vid.currentTime + 2.0); } catch (e) {}
            vid.play().catch(() => {});
            showToast('Skipped stuck frame (+2s)');
          }
        } else { stuckSec = 0; lastWatchT = vid.currentTime; }
      }, 1000);
    }

    function leaveWatchRoom() {
      const vid = document.getElementById('realVideo');
      if (vid) { vid.pause(); vid.removeAttribute('src'); vid.load(); }
      if (watchJoined && currentRoom) {
        const body = JSON.stringify({ cid: myCid, name: userName || 'Bestie', action: 'leave' });
        navigator.sendBeacon('/api/sync/' + encodeURIComponent(currentRoom.id), new Blob([body], { type: 'application/json' }));
      }
      watchJoined = false; currentRoom = null;
      stopWatchLoops();
      stopVoiceChannel();
      switchTab('home');
    }

    function togglePlay() {
      const vid = document.getElementById('realVideo');
      if (!wVideoReady) return;
      playSfx('pop');
      if (vid.paused) vid.play().catch(() => {});
      else vid.pause();
    }

    function jumpVid(delta) {
      const vid = document.getElementById('realVideo');
      if (!wVideoReady || wAudioReloading) return;
      const next = Math.max(0, Math.min(vid.duration || 1e9, (vid.currentTime || 0) + delta));
      const shouldPlay = !vid.paused;
      clearTimeout(wPauseTimer); clearTimeout(wSeekTimer);
      wPauseTimer = null; wSeekTimer = null; wLocalScrub = false;
      lockWatchRemote(900);
      vid.currentTime = next;
      postWatchAction('seek', { position: next, playing: shouldPlay });
      showToast('Jumped to ' + fmtTime(next));
    }

    function toggleFS() {
      const el = document.getElementById('videoShell'), vid = document.getElementById('realVideo');
      if (!document.fullscreenElement) {
        if (el.requestFullscreen) el.requestFullscreen().catch(() => vid.webkitEnterFullscreen && vid.webkitEnterFullscreen());
        else if (vid.webkitEnterFullscreen) vid.webkitEnterFullscreen();
      } else if (document.exitFullscreen) document.exitFullscreen();
    }

    function addWatchMsg(sender, htmlBody, bg, me) {
      const box = document.getElementById('watchChatMsgs'), d = document.createElement('div');
      d.className = 'c-bub ' + (me ? 'me' : (bg || 'bg-cream'));
      d.innerHTML = '<strong>' + escHtml(sender) + ':</strong> ' + htmlBody;
      box.appendChild(d); box.scrollTop = box.scrollHeight;
    }
    function addWatchSys(text) {
      const box = document.getElementById('watchChatMsgs'), d = document.createElement('div');
      d.className = 'c-sys'; d.textContent = text;
      box.appendChild(d); box.scrollTop = box.scrollHeight;
    }
    function sendWatchChat() {
      const i = document.getElementById('watchChatIn'), txt = i.value.trim();
      if (!txt || !currentRoom) return;
      i.value = '';
      postWatchAction('chat', { text: txt }).then(d => { if (d) handleWatchSyncData(d, false, 0); });
    }

    // ==================== MULTIPLAYER GAMES ENGINE (FIXED SEATS + ANTI-RACE) ====================
    let gamePollTimer = null, gLastSeq = -1, gLastMsg = 0, gLastReact = 0, gSending = false;
    let gPlayers = [], gMySeat = -1, gLastPlayersHash = '', gAnimGen = 0, gRoomGone = false;

    async function fetchActiveGames(force) {
      if (!force && document.hidden) return;
      try {
        const res = await fetch('/api/games', { cache: 'no-store' });
        if (!res.ok) return;
        const data = await res.json();
        const list = data.games || [];
        activeGamesCache = list;
        const h = JSON.stringify(list);
        if (!force && h === lastGamesHash) return;
        lastGamesHash = h;

        const box = document.getElementById('activeGamesList');
        if (!list.length) {
          box.innerHTML = `<div class="empty-box">Abhi koi active game table nahi hai — upar se koi bhi game Play dabao!</div>`;
          return;
        }
        box.innerHTML = list.map(g => `<div class="active-g-row">
          <div style="min-width:0;">
            <div style="font-family:'Fredoka',sans-serif; font-weight:700; font-size:14px;">${g.emoji} ${escHtml(g.title)} <span class="nb-pill bg-yellow" style="font-size:9.5px; padding:1px 6px;">#${g.game_id}</span></div>
            <div style="font-size:11px; font-weight:700; color:#5C524A;">${g.players}/${g.max_players} players • ${escHtml(g.player_names.join(', ') || 'Waiting')}</div>
          </div>
          <div style="display:flex; gap:4px; flex-shrink:0;">
            <button class="nb-btn bg-pink" style="padding:5px 10px; font-size:11.5px;" onclick="openGame('${g.type}','${g.game_id}')">Join</button>
            <button class="nb-btn bg-danger" style="padding:5px 8px; font-size:11.5px;" onclick="deleteGameTable('${g.game_id}')">&#10005;</button>
          </div>
        </div>`).join('');
      } catch (e) {}
    }

    async function deleteGameTable(gid) {
      await fetch('/api/games/' + encodeURIComponent(gid), { method: 'DELETE' });
      lastGamesHash = ''; fetchActiveGames(true);
    }

    async function joinGameByCode() {
      const inp = document.getElementById('gameCodeIn');
      let raw = inp.value.trim(); if (!raw) return inp.focus();
      const m = raw.match(/\/game\/([a-zA-Z0-9_-]+)/);
      const code = (m ? m[1] : raw).replace(/^#/, '').trim();
      if (!code) return;
      try {
        const res = await fetch('/api/games/' + encodeURIComponent(code) + '/sync?cid=' + myCid, { cache: 'no-store' });
        if (!res.ok) return showToast('Room code nahi mila!');
        const d = await res.json();
        inp.value = '';
        openGame(d.type || 'ludo', code);
      } catch (e) { showToast('Connect error'); }
    }

    async function openGame(type, existingId) {
      activeGame = type; stopGameLoops();
      gAnimGen += 1; gRoomGone = false; gLastSeq = -1; gLastMsg = 0; gLastReact = 0; gLastPlayersHash = '';
      if (!userName) userName = 'Bestie';
      const map = { ludo: 'LUDO', chess: 'CHESS', carrom: 'CARROM', snakes: 'SAANP SEEDHI', memory: 'MEMORY MATCH', ttt: 'TIC-TAC-TOE' };
      document.getElementById('gTitle').textContent = map[type] || type.toUpperCase();
      document.getElementById('gameChatMsgs').innerHTML = '';

      if (existingId) {
        activeGameRoomId = existingId;
      } else {
        try {
          const r = await fetch('/api/games/create', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ type }) });
          if (r.ok) { const d = await r.json(); activeGameRoomId = d.game_id; }
        } catch (e) { activeGameRoomId = null; }
      }

      gameMode = activeGameRoomId ? 'online' : 'bot';
      updateModeBtn();
      switchTab('gameroom');
      startVoiceChannel('g_' + (activeGameRoomId || type));

      if (type === 'snakes') initSnakes();
      else if (type === 'chess') initChess();
      else if (type === 'carrom') initCarrom();
      else if (type === 'ludo') initLudo();
      else if (type === 'memory') initMemory();
      else if (type === 'ttt') initTTT();

      if (activeGameRoomId) {
        await sendGameApi('join');
        gamePollTimer = setInterval(() => pollGameApi(), 1000);
      }
    }

    function leaveGameRoom() {
      if (activeGameRoomId) {
        const body = JSON.stringify({ cid: myCid, name: userName || 'Bestie', action: 'leave' });
        navigator.sendBeacon('/api/games/' + encodeURIComponent(activeGameRoomId) + '/sync', new Blob([body], { type: 'application/json' }));
      }
      activeGameRoomId = null; activeGame = null;
      stopGameLoops(); stopVoiceChannel();
      switchTab('games');
    }

    function updateModeBtn() {
      const b = document.getElementById('gModeBtn');
      if (b) b.textContent = gameMode === 'online' ? 'Online' : (gameMode === 'bot' ? 'vs Bot' : '2P Local');
    }
    function cycleGameMode() {
      gameMode = gameMode === 'online' ? 'bot' : (gameMode === 'bot' ? 'local' : (activeGameRoomId ? 'online' : 'bot'));
      updateModeBtn();
      showToast(gameMode === 'online' ? 'Online Sync Mode' : (gameMode === 'bot' ? 'Practice vs Bot' : '2P Same Phone'));
    }

    function resetCurrentGame() {
      gAnimGen += 1;
      if (gameMode === 'online' && activeGameRoomId) sendGameApi('reset');
      else if (activeGame === 'snakes') initSnakes();
      else if (activeGame === 'chess') initChess();
      else if (activeGame === 'carrom') initCarrom();
      else if (activeGame === 'ludo') initLudo();
      else if (activeGame === 'memory') initMemory();
      else if (activeGame === 'ttt') initTTT();
    }

    async function sendGameApi(action, extra) {
      if (!activeGameRoomId || gRoomGone) return null;
      const isMove = action === 'state';
      if (isMove) { if (gSending) return null; gSending = true; }
      try {
        const payload = Object.assign({
          cid: myCid, name: userName || 'Bestie', avatar: userBuddy, action: action,
          since: gLastMsg, since_react: gLastReact
        }, extra || {});
        if (isMove) payload.base_seq = gLastSeq;
        const res = await fetch('/api/games/' + encodeURIComponent(activeGameRoomId) + '/sync', {
          method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload)
        });
        if (res.status === 404) { gRoomGone = true; showToast('Game table expired'); return null; }
        if (!res.ok) return null;
        const d = await res.json();
        handleGameSyncData(d);
        return d;
      } catch (e) { return null; }
      finally { if (isMove) gSending = false; }
    }

    async function pollGameApi() {
      if (!activeGameRoomId || gRoomGone || gSending || document.hidden) return;
      try {
        const q = new URLSearchParams({ cid: myCid, name: userName || 'Bestie', avatar: userBuddy, since: String(gLastMsg), since_react: String(gLastReact) });
        const res = await fetch('/api/games/' + encodeURIComponent(activeGameRoomId) + '/sync?' + q.toString(), { cache: 'no-store' });
        if (res.status === 404) { gRoomGone = true; showToast('Game table expired'); }
        else if (res.ok) handleGameSyncData(await res.json());
      } catch (e) {}
    }

    function seatMapObj() {
      const m = {};
      gPlayers.forEach((p, idx) => { const s = typeof p.seat === 'number' ? p.seat : idx; m[s] = p; });
      return m;
    }

    function nextOnlineSeat(cur) {
      const seats = gPlayers.map((p, i) => typeof p.seat === 'number' ? p.seat : i).sort((a, b) => a - b);
      if (seats.length >= 2) {
        const i = seats.indexOf(cur);
        return i >= 0 ? seats[(i + 1) % seats.length] : seats[0];
      }
      return cur === 0 ? 1 : 0;
    }

    function canPlayTurn(turnSeat) {
      if (gameMode === 'local') return true;
      if (gameMode === 'bot') return turnSeat === 0;
      if (gMySeat < 0) return false;
      return turnSeat === gMySeat;
    }

    function handleGameSyncData(d) {
      const first = gLastSeq === -1;
      gPlayers = d.players || [];
      const me = gPlayers.find(p => p.cid === myCid);
      gMySeat = me ? (typeof me.seat === 'number' ? me.seat : gPlayers.indexOf(me)) : -1;
      document.getElementById('gSeatPill').textContent = gMySeat >= 0 ? ('Seat #' + (gMySeat + 1)) : 'Spectator';

      (d.messages || []).forEach(m => {
        if (m.id > gLastMsg) {
          gLastMsg = m.id;
          if (m.sys) addGameSys(m.text);
          else addGameMsg(m.name, escHtml(m.text), m.name === userName ? 'bg-pink' : 'bg-cream', m.name === userName);
        }
      });
      (d.reactions || []).forEach(r => {
        if (r.id > gLastReact) {
          gLastReact = r.id;
          if (!first && r.sender !== myCid) { playSfx('squeak'); spawnStickerNode('gameStickersLayer', r.sticker); }
        }
      });

      if (d.seq !== gLastSeq && d.state) {
        gLastSeq = d.seq;
        if (gameMode === 'online') applyRemoteGameState(d.state, first);
      } else if (gameMode === 'online') {
        refreshActiveGameHUD();
      }
    }

    function refreshActiveGameHUD() {
      if (activeGame === 'snakes' && snl) updateSnlHUD();
      else if (activeGame === 'ludo' && ludo) updateLudoHUD();
      else if (activeGame === 'chess' && chess) updateChessHUD();
      else if (activeGame === 'carrom' && carrom) updateCarromHUD();
      else if (activeGame === 'memory' && mem) renderMemory();
      else if (activeGame === 'ttt') renderTTT();
    }

    function applyRemoteGameState(st, first) {
      if (activeGame === 'ttt' && st.board) {
        ttt.board = st.board; ttt.turn = st.turn === 0 ? 'bow' : 'heart'; ttt.winLine = st.winLine;
        ttt.round = st.round || 1;
        if (st.scores) ttt.scores = { bow: st.scores[0] || 0, heart: st.scores[1] || 0 };
        renderTTT();
        if (!first && Array.isArray(st.winLine)) showVictory(st.winner === 0 ? 'mimi' : 'yuki', (seatMapObj()[st.winner]?.name || 'Winner') + ' Wins!', 'Round ' + ttt.round);
      } else if (activeGame === 'memory' && st.cards && mem) {
        mem.cards = st.cards.map(c => ({ id: c.id, key: c.key, flipped: c.matched || (st.open || []).includes(c.id), matched: c.matched }));
        mem.open = st.open || []; mem.turn = st.turn || 0; mem.lock = false;
        if (st.scores) mem.scores = st.scores;
        renderMemory();
        if (!first && mem.cards.every(c => c.matched)) showVictory('pippin', 'All Matched!', 'Score: ' + mem.scores[0] + ' - ' + mem.scores[1]);
      } else if (activeGame === 'snakes' && snl && st.positions) {
        snl.pos = st.positions; snl.dice = st.dice || 1; snl.turn = st.turn || 0; snl.winner = st.winner ?? null;
        positionSnlPawns(); updateSnlHUD();
        if (!first && snl.winner !== null) showVictory(BUDDIES[snl.winner % 4].id, (seatMapObj()[snl.winner]?.name || BUDDIES[snl.winner % 4].name) + ' Wins!', 'First to Tile 100!');
      } else if (activeGame === 'ludo' && ludo && st.tokens) {
        ludo.tokens = st.tokens; ludo.dice = st.dice; ludo.phase = st.phase || 'roll'; ludo.turn = st.turn || 0; ludo.winner = st.winner ?? null;
        updateLudoHUD();
        if (!first && ludo.winner !== null) showVictory(BUDDIES[ludo.winner % 4].id, (seatMapObj()[ludo.winner]?.name || BUDDIES[ludo.winner % 4].name) + ' Wins!', 'All 4 pawns home!');
      } else if (activeGame === 'chess' && chess && st.board) {
        chess.board = st.board; chess.turn = st.turn === 0 ? 'w' : 'b'; chess.last = st.last || null;
        chess.checkKing = st.checkKing || null; chess.winner = st.winner ?? null; chess.sel = null; chess.moves = [];
        renderChess();
        if (!first && chess.winner !== null) showVictory(chess.winner === 0 ? 'bubu' : 'yuki', (seatMapObj()[chess.winner]?.name || 'Winner') + ' Wins!', 'Checkmate!');
      } else if (activeGame === 'carrom' && carrom && st.coins) {
        if (!first && st.lastShot && st.lastShot.id > carromLastShotId && st.lastShot.shooter !== myCid) {
          carromLastShotId = st.lastShot.id;
          carrom.coins = st.lastShot.beforeCoins.map(c => Object.assign({ vx: 0, vy: 0 }, c));
          carrom.striker.x = st.lastShot.sx; carrom.striker.y = st.lastShot.sy;
          carrom.striker.vx = st.lastShot.vx; carrom.striker.vy = st.lastShot.vy;
          carrom.moving = true; carrom._remoteFinal = st;
          playSfx('clack');
        } else {
          carrom.coins = st.coins.map(c => Object.assign({ vx: 0, vy: 0 }, c));
          carrom.scores = st.scores || [0, 0]; carrom.turn = st.turn || 0;
          carrom.striker.x = 400; carrom.striker.y = carrom.turn === 0 ? 652 : 148;
          carrom.moving = false; updateCarromHUD();
        }
      }
    }

    function renderPlayers(defaults, activeIdx, moods) {
      moods = moods || [];
      const sm = seatMapObj();
      const list = defaults.map((d, i) => {
        const real = gameMode === 'online' ? sm[i] : null;
        return {
          name: real ? real.name : d.name,
          buddy: real ? (real.avatar || d.buddy) : d.buddy,
          bg: d.bg,
          sub: d.sub,
          crown: d.crown,
          cid: real ? real.cid : (i === 0 ? myCid : ''),
          offline: real ? (real.online === false) : false
        };
      });
      const strip = document.getElementById('gPlayersStrip');
      strip.className = 'players-strip ' + (list.length > 2 ? 'four-p' : '');
      strip.innerHTML = list.map((p, i) =>
        `<div class="p-card ${p.bg} ${i === activeIdx ? 'active-turn' : ''} ${p.offline ? 'offline' : ''}" data-vcid="${escHtml(p.cid)}">
          ${i === activeIdx ? '<span class="turn-star-pos">' + STICKERS.star(20) + '</span>' : ''}
          <div class="p-avatar">${renderBuddySVG(p.buddy, { size: list.length > 2 ? 28 : 34, mood: moods[i] || '', crown: p.crown })}</div>
          <div style="min-width:0;flex:1;">
            <div style="font-family:'Fredoka',sans-serif;font-weight:700;font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${escHtml(p.name)}</div>
            <div style="font-size:11px;font-weight:800;">${escHtml(p.sub)}</div>
          </div>
        </div>`
      ).join('');
    }

    function addGameMsg(sender, htmlBody, bg, me) {
      const box = document.getElementById('gameChatMsgs'), d = document.createElement('div');
      d.className = 'c-bub ' + (me ? 'me' : (bg || 'bg-cream'));
      d.innerHTML = '<strong>' + escHtml(sender) + ':</strong> ' + htmlBody;
      box.appendChild(d); box.scrollTop = box.scrollHeight;
    }
    function addGameSys(text) {
      const box = document.getElementById('gameChatMsgs'), d = document.createElement('div');
      d.className = 'c-sys'; d.textContent = text;
      box.appendChild(d); box.scrollTop = box.scrollHeight;
    }
    function sendGameChat() {
      const i = document.getElementById('gameChatIn'), txt = i.value.trim(); if (!txt) return;
      i.value = '';
      if (activeGameRoomId) sendGameApi('chat', { text: txt });
      else addGameMsg(userName || 'Bestie', escHtml(txt), 'bg-pink', true);
    }

    function rRect(ctx, x, y, w, h, r) { ctx.beginPath(); ctx.roundRect(x, y, w, h, r); ctx.closePath(); }

    /* ==================== 1. SAANP SEEDHI ==================== */
    let snl = null;
    const SNL_LADDERS = [[3, 22], [41, 62], [7, 28], [69, 90]];
    const SNL_SNAKES = [
      { from: 98, to: 64, id: 'g', c1: '#86EFAC', c2: '#22C55E', wave: -44 },
      { from: 95, to: 55, id: 'p', c1: '#FDA4AF', c2: '#F43F5E', wave: 42 },
      { from: 49, to: 30, id: 'l', c1: '#DDD6FE', c2: '#8B5CF6', wave: -38 },
      { from: 44, to: 16, id: 'c', c1: '#BAE6FD', c2: '#0EA5E9', wave: 38 }
    ];
    function snlTileCenter(n) { const idx = n - 1, rBot = Math.floor(idx / 10), colRaw = idx % 10, col = rBot % 2 === 0 ? colRaw : 9 - colRaw, row = 9 - rBot; return { x: (col + 0.5) * 100, y: (row + 0.5) * 100 }; }
    function cubicPt(p0, p1, p2, p3, t) { const u = 1 - t; return { x: u*u*u*p0.x + 3*u*u*t*p1.x + 3*u*t*t*p2.x + t*t*t*p3.x, y: u*u*u*p0.y + 3*u*u*t*p1.y + 3*u*t*t*p2.y + t*t*t*p3.y }; }
    function buildSnakeSvg(snk) {
      const a = snlTileCenter(snk.from), b = snlTileCenter(snk.to), dx = b.x - a.x, dy = b.y - a.y, len = Math.hypot(dx, dy) || 1, nx0 = -dy/len, ny0 = dx/len;
      const p1 = { x: a.x + dx*0.3 + nx0*snk.wave, y: a.y + dy*0.3 + ny0*snk.wave }, p2 = { x: a.x + dx*0.7 - nx0*snk.wave, y: a.y + dy*0.7 - ny0*snk.wave };
      const pts = []; for (let i = 0; i <= 40; i++) pts.push(cubicPt(a, p1, p2, b, i / 40));
      const left = [], right = [];
      for (let i = 0; i <= 40; i++) {
        const t = i / 40, p = pts[i], pPrev = pts[Math.max(0, i-1)], pNext = pts[Math.min(40, i+1)];
        const tx = pNext.x - pPrev.x, ty = pNext.y - pPrev.y, tlen = Math.hypot(tx, ty) || 1, nx = -ty/tlen, ny = tx/tlen;
        const r = t < 0.25 ? 16 + (t/0.25)*7 : 23*Math.pow(1 - (t-0.25)/0.75, 0.85) + 3;
        left.push((p.x + nx*r).toFixed(1) + ',' + (p.y + ny*r).toFixed(1)); right.unshift((p.x - nx*r).toFixed(1) + ',' + (p.y - ny*r).toFixed(1));
      }
      const headAng = Math.atan2(pts[2].y - pts[0].y, pts[2].x - pts[0].x)*180/Math.PI - 90;
      return `<g><path d="M${left.join(' L')} L${right.join(' L')} Z" fill="url(#snkGrad-${snk.id})" stroke="#141414" stroke-width="4.8" stroke-linejoin="round"/><g transform="translate(${a.x.toFixed(1)},${a.y.toFixed(1)}) rotate(${headAng.toFixed(1)})"><path d="M-28 -4 C-30 -26, 30 -26, 28 -4 C28 16, 14 26, 0 26 C-14 26, -28 16, -28 -4 Z" fill="url(#snkGrad-${snk.id})" stroke="#141414" stroke-width="4.8"/><circle cx="-11" cy="2" r="7" fill="#141414"/><circle cx="11" cy="2" r="7" fill="#141414"/><circle cx="-13" cy="-0.5" r="2.5" fill="#FFF"/><circle cx="9" cy="-0.5" r="2.5" fill="#FFF"/></g></g>`;
    }
    function buildLadderSvg(pair) {
      const a = snlTileCenter(pair[0]), b = snlTileCenter(pair[1]), dx = b.x - a.x, dy = b.y - a.y, len = Math.hypot(dx, dy) || 1, nx = (-dy/len)*23, ny = (dx/len)*23;
      const rungs = [];
      for (let i = 1; i <= 6; i++) { const t = i/7, rx = a.x + dx*t, ry = a.y + dy*t; rungs.push(`<line x1="${(rx+nx).toFixed(1)}" y1="${(ry+ny).toFixed(1)}" x2="${(rx-nx).toFixed(1)}" y2="${(ry-ny).toFixed(1)}" stroke="#141414" stroke-width="13" stroke-linecap="round"/><line x1="${(rx+nx).toFixed(1)}" y1="${(ry+ny).toFixed(1)}" x2="${(rx-nx).toFixed(1)}" y2="${(ry-ny).toFixed(1)}" stroke="#F6BE7C" stroke-width="8" stroke-linecap="round"/>`); }
      return `<g>${rungs.join('')}<line x1="${(a.x+nx).toFixed(1)}" y1="${(a.y+ny).toFixed(1)}" x2="${(b.x+nx).toFixed(1)}" y2="${(b.y+ny).toFixed(1)}" stroke="#141414" stroke-width="14" stroke-linecap="round"/><line x1="${(a.x+nx).toFixed(1)}" y1="${(a.y+ny).toFixed(1)}" x2="${(b.x+nx).toFixed(1)}" y2="${(b.y+ny).toFixed(1)}" stroke="#E59B56" stroke-width="9" stroke-linecap="round"/><line x1="${(a.x-nx).toFixed(1)}" y1="${(a.y-ny).toFixed(1)}" x2="${(b.x-nx).toFixed(1)}" y2="${(b.y-ny).toFixed(1)}" stroke="#141414" stroke-width="14" stroke-linecap="round"/><line x1="${(a.x-nx).toFixed(1)}" y1="${(a.y-ny).toFixed(1)}" x2="${(b.x-nx).toFixed(1)}" y2="${(b.y-ny).toFixed(1)}" stroke="#E59B56" stroke-width="9" stroke-linecap="round"/></g>`;
    }
    function initSnakes() {
      snl = { pos: [1,1,1,1], turn: 0, dice: 1, rolling: false, animating: false, winner: null };
      const pal = ['#FFFDF5','#FFF1B8','#FFD6E5','#CFF5DC','#D6EEFF'];
      let tilesHtml = '';
      for (let r = 9; r >= 0; r--) for (let c = 0; c < 10; c++) { const n = r%2===0 ? r*10+c+1 : r*10+(9-c)+1; tilesHtml += `<div class="snl-tile" style="background:${n===100?'#FFE169':pal[(r*3+c)%pal.length]};">${n}${n===1?'<span class="go-pill">GO</span>':''}</div>`; }
      const defs = SNL_SNAKES.map(s=>`<linearGradient id="snkGrad-${s.id}" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="${s.c1}"/><stop offset="100%" stop-color="${s.c2}"/></linearGradient>`).join('');
      const pawnsHtml = BUDDIES.map((b,i)=>`<div class="snl-pawn" id="snlPawn-${i}" style="background:${b.hex};">${renderBuddySVG(b.id,{size:22,faceOnly:true})}</div>`).join('');
      document.getElementById('gStage').innerHTML = `<div class="snl-board-shell"><div class="snl-grid">${tilesHtml}</div><svg class="snl-art-svg" viewBox="0 0 1000 1000"><defs>${defs}</defs>${SNL_LADDERS.map(buildLadderSvg).join('')}${SNL_SNAKES.map(buildSnakeSvg).join('')}</svg><div class="snl-pawns-layer">${pawnsHtml}</div></div><div style="display:flex;gap:8px;align-items:center;margin-top:9px;"><button class="nb-btn bg-pink" id="snlRollBtn" style="flex:1;" onclick="rollSnl()">ROLL DICE</button><div class="dice-svg-wrap" id="snlDieWrap">${renderDieSVG(1)}</div><button class="nb-btn bg-cream" style="padding:8px 10px;" onclick="resetCurrentGame()">Reset</button></div>`;
      positionSnlPawns(); updateSnlHUD();
    }
    function positionSnlPawns() {
      if (!snl) return; const offs = [[-1.7,-1.7],[1.7,-1.7],[-1.7,1.7],[1.7,1.7]];
      snl.pos.forEach((tile,i) => { const el = document.getElementById('snlPawn-'+i); if (!el) return; const pt = snlTileCenter(tile), same = snl.pos.filter(x=>x===tile).length>1; el.style.left = (pt.x/10+(same?offs[i][0]:0))+'%'; el.style.top = (pt.y/10+(same?offs[i][1]:0))+'%'; });
    }
    function updateSnlHUD() {
      const s = snl; const sm = seatMapObj();
      const tName = (gameMode === 'online' && sm[s.turn]) ? sm[s.turn].name : BUDDIES[s.turn].name;
      document.getElementById('gTurnPill').innerHTML = '<span class="status-dot"></span> ' + escHtml(tName.toUpperCase()) + "'S TURN";
      renderPlayers(BUDDIES.map((b,i)=>({name:b.name,buddy:b.id,bg:b.bg,sub:'Tile '+s.pos[i]})), s.turn);
      const dw = document.getElementById('snlDieWrap'), btn = document.getElementById('snlRollBtn');
      if (dw) { dw.innerHTML = renderDieSVG(s.dice); dw.className = 'dice-svg-wrap ' + (s.rolling?'tumbling':''); }
      if (btn) btn.disabled = !canPlayTurn(s.turn) || s.rolling || s.animating || s.winner !== null;
    }
    function rollSnl() {
      const s = snl; if (!s || s.winner !== null || s.rolling || s.animating) return;
      if (!canPlayTurn(s.turn)) return showToast('Apni turn ka wait karo!');
      const myGen = gAnimGen;
      s.rolling = true; playSfx('dice'); updateSnlHUD();
      setTimeout(() => {
        if (myGen !== gAnimGen) return;
        s.rolling = false; const r = 1 + Math.floor(Math.random()*6); s.dice = r; updateSnlHUD();
        const p = s.turn;
        const nextT = r === 6 ? p : (gameMode === 'online' ? nextOnlineSeat(p) : ((p + 1) % 4));
        if (s.pos[p] + r > 100) {
          showToast('Exact 100 chahiye!');
          s.turn = nextT; updateSnlHUD();
          if (gameMode === 'online' && activeGameRoomId) sendGameApi('state', { state: { positions: s.pos, dice: r, turn: s.turn, winner: null } });
          else if (gameMode === 'bot' && s.turn > 0) setTimeout(rollSnl, 620);
          return;
        }
        s.animating = true; let left = r;
        const step = () => {
          if (myGen !== gAnimGen) return;
          s.pos[p]++; const el = document.getElementById('snlPawn-'+p); if (el) { el.classList.add('hopping'); setTimeout(()=>el.classList.remove('hopping'),120); }
          playSfx('hop'); positionSnlPawns(); updateSnlHUD(); left--;
          if (left > 0) setTimeout(step, 175);
          else {
            const cur = s.pos[p], lad = SNL_LADDERS.find(l=>l[0]===cur), snk = SNL_SNAKES.find(x=>x.from===cur);
            if (lad) { playSfx('ladder'); showToast('Ladder ' + lad[0] + ' -> ' + lad[1]); s.pos[p] = lad[1]; positionSnlPawns(); }
            else if (snk) { playSfx('snake'); showToast('Snake ' + snk.from + ' -> ' + snk.to); s.pos[p] = snk.to; positionSnlPawns(); }
            s.animating = false;
            const win = s.pos[p] === 100 ? p : null;
            s.winner = win;
            if (win === null) s.turn = nextT;
            updateSnlHUD();
            if (gameMode === 'online' && activeGameRoomId) sendGameApi('state', { state: { positions: s.pos, dice: r, turn: s.turn, winner: win } });
            if (win !== null) { showVictory(BUDDIES[p].id, (seatMapObj()[p]?.name || BUDDIES[p].name) + ' Wins!', 'First to Tile 100!'); return; }
            if (gameMode === 'bot' && s.turn > 0) setTimeout(rollSnl, 640);
          }
        }; step();
      }, 360);
    }

    /* ==================== 2. CHESS ==================== */
    let chess = null, chessInt = null, chessBotTo = null;
    function initChess() {
      clearInterval(chessInt); clearTimeout(chessBotTo);
      chess = { board: [['br','bn','bb','bq','bk','bb','bn','br'],['bp','bp','bp','bp','bp','bp','bp','bp'],Array(8).fill(null),Array(8).fill(null),Array(8).fill(null),Array(8).fill(null),['wp','wp','wp','wp','wp','wp','wp','wp'],['wr','wn','wb','wq','wk','wb','wn','wr']], turn:'w', sel:null, moves:[], last:null, hist:[], timers:{w:300,b:300}, animating:false, justLanded:null, hideSq:null, checkKing:null, winner:null };
      chessInt = setInterval(() => { if (activeGame==='chess' && chess && chess.winner===null) { chess.timers[chess.turn] = Math.max(0, chess.timers[chess.turn]-1); updateChessHUD(); } }, 1000);
      renderChess();
    }
    function updateChessHUD() {
      if (!chess) return; const tIdx = chess.turn === 'w' ? 0 : 1;
      const thinking = gameMode === 'bot' && tIdx === 1 && chess.winner === null;
      document.getElementById('gTurnPill').innerHTML = '<span class="status-dot '+(thinking?'thinking':'')+'"></span> '+(tIdx===0?'WHITE TURN':(thinking?'SNOWY THINKING...':'BLACK TURN'));
      renderPlayers([{name:'White',buddy:'bubu',bg:'bg-pink',sub:fmtTime(chess.timers.w)},{name:'Black',buddy:'yuki',bg:'bg-lilac',sub:fmtTime(chess.timers.b),crown:true}], tIdx, ['',thinking?'think':'']);
    }
    function getCMoves(b,r,c) {
      const p = b[r][c]; if(!p) return []; const col=p[0],t=p[1],m=[],ok=(nr,nc)=>nr>=0&&nr<8&&nc>=0&&nc<8;
      if(t==='p'){const d=col==='w'?-1:1;if(ok(r+d,c)&&!b[r+d][c]){m.push([r+d,c]);if((col==='w'?r===6:r===1)&&!b[r+2*d][c])m.push([r+2*d,c]);}[-1,1].forEach(dc=>{if(ok(r+d,c+dc)&&b[r+d][c+dc]&&b[r+d][c+dc][0]!==col)m.push([r+d,c+dc]);});}
      else if(t==='n'){[[-2,-1],[-2,1],[-1,-2],[-1,2],[1,-2],[1,2],[2,-1],[2,1]].forEach(pair=>{const nr=r+pair[0],nc=c+pair[1];if(ok(nr,nc)&&(!b[nr][nc]||b[nr][nc][0]!==col))m.push([nr,nc]);});}
      else if(t==='k'){for(let dr=-1;dr<=1;dr++)for(let dc=-1;dc<=1;dc++)if((dr||dc)&&ok(r+dr,c+dc)&&(!b[r+dr][c+dc]||b[r+dr][c+dc][0]!==col))m.push([r+dr,c+dc]);}
      else{const dirs=t==='r'?[[1,0],[-1,0],[0,1],[0,-1]]:t==='b'?[[1,1],[1,-1],[-1,1],[-1,-1]]:[[1,0],[-1,0],[0,1],[0,-1],[1,1],[1,-1],[-1,1],[-1,-1]];dirs.forEach(pair=>{let nr=r+pair[0],nc=c+pair[1];while(ok(nr,nc)){if(!b[nr][nc])m.push([nr,nc]);else{if(b[nr][nc][0]!==col)m.push([nr,nc]);break;}nr+=pair[0];nc+=pair[1];}});}
      return m;
    }
    function findCheckedKing(b, kingColor) {
      let kr=-1,kc=-1; for(let r=0;r<8;r++)for(let c=0;c<8;c++)if(b[r][c]===kingColor+'k'){kr=r;kc=c;} if(kr===-1)return null;
      const opp=kingColor==='w'?'b':'w'; for(let r=0;r<8;r++)for(let c=0;c<8;c++)if(b[r][c]&&b[r][c][0]===opp&&getCMoves(b,r,c).some(m=>m[0]===kr&&m[1]===kc))return[kr,kc];
      return null;
    }
    function renderChess() {
      updateChessHUD(); const s = chess;
      const flip = (gameMode === 'online' && gMySeat === 1);
      const files = (flip?['H','G','F','E','D','C','B','A']:['A','B','C','D','E','F','G','H']).map(f=>'<span>'+f+'</span>').join('');
      const ranks = (flip?[1,2,3,4,5,6,7,8]:[8,7,6,5,4,3,2,1]).map(n=>'<span>'+n+'</span>').join('');
      let cells = '';
      for (let vi = 0; vi < 8; vi++) for (let vj = 0; vj < 8; vj++) {
        const r = flip ? 7 - vi : vi, c = flip ? 7 - vj : vj, p = s.board[r][c];
        const sel=s.sel&&s.sel[0]===r&&s.sel[1]===c, mv=s.moves.some(x=>x[0]===r&&x[1]===c), ls=s.last&&((s.last.sr===r&&s.last.sc===c)||(s.last.r===r&&s.last.c===c)), chk=s.checkKing&&s.checkKing[0]===r&&s.checkKing[1]===c, landed=s.justLanded&&s.justLanded[0]===r&&s.justLanded[1]===c, hidden=s.hideSq&&s.hideSq[0]===r&&s.hideSq[1]===c;
        cells += `<div class="c-sq ${(r+c)%2===0?'light':'dark'} ${ls?'last':''} ${sel?'sel':''} ${chk?'chk':''} ${landed?'c-land-pop':''} ${mv?(p?'v-cap':'v-move'):''}" onclick="clickChess(${r},${c})">${(p&&!hidden)?chessPieceSVG(p):''}</div>`;
      }
      document.getElementById('gStage').innerHTML = `<div class="chess-outer"><div></div><div class="chess-files">${files}</div><div></div><div class="chess-ranks">${ranks}</div><div class="c-board-wrap"><div class="c-board-frame">${cells}</div><div class="c-anim-layer" id="chessAnimLayer"></div></div><div class="chess-ranks">${ranks}</div><div></div><div class="chess-files">${files}</div><div></div></div><div style="display:grid;grid-template-columns:1fr 1fr;gap:7px;margin-top:9px;"><button class="nb-btn bg-yellow" style="padding:7px;font-size:12.5px;" onclick="undoChess()">Undo</button><button class="nb-btn bg-pink" style="padding:7px;font-size:12.5px;" onclick="resetCurrentGame()">Reset</button></div>`;
    }
    function executeChessMove(sr,sc,r,c) {
      const s = chess; if (!s || s.animating || s.winner !== null) return;
      const piece = s.board[sr][sc], cap = s.board[r][c]; if (!piece) return;
      const flip = (gameMode === 'online' && gMySeat === 1);
      const vsr = flip ? 7 - sr : sr, vsc = flip ? 7 - sc : sc, vr = flip ? 7 - r : r, vc = flip ? 7 - c : c;
      s.animating = true; s.sel = null; s.moves = []; s.justLanded = null; s.hideSq = [sr,sc]; renderChess();
      const layer = document.getElementById('chessAnimLayer');
      const finish = () => {
        if (!chess || activeGame !== 'chess') return;
        s.hideSq = null; s.hist.push(s.board.map(row=>row.slice()));
        let finalP = piece, promoted = false;
        if (piece==='wp'&&r===0){finalP='wq';promoted=true;} else if (piece==='bp'&&r===7){finalP='bq';promoted=true;}
        s.board[r][c] = finalP; s.board[sr][sc] = null; s.last = {sr,sc,r,c}; s.justLanded = [r,c];
        const nextTurn = s.turn==='w'?'b':'w'; s.checkKing = findCheckedKing(s.board, nextTurn);
        if (promoted) playSfx('chessPromote'); else if (cap) playSfx('chessCapture'); else playSfx('chessMove');
        s.animating = false;
        const winIdx = (cap === 'bk') ? 0 : (cap === 'wk' ? 1 : null);
        if (winIdx !== null) s.winner = winIdx; else s.turn = nextTurn;
        renderChess();
        if (gameMode === 'online' && activeGameRoomId) sendGameApi('state', { state: { board: s.board, turn: s.turn==='w'?0:1, last: s.last, checkKing: s.checkKing, winner: winIdx } });
        if (winIdx !== null) { setTimeout(()=>showVictory(winIdx===0?'bubu':'yuki',(seatMapObj()[winIdx]?.name||(winIdx===0?'White':'Black'))+' Wins!','Checkmate!'),360); return; }
        if (s.checkKing) { setTimeout(()=>playSfx('chessCheck'),110); showToast('Check!'); }
        if (gameMode==='bot' && s.turn==='b') { clearTimeout(chessBotTo); chessBotTo = setTimeout(runChessBot,520); }
      };
      if (layer && typeof Element.prototype.animate === 'function') {
        const fly = document.createElement('div'); fly.className = 'c-flying-piece'; fly.style.left = (vsc*12.5)+'%'; fly.style.top = (vsr*12.5)+'%'; fly.innerHTML = chessPieceSVG(piece); layer.appendChild(fly);
        const anim = fly.animate([{transform:'translate(0,0) scale(1)'},{transform:`translate(${(vc-vsc)*50}%,${(vr-vsr)*50-14}%) scale(1.18)`},{transform:`translate(${(vc-vsc)*100}%,${(vr-vsr)*100}%) scale(1)`}],{duration:240,easing:'cubic-bezier(0.22,1,0.36,1)',fill:'forwards'});
        anim.onfinish = finish;
      } else finish();
    }
    function clickChess(r,c) {
      const s = chess; if (!s || s.animating || s.winner !== null) return;
      if (!canPlayTurn(s.turn === 'w' ? 0 : 1)) return showToast('Apni turn ka wait karo!');
      if (s.sel && s.moves.some(x=>x[0]===r&&x[1]===c)) { executeChessMove(s.sel[0],s.sel[1],r,c); return; }
      if (s.board[r][c] && s.board[r][c][0]===s.turn) { s.sel=[r,c]; s.moves=getCMoves(s.board,r,c); playSfx('chessSelect'); } else { s.sel=null; s.moves=[]; }
      renderChess();
    }
    function runChessBot() {
      const s = chess; if (!s || activeGame!=='chess' || s.animating || s.winner!==null || s.turn!=='b') return;
      const all = []; for(let r=0;r<8;r++)for(let c=0;c<8;c++)if(s.board[r][c]&&s.board[r][c][0]==='b')getCMoves(s.board,r,c).forEach(m=>all.push({sr:r,sc:c,r:m[0],c:m[1],cap:s.board[m[0]][m[1]]}));
      if (!all.length) return;
      const caps = all.filter(x=>x.cap); const pick = caps.length ? caps[0] : all[Math.floor(Math.random()*all.length)];
      executeChessMove(pick.sr,pick.sc,pick.r,pick.c);
    }
    function undoChess() { if (!chess||!chess.hist.length||chess.animating||gameMode==='online') return; clearTimeout(chessBotTo); chess.board=chess.hist.pop(); chess.turn=chess.turn==='w'?'b':'w'; chess.sel=null; chess.moves=[]; chess.last=null; chess.winner=null; playSfx('chessUndo'); renderChess(); }

    /* ==================== 3. CARROM ==================== */
    let carromRaf = null, carromBotIv = null, carrom = null, carromPov = 'my', carromLastShotId = 0, activeCarromDrag = null;
    window.addEventListener('mousemove', e => { if (activeCarromDrag) activeCarromDrag.move(e); });
    window.addEventListener('mouseup', () => { if (activeCarromDrag) activeCarromDrag.end(); });
    window.addEventListener('touchmove', e => { if (activeCarromDrag) activeCarromDrag.move(e); }, { passive: false });
    window.addEventListener('touchend', () => { if (activeCarromDrag) activeCarromDrag.end(); });

    function initCarrom() {
      clearInterval(carromBotIv); activeCarromDrag = null;
      document.getElementById('gStage').innerHTML = `<div class="pov-bar"><button class="pov-pill active" id="povMy" onclick="setCarromPov('my')">My POV</button><button class="pov-pill" id="povOpp" onclick="setCarromPov('opp')">Opponent POV (180&deg;)</button></div><div class="carrom-board-box" id="carromBox"><canvas id="carromCanvas" class="hi-canvas" width="800" height="800" style="cursor:crosshair;"></canvas></div><div style="margin-top:9px;"><div style="display:flex;justify-content:space-between;align-items:center;font-size:11.5px;font-weight:800;margin-bottom:4px;"><span>&lt; Slide to Position Striker &gt;</span><button class="nb-pill bg-cream" style="cursor:pointer;font-size:10px;" onclick="resetCurrentGame()">Reset 19</button></div><input type="range" id="carromSlider" class="nb-range" style="background:#FFE2CC;" min="175" max="625" value="400" oninput="onCarromSlider(this.value)" /></div>`;
      const coins = [{x:400,y:400,vx:0,vy:0,r:18,color:'#FF4F9A',type:'queen'}];
      for(let i=0;i<6;i++){const a=(i*Math.PI)/3;coins.push({x:400+Math.cos(a)*38,y:400+Math.sin(a)*38,vx:0,vy:0,r:18,color:i%2===0?'#FFFDF5':'#6D4C41',type:i%2===0?'w':'b'});}
      for(let i=0;i<12;i++){const a=(i*Math.PI)/6;coins.push({x:400+Math.cos(a)*75,y:400+Math.sin(a)*75,vx:0,vy:0,r:18,color:i%2===0?'#FFFDF5':'#6D4C41',type:i%2===0?'w':'b'});}
      carrom = { turn:0, scores:[0,0], coins, striker:{x:400,y:652,vx:0,vy:0,r:24}, dragging:false, dx:400, dy:652, moving:false, scored:false, botAiming:false, botAimX:400, botAimY:148, _beforeShot:null, _shotMeta:null, _remoteFinal:null };
      updateCarromHUD(); bindCarromInputs(); carromLoop();
    }
    function setCarromPov(p){playSfx('pop');carromPov=p;document.getElementById('povMy').classList.toggle('active',p==='my');document.getElementById('povOpp').classList.toggle('active',p==='opp');document.getElementById('carromBox').classList.toggle('rotated',p==='opp');}
    function onCarromSlider(val){if(!carrom||carrom.moving||carrom.botAiming||!canPlayTurn(carrom.turn))return;carrom.striker.x=Number(val);}
    function updateCarromHUD(){
      const sm = seatMapObj();
      const tName = (gameMode==='online'&&sm[carrom.turn]) ? sm[carrom.turn].name : (carrom.turn===0?'BunBun':'Yuki');
      document.getElementById('gTurnPill').innerHTML='<span class="status-dot '+(carrom.botAiming?'thinking':'')+'"></span> '+escHtml(tName.toUpperCase())+"'S TURN";
      renderPlayers([{name:'White Coins',buddy:'bunbun',bg:'bg-pink',sub:carrom.scores[0]+' pts'},{name:'Cocoa Coins',buddy:'yuki',bg:'bg-peach',sub:carrom.scores[1]+' pts'}],carrom.turn);
    }
    function bindCarromInputs(){
      const can=document.getElementById('carromCanvas');
      const getPt=(e)=>{const r=can.getBoundingClientRect(),t=(e.touches&&e.touches[0])?e.touches[0]:(e.changedTouches&&e.changedTouches[0])?e.changedTouches[0]:e;let x=((t.clientX-r.left)/r.width)*800,y=((t.clientY-r.top)/r.height)*800;if(carromPov==='opp'){x=800-x;y=800-y;}return{x,y};};
      const move=(e)=>{if(!carrom||!carrom.dragging)return;const p=getPt(e);carrom.dx=p.x;carrom.dy=p.y;if(e.cancelable)e.preventDefault();};
      const end=()=>{
        if(!carrom||!carrom.dragging)return;
        carrom.dragging=false; activeCarromDrag=null;
        const vx=carrom.striker.x-carrom.dx,vy=carrom.striker.y-carrom.dy,dist=Math.hypot(vx,vy);
        if(dist>22){
          const pwr=Math.min(dist,195)*0.24;
          const svx=(vx/dist)*pwr, svy=(vy/dist)*pwr;
          carrom._beforeShot = carrom.coins.map(c=>({x:c.x,y:c.y,r:c.r,color:c.color,type:c.type}));
          carrom._shotMeta = { id: Date.now(), shooter: myCid, sx: carrom.striker.x, sy: carrom.striker.y, vx: svx, vy: svy };
          carromLastShotId = carrom._shotMeta.id;
          carrom.striker.vx=svx; carrom.striker.vy=svy;
          carrom.moving=true; carrom.scored=false; playSfx('clack');
        }
      };
      const start=(e)=>{
        if(!carrom||carrom.moving||carrom.botAiming)return;
        if(!canPlayTurn(carrom.turn)) return showToast('Apni turn ka wait karo!');
        const p=getPt(e);
        if(Math.hypot(p.x-carrom.striker.x,p.y-carrom.striker.y)<82){
          carrom.dragging=true; carrom.dx=p.x; carrom.dy=p.y;
          activeCarromDrag={move,end};
          if(e.cancelable)e.preventDefault();
        }
      };
      can.addEventListener('mousedown',start);
      can.addEventListener('touchstart',start,{passive:false});
    }
    function triggerCarromBot(){
      if(!carrom||carrom.moving||!carrom.coins.length)return;carrom.botAiming=true;updateCarromHUD();
      const target=carrom.coins[Math.floor(Math.random()*carrom.coins.length)],tx=Math.max(185,Math.min(615,target.x));
      let f=0;clearInterval(carromBotIv);
      carromBotIv=setInterval(()=>{if(!carrom||activeGame!=='carrom'){clearInterval(carromBotIv);return;}f++;if(f<=25)carrom.striker.x+=(tx-carrom.striker.x)*0.16;else if(f<=50){const ang=Math.atan2(target.y-carrom.striker.y,target.x-carrom.striker.x);carrom.botAimX=carrom.striker.x-Math.cos(ang)*110;carrom.botAimY=carrom.striker.y-Math.sin(ang)*110;}else{clearInterval(carromBotIv);carrom.botAiming=false;const ang=Math.atan2(target.y-carrom.striker.y,target.x-carrom.striker.x);carrom.striker.vx=Math.cos(ang)*28;carrom.striker.vy=Math.sin(ang)*28;carrom.moving=true;carrom.scored=false;playSfx('clack');updateCarromHUD();}},28);
    }
    function carromLoop(){
      const can=document.getElementById('carromCanvas');if(!can||activeGame!=='carrom')return;
      const ctx=can.getContext('2d'),s=carrom,pockets=[{x:72,y:72},{x:728,y:72},{x:72,y:728},{x:728,y:728}];
      if(s.moving){
        const bodies=[s.striker].concat(s.coins);let any=false;
        bodies.forEach(b=>{b.x+=b.vx;b.y+=b.vy;b.vx*=0.983;b.vy*=0.983;if(Math.hypot(b.vx,b.vy)<0.16){b.vx=0;b.vy=0;}else any=true;const minB=54+b.r,maxB=746-b.r;if(b.x<minB){b.x=minB;b.vx=Math.abs(b.vx)*0.85;playSfx('clack');}if(b.x>maxB){b.x=maxB;b.vx=-Math.abs(b.vx)*0.85;playSfx('clack');}if(b.y<minB){b.y=minB;b.vy=Math.abs(b.vy)*0.85;playSfx('clack');}if(b.y>maxB){b.y=maxB;b.vy=-Math.abs(b.vy)*0.85;playSfx('clack');}});
        for(let i=0;i<bodies.length;i++)for(let j=i+1;j<bodies.length;j++){const a=bodies[i],b=bodies[j],dx=b.x-a.x,dy=b.y-a.y,dist=Math.hypot(dx,dy),minD=a.r+b.r;if(dist>0&&dist<minD){const nx=dx/dist,ny=dy/dist,ov=(minD-dist)/2;a.x-=nx*ov;a.y-=ny*ov;b.x+=nx*ov;b.y+=ny*ov;const dot=(a.vx-b.vx)*nx+(a.vy-b.vy)*ny;if(dot>0){const imp=dot*0.93;a.vx-=imp*nx;a.vy-=imp*ny;b.vx+=imp*nx;b.vy+=imp*ny;if(dot>2.5)playSfx('clack');}}}
        s.coins=s.coins.filter(c=>{for(let p of pockets)if(Math.hypot(c.x-p.x,c.y-p.y)<38){if(!s._remoteFinal){s.scores[s.turn]+=(c.type==='queen'?3:1);s.scored=true;}playSfx('win');updateCarromHUD();return false;}return true;});
        if(!any){
          s.moving=false;
          if(s._remoteFinal){
            const rf=s._remoteFinal; s._remoteFinal=null;
            s.coins=rf.coins.map(c=>Object.assign({vx:0,vy:0},c)); s.scores=rf.scores||s.scores; s.turn=rf.turn;
            s.striker.x=400; s.striker.y=s.turn===0?652:148;
            const sl=document.getElementById('carromSlider'); if(sl)sl.value=400;
            updateCarromHUD();
          } else {
            const win = !s.coins.length ? (s.scores[0]>=s.scores[1]?0:1) : null;
            if(!s.scored && win===null) s.turn=1-s.turn;
            s.striker.x=400; s.striker.y=s.turn===0?652:148;
            const sl=document.getElementById('carromSlider'); if(sl)sl.value=400;
            updateCarromHUD();
            if(gameMode==='online' && activeGameRoomId && s._shotMeta){
              const finalCoins=s.coins.map(c=>({x:Math.round(c.x*10)/10,y:Math.round(c.y*10)/10,r:c.r,color:c.color,type:c.type}));
              sendGameApi('state',{state:{coins:finalCoins,scores:s.scores,turn:s.turn,winner:win,lastShot:Object.assign({beforeCoins:s._beforeShot},s._shotMeta)}});
              s._shotMeta=null; s._beforeShot=null;
            }
            if(win!==null){showVictory(win===0?'bunbun':'yuki','Carrom Complete!','Score: '+s.scores[0]+' - '+s.scores[1]);return;}
            if(gameMode==='bot'&&s.turn===1)setTimeout(triggerCarromBot,480);
          }
        }
      }
      ctx.fillStyle='#C9895B';ctx.fillRect(0,0,800,800);ctx.fillStyle='#FFF4DC';ctx.strokeStyle='#141414';ctx.lineWidth=6;ctx.fillRect(46,46,708,708);ctx.strokeRect(46,46,708,708);
      ctx.lineWidth=3;[[160,136,480,24],[160,640,480,24],[136,160,24,480],[640,160,24,480]].forEach(b=>ctx.strokeRect(b[0],b[1],b[2],b[3]));
      [[160,148],[640,148],[160,652],[640,652],[148,160],[148,640],[652,160],[652,640]].forEach(c=>{ctx.fillStyle='#FF85B3';ctx.beginPath();ctx.arc(c[0],c[1],13,0,Math.PI*2);ctx.fill();ctx.stroke();});
      ctx.save();ctx.translate(400,400);for(let i=0;i<8;i++){ctx.rotate(Math.PI/4);ctx.fillStyle=i%2===0?'#FFD6E7':'#FF85B3';ctx.beginPath();ctx.ellipse(0,-48,16,36,0,0,Math.PI*2);ctx.fill();ctx.stroke();}ctx.fillStyle='#FFE169';ctx.beginPath();ctx.arc(0,0,22,0,Math.PI*2);ctx.fill();ctx.stroke();ctx.restore();
      pockets.forEach(p=>{ctx.fillStyle='#141414';ctx.beginPath();ctx.arc(p.x,p.y,34,0,Math.PI*2);ctx.fill();});
      if(s.dragging||s.botAiming){const ax=s.dragging?s.dx:s.botAimX,ay=s.dragging?s.dy:s.botAimY,dx=s.striker.x-ax,dy=s.striker.y-ay,dist=Math.min(Math.hypot(dx,dy),195);if(dist>14){ctx.strokeStyle=s.botAiming?'#FFB07C':'#8CE99A';ctx.lineWidth=6;ctx.beginPath();ctx.arc(s.striker.x,s.striker.y,32+dist*0.35,0,Math.PI*2);ctx.stroke();ctx.setLineDash([12,10]);ctx.strokeStyle=s.botAiming?'#E8590C':'#141414';ctx.lineWidth=4;ctx.beginPath();ctx.moveTo(s.striker.x,s.striker.y);ctx.lineTo(s.striker.x+(dx/dist)*320,s.striker.y+(dy/dist)*320);ctx.stroke();ctx.setLineDash([]);}}
      s.coins.forEach(c=>{ctx.fillStyle=c.color;ctx.strokeStyle='#141414';ctx.lineWidth=4;ctx.beginPath();ctx.arc(c.x,c.y,c.r,0,Math.PI*2);ctx.fill();ctx.stroke();});
      ctx.fillStyle='#FF85B3';ctx.strokeStyle='#141414';ctx.lineWidth=4.5;ctx.beginPath();ctx.arc(s.striker.x,s.striker.y,s.striker.r,0,Math.PI*2);ctx.fill();ctx.stroke();
      carromRaf=requestAnimationFrame(carromLoop);
    }

    /* ==================== 4. LUDO ==================== */
    let ludo = null, ludoRaf = null;
    const L_TRACK = [[6,1],[6,2],[6,3],[6,4],[6,5],[5,6],[4,6],[3,6],[2,6],[1,6],[0,6],[0,7],[0,8],[1,8],[2,8],[3,8],[4,8],[5,8],[6,9],[6,10],[6,11],[6,12],[6,13],[6,14],[7,14],[8,14],[8,13],[8,12],[8,11],[8,10],[8,9],[9,8],[10,8],[11,8],[12,8],[13,8],[14,8],[14,7],[14,6],[13,6],[12,6],[11,6],[10,6],[9,6],[8,5],[8,4],[8,3],[8,2],[8,1],[8,0],[7,0],[6,0]];
    const L_LANES = [[[7,1],[7,2],[7,3],[7,4],[7,5]],[[1,7],[2,7],[3,7],[4,7],[5,7]],[[7,13],[7,12],[7,11],[7,10],[7,9]],[[13,7],[12,7],[11,7],[10,7],[9,7]]];
    const L_STARTS = [0,13,26,39], L_SAFE = new Set([0,8,13,21,26,34,39,47]), L_COLS = ['#FF85B3','#8CE99A','#89D4FF','#FFE169'];
    const L_YARDS = [[[1.9,1.9],[4.1,1.9],[1.9,4.1],[4.1,4.1]],[[10.9,1.9],[13.1,1.9],[10.9,4.1],[13.1,4.1]],[[10.9,10.9],[13.1,10.9],[10.9,13.1],[13.1,13.1]],[[1.9,10.9],[4.1,10.9],[1.9,13.1],[4.1,13.1]]];
    function initLudo(){
      ludo={turn:0,dice:null,phase:'roll',rolling:false,animating:false,winner:null,tokens:[[-1,-1,-1,-1],[-1,-1,-1,-1],[-1,-1,-1,-1],[-1,-1,-1,-1]]};
      document.getElementById('gStage').innerHTML=`<canvas id="ludoCanvas" class="hi-canvas" width="900" height="900" style="cursor:pointer;"></canvas><div style="display:flex;gap:8px;align-items:center;margin-top:9px;"><button class="nb-btn bg-pink" id="ludoRollBtn" style="flex:1;" onclick="rollLudo()">ROLL DICE</button><div class="dice-svg-wrap" id="ludoDieWrap">${renderDieSVG(5)}</div><button class="nb-btn bg-cream" style="padding:8px 10px;" onclick="resetCurrentGame()">Reset</button></div>`;
      document.getElementById('ludoCanvas').addEventListener('click',onLudoClick);
      updateLudoHUD(); ludoLoop();
    }
    function updateLudoHUD(){
      const sm = seatMapObj();
      const tName = (gameMode==='online'&&sm[ludo.turn]) ? sm[ludo.turn].name : BUDDIES[ludo.turn].name;
      document.getElementById('gTurnPill').innerHTML='<span class="status-dot"></span> '+escHtml(tName.toUpperCase())+"'S TURN";
      renderPlayers(BUDDIES.map((b,i)=>({name:b.name,buddy:b.id,bg:b.bg,sub:ludo.tokens[i].filter(t=>t===56).length+'/4'})),ludo.turn);
      const dw=document.getElementById('ludoDieWrap'),btn=document.getElementById('ludoRollBtn');
      if(dw){dw.innerHTML=renderDieSVG(ludo.dice||5);dw.className='dice-svg-wrap '+(ludo.rolling?'tumbling':'');}
      if(btn){btn.textContent=ludo.dice?'TAP PAWN ['+ludo.dice+']':'ROLL DICE';btn.disabled=!canPlayTurn(ludo.turn)||ludo.dice!==null||ludo.rolling||ludo.winner!==null;}
    }
    function ludoXY(p,ti,st){if(st===-1)return{x:L_YARDS[p][ti][0]*60,y:L_YARDS[p][ti][1]*60};if(st===56)return{x:450,y:450};const pair=st<=50?L_TRACK[(L_STARTS[p]+st)%52]:L_LANES[p][st-51];return{x:(pair[1]+0.5)*60,y:(pair[0]+0.5)*60};}
    function applyLudoMove(ti){
      const s=ludo, p=s.turn, d=s.dice;
      const nextV = s.tokens[p][ti] === -1 ? 0 : s.tokens[p][ti] + d;
      s.tokens[p][ti] = nextV;
      let cap = false;
      if (nextV >= 0 && nextV <= 50) {
        const gCell = (L_STARTS[p] + nextV) % 52;
        if (!L_SAFE.has(gCell)) {
          for (let op = 0; op < 4; op++) {
            if (op === p) continue;
            s.tokens[op].forEach((ov, oti) => {
              if (ov >= 0 && ov <= 50 && ((L_STARTS[op] + ov) % 52) === gCell) { s.tokens[op][oti] = -1; cap = true; }
            });
          }
        }
      }
      playSfx(cap ? 'chessCapture' : 'hop');
      const win = s.tokens[p].every(x => x === 56) ? p : null;
      s.winner = win;
      const bonus = (d === 6 || cap || nextV === 56) && win === null;
      s.dice = null; s.phase = 'roll';
      if (!bonus && win === null) s.turn = gameMode === 'online' ? nextOnlineSeat(p) : ((p + 1) % 4);
      updateLudoHUD();
      if (gameMode === 'online' && activeGameRoomId) sendGameApi('state', { state: { tokens: s.tokens, dice: null, phase: 'roll', turn: s.turn, winner: win } });
      if (win !== null) { showVictory(BUDDIES[p].id, (seatMapObj()[p]?.name || BUDDIES[p].name) + ' Wins!', 'All 4 pawns home!'); return; }
      if (gameMode === 'bot' && s.turn > 0) setTimeout(rollLudo, 550);
    }
    function onLudoClick(e){
      const s=ludo; if(!s||s.dice===null||s.animating||!canPlayTurn(s.turn)) return;
      const r=e.target.getBoundingClientRect(),mx=((e.clientX-r.left)/r.width)*900,my=((e.clientY-r.top)/r.height)*900;
      let best=-1,bd=62;
      s.tokens[s.turn].forEach((st,ti)=>{if((st===-1&&s.dice===6)||(st>=0&&st+s.dice<=56)){const pt=ludoXY(s.turn,ti,st),d=Math.hypot(mx-pt.x,my-pt.y);if(d<bd){bd=d;best=ti;}}});
      if(best>=0) applyLudoMove(best);
    }
    function rollLudo(){
      const s=ludo; if(!s||s.dice!==null||s.rolling||s.winner!==null) return;
      if(!canPlayTurn(s.turn)) return showToast('Apni turn ka wait karo!');
      s.rolling=true; playSfx('dice'); updateLudoHUD();
      setTimeout(()=>{
        s.rolling=false; s.dice=1+Math.floor(Math.random()*6);
        const valid=s.tokens[s.turn].map((st,i)=>((st===-1&&s.dice===6)||(st>=0&&st+s.dice<=56))?i:-1).filter(i=>i>=0);
        updateLudoHUD();
        if(!valid.length){
          setTimeout(()=>{
            s.dice=null; s.turn=gameMode==='online'?nextOnlineSeat(s.turn):((s.turn+1)%4); updateLudoHUD();
            if(gameMode==='online'&&activeGameRoomId) sendGameApi('state',{state:{tokens:s.tokens,dice:null,phase:'roll',turn:s.turn,winner:null}});
            if(gameMode==='bot'&&s.turn>0) setTimeout(rollLudo,500);
          }, 500);
        } else if (valid.length === 1 || (gameMode === 'bot' && s.turn > 0)) {
          setTimeout(() => applyLudoMove(valid[0]), 380);
        } else if (gameMode === 'online' && activeGameRoomId) {
          sendGameApi('state', { state: { tokens: s.tokens, dice: s.dice, phase: 'move', turn: s.turn, winner: null } });
        }
      }, 360);
    }
    function ludoLoop(){
      const can=document.getElementById('ludoCanvas');if(!can||activeGame!=='ludo')return;
      const ctx=can.getContext('2d'),s=ludo;ctx.fillStyle='#FFFDF5';ctx.fillRect(0,0,900,900);
      for(let r=0;r<15;r++)for(let c=0;c<15;c++){if((r<6&&c<6)||(r<6&&c>8)||(r>8&&c<6)||(r>8&&c>8)||(r>=6&&r<=8&&c>=6&&c<=8))continue;let f='#FFFDF5';if(r===7&&c>0&&c<6)f='#FFD6E7';else if(c===7&&r>0&&r<6)f='#D3F9D8';else if(r===7&&c>8&&c<14)f='#D6F2FF';else if(c===7&&r>8&&r<14)f='#FFF4BD';ctx.fillStyle=f;ctx.fillRect(c*60,r*60,60,60);ctx.strokeStyle='rgba(20,20,20,0.22)';ctx.lineWidth=2;ctx.strokeRect(c*60,r*60,60,60);}
      [[0,0,'#FF85B3',L_YARDS[0]],[540,0,'#8CE99A',L_YARDS[1]],[540,540,'#89D4FF',L_YARDS[2]],[0,540,'#FFE169',L_YARDS[3]]].forEach(y=>{ctx.fillStyle=y[2];ctx.strokeStyle='#141414';ctx.lineWidth=4;ctx.fillRect(y[0],y[1],360,360);ctx.strokeRect(y[0],y[1],360,360);ctx.fillStyle='#FFFDF5';rRect(ctx,y[0]+36,y[1]+36,288,288,32);ctx.fill();ctx.stroke();y[3].forEach(pt=>{ctx.fillStyle=y[2];ctx.globalAlpha=0.25;ctx.beginPath();ctx.arc(pt[0]*60,pt[1]*60,34,0,Math.PI*2);ctx.fill();ctx.globalAlpha=1;ctx.beginPath();ctx.arc(pt[0]*60,pt[1]*60,34,0,Math.PI*2);ctx.stroke();});});
      [[[360,360],[360,540],[450,450],'#FF85B3'],[[360,360],[540,360],[450,450],'#8CE99A'],[[540,360],[540,540],[450,450],'#89D4FF'],[[360,540],[540,540],[450,450],'#FFE169']].forEach(t=>{ctx.fillStyle=t[3];ctx.strokeStyle='#141414';ctx.lineWidth=3.5;ctx.beginPath();ctx.moveTo(t[0][0],t[0][1]);ctx.lineTo(t[1][0],t[1][1]);ctx.lineTo(t[2][0],t[2][1]);ctx.closePath();ctx.fill();ctx.stroke();});
      s.tokens.forEach((arr,p)=>arr.forEach((st,ti)=>{const pt=ludoXY(p,ti,st);const hi=s.dice!==null&&p===s.turn&&((st===-1&&s.dice===6)||(st>=0&&st+s.dice<=56));ctx.fillStyle=L_COLS[p];ctx.strokeStyle='#141414';ctx.lineWidth=hi?5.5:3.5;ctx.beginPath();ctx.arc(pt.x,pt.y,hi?22:18,0,Math.PI*2);ctx.fill();ctx.stroke();ctx.fillStyle='#141414';ctx.beginPath();ctx.arc(pt.x-5,pt.y-3,2.2,0,Math.PI*2);ctx.arc(pt.x+5,pt.y-3,2.2,0,Math.PI*2);ctx.fill();}));
      ludoRaf=requestAnimationFrame(ludoLoop);
    }

    /* ==================== 5. MEMORY MATCH ==================== */
    let mem = null;
    const MEM_KEYS = ['popcorn','bow','bunny','cat','bear','duck','sparkleHeart','trophy'];
    function initMemory(){const deck=MEM_KEYS.concat(MEM_KEYS).sort(()=>Math.random()-0.5).map((k,i)=>({id:i,key:k,flipped:false,matched:false}));mem={cards:deck,open:[],lock:false,turn:0,scores:[0,0]};renderMemory();}
    function renderMemory(){
      const sm = seatMapObj();
      const tName = (gameMode==='online'&&sm[mem.turn]) ? sm[mem.turn].name : (mem.turn===0?'Pippin':'Yuki');
      document.getElementById('gTurnPill').innerHTML='<span class="status-dot"></span> '+escHtml(tName.toUpperCase())+"'S TURN";
      renderPlayers([{name:'Pippin',buddy:'pippin',bg:'bg-sky',sub:mem.scores[0]+' pairs'},{name:'Yuki',buddy:'yuki',bg:'bg-pink',sub:mem.scores[1]+' pairs'}],mem.turn);
      document.getElementById('gStage').innerHTML=`<div class="mem-grid">${mem.cards.map((c,i)=>`<div class="mem-card ${c.flipped?'flipped':''} ${c.matched?'matched':''}" id="mc-${i}" onclick="flipMem(${i})"><div class="mem-inner"><div class="mem-face mem-back">${STICKERS.star(24)}</div><div class="mem-face mem-front">${STICKERS[c.key](36)}</div></div></div>`).join('')}</div><button class="nb-btn bg-yellow" style="width:100%;margin-top:9px;" onclick="resetCurrentGame()">Shuffle Cards</button>`;
    }
    function flipMem(i){
      const s=mem; if(s.lock||s.cards[i].flipped||s.cards[i].matched) return;
      if(!canPlayTurn(s.turn)) return showToast('Apni turn ka wait karo!');
      s.cards[i].flipped=true; s.open.push(i); playSfx('flip');
      const el=document.getElementById('mc-'+i); if(el)el.classList.add('flipped');
      if(s.open.length===1 && gameMode==='online' && activeGameRoomId) {
        sendGameApi('state',{state:{cards:s.cards.map(c=>({id:c.id,key:c.key,matched:c.matched})),open:s.open,turn:s.turn,scores:s.scores,winner:null}});
      }
      if(s.open.length===2){
        s.lock=true; const a=s.open[0],b=s.open[1];
        if(s.cards[a].key===s.cards[b].key){
          setTimeout(()=>{
            s.cards[a].matched=true; s.cards[b].matched=true; s.scores[s.turn]++; s.open=[]; s.lock=false; playSfx('match'); renderMemory();
            const win=s.cards.every(c=>c.matched)?(s.scores[0]>=s.scores[1]?0:1):null;
            if(gameMode==='online'&&activeGameRoomId) sendGameApi('state',{state:{cards:s.cards.map(c=>({id:c.id,key:c.key,matched:c.matched})),open:[],turn:s.turn,scores:s.scores,winner:win}});
            if(win!==null) showVictory(win===0?'pippin':'yuki','All Matched!','Score: '+s.scores[0]+' - '+s.scores[1]);
          },360);
        } else {
          setTimeout(()=>{
            document.getElementById('mc-'+a)?.classList.add('shake'); document.getElementById('mc-'+b)?.classList.add('shake');
            setTimeout(()=>{
              s.cards[a].flipped=false; s.cards[b].flipped=false; s.open=[]; s.turn=1-s.turn; s.lock=false; renderMemory();
              if(gameMode==='online'&&activeGameRoomId) sendGameApi('state',{state:{cards:s.cards.map(c=>({id:c.id,key:c.key,matched:c.matched})),open:[],turn:s.turn,scores:s.scores,winner:null}});
              if(gameMode==='bot'&&s.turn===1) setTimeout(runMemBot,500);
            },420);
          },420);
        }
      }
    }
    function runMemBot(){const avail=mem.cards.map((c,i)=>(!c.flipped&&!c.matched)?i:-1).filter(i=>i>=0);if(avail.length<2)return;const a=avail[Math.floor(Math.random()*avail.length)];flipMem(a);setTimeout(()=>{const rest=avail.filter(x=>x!==a);flipMem(rest[Math.floor(Math.random()*rest.length)]);},480);}

    /* ==================== 6. TIC-TAC-TOE ==================== */
    let ttt = { board:Array(9).fill(null), turn:'bow', scores:{bow:0,heart:0}, round:1, winLine:null };
    function initTTT(){ttt.board=Array(9).fill(null);ttt.turn='bow';ttt.winLine=null;renderTTT();}
    function renderTTT(){
      const s=ttt, tIdx=s.turn==='bow'?0:1;
      document.getElementById('gTurnPill').innerHTML='<span class="status-dot"></span> ROUND '+s.round;
      renderPlayers([{name:'Pink Bow',buddy:'mimi',bg:'bg-pink',sub:'Score: '+s.scores.bow},{name:'Choco Heart',buddy:'yuki',bg:'bg-sky',sub:'Score: '+s.scores.heart}],tIdx);
      let lineSvg='';
      if(Array.isArray(s.winLine)){const pt=(i)=>({x:(i%3)*100+50,y:Math.floor(i/3)*100+50});const a=pt(s.winLine[0]),b=pt(s.winLine[2]);lineSvg=`<svg class="ttt-strike" viewBox="0 0 300 300"><line class="ttt-line" x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}"/></svg>`;}
      document.getElementById('gStage').innerHTML=`<div class="ttt-wrap"><div class="ttt-grid">${s.board.map((v,i)=>`<div class="ttt-cell" onclick="playTTT(${i})">${v==='bow'?'<div class="ttt-pop">'+STICKERS.bow(50)+'</div>':v==='heart'?'<div class="ttt-pop">'+STICKERS.chocoheart(48)+'</div>':''}</div>`).join('')}</div>${lineSvg}</div>${s.winLine?'<div class="nb-pill bg-yellow" style="width:100%;justify-content:center;padding:7px;font-size:14px;margin-top:9px;">'+(s.winLine==='draw'?"IT'S A DRAW!":(s.turn==='bow'?'BOW WINS!':'HEART WINS!'))+'</div>':''}<button class="nb-btn bg-pink" style="width:100%;margin-top:9px;" onclick="resetCurrentGame()">PLAY AGAIN</button>`;
    }
    function playTTT(i){
      const s=ttt; if(s.board[i]||s.winLine) return;
      const tIdx=s.turn==='bow'?0:1;
      if(!canPlayTurn(tIdx)) return showToast('Apni turn ka wait karo!');
      s.board[i]=s.turn; playSfx('pop');
      const lines=[[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]];
      for(let l of lines){
        if(s.board[l[0]]&&s.board[l[0]]===s.board[l[1]]&&s.board[l[0]]===s.board[l[2]]){
          s.winLine=l; s.scores[s.turn]++; renderTTT();
          if(gameMode==='online'&&activeGameRoomId) sendGameApi('state',{state:{board:s.board,turn:tIdx,winLine:l,winner:tIdx,round:s.round,scores:[s.scores.bow,s.scores.heart]}});
          setTimeout(()=>showVictory(tIdx===0?'mimi':'yuki',(seatMapObj()[tIdx]?.name||(tIdx===0?'Bow':'Heart'))+' Wins!','Round '+s.round+' Victory!'),420);
          return;
        }
      }
      if(s.board.every(Boolean)){
        s.winLine='draw'; renderTTT();
        if(gameMode==='online'&&activeGameRoomId) sendGameApi('state',{state:{board:s.board,turn:tIdx,winLine:'draw',winner:-1,round:s.round,scores:[s.scores.bow,s.scores.heart]}});
        return;
      }
      s.turn=s.turn==='bow'?'heart':'bow'; renderTTT();
      if(gameMode==='online'&&activeGameRoomId) sendGameApi('state',{state:{board:s.board,turn:s.turn==='bow'?0:1,winLine:null,winner:null,round:s.round,scores:[s.scores.bow,s.scores.heart]}});
      if(gameMode==='bot'&&s.turn==='heart') setTimeout(()=>{const open=s.board.map((v,idx)=>v?-1:idx).filter(idx=>idx>=0);if(open.length)playTTT(open[Math.floor(Math.random()*open.length)]);},420);
    }

    // ==================== NATIVE VIDEO SYNC BINDINGS & BOOTSTRAP ====================
    function bindWatchVideoEvents() {
      const vid = document.getElementById('realVideo');
      const sel = document.getElementById('audioSelect');

      vid.addEventListener('seeking', () => {
        if (isWatchRemoteLocked()) { lockWatchRemote(1500); return; }
        if (!watchJoined || !wVideoReady) return;
        if (!wLocalScrub) {
          const hadPause = wPauseTimer !== null;
          if (hadPause) { clearTimeout(wPauseTimer); wPauseTimer = null; }
          wIntendedPlay = hadPause || !vid.paused;
          wLocalScrub = true;
        }
        markWatchLocal();
      });

      vid.addEventListener('waiting', () => {
        if (wRemoteSeekActive || isWatchRemoteLocked()) lockWatchRemote(1500);
      });

      vid.addEventListener('seeked', () => {
        if (wRemoteSeekActive) { wRemoteSeekActive = false; lockWatchRemote(800); return; }
        if (!watchJoined || !wVideoReady || isWatchRemoteLocked()) return;
        clearTimeout(wPauseTimer); wPauseTimer = null;
        clearTimeout(wSeekTimer); markWatchLocal();
        wSeekTimer = setTimeout(() => {
          wSeekTimer = null;
          const shouldPlay = wIntendedPlay || !vid.paused;
          wLocalScrub = false;
          if (shouldPlay && vid.paused) { lockWatchRemote(500); vid.play().catch(() => {}); }
          postWatchAction('seek', { position: vid.currentTime, playing: shouldPlay });
        }, 240);
      });

      vid.addEventListener('play', () => {
        document.getElementById('playBtn').textContent = 'PAUSE';
        clearTimeout(wPauseTimer); wPauseTimer = null;
        if (!watchJoined || !wVideoReady || isWatchRemoteLocked() || wLocalScrub || vid.seeking) return;
        postWatchAction('play', { position: vid.currentTime });
      });

      vid.addEventListener('pause', () => {
        document.getElementById('playBtn').textContent = 'PLAY';
        if (!watchJoined || !wVideoReady || isWatchRemoteLocked() || wLocalScrub || vid.seeking) return;
        clearTimeout(wPauseTimer);
        wPauseTimer = setTimeout(() => {
          wPauseTimer = null;
          if (!vid.paused || vid.seeking || wLocalScrub || isWatchRemoteLocked()) return;
          postWatchAction('pause', { position: vid.currentTime });
        }, 280);
      });

      vid.addEventListener('timeupdate', () => {
        document.getElementById('vidTime').textContent = fmtTime(vid.currentTime) + ' / ' + fmtTime(vid.duration);
      });

      sel.addEventListener('change', async () => {
        if (wAudioReloading || !currentRoom) return;
        const idx = Number(sel.value);
        wAudioReloading = true; sel.disabled = true;
        showToast('Switching audio (5-12s)...');
        try {
          const res = await fetch('/api/audio/' + encodeURIComponent(currentRoom.id), {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ index: idx, actor: userName || 'Bestie' })
          });
          const out = await res.json();
          if (res.ok && out.ok) {
            wLastSeq = Math.max(wLastSeq, out.seq || wLastSeq);
            reloadWatchAudio(out.audio_index, out.audio_ver, out.position ?? vid.currentTime, out.playing ?? !vid.paused, out.label);
          } else {
            showToast(out.error || 'Audio switch failed');
            sel.value = String(wAudioIdx); wAudioReloading = false;
          }
        } catch (e) {
          showToast('Audio switch error');
          sel.value = String(wAudioIdx); wAudioReloading = false;
        } finally { sel.disabled = false; }
      });
    }

    document.addEventListener('visibilitychange', () => {
      if (document.hidden) return;
      if (watchJoined) pollWatchSync(false);
      else if (activeGameRoomId) pollGameApi();
      else fetchBackendRooms(false);
    });

    const onLeavePage = () => {
      if (watchJoined && currentRoom) {
        const b = JSON.stringify({ cid: myCid, name: userName || 'Bestie', action: 'leave' });
        navigator.sendBeacon('/api/sync/' + encodeURIComponent(currentRoom.id), new Blob([b], { type: 'application/json' }));
      }
      if (activeGameRoomId) {
        const b = JSON.stringify({ cid: myCid, name: userName || 'Bestie', action: 'leave' });
        navigator.sendBeacon('/api/games/' + encodeURIComponent(activeGameRoomId) + '/sync', new Blob([b], { type: 'application/json' }));
      }
      if (voice.channel) {
        const b = JSON.stringify({ cid: myCid, name: userName || 'Bestie', action: 'leave' });
        navigator.sendBeacon('/api/rtc/' + encodeURIComponent(voice.channel), new Blob([b], { type: 'application/json' }));
      }
    };
    window.addEventListener('pagehide', onLeavePage);
    window.addEventListener('beforeunload', onLeavePage);

    window.onload = async function () {
      if (localStorage.getItem('zubi_dim') === '1') document.documentElement.setAttribute('data-theme', 'dim');

      document.getElementById('hdrBow').innerHTML = STICKERS.bow(28);
      document.getElementById('rmBowIcon').innerHTML = STICKERS.bow(22);
      document.getElementById('gBowIcon').innerHTML = STICKERS.bow(22);
      document.getElementById('heroStarMini').innerHTML = STICKERS.star(15);
      document.getElementById('heroFoot').innerHTML = renderBuddySVG('mimi',{size:24,faceOnly:true}) + ' ' + renderBuddySVG('yuki',{size:24,faceOnly:true}) + ' <span>Mimi, Yuki &amp; besties ready</span> ' + STICKERS.popcorn(20);
      document.getElementById('secTicketIcon').innerHTML = ICONS.ticket;

      document.getElementById('lampBtn').innerHTML = ICONS.lamp;
      document.getElementById('sndBtn').innerHTML = muted ? ICONS.soundOff : ICONS.soundOn;
      document.getElementById('wBackBtn').innerHTML = ICONS.back;
      document.getElementById('gBackBtn').innerHTML = ICONS.back;
      document.getElementById('wLampBtn').innerHTML = ICONS.lamp;
      document.getElementById('wInvBtn').innerHTML = ICONS.invite;
      document.getElementById('wSyncBtn').innerHTML = ICONS.sync;
      document.getElementById('wChatStkBtn').innerHTML = STICKERS.star(19);
      document.getElementById('wChatSendBtn').innerHTML = ICONS.send;
      document.getElementById('gChatSendBtn').innerHTML = ICONS.send;
      updateVoiceButtons();

      document.getElementById('icoNavHome').innerHTML = ICONS.home;
      document.getElementById('icoNavRooms').innerHTML = ICONS.rooms;
      document.getElementById('icoNavGames').innerHTML = ICONS.games;

      buildStickerDock('watchDockWrap', 'watchStickersLayer', 'watch');
      buildStickerDock('gameDockWrap', 'gameStickersLayer', 'game');

      document.getElementById('art-ludo').innerHTML = renderBuddySVG('mimi',{size:62}) + renderDieSVG(6);
      document.getElementById('art-chess').innerHTML = renderBuddySVG('yuki',{size:66,crown:true});
      document.getElementById('art-carrom').innerHTML = renderBuddySVG('bunbun',{size:66});
      document.getElementById('art-snakes').innerHTML = '<svg width="74" height="72" viewBox="0 0 80 80"><path d="M22 68C6 46 38 30 22 14" stroke="#141414" stroke-width="14" stroke-linecap="round" fill="none"/><path d="M22 68C6 46 38 30 22 14" stroke="#22C55E" stroke-width="9" stroke-linecap="round" fill="none"/><circle cx="22" cy="14" r="9" fill="#86EFAC" stroke="#141414" stroke-width="2.6"/><line x1="56" y1="68" x2="64" y2="16" stroke="#141414" stroke-width="7" stroke-linecap="round"/><line x1="42" y1="68" x2="50" y2="16" stroke="#141414" stroke-width="7" stroke-linecap="round"/></svg>';
      document.getElementById('art-memory').innerHTML = renderBuddySVG('pippin',{size:54}) + STICKERS.star(34);
      document.getElementById('art-ttt').innerHTML = STICKERS.bow(44) + STICKERS.chocoheart(42);

      bindWatchVideoEvents();
      renderHeroBanner();
      await fetchBackendRooms(true);
      setInterval(() => fetchBackendRooms(false), 2500);
      setInterval(() => {
        if (document.getElementById('screen-games').classList.contains('active')) fetchActiveGames(false);
      }, 3500);

      if (INIT_MODE === 'room' && INIT_ID) openJoinView(INIT_ID);
      else if (INIT_MODE === 'games') switchTab('games');
      else if (INIT_MODE === 'game' && INIT_ID) {
        try {
          const r = await fetch('/api/games/' + encodeURIComponent(INIT_ID) + '/sync?cid=' + myCid, { cache: 'no-store' });
          if (r.ok) { const d = await r.json(); openGame(d.type || 'ludo', INIT_ID); }
          else switchTab('games');
        } catch (e) { switchTab('games'); }
      }
    };
  </script>
</body>
</html>
"""