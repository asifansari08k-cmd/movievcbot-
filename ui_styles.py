# Zubi Neo-Brutalist CSS & Animations

CSS_CODE = r"""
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
"""