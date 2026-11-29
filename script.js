/* TextTone – plain JavaScript. The page content lives in index.html; this file only adds behaviour. */
"use strict";

/* ---------- helpers ---------- */
const $ = (q, el = document) => el.querySelector(q);
const $$ = (q, el = document) => [...el.querySelectorAll(q)];
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const load = (k, d) => { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } };
const save = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} };
const root = document.documentElement;
let ENERGY = 0; // speech "beat", read by the visual effects

/* ---------- 1. split text into animated pieces (text stays in the HTML) ---------- */
$$("[data-split=letters]").forEach(el => {
  const txt = el.textContent.trim();
  el.setAttribute("aria-label", txt);
  el.textContent = "";
  txt.split(" ").forEach((w, wi) => {
    const ws = document.createElement("span");
    ws.className = "word"; ws.style.setProperty("--i", wi); ws.setAttribute("aria-hidden", "true");
    [...w].forEach(c => { const l = document.createElement("span"); l.className = "ltr"; l.textContent = c; ws.appendChild(l); });
    el.appendChild(ws);
  });
});
$$("[data-split=chars]").forEach(el => {
  const txt = el.textContent.trim();
  el.setAttribute("aria-label", txt);
  el.textContent = "";
  [...txt].forEach(c => { const l = document.createElement("span"); l.className = "ltr"; l.setAttribute("aria-hidden", "true"); l.textContent = c; el.appendChild(l); });
});
$$("[data-scatter]").forEach(el => {
  const txt = el.textContent.trim();
  el.textContent = "";
  [...txt].forEach((c, i) => {
    const s = document.createElement("span");
    s.textContent = c === " " ? "\u00a0" : c;
    s.style.setProperty("--rx", Math.round(Math.sin(i * 12.9) * 260) + "px");
    s.style.setProperty("--ry", Math.round(Math.cos(i * 7.3) * 170) + "px");
    s.style.setProperty("--rr", Math.round(Math.sin(i * 3.1) * 90) + "deg");
    el.appendChild(s);
  });
});
$$("[data-bars]").forEach(el => {
  const n = +el.dataset.bars, min = +el.dataset.min, amp = +el.dataset.amp, k = +el.dataset.k;
  for (let i = 0; i < n; i++) {
    const b = document.createElement("i");
    b.style.setProperty("--h", (min + Math.abs(Math.sin(i * k)) * amp) + "%");
    if ("anim" in el.dataset) { b.style.animationDelay = (i % 9) * -140 + "ms"; b.style.animationDuration = 900 + (i % 5) * 160 + "ms"; }
    el.appendChild(b);
  }
});
$$("[data-repeat]").forEach(el => { el.textContent = el.textContent.repeat(+el.dataset.repeat); });

/* ---------- 2. loader ---------- */
(function loader() {
  const n = $(".ld-n"), bar = $(".ld-bar i"), ld = $(".loader"), t0 = performance.now();
  const step = t => {
    const k = Math.min(1, (t - t0) / 1500), e = 1 - Math.pow(1 - k, 3);
    n.textContent = Math.round(e * 100); bar.style.width = e * 100 + "%";
    if (k < 1) requestAnimationFrame(step);
    else {
      ld.classList.add("done"); document.body.classList.remove("loading"); document.body.classList.add("ready");
      setTimeout(() => { ld.style.display = "none"; }, 1200);
    }
  };
  requestAnimationFrame(step);
})();

/* ---------- 3. visual effects: cursor, particles, scroll animations ---------- */
(function effects() {
  const ring = $(".cursor"), field = $(".field"), fx = field.getContext("2d"), vc = $(".viz").getContext("2d"), sk = $(".sparkles"), sx = sk.getContext("2d");
  const story = $(".story"), hs = $(".hs"), track = $(".htrack"), mani = $(".mani");
  const words = $$(".mw"), cards = $$(".scard"), letters = $$(".ltr");
  const reduce = matchMedia("(prefers-reduced-motion:reduce)").matches;
  let tx = innerWidth / 2, ty = innerHeight / 3, cx = tx, cy = ty, W, H, P = [], t = 0, lastY = scrollY, vel = 0;

  const resizeField = () => {
    W = field.width = innerWidth; H = field.height = innerHeight;
    P = Array.from({ length: Math.min(90, Math.floor(W * H / 16000)) }, () => ({ x: Math.random() * W, y: Math.random() * H, vx: (Math.random() - .5) * .4, vy: (Math.random() - .5) * .4 }));
  };
  const layout = () => { resizeField(); if (hs && track) hs.style.height = (track.scrollWidth - innerWidth + innerHeight) + "px"; };

  // sparkle engine: tiny glowing stars shed by the cursor ring
  const SP = [], dprS = Math.min(2, devicePixelRatio || 1);
  const sizeSparkles = () => { sk.width = innerWidth * dprS; sk.height = innerHeight * dprS; sx.setTransform(dprS, 0, 0, dprS, 0, 0); };
  sizeSparkles(); addEventListener("resize", sizeSparkles);
  const PAL = { dark: ["#7ff5e6", "#ff7fa8", "#ffe08a", "#b9afff", "#ffffff"], light: ["#0b8f83", "#e0336f", "#e59a00", "#5b4cf0", "#1a2233"] };
  let pvx = 0, pvy = 0;
  function emit(x, y, n, spd, burst) {
    if (reduce) return;
    const pal = PAL[root.dataset.theme === "light" ? "light" : "dark"];
    for (let i = 0; i < n; i++) {
      const a = Math.random() * 6.283, v = (burst ? 1.4 + Math.random() * 3.6 : .15 + Math.random() * .8) * spd;
      SP.push({ x: x + (Math.random() - .5) * 10, y: y + (Math.random() - .5) * 10, vx: Math.cos(a) * v + pvx * .12, vy: Math.sin(a) * v + pvy * .12 - .15,
        life: 0, max: .55 + Math.random() * .75, s: 1.6 + Math.random() * 3.6, rot: Math.random() * 3.14, vr: (Math.random() - .5) * .22,
        c: pal[(Math.random() * pal.length) | 0], star: Math.random() < .68 });
    }
    if (SP.length > 220) SP.splice(0, SP.length - 220);
  }
  function drawSparkles() {
    sx.clearRect(0, 0, innerWidth, innerHeight);
    const light = root.dataset.theme === "light";
    sx.globalCompositeOperation = light ? "source-over" : "lighter";
    for (let i = SP.length - 1; i >= 0; i--) {
      const p = SP[i]; p.life += 1 / 60; const k = p.life / p.max;
      if (k >= 1) { SP.splice(i, 1); continue; }
      p.vx *= .97; p.vy = p.vy * .97 + .018; p.x += p.vx; p.y += p.vy; p.rot += p.vr;
      const tw = .65 + .35 * Math.sin(p.life * 28 + p.rot * 5), a = Math.pow(1 - k, 1.2) * tw, s = p.s * (1 - k * .55);
      sx.globalAlpha = a; sx.fillStyle = p.c;
      if (p.star) {
        const L = s * 2.1; sx.save(); sx.translate(p.x, p.y); sx.rotate(p.rot);
        if (!light) { sx.shadowColor = p.c; sx.shadowBlur = 9; }
        sx.beginPath(); sx.moveTo(0, -L); sx.quadraticCurveTo(0, 0, L, 0); sx.quadraticCurveTo(0, 0, 0, L); sx.quadraticCurveTo(0, 0, -L, 0); sx.quadraticCurveTo(0, 0, 0, -L); sx.fill(); sx.restore();
      } else { sx.beginPath(); sx.arc(p.x, p.y, s * .5, 0, 6.283); sx.fill(); }
    }
    sx.globalAlpha = 1; sx.globalCompositeOperation = "source-over";
  }

  // mouse: spotlight, card glow, 3D tilt, magnetic buttons, cursor ring
  addEventListener("mousemove", e => {
    tx = e.clientX; ty = e.clientY; ring.classList.add("on");
    root.style.setProperty("--mx", tx + "px"); root.style.setProperty("--my", ty + "px");
    root.style.setProperty("--px", (tx / innerWidth - .5) * 2); root.style.setProperty("--py", (ty / innerHeight - .5) * 2);
    const el = e.target.closest ? e.target : null, c = el && el.closest(".card");
    if (c) { const r = c.getBoundingClientRect(); c.style.setProperty("--x", e.clientX - r.left + "px"); c.style.setProperty("--y", e.clientY - r.top + "px"); }
    const tl = el && el.closest(".tilt");
    if (tl) { const r = tl.getBoundingClientRect(); tl.style.setProperty("--ry", ((e.clientX - r.left) / r.width - .5) * 12 + "deg"); tl.style.setProperty("--rx", -((e.clientY - r.top) / r.height - .5) * 12 + "deg"); }
    $$(".mag").forEach(d => {
      const r = d.getBoundingClientRect(); if (r.bottom < 0 || r.top > innerHeight) return;
      const dx = e.clientX - (r.left + r.width / 2), dy = e.clientY - (r.top + r.height / 2);
      d.style.transform = Math.hypot(dx, dy) < 110 + r.width / 2 ? `translate(${dx * .25}px,${dy * .25}px)` : "";
    });
    const overRope = !!(el && el.closest(".rope-grab"));
    ring.classList.toggle("grab", overRope);
    ring.classList.toggle("hot", !overRope && !!(el && el.closest("button,a,select,input,textarea,.tab,.chip")));
  });
  document.addEventListener("mouseleave", () => ring.classList.remove("on"));
  addEventListener("mousedown", () => ring.classList.add("down")); addEventListener("mouseup", () => ring.classList.remove("down"));
  addEventListener("click", e => {
    ENERGY = 1; emit(e.clientX, e.clientY, 16, 1, true);
    const r = document.createElement("i"); r.className = "rip"; r.style.left = e.clientX + "px"; r.style.top = e.clientY + "px";
    document.body.appendChild(r); setTimeout(() => r.remove(), 900);
  });

  // animation loop
  (function loop() {
    t++; ENERGY *= .94;
    const v = scrollY - lastY; lastY = scrollY; vel += (v - vel) * .12; root.style.setProperty("--vel", vel.toFixed(2));
    const sp = document.body.dataset.speaking === "true", b = Math.max(ENERGY, sp ? .22 : 0), rgb = root.dataset.theme === "light" ? "11,143,131" : "61,224,207";
    pvx = tx - (loop.lx ?? tx); pvy = ty - (loop.ly ?? ty); loop.lx = tx; loop.ly = ty;
    cx += (tx - cx) * .4; cy += (ty - cy) * .4; ring.style.transform = `translate(${cx}px,${cy}px)`;
    const speed = Math.hypot(pvx, pvy);
    if (Math.random() < Math.min(1, speed / 9)) emit(cx, cy, speed > 28 ? 3 : speed > 12 ? 2 : 1, 1);
    else if (t % 16 === 0) emit(cx, cy, 1, .5);
    drawSparkles();
    fx.clearRect(0, 0, W, H);
    for (const p of P) {
      p.x += p.vx; p.y += p.vy - vel * .02;
      if (p.x < 0) p.x = W; if (p.x > W) p.x = 0; if (p.y < 0) p.y = H; if (p.y > H) p.y = 0;
      const dx = p.x - tx, dy = p.y - ty, d = Math.hypot(dx, dy);
      if (d < 150 && d > 0) { p.x += dx / d * (150 - d) * .04; p.y += dy / d * (150 - d) * .04; }
      fx.fillStyle = `rgba(${rgb},.6)`; fx.beginPath(); fx.arc(p.x, p.y, 1.4 + b * 2.5, 0, 6.283); fx.fill();
    }
    for (let i = 0; i < P.length; i++) for (let j = i + 1; j < P.length; j++) {
      const d = Math.hypot(P[i].x - P[j].x, P[i].y - P[j].y);
      if (d < 115) { fx.strokeStyle = `rgba(${rgb},${(1 - d / 115) * (.18 + b * .5)})`; fx.beginPath(); fx.moveTo(P[i].x, P[i].y); fx.lineTo(P[j].x, P[j].y); fx.stroke(); }
    }
    for (const l of letters) {   // headline letters react to the mouse
      const r = l.getBoundingClientRect(); if (r.bottom < 0 || r.top > innerHeight) continue;
      const k = Math.max(0, 1 - Math.hypot(tx - (r.left + r.width / 2), ty - (r.top + r.height / 2)) / 170);
      l.style.transform = `translateY(${-k * 16}px) scale(${1 + k * .22})`;
      l.style.color = k > .01 ? `color-mix(in srgb,var(--hot) ${Math.round(k * 100)}%,var(--ink))` : "";
    }
    vc.clearRect(0, 0, 640, 64);  // player waveform
    const amp = sp ? Math.max(ENERGY, .22) : .05;
    for (let i = 0; i < 48; i++) {
      const q = amp * (.55 + .45 * Math.sin(t * .09 + i * .7) * Math.sin(t * .05 + i * .31)), h = 4 + q * 56;
      vc.fillStyle = `rgba(${rgb},.95)`; vc.beginPath(); vc.roundRect(i * 13.3, 32 - h / 2, 8, h, 4); vc.fill();
    }
    requestAnimationFrame(loop);
  })();

  // scroll-driven animations
  const onScroll = () => {
    const h = root.scrollHeight - innerHeight;
    root.style.setProperty("--sy", scrollY); root.style.setProperty("--prog", h > 0 ? scrollY / h : 0);
    document.body.classList.toggle("scrolled", scrollY > 40);
    if (story) {
      const r = story.getBoundingClientRect(), p = clamp(-r.top / (r.height - innerHeight)), st = Math.min(3, Math.floor(p * 4));
      story.style.setProperty("--p", p);
      $$(".cap", story).forEach((n, i) => n.classList.toggle("on", i === st));
      $$(".dots i", story).forEach((n, i) => n.classList.toggle("on", i === st));
    }
    if (mani) {
      const r = mani.getBoundingClientRect(), mp = clamp(-r.top / (r.height - innerHeight)), n = words.length;
      words.forEach((w, i) => { const k = reduce ? 1 : clamp(mp * (n + 3) - i); w.style.opacity = .14 + .86 * k; w.style.textShadow = k > 0 && k < 1 ? "0 0 28px var(--brand)" : ""; });
    }
    if (hs && track) {
      const r = hs.getBoundingClientRect(), p = clamp(-r.top / (r.height - innerHeight));
      track.style.transform = `translateX(${-p * (track.scrollWidth - innerWidth)}px)`; hs.style.setProperty("--hp", p);
    }
    cards.forEach((c, i) => {
      const nx = cards[i + 1], k = nx ? clamp((innerHeight * .85 - nx.getBoundingClientRect().top) / (innerHeight * .5)) : 0;
      c.style.transform = `scale(${1 - k * .07})`; c.firstElementChild.style.filter = `brightness(${1 - k * .4})`;
    });
  };
  const relayout = () => { layout(); onScroll(); };
  relayout();
  if (document.fonts) document.fonts.ready.then(relayout);
  addEventListener("load", relayout); addEventListener("resize", relayout); addEventListener("scroll", onScroll, { passive: true });

  // reveal-on-scroll
  const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } }), { threshold: .12 });
  $$("[data-reveal]").forEach(n => io.observe(n));
})();

/* ---------- 4. the studio (text to speech + AI) ---------- */
(function studio() {
  const SAMPLE = "Welcome to TextTone. Paste any text, pick a voice, and press play. Try changing the speed or pitch while it reads. You can also ask the AI tab to summarize, simplify, or translate your text before it speaks.";
  const S = {
    text: load("text", SAMPLE),
    cfg: Object.assign({ voice: "", rate: 1, pitch: 1, volume: 1, provider: "browser", oaiVoice: "coral" }, load("cfg", {})),
    keys: Object.assign({ gemini: "", geminiModel: "gemini-2.5-flash", openai: "" }, load("keys", {})),
    hist: load("hist", []),
    voices: [], lang: "all", status: "idle", cur: -1, word: null, token: 0, audio: null, audioUrl: ""
  };
  const el = {
    text: $("#text"), stats: $("#stats"), play: $("#playBtn"), prev: $("#prevBtn"), next: $("#nextBtn"), stop: $("#stopBtn"), player: $("#player"),
    dl: $("#dlLink"), err: $("#err"), readerCard: $("#readerCard"), reader: $("#reader"),
    engine: $("#engine"), lang: $("#langSel"), voice: $("#voiceSel"), oai: $("#oaiVoice"), browserWrap: $("#browserVoices"), oaiWrap: $("#oaiWrap"),
    rate: $("#rate"), pitch: $("#pitch"), volume: $("#volume")
  };

  /* --- sentences --- */
  const sentences = () => {
    const out = [], re = /[^.!?\n]+[.!?]*\s*/g; let m;
    while ((m = re.exec(S.text))) if (m[0].trim()) out.push({ start: m.index, text: m[0] });
    return out;
  };

  /* --- rendering --- */
  function showError(msg) { el.err.textContent = msg || ""; el.err.hidden = !msg; }
  function renderStats() {
    const w = (S.text.trim().match(/\S+/g) || []).length, mins = Math.max(1, Math.round(w / (150 * S.cfg.rate)));
    el.stats.textContent = `${w} words · ${S.text.length} characters · about ${mins} min`;
  }
  function renderPlayer() {
    const playing = S.status === "playing";
    el.play.textContent = S.status === "loading" ? "…" : playing ? "❚❚" : "▶";
    el.play.setAttribute("aria-label", playing ? "Pause" : "Play");
    el.player.classList.toggle("playing", playing);
    document.body.dataset.speaking = String(playing);
    el.prev.disabled = el.next.disabled = S.cfg.provider !== "browser";
    el.dl.hidden = !(S.audioUrl && S.cfg.provider === "openai"); if (S.audioUrl) el.dl.href = S.audioUrl;
  }
  function renderReader() {
    const s = S.cur >= 0 ? sentences()[S.cur] : null;
    el.readerCard.hidden = !s; if (!s) return;
    const t = S.text, r = el.reader, add = (p, str) => p.appendChild(document.createTextNode(str));
    r.textContent = ""; add(r, t.slice(0, s.start));
    const m = document.createElement("mark"); m.className = "s"; const w = S.word;
    if (w && w.start >= s.start) {
      add(m, t.slice(s.start, w.start));
      const mw = document.createElement("mark"); mw.className = "w"; mw.textContent = t.slice(w.start, w.start + w.len); m.appendChild(mw);
      add(m, t.slice(w.start + w.len, s.start + s.text.length));
    } else m.textContent = s.text;
    r.appendChild(m); add(r, t.slice(s.start + s.text.length));
  }
  function setStatus(st) { S.status = st; renderPlayer(); }
  function setCur(i, w) { S.cur = i; S.word = w || null; renderReader(); }
  function setText(t, fromInput) {
    S.text = t; save("text", t); if (!fromInput) el.text.value = t; renderStats();
  }

  /* --- voices --- */
  function fillVoices() {
    S.voices = speechSynthesis.getVoices();
    if (S.voices.length && !S.cfg.voice) { const d = S.voices.find(v => v.default) || S.voices[0]; S.cfg.voice = d.name; save("cfg", S.cfg); }
    const langs = [...new Set(S.voices.map(v => v.lang))].sort();
    el.lang.innerHTML = '<option value="all">All languages</option>' + langs.map(l => `<option>${l}</option>`).join("");
    el.lang.value = S.lang;
    fillVoiceList();
  }
  function fillVoiceList() {
    const shown = S.voices.filter(v => S.lang === "all" || v.lang === S.lang);
    el.voice.innerHTML = "";
    shown.forEach(v => { const o = document.createElement("option"); o.value = v.name; o.textContent = `${v.name} (${v.lang})`; el.voice.appendChild(o); });
    el.voice.value = S.cfg.voice;
  }
  const pickedVoice = () => S.voices.find(v => v.name === S.cfg.voice);

  /* --- settings UI --- */
  function setCfg(k, v) { S.cfg[k] = v; save("cfg", S.cfg); syncCfg(); }
  function syncCfg() {
    const c = S.cfg;
    el.engine.value = c.provider; el.oai.value = c.oaiVoice;
    el.browserWrap.hidden = c.provider !== "browser"; el.oaiWrap.hidden = c.provider === "browser";
    el.rate.value = c.rate; el.pitch.value = c.pitch; el.volume.value = c.volume; el.pitch.disabled = c.provider !== "browser";
    $("#rateV").textContent = (+c.rate).toFixed(2) + "x"; $("#pitchV").textContent = (+c.pitch).toFixed(2); $("#volumeV").textContent = Math.round(c.volume * 100) + "%";
    renderStats(); renderPlayer();
  }

  /* --- speaking --- */
  function stop() {
    S.token++; speechSynthesis.cancel();
    if (S.audio) { S.audio.pause(); S.audio = null; }
    setStatus("idle"); setCur(-1);
  }
  function speakAt(i, tk) {
    if (tk !== S.token) return;
    const list = sentences();
    if (i >= list.length) { setStatus("idle"); setCur(-1); return; }
    const s = list[i], u = new SpeechSynthesisUtterance(s.text), v = pickedVoice();
    if (v) { u.voice = v; u.lang = v.lang; }
    u.rate = S.cfg.rate; u.pitch = S.cfg.pitch; u.volume = S.cfg.volume;
    u.onstart = () => { setCur(i); setStatus("playing"); };
    u.onboundary = e => {
      ENERGY = 1;
      if (e.name === "word" || e.charLength !== undefined) {
        const len = e.charLength || (s.text.slice(e.charIndex).search(/\s/) + 1 || s.text.length - e.charIndex);
        setCur(i, { start: s.start + e.charIndex, len });
      }
    };
    u.onend = () => speakAt(i + 1, tk);
    u.onerror = e => { if (e.error !== "interrupted" && e.error !== "canceled") { showError("Speech error: " + e.error); setStatus("idle"); } };
    speechSynthesis.speak(u);
  }
  async function playOpenAI() {
    if (!S.keys.openai) { showError("Add your OpenAI key in Settings to use cloud voices."); return; }
    setStatus("loading");
    try {
      const chunks = S.text.match(/[\s\S]{1,3800}(?=\s|$)/g) || [], blobs = [];
      for (const c of chunks) {
        const r = await fetch("https://api.openai.com/v1/audio/speech", {
          method: "POST", headers: { "Content-Type": "application/json", Authorization: "Bearer " + S.keys.openai },
          body: JSON.stringify({ model: "gpt-4o-mini-tts", voice: S.cfg.oaiVoice, input: c, speed: clamp(S.cfg.rate, .25, 4) })
        });
        if (!r.ok) { let m = "OpenAI request failed"; try { m = (await r.json()).error.message || m; } catch (e) {} throw new Error(m); }
        blobs.push(await r.blob());
      }
      S.audioUrl = URL.createObjectURL(new Blob(blobs, { type: "audio/mpeg" }));
      const a = new Audio(S.audioUrl); a.volume = S.cfg.volume; a.onended = () => setStatus("idle"); S.audio = a;
      await a.play(); setStatus("playing");
    } catch (e) { showError(e.message); setStatus("idle"); }
  }
  function addHistory() {
    S.hist = [{ t: S.text.slice(0, 2000), at: Date.now() }, ...S.hist.filter(x => x.t !== S.text)].slice(0, 15);
    save("hist", S.hist); renderHistory();
  }
  function play() {
    if (!S.text.trim()) return;
    showError(""); stop(); addHistory();
    if (S.cfg.provider === "openai") return playOpenAI();
    speakAt(0, ++S.token);
  }
  function toggle() {
    if (S.status === "playing") { S.cfg.provider === "openai" ? S.audio && S.audio.pause() : speechSynthesis.pause(); setStatus("paused"); }
    else if (S.status === "paused") { S.cfg.provider === "openai" ? S.audio && S.audio.play() : speechSynthesis.resume(); setStatus("playing"); }
    else play();
  }
  function skip(d) {
    if (S.cfg.provider !== "browser" || S.cur < 0) return;
    const n = Math.max(0, S.cur + d); S.token++; speechSynthesis.cancel(); speakAt(n, ++S.token);
  }

  /* --- AI (Gemini) --- */
  async function askAI(prompt) {
    const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${S.keys.geminiModel}:generateContent?key=${encodeURIComponent(S.keys.gemini)}`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ contents: [{ parts: [{ text: prompt }] }] })
    });
    const j = await r.json(); if (j.error) throw new Error(j.error.message);
    return ((j.candidates && j.candidates[0] && j.candidates[0].content.parts) || []).map(p => p.text).join("");
  }
  function busy(b) { $("#aiBusy").hidden = !b; $$("[data-panel=ai] button").forEach(x => x.disabled = b); }
  function needKey() { showError("Add your Gemini API key in Settings first."); openTab("settings"); }
  async function runAI(task) {
    if (!S.keys.gemini) return needKey();
    showError(""); busy(true); $("#aiResult").hidden = true;
    try { $("#aiOut").textContent = await askAI(`${task}\nReturn only the result, no commentary.\n\nTEXT:\n${S.text}`); $("#aiResult").hidden = false; }
    catch (e) { showError(e.message); }
    busy(false);
  }
  async function detectVoice() {
    if (!S.keys.gemini) return needKey();
    busy(true);
    try {
      const c = (await askAI(`Give only the BCP-47 language code (like en-US, hi-IN, fr-FR) of this text:\n${S.text.slice(0, 500)}`)).trim();
      const v = S.voices.find(x => x.lang.toLowerCase() === c.toLowerCase()) || S.voices.find(x => x.lang.toLowerCase().startsWith(c.slice(0, 2).toLowerCase()));
      if (v) { setCfg("voice", v.name); fillVoiceList(); $("#aiOut").textContent = `Switched to ${v.name} (${v.lang})`; }
      else $("#aiOut").textContent = `Detected ${c}, but no matching voice is installed.`;
      $("#aiResult").hidden = false;
    } catch (e) { showError(e.message); }
    busy(false);
  }

  /* --- history --- */
  function renderHistory() {
    const list = $("#histList"); list.textContent = "";
    $("#histEmpty").hidden = S.hist.length > 0; $("#clearHist").hidden = S.hist.length === 0;
    S.hist.forEach(h => {
      const d = document.createElement("div"); d.className = "hist";
      d.append(h.t.slice(0, 80) + (h.t.length > 80 ? "…" : ""));
      const m = document.createElement("div"); m.className = "mute"; m.textContent = new Date(h.at).toLocaleString(); d.appendChild(m);
      d.onclick = () => setText(h.t); list.appendChild(d);
    });
  }

  /* --- tabs --- */
  function openTab(name) {
    $$(".tab").forEach(t => t.setAttribute("aria-selected", String(t.dataset.tab === name)));
    $$(".panel").forEach(p => { p.hidden = p.dataset.panel !== name; });
  }
  $$(".tab").forEach(t => t.addEventListener("click", () => openTab(t.dataset.tab)));

  /* --- wiring --- */
  el.text.value = S.text;
  el.text.addEventListener("input", () => setText(el.text.value, true));
  el.play.addEventListener("click", toggle); el.stop.addEventListener("click", stop);
  el.prev.addEventListener("click", () => skip(-1)); el.next.addEventListener("click", () => skip(1));
  $("#openFile").addEventListener("click", () => $("#fileInput").click());
  const readFile = f => { if (!f) return; const r = new FileReader(); r.onload = () => setText(String(r.result)); r.readAsText(f); };
  $("#fileInput").addEventListener("change", e => readFile(e.target.files[0]));
  $("#pasteBtn").addEventListener("click", async () => { try { setText(await navigator.clipboard.readText()); } catch (e) { showError("Clipboard access was blocked by the browser."); } });
  $("#copyBtn").addEventListener("click", () => navigator.clipboard.writeText(S.text).catch(() => {}));
  $("#clearBtn").addEventListener("click", () => setText(""));
  const card = $("#textCard");
  card.addEventListener("dragover", e => { e.preventDefault(); card.classList.add("drop"); });
  card.addEventListener("dragleave", () => card.classList.remove("drop"));
  card.addEventListener("drop", e => { e.preventDefault(); card.classList.remove("drop"); readFile(e.dataTransfer.files[0]); });

  el.engine.addEventListener("change", () => setCfg("provider", el.engine.value));
  el.lang.addEventListener("change", () => { S.lang = el.lang.value; fillVoiceList(); });
  el.voice.addEventListener("change", () => setCfg("voice", el.voice.value));
  el.oai.addEventListener("change", () => setCfg("oaiVoice", el.oai.value));
  el.rate.addEventListener("input", () => setCfg("rate", +el.rate.value));
  el.pitch.addEventListener("input", () => setCfg("pitch", +el.pitch.value));
  el.volume.addEventListener("input", () => setCfg("volume", +el.volume.value));
  $$(".chip[data-rate]").forEach(c => c.addEventListener("click", () => { S.cfg.rate = +c.dataset.rate; S.cfg.pitch = +c.dataset.pitch; save("cfg", S.cfg); syncCfg(); }));

  $$(".chip[data-ai]").forEach(c => c.addEventListener("click", () => runAI(c.dataset.ai)));
  $("#translateBtn").addEventListener("click", () => runAI(`Translate the following text to ${$("#target").value}.`));
  $("#detectBtn").addEventListener("click", detectVoice);
  $("#useBtn").addEventListener("click", () => { setText($("#aiOut").textContent); $("#aiResult").hidden = true; });
  $("#useSpeakBtn").addEventListener("click", () => { setText($("#aiOut").textContent); setTimeout(play, 0); });
  $("#clearHist").addEventListener("click", () => { S.hist = []; save("hist", []); renderHistory(); });

  [["geminiKey", "gemini"], ["geminiModel", "geminiModel"], ["openaiKey", "openai"]].forEach(([id, key]) => {
    const i = $("#" + id); i.value = S.keys[key];
    i.addEventListener("input", () => { S.keys[key] = i.value; save("keys", S.keys); });
  });

  addEventListener("keydown", e => { if (e.ctrlKey && e.key === "Enter") toggle(); if (e.key === "Escape") stop(); });
  addEventListener("beforeunload", () => speechSynthesis.cancel());

  /* hero "Hear it speak" button */
  $("#heroSpeak").addEventListener("click", () => {
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance("Give your words a voice. Welcome to Text Tone."), v = pickedVoice();
    if (v) u.voice = v;
    u.onboundary = () => { ENERGY = 1; }; u.onend = () => { document.body.dataset.speaking = "false"; };
    document.body.dataset.speaking = "true"; speechSynthesis.speak(u);
  });

  /* start */
  speechSynthesis.onvoiceschanged = fillVoices; fillVoices();
  syncCfg(); renderHistory();
})();

/* ---------- 5. theme + pull cord ---------- */
(function themeAndRope() {
  const themeBtn = $("#themeBtn"), reduce = matchMedia("(prefers-reduced-motion:reduce)").matches;
  const applyTheme = t => {
    root.dataset.theme = t; save("theme", t);
    themeBtn.textContent = t === "light" ? "Switch to dark mode" : "Switch to light mode";
  };
  applyTheme(load("theme", "dark"));

  const tick = () => {   // tiny mechanical click
    try {
      const AC = new (window.AudioContext || window.webkitAudioContext)(), t = AC.currentTime;
      [[170, .05, "square"], [1300, .025, "triangle"]].forEach(([f, d, type]) => {
        const o = AC.createOscillator(), g = AC.createGain(); o.type = type; o.frequency.value = f;
        g.gain.setValueAtTime(.05, t); g.gain.exponentialRampToValueAtTime(.0001, t + d);
        o.connect(g); g.connect(AC.destination); o.start(t); o.stop(t + d);
      });
      setTimeout(() => AC.close(), 300);
    } catch (e) {}
  };

  function toggleTheme(x, y) {
    const next = root.dataset.theme === "light" ? "dark" : "light";
    tick(); if (navigator.vibrate) navigator.vibrate(18);
    if (reduce) return applyTheme(next);
    // flash of light (or dimming) from the bulb
    const f = document.createElement("div"); f.className = "flash";
    f.style.background = next === "light" ? `radial-gradient(circle at ${x}px ${y}px,rgba(255,244,200,.95),rgba(255,214,120,.35) 40%,transparent 70%)` : `radial-gradient(circle at ${x}px ${y}px,rgba(40,30,90,.7),transparent 65%)`;
    document.body.appendChild(f); setTimeout(() => f.remove(), 900);
    // sparks
    const cols = ["#3de0cf", "#ff4f8b", "#ffd36b", "#7b6cff"];
    for (let i = 0; i < 18; i++) {
      const s = document.createElement("i"), a = Math.random() * 6.283, d = 60 + Math.random() * 150;
      s.className = "spark"; s.style.left = x + "px"; s.style.top = y + "px"; s.style.background = cols[i % 4]; s.style.boxShadow = `0 0 12px ${cols[i % 4]}`;
      s.style.setProperty("--dx", Math.cos(a) * d + "px"); s.style.setProperty("--dy", Math.sin(a) * d + "px");
      document.body.appendChild(s); setTimeout(() => s.remove(), 1000);
    }
    document.body.classList.add("shake"); setTimeout(() => document.body.classList.remove("shake"), 480);
    // circular reveal expanding from the bulb
    if (document.startViewTransition) {
      const end = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
      const vt = document.startViewTransition(() => applyTheme(next));
      vt.ready.then(() => root.animate({ clipPath: [`circle(0px at ${x}px ${y}px)`, `circle(${end}px at ${x}px ${y}px)`] },
        { duration: 950, easing: "cubic-bezier(.7,0,.2,1)", pseudoElement: "::view-transition-new(root)" })).catch(() => {});
    } else applyTheme(next);
  }
  themeBtn.addEventListener("click", () => toggleTheme(innerWidth - 72, 200));

  /* --- rope: verlet physics --- */
  const cv = $("#rope"), ctx = cv.getContext("2d"), grab = $("#ropeGrab"), hint = $(".rope-hint");
  const dpr = Math.min(2, devicePixelRatio || 1); cv.width = 260 * dpr; cv.height = 440 * dpr; ctx.scale(dpr, dpr);
  const N = 16, L = 11.5, AX = 130, AY = -6, REST = (N - 1) * L, TH = 50, MAXD = REST * 2.1, BULB = 22;
  const pts = Array.from({ length: N }, (_, i) => ({ x: AX, y: AY + i * L, ox: AX, oy: AY + i * L }));
  let seg = L, drag = false, armed = true, flash = 0, t = 0;
  const ptr = { x: AX, y: REST }, mouse = { x: -999, y: -999, vx: 0, vy: 0 };
  const rel = e => { const r = cv.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };

  grab.addEventListener("pointerdown", e => { drag = true; armed = true; grab.setPointerCapture(e.pointerId); Object.assign(ptr, rel(e)); hint.classList.add("gone"); e.preventDefault(); });
  grab.addEventListener("pointermove", e => { if (drag) Object.assign(ptr, rel(e)); });
  const release = () => { drag = false; };
  grab.addEventListener("pointerup", release); grab.addEventListener("pointercancel", release);
  addEventListener("mousemove", e => {   // brushing past the rope makes it swing
    const p = rel(e); mouse.vx = clamp(p.x - mouse.x, -30, 30); mouse.vy = clamp(p.y - mouse.y, -30, 30); mouse.x = p.x; mouse.y = p.y;
  });

  function step() {
    t++;
    const last = pts[N - 1];
    // integrate
    for (let i = 1; i < N; i++) {
      const p = pts[i]; if (drag && i === N - 1) continue;
      const vx = (p.x - p.ox) * .985, vy = (p.y - p.oy) * .985;
      p.ox = p.x; p.oy = p.y;
      p.x += vx + Math.sin(t * .02 + i * .5) * .025;
      p.y += vy + .6;
      const dx = p.x - mouse.x, dy = p.y - mouse.y, d = Math.hypot(dx, dy);
      if (d < 36 && !drag) { const k = 1 - d / 36; p.x += mouse.vx * .3 * k; p.y += mouse.vy * .15 * k; }
    }
    mouse.vx *= .8; mouse.vy *= .8;
    let pulled = 0;
    if (drag) {
      let dx = ptr.x - AX, dy = ptr.y - BULB - AY; const d = Math.hypot(dx, dy) || 1, m = Math.min(d, MAXD), k = m / d;
      last.x = AX + dx * k; last.y = AY + dy * k; last.ox = last.x; last.oy = last.y;
      seg += (Math.max(L, m / (N - 1)) - seg) * .55;
      pulled = m - REST;
      if (pulled > TH && armed) { armed = false; flash = 1; const r = cv.getBoundingClientRect(); toggleTheme(r.left + last.x, r.top + last.y + BULB); }
      if (pulled < TH * .4) armed = true;
    } else seg += (L - seg) * .16;   // rope snaps back after release
    // constraints
    for (let it = 0; it < 14; it++) for (let i = 0; i < N - 1; i++) {
      const a = pts[i], b = pts[i + 1], dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy) || .001, diff = (d - seg) / d;
      const wa = i === 0 ? 0 : 1, wb = drag && i + 1 === N - 1 ? 0 : 1, ws = wa + wb; if (!ws) continue;
      a.x += dx * diff * wa / ws; a.y += dy * diff * wa / ws; b.x -= dx * diff * wb / ws; b.y -= dy * diff * wb / ws;
    }
    pts[0].x = AX; pts[0].y = AY;
  }

  function draw() {
    ctx.clearRect(0, 0, 260, 440);
    const light = root.dataset.theme === "light", p = pts[N - 1], q = pts[N - 2];
    // ceiling mount
    ctx.fillStyle = light ? "#5a6782" : "#8b97b3"; ctx.beginPath(); ctx.roundRect(AX - 10, -6, 20, 12, 4); ctx.fill();
    // rope
    ctx.lineCap = "round"; ctx.lineJoin = "round";
    ctx.beginPath(); ctx.moveTo(pts[0].x, pts[0].y); for (let i = 1; i < N; i++) ctx.lineTo(pts[i].x, pts[i].y);
    ctx.strokeStyle = light ? "#33415c" : "#d9e2ff"; ctx.lineWidth = 3.6; ctx.setLineDash([]); ctx.stroke();
    ctx.strokeStyle = light ? "rgba(255,255,255,.45)" : "rgba(10,16,30,.5)"; ctx.setLineDash([2, 3.2]); ctx.lineDashOffset = -p.y * .5; ctx.stroke(); ctx.setLineDash([]);
    // bulb handle, rotated along the rope
    const ang = Math.atan2(p.x - q.x, p.y - q.y);
    ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(-ang);
    const lit = light || flash > .05;
    ctx.fillStyle = light ? "#33415c" : "#9aa7c7"; ctx.beginPath(); ctx.roundRect(-5.5, -2, 11, 9, 3); ctx.fill();
    ctx.shadowColor = lit ? "#ffd36b" : "rgba(255,79,139,.55)"; ctx.shadowBlur = lit ? 26 + flash * 30 : 14;
    const g = ctx.createRadialGradient(-4, BULB - 5, 2, 0, BULB, 15);
    if (lit) { g.addColorStop(0, "#fffbe0"); g.addColorStop(.5, "#ffd36b"); g.addColorStop(1, "#ff9d3d"); }
    else { g.addColorStop(0, "#6c7ba6"); g.addColorStop(1, "#27304d"); }
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(0, BULB, 13.5, 0, 6.283); ctx.fill();
    ctx.shadowBlur = 0; ctx.strokeStyle = lit ? "#b8741c" : "rgba(255,255,255,.35)"; ctx.lineWidth = 1.4;
    ctx.beginPath(); ctx.moveTo(-4, BULB + 6); ctx.lineTo(-2, BULB - 1); ctx.lineTo(0, BULB + 3); ctx.lineTo(2, BULB - 1); ctx.lineTo(4, BULB + 6); ctx.stroke();
    ctx.restore();
    flash *= .93;
    // keep the invisible grab area on the bulb
    const len = Math.hypot(p.x - q.x, p.y - q.y) || 1;
    grab.style.transform = `translate(${p.x + (p.x - q.x) / len * BULB - 32}px,${p.y + (p.y - q.y) / len * BULB - 32}px)`;
  }

  (function frame() { step(); draw(); requestAnimationFrame(frame); })();
})();
