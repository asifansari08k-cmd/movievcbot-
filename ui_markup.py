# Zubi HTML Body — Saare Screens, Player, Games Arcade aur Modals (Zero Dummy Data)

BODY_HTML = r"""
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

    <!-- 4. DARK WATCH ROOM -->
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
"""