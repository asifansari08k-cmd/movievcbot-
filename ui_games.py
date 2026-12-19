JS_GAMES = r"""
    let gamePollTimer = null, gLastSeq = -1, gLastMsg = 0, gLastReact = 0, gSending = false;
    let gPlayers = [], gMySeat = -1, gAnimGen = 0, gRoomGone = false, gLastVictorySeq = -1;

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
      gAnimGen += 1; gRoomGone = false; gLastSeq = -1; gLastMsg = 0; gLastReact = 0; gLastVictorySeq = -1;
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
      refreshActiveGameHUD();
    }

    function resetCurrentGame() {
      gAnimGen += 1; gLastVictorySeq = -1;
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
        handleGameSyncData(d, isMove && !d.stale);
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
        else if (res.ok) handleGameSyncData(await res.json(), false);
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

    function handleGameSyncData(d, isSelfMove) {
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
        if (gameMode === 'online' && !isSelfMove) applyRemoteGameState(d.state, first);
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

    function maybeShowRemoteWin(buddyId, title, sub) {
      if (gLastVictorySeq === gLastSeq) return;
      gLastVictorySeq = gLastSeq;
      showVictory(buddyId, title, sub);
    }

    function applyRemoteGameState(st, first) {
      if (activeGame === 'ttt' && st.board) {
        ttt.board = st.board; ttt.turn = st.turn === 0 ? 'bow' : 'heart'; ttt.winLine = st.winLine;
        ttt.round = st.round || 1;
        if (st.scores) ttt.scores = { bow: st.scores[0] || 0, heart: st.scores[1] || 0 };
        renderTTT();
        if (!first && Array.isArray(st.winLine)) maybeShowRemoteWin(st.winner === 0 ? 'mimi' : 'yuki', (seatMapObj()[st.winner]?.name || 'Winner') + ' Wins!', 'Round ' + ttt.round);
      } else if (activeGame === 'memory' && st.cards && mem) {
        mem.cards = st.cards.map(c => ({ id: c.id, key: c.key, flipped: c.matched || (st.open || []).includes(c.id), matched: c.matched }));
        mem.open = st.open || []; mem.turn = st.turn || 0; mem.lock = false;
        if (st.scores) mem.scores = st.scores;
        renderMemory();
        if (!first && mem.cards.every(c => c.matched)) maybeShowRemoteWin('pippin', 'All Matched!', 'Score: ' + mem.scores[0] + ' - ' + mem.scores[1]);
      } else if (activeGame === 'snakes' && snl && st.positions) {
        snl.pos = st.positions; snl.dice = st.dice || 1; snl.turn = st.turn || 0; snl.winner = st.winner ?? null;
        positionSnlPawns(); updateSnlHUD();
        if (!first && snl.winner !== null) maybeShowRemoteWin(BUDDIES[snl.winner % 4].id, (seatMapObj()[snl.winner]?.name || BUDDIES[snl.winner % 4].name) + ' Wins!', 'First to Tile 100!');
      } else if (activeGame === 'ludo' && ludo && st.tokens) {
        ludo.tokens = st.tokens; ludo.dice = st.dice; ludo.phase = st.phase || 'roll'; ludo.turn = st.turn || 0; ludo.winner = st.winner ?? null;
        updateLudoHUD();
        if (!first && ludo.winner !== null) maybeShowRemoteWin(BUDDIES[ludo.winner % 4].id, (seatMapObj()[ludo.winner]?.name || BUDDIES[ludo.winner % 4].name) + ' Wins!', 'All 4 pawns home!');
      } else if (activeGame === 'chess' && chess && st.board) {
        chess.board = st.board; chess.turn = st.turn === 0 ? 'w' : 'b'; chess.last = st.last || null;
        chess.checkKing = st.checkKing || null; chess.winner = st.winner ?? null; chess.sel = null; chess.moves = [];
        renderChess();
        if (!first && chess.winner !== null) maybeShowRemoteWin(chess.winner === 0 ? 'bubu' : 'yuki', (seatMapObj()[chess.winner]?.name || 'Winner') + ' Wins!', 'Checkmate!');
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
    function spawnChessCaptureBurst(vr, vc) {
      const layer = document.getElementById('chessAnimLayer');
      if (!layer) return;
      const burst = document.createElement('div');
      burst.className = 'c-cap-burst';
      burst.style.left = (vc * 12.5) + '%';
      burst.style.top = (vr * 12.5) + '%';
      burst.innerHTML = '<div class="c-cap-ring"></div>';
      layer.appendChild(burst);
      setTimeout(() => burst.remove(), 400);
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
        if (cap) spawnChessCaptureBurst(vr, vc);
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
    window.addEventListener('touchcancel', () => { if (activeCarromDrag) activeCarromDrag.end(); });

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

    /* ==================== LIFECYCLE & BOOTSTRAP ==================== */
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
"""