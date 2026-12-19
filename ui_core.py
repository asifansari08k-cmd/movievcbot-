JS_CORE = r"""
    const INIT_MODE = "__INIT_MODE__";
    const INIT_ID = "__INIT_ID__";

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

    let rooms = [];
    let lastRoomsHash = '';
    let activeGamesCache = [];
    let lastGamesHash = '';
    let pendingRoomId = null, currentRoom = null;
    let activeGame = null, activeGameRoomId = null;
    let gameMode = 'online';
    let modMode = 'file', rmMode = 'file', modFile = null, rmFile = null, isUploading = false;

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
"""