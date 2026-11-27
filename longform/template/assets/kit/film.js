/* GTA 6 x RDR2 film kit: data-driven designed objects on a paused GSAP timeline.
   Every `.fk[data-fk]` node is a timed clip (data-start/data-duration, composition-local seconds). FK.init(tl, rootSel)
   builds each object's DOM inside its node and adds its tweens to `tl` at the node's start. All tweens are fromTo with
   immediateRender:false, so a seek to any frame is a pure function of time. Entrances 0.22-0.30 s expo.out (wipes or
   slides), exits whole-object power3.in, stamps as position/scale springs (0.6 -> 1.07 -> 1), never opacity. */
(function () {
  const GAMES = { g5: { name: "GTA V", year: "2013", c: "#46B64F" }, rdr: { name: "RED DEAD 2", year: "2018", c: "#A3262F" }, g6: { name: "GTA VI", year: "2026", c: "#F2558E" } };
  const EXPO = "expo.out", IN = "power3.in";
  function el(tag, cls, html) { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }
  let REG = null; // every tween's (target, from, at) for the current object, so its first state can be pinned at the clip start
  function T(tl, target, from, to, dur, at, ease) { if (REG) REG.push({ target, from, at }); tl.fromTo(target, from, Object.assign({ duration: dur, ease: ease || EXPO, immediateRender: false }, to), at); }
  function pinStarts(tl, s) { // before an element's first tween, hold that tween's `from` state from the clip start
    const first = new Map();
    for (const r of REG) { const f = first.get(r.target); if (!f || r.at < f.at) first.set(r.target, r); }
    first.forEach(r => { if (r.at > s + 0.001) { const from = Object.assign({}, r.from); delete from.transformOrigin; tl.set(r.target, Object.assign(from, { immediateRender: false }), s); } });
    REG = null;
  }
  function wipeIn(tl, target, at, dur, dir) { // mask wipe + 24 px slide
    dir = dir || "l";
    const fromClip = dir === "l" ? "inset(0% 100% 0% 0%)" : dir === "r" ? "inset(0% 0% 0% 100%)" : dir === "u" ? "inset(100% 0% 0% 0%)" : "inset(0% 0% 100% 0%)";
    const dx = dir === "l" ? -24 : dir === "r" ? 24 : 0, dy = dir === "u" ? 24 : dir === "d" ? -24 : 0;
    T(tl, target, { clipPath: fromClip, x: dx, y: dy }, { clipPath: "inset(0% 0% 0% 0%)", x: 0, y: 0 }, dur || 0.26, at);
  }
  function slideOut(tl, target, at, dur, dir) { // wipe-out: the mask closes in the move's direction while the object nudges that way
    const dx = dir === "l" ? -40 : dir === "r" ? 40 : 0, dy = dir === "u" ? -30 : dir === "d" ? 30 : 0;
    const toClip = dir === "l" ? "inset(0% 100% 0% 0%)" : dir === "r" ? "inset(0% 0% 0% 100%)" : dir === "u" ? "inset(0% 0% 100% 0%)" : "inset(100% 0% 0% 0%)";
    T(tl, target, { x: 0, y: 0, clipPath: "inset(0% 0% 0% 0%)" }, { x: dx, y: dy, clipPath: toClip }, dur || 0.22, at, IN);
  }
  function spring(tl, target, at) { // stamp: 0.6 -> 1.07 -> 1 over 9 frames, position/scale only
    T(tl, target, { scale: 0.6 }, { scale: 1.07 }, 0.14, at, "power2.out");
    T(tl, target, { scale: 1.07 }, { scale: 1.0 }, 0.16, at + 0.14, "power2.inOut");
  }
  function impact(tl, shake, at, px) { // 3-frame shake on the chapter stage
    if (!shake) return; px = px || 6;
    T(tl, shake, { x: 0, y: 0 }, { x: -px, y: px * 0.6 }, 0.033, at, "none");
    T(tl, shake, { x: -px, y: px * 0.6 }, { x: px * 0.7, y: -px * 0.4 }, 0.033, at + 0.033, "none");
    T(tl, shake, { x: px * 0.7, y: -px * 0.4 }, { x: 0, y: 0 }, 0.05, at + 0.066, "none");
  }
  const C = {};

  // ---- identity chip: coloured spine, name, year ----
  C.chip = (n, p, tl, s, d) => {
    const g = GAMES[p.game];
    const c = el("div", "o chip " + p.game, `<i class="spine"></i><span class="name">${p.name || g.name}</span><span class="year">${p.year || g.year}</span>`);
    c.style.left = (p.x ?? 96) + "px"; c.style.top = (p.y ?? 96) + "px"; n.appendChild(c);
    wipeIn(tl, c, s + (p.delay || 0), 0.26, p.dir || "l"); if (!p.stay) slideOut(tl, c, s + d - 0.22, 0.22, "u");
  };
  // ---- source pill: timed, only on claims ----
  C.pill = (n, p, tl, s, d) => {
    const parts = (p.parts || []).map((t, i) => (i ? `<span class="sep">·</span>` : "") + `<span>${t}</span>`).join("");
    const c = el("div", "o pill", `<i class="dot"></i>${parts}`);
    if (p.game) c.querySelector(".dot").style.background = GAMES[p.game].c;
    c.style.left = (p.x ?? 192) + "px"; c.style.top = (p.y ?? 912) + "px"; n.appendChild(c);
    wipeIn(tl, c, s, 0.24, "l"); slideOut(tl, c, s + d - 0.2, 0.2, "d");
  };
  // ---- name tag: pin + two-line solid tag ----
  C.ntag = (n, p, tl, s, d) => {
    const c = el("div", "o ntag", `<i class="pin"></i><div class="box"><div class="n1">${p.n1}</div><div class="n2">${p.n2 || ""}</div></div>`);
    c.style.left = (p.x ?? 192) + "px"; c.style.top = (p.y ?? 860) + "px"; n.appendChild(c);
    T(tl, c.querySelector(".pin"), { scale: 0 }, { scale: 1 }, 0.18, s, "back.out(2)");
    wipeIn(tl, c.querySelector(".box"), s + 0.08, 0.26, "l"); slideOut(tl, c, s + d - 0.22, 0.22, "d");
  };
  // ---- quote ticket ----
  C.quote = (n, p, tl, s, d) => {
    let q = p.text; if (p.hl) q = q.replace(p.hl, `<span class="hl">${p.hl}</span>`);
    const c = el("div", "o quote", `<i class="spine"></i><div class="body"><div class="q">“${q}”</div><div class="by"><span class="outlet">${p.outlet}</span>${p.by ? " · " + p.by : ""}${p.date ? " · " + p.date : ""}</div></div>`);
    const g = GAMES[p.game || "g6"]; c.querySelector(".spine").style.background = g.c; c.style.setProperty("--acc", g.c);
    c.style.left = (p.x ?? 192) + "px"; c.style.top = (p.y ?? 560) + "px"; if (p.width) c.style.width = p.width + "px"; if (p.size) c.querySelector(".q").style.fontSize = p.size + "px";
    n.appendChild(c);
    wipeIn(tl, c, s, 0.3, "l"); slideOut(tl, c, s + d - 0.24, 0.24, "l");
  };
  // ---- plain label chip (A/B tags, stamps) ----
  C.label = (n, p, tl, s, d) => {
    const c = el("div", "o lbl " + (p.cls || ""), p.text); c.style.left = p.x + "px"; c.style.top = p.y + "px"; n.appendChild(c);
    if (p.stamp) { c.style.transformOrigin = "50% 50%"; spring(tl, c, s); impact(tl, p.shake, s, 5); } else wipeIn(tl, c, s, 0.24, p.dir || "l");
    if (!p.stay) slideOut(tl, c, s + d - 0.2, 0.2, "u");
  };
  // ---- progress chip, top right ----
  C.prog = (n, p, tl, s, d) => {
    const c = el("div", "o prog", `<span class="n">${String(p.num).padStart(2, "0")}</span><span class="d">/ ${p.of || 14}</span>`);
    c.style.right = "96px"; c.style.top = "96px"; c.style.left = "auto"; n.appendChild(c);
    wipeIn(tl, c, s, 0.26, "r"); slideOut(tl, c, s + d - 0.22, 0.22, "u");
  };
  // ---- chapter card: board + counter drum + "X becomes Y" ----
  C.card = (n, p, tl, s, d) => {
    const board = el("div", "board"); board.appendChild(el("div", "grain")); n.appendChild(board);
    const from = p.from ?? (p.num - 1), to = p.num;
    const wrap = el("div", "o"); wrap.style.left = "192px"; wrap.style.top = "250px"; wrap.style.display = "flex"; wrap.style.alignItems = "baseline"; wrap.style.gap = "26px";
    const win = el("div", "drumwin"); win.setAttribute("data-layout-ignore", "");
    const fs = String(from).padStart(2, "0"), ts = String(to).padStart(2, "0"); const cols = [];
    for (let c = 0; c < 2; c++) { const colEl = el("div", "drumcol"); const a = fs[c], b = ts[c];
      const digits = a === b ? [a] : [a, b]; digits.forEach(dg => { const r = el("div", "cnum", dg); colEl.appendChild(r); }); win.appendChild(colEl); cols.push({ el: colEl, rolls: a !== b }); }
    win.appendChild(el("i", "drumline")); wrap.appendChild(win);
    const of = el("div", "cof", `/ ${p.of || 14}`); wrap.appendChild(of); n.appendChild(wrap);
    const kick = el("div", "o kick", p.kick || "SYSTEM"); kick.style.left = "196px"; kick.style.top = "200px"; n.appendChild(kick);
    const head = el("div", "o head"); head.style.left = "192px"; head.style.top = "560px";
    const line = (txt, cls) => `<span class="m"><span class="${cls}">${txt}</span></span>`;
    head.innerHTML = `<div class="hl1">${line(p.a, "a")}</div><div class="hl2">${line(p.v || "BECOMES", "v")} ${line(p.b, "b")}</div>`; n.appendChild(head);
    const fit = () => { head.querySelectorAll(".hl1, .hl2").forEach(h => { h.style.fontSize = ""; const w = h.scrollWidth; if (w > 1536) h.style.fontSize = Math.floor(112 * 1536 / w) + "px"; }); };
    fit(); if (document.fonts && document.fonts.ready) document.fonts.ready.then(fit);
    const rule = el("div", "o rule"); rule.style.left = "192px"; rule.style.top = "810px"; rule.style.width = "520px"; n.appendChild(rule);
    // drum rolls on entry (a hair back, then down to `to`), locks with a hit
    cols.forEach(c => { if (!c.rolls) return; T(tl, c.el, { y: 0 }, { y: 18 }, 0.12, s, "power2.out"); T(tl, c.el, { y: 18 }, { y: -300 }, 0.46, s + 0.12, "back.out(1.4)"); });
    impact(tl, p.shake, s + 0.58, 5);
    wipeIn(tl, kick, s + 0.05, 0.26, "l");
    T(tl, of, { x: -20, opacity: 0 }, { x: 0, opacity: 1 }, 0.26, s + 0.3);
    head.querySelectorAll(".m > span").forEach((w, i) => T(tl, w, { yPercent: 130 }, { yPercent: 0 }, 0.34, s + 0.42 + i * 0.1, EXPO));
    T(tl, kick, { opacity: 1 }, { opacity: 1 }, 0.01, s + 0.5, "none");
    T(tl, rule, { scaleX: 0 }, { scaleX: 1 }, 0.4, s + 0.75);
    // exit: whole card slides up off frame (the footage behind is revealed)
    T(tl, n, { y: 0 }, { y: -1080 }, 0.4, s + d - 0.4, "power3.in");
  };
  // ---- three-way live split ----
  C.split3 = (n, p, tl, s, d) => {
    const vids = Array.from(n.querySelectorAll("video[data-game]")).filter(v => !v.dataset.game.endsWith("-full"));
    const order = p.order || ["g5", "rdr", "g6"], W = 640;
    const cols = {};
    order.forEach((g, i) => {
      const col = el("div", "col"); col.style.left = (i * W) + "px"; col.style.width = W + "px";
      const inn = el("div", "colIn"); const v = vids.find(x => x.dataset.game === g); if (v) inn.appendChild(v);
      col.appendChild(inn); n.appendChild(col);
      const focus = (p.focus && p.focus[g]) ?? 960; // source x kept centred in the column
      inn.style.transform = `translateX(${(W / 2 - focus)}px)`;
      cols[g] = { col, inn, v };
      const chip = el("div", "o chip " + g, `<i class="spine"></i><span class="name">${GAMES[g].name}</span><span class="year">${GAMES[g].year}</span>`);
      chip.style.left = (i * W + 40) + "px"; chip.style.top = "96px"; n.appendChild(chip); cols[g].chip = chip;
    });
    const divs = [1, 2].map(i => { const dv = el("div", "div"); dv.style.left = (i * W - 4) + "px"; n.appendChild(dv); return dv; });
    // entrance: columns slide in from their side, 0.1 s apart; dividers drop in
    order.forEach((g, i) => {
      const dir = i === 0 ? -1 : i === 2 ? 1 : 0;
      const colEl = cols[g].col;
      if (dir) T(tl, colEl, { x: dir * W }, { x: 0 }, 0.34, s + i * 0.1, EXPO); else T(tl, colEl, { y: 1080 }, { y: 0 }, 0.34, s + i * 0.1, EXPO);
      wipeIn(tl, cols[g].chip, s + 0.3 + i * 0.1, 0.24, "l");
    });
    divs.forEach((dv, i) => T(tl, dv, { scaleY: 0, transformOrigin: "50% 0" }, { scaleY: 1 }, 0.3, s + 0.15 + i * 0.1));
    impact(tl, p.shake, s + 0.3, 4);
    // exit: either the winner takes the frame (clip-path reveal of its full-frame copy) or the whole split slides off
    const exitAt = s + d - 0.4;
    if (p.exit && cols[p.exit]) {
      const g = p.exit; const vc = n.querySelector("video[data-game=\"" + g + "-full\"]");
      const full = el("div", "full"); if (vc) full.appendChild(vc); n.appendChild(full);
      const i = order.indexOf(g), L = i * W, R = 1920 - (i + 1) * W;
      T(tl, full, { clipPath: `inset(0 ${R}px 0 ${L}px)` }, { clipPath: "inset(0 0px 0 0px)" }, 0.4, exitAt, "power3.inOut");
      order.forEach(h => slideOut(tl, cols[h].chip, exitAt, 0.2, "u")); divs.forEach(dv => T(tl, dv, { opacity: 1 }, { opacity: 0 }, 0.25, exitAt));
    } else {
      order.forEach(h => slideOut(tl, cols[h].chip, exitAt, 0.2, "u"));
      T(tl, n, { x: 0 }, { x: -1920 }, 0.36, s + d - 0.36, "power3.in");
    }
  };
  // ---- A/B wipe: A full, then B wipes across on `wipeAt` (clip-local), chips swap ----
  C.split2 = (n, p, tl, s, d) => {
    const vids = Array.from(n.querySelectorAll("video[data-game]"));
    const A = vids.find(v => v.dataset.game === p.a), B = vids.find(v => v.dataset.game === p.b);
    const fa = el("div", "full"); fa.appendChild(A); n.appendChild(fa);
    const fb = el("div", "full"); fb.appendChild(B); n.appendChild(fb);
    const dv = el("div", "div"); n.appendChild(dv);
    const chipA = el("div", "o chip " + p.a, `<i class="spine"></i><span class="name">${GAMES[p.a].name}</span><span class="year">${GAMES[p.a].year}</span>`); chipA.style.left = "96px"; chipA.style.top = "96px"; n.appendChild(chipA);
    const chipB = el("div", "o chip " + p.b, `<i class="spine"></i><span class="name">${GAMES[p.b].name}</span><span class="year">${GAMES[p.b].year}</span>`); chipB.style.left = "96px"; chipB.style.top = "96px"; n.appendChild(chipB);
    const wa = s + (p.wipeAt ?? 1.5), wd = p.wipeDur ?? 0.6;
    T(tl, fb, { clipPath: "inset(0% 0% 0% 100%)" }, { clipPath: "inset(0% 0% 0% 0%)" }, wd, wa, "power2.inOut");
    T(tl, dv, { x: 1916 }, { x: -8 }, wd, wa, "power2.inOut");
    wipeIn(tl, chipA, s, 0.24, "l"); slideOut(tl, chipA, wa + wd * 0.5, 0.2, "u");
    wipeIn(tl, chipB, wa + wd * 0.55, 0.24, "l"); slideOut(tl, chipB, s + d - 0.2, 0.2, "u");
  };
  // ---- same-scale tiles: one tile per `unit` ----
  C.tiles = (n, p, tl, s, d) => {
    const rows = p.rows, y0 = p.y ?? 300, gap = p.gap ?? 150;
    rows.forEach((r, ri) => {
      const g = GAMES[r.game], y = y0 + ri * gap;
      const name = el("div", "o tname", g.name); name.style.left = "192px"; name.style.top = (y + 20) + "px"; n.appendChild(name);
      const num = el("div", "o tnum", r.label); num.style.left = "192px"; num.style.top = (y + 56) + "px"; num.style.color = g.c; n.appendChild(num);
      const tiles = el("div", "o tiles"); tiles.style.left = "520px"; tiles.style.top = (y + 14) + "px"; tiles.style.setProperty("--c", g.c);
      const full = Math.floor(r.count), half = r.count - full >= 0.4;
      for (let i = 0; i < full; i++) tiles.appendChild(el("i")); if (half) tiles.appendChild(el("i", "half"));
      n.appendChild(tiles);
      const at = s + (r.at ?? ri * 0.8);
      wipeIn(tl, name, at, 0.24, "l"); T(tl, num, { y: 16, opacity: 0 }, { y: 0, opacity: 1 }, 0.26, at + 0.05);
      Array.from(tiles.children).forEach((t, i) => { T(tl, t, { scale: 0, transformOrigin: "50% 100%" }, { scale: 1 }, 0.22, at + 0.1 + i * (r.step ?? 0.06), "back.out(2)"); });
    });
    const out = s + d - 0.3; Array.from(n.children).forEach(c => slideOut(tl, c, out, 0.26, "l"));
  };
  // ---- focus: two coins merge into one button ----
  C.focus = (n, p, tl, s, d) => {
    const mk = (txt, c, x) => { const e = el("div", "o coin", txt); e.style.setProperty("--c", c); e.style.left = x + "px"; e.style.top = (p.y ?? 390) + "px"; e.style.transformOrigin = "50% 50%"; n.appendChild(e); return e; };
    const a = mk("EAGLE<br>EYE", "#A3262F", 500), b = mk("DEAD<br>EYE", "#A3262F", 1120), f = mk("FOCUS", "#F2558E", 810);
    f.style.opacity = "0";
    const t1 = s + (p.t1 ?? 0), t2 = s + (p.t2 ?? 1.2), t3 = s + (p.t3 ?? 2.4), t4 = s + (p.t4 ?? 3.6);
    spring(tl, a, t1); spring(tl, b, t2); impact(tl, p.shake, t1 + 0.1, 4); impact(tl, p.shake, t2 + 0.1, 4);
    T(tl, a, { x: 0 }, { x: 310 }, 0.5, t3, "power3.inOut"); T(tl, b, { x: 0 }, { x: -310 }, 0.5, t3, "power3.inOut");
    T(tl, a, { opacity: 1 }, { opacity: 0 }, 0.08, t3 + 0.46, "none"); T(tl, b, { opacity: 1 }, { opacity: 0 }, 0.08, t3 + 0.46, "none");
    T(tl, f, { opacity: 0 }, { opacity: 1 }, 0.04, t3 + 0.46, "none"); spring(tl, f, t3 + 0.46); impact(tl, p.shake, t3 + 0.56, 6);
    // the press on "button"
    T(tl, f, { scale: 1, y: 0 }, { scale: 0.94, y: 6 }, 0.1, t4, "power2.in"); T(tl, f, { scale: 0.94, y: 6 }, { scale: 1, y: 0 }, 0.3, t4 + 0.1, "back.out(2)");
    impact(tl, p.shake, t4 + 0.1, 5);
    slideOut(tl, f, s + d - 0.26, 0.26, "u");
  };
  // ---- slider: honor rail flips to the criminal profile rail ----
  C.slider = (n, p, tl, s, d) => {
    const x0 = 360, w = 1200, y = p.y ?? 560;
    const rail = el("div", "rail"); rail.style.left = x0 + "px"; rail.style.top = y + "px"; rail.style.width = w + "px"; n.appendChild(rail);
    const fill = el("div", "fill"); fill.style.left = x0 + "px"; fill.style.top = y + "px"; fill.style.width = w + "px"; fill.style.setProperty("--c", "#A3262F"); n.appendChild(fill);
    const knob = el("div", "knob"); knob.style.left = (x0 - 32) + "px"; knob.style.top = (y - 21) + "px"; n.appendChild(knob);
    const L = el("div", "end", p.l1 || "LOW HONOR"), R = el("div", "end", p.r1 || "HIGH HONOR");
    L.style.left = x0 + "px"; L.style.top = (y + 50) + "px"; L.style.color = "#A3262F"; R.style.right = (1920 - x0 - w) + "px"; R.style.left = "auto"; R.style.top = (y + 50) + "px"; R.style.color = "#A3262F"; n.appendChild(L); n.appendChild(R);
    const L2 = el("div", "end", p.l2 || "PROFESSIONAL"), R2 = el("div", "end", p.r2 || "IRREDEEMABLE");
    L2.style.left = x0 + "px"; L2.style.top = (y + 50) + "px"; L2.style.color = "#F2558E"; R2.style.right = (1920 - x0 - w) + "px"; R2.style.left = "auto"; R2.style.top = (y + 50) + "px"; R2.style.color = "#F2558E"; n.appendChild(L2); n.appendChild(R2);
    const title = el("div", "o kick", p.t1 || "HONOR"); title.style.left = x0 + "px"; title.style.top = (y - 90) + "px"; n.appendChild(title);
    const title2 = el("div", "o kick", p.t2 || "CRIMINAL PROFILE"); title2.style.left = x0 + "px"; title2.style.top = (y - 90) + "px"; n.appendChild(title2);
    const tFlip = s + (p.flipAt ?? 2), tSlide = s + (p.slideAt ?? 4), tHome = s + (p.homeAt ?? 1);
    T(tl, rail, { scaleX: 0, transformOrigin: "0 50%" }, { scaleX: 1 }, 0.4, s); T(tl, fill, { scaleX: 0 }, { scaleX: 0 }, 0.01, s, "none");
    wipeIn(tl, title, s + 0.1, 0.24, "l"); wipeIn(tl, L, s + 0.2, 0.24, "l"); wipeIn(tl, R, s + 0.2, 0.24, "r");
    T(tl, knob, { scale: 0, x: w * 0.5 }, { scale: 1, x: w * 0.5 }, 0.2, s + 0.3, "back.out(2)");
    T(tl, knob, { x: w * 0.5 }, { x: w * 0.9 }, 0.6, tHome, "power2.inOut"); T(tl, fill, { scaleX: 0 }, { scaleX: 0.9 }, 0.6, tHome, "power2.inOut");
    // flip: old labels drop, new labels rise, fill goes pink, knob returns to the centre
    [L, R, title].forEach(e => slideOut(tl, e, tFlip, 0.22, "d"));
    T(tl, L2, { y: 30, opacity: 0 }, { y: 0, opacity: 1 }, 0.26, tFlip + 0.18); T(tl, R2, { y: 30, opacity: 0 }, { y: 0, opacity: 1 }, 0.26, tFlip + 0.18); T(tl, title2, { y: 30, opacity: 0 }, { y: 0, opacity: 1 }, 0.26, tFlip + 0.18);
    T(tl, fill, { "--c": "#A3262F", scaleX: 0.9 }, { "--c": "#F2558E", scaleX: 0.08 }, 0.5, tFlip, "power2.inOut"); T(tl, knob, { x: w * 0.9 }, { x: w * 0.08 }, 0.5, tFlip, "power2.inOut");
    impact(tl, p.shake, tFlip + 0.2, 4);
    // slide all the way to IRREDEEMABLE
    T(tl, knob, { x: w * 0.08 }, { x: w * 1.0 }, 1.0, tSlide, "power2.inOut"); T(tl, fill, { scaleX: 0.08 }, { scaleX: 1.0 }, 1.0, tSlide, "power2.inOut");
    impact(tl, p.shake, tSlide + 1.0, 6);
    const out = s + d - 0.3; [rail, fill, knob, L2, R2, title2].forEach(e => slideOut(tl, e, out, 0.26, "l"));
  };
  // ---- police report icons (our own marks): land one by one, then dock to a top strip ----
  C.report = (n, p, tl, s, d) => {
    const ICON = {
      outfit: `<svg viewBox="0 0 100 100"><path d="M30 18 L42 12 Q50 22 58 12 L70 18 L86 34 L74 46 L70 42 L70 86 L30 86 L30 42 L26 46 L14 34 Z"/></svg>`,
      camera: `<svg viewBox="0 0 100 100"><rect x="12" y="30" width="76" height="50" rx="8"/><circle cx="50" cy="55" r="15"/><path d="M36 30 L42 18 L58 18 L64 30"/></svg>`,
      weapon: `<svg viewBox="0 0 100 100"><path d="M12 34 L84 34 L84 50 L40 50 L36 62 L34 78 L18 78 L22 50 L12 50 Z"/><path d="M52 50 L52 60 L62 60"/></svg>`
    };
    const xs = p.xs || [540, 870, 1200], y = p.y ?? 420;
    const icons = (p.icons || []).map((ic, i) => {
      const e = el("div", "o ico", ICON[ic.kind] + `<b>${ic.label}</b>`); e.style.left = xs[i] + "px"; e.style.top = y + "px"; e.style.transformOrigin = "50% 50%"; n.appendChild(e);
      spring(tl, e, s + ic.at); impact(tl, p.shake, s + ic.at + 0.1, 4); return e;
    });
    if (p.dockAt != null) { // dock: shrink to a strip at the top centre ("icons at the top of your screen")
      icons.forEach((e, i) => T(tl, e, { x: 0, y: 0, scale: 1 }, { x: (i - 1) * 60 + (960 - xs[i] - 90) + 90 * (i - 1) * 0, y: 150 - y, scale: 0.6 }, 0.5, s + p.dockAt, "power3.inOut"));
      const strip = el("div", "o solid"); strip.style.left = "812px"; strip.style.top = "134px"; strip.style.width = "296px"; strip.style.height = "140px"; strip.style.background = "rgba(14,18,38,0.0)"; strip.style.border = "0"; n.appendChild(strip);
      const tag = el("div", "o kick", p.dockLabel || "POLICE REPORT"); tag.style.left = "0"; tag.style.top = "290px"; tag.style.width = "1920px"; tag.style.textAlign = "center"; tag.style.color = "#F2558E"; n.appendChild(tag);
      T(tl, tag, { y: 20, opacity: 0 }, { y: 0, opacity: 1 }, 0.26, s + p.dockAt + 0.35);
      slideOut(tl, tag, s + d - 0.24, 0.24, "u");
    }
    icons.forEach(e => T(tl, e, { opacity: 1 }, { opacity: 0, y: "-=40" }, 0.24, s + d - 0.24, IN));
  };
  // ---- tally of 14 tokens: `lit` light up one by one; optional names under each lit one ----
  // r14: `sides` ("rdr" | "g5" | "g6" per token, string of r/g/p letters or an array) colours each lit token by which half it
  // belongs to (oxblood = Red Dead's, green = GTA 5's, pink = rebuilt for Leonida); `at` = explicit light time per token (s from
  // the graphic's start) so the ten, the three and the one can land on their own words; default stays pink, litAt + i*step.
  const SIDE_COL = { rdr: "#A3262F", r: "#A3262F", g5: "#46B64F", g: "#46B64F", g6: "#F2558E", p: "#F2558E", x: "#F2558E" };
  C.tally = (n, p, tl, s, d) => {
    const of = p.of || 14, lit = p.lit || 0, w = 92, gap = 24, x0 = (1920 - (of * w + (of - 1) * gap)) / 2, y = p.y ?? 500;
    const sides = typeof p.sides === "string" ? p.sides.split("") : (p.sides || []);
    const col = i => SIDE_COL[sides[i]] || "#F2558E";
    const toks = [];
    for (let i = 0; i < of; i++) { const t = el("div", "tok", String(i + 1)); t.style.left = (x0 + i * (w + gap)) + "px"; t.style.top = y + "px"; t.style.transformOrigin = "50% 50%"; n.appendChild(t); toks.push(t); }
    toks.forEach((t, i) => T(tl, t, { scale: 0 }, { scale: 1 }, 0.2, s + 0.02 + i * 0.02, "back.out(2)"));
    const step = p.step ?? 0.14, t0 = s + Math.max(p.litAt ?? 1.0, 0.02 + of * 0.02 + 0.21);
    for (let i = 0; i < lit; i++) {
      const t = toks[i], at = (p.at && p.at[i] != null) ? s + p.at[i] : t0 + i * step;
      T(tl, t, { "--bg": 0 }, { "--bg": 1 }, 0.01, at, "none");
      T(tl, t, { backgroundColor: "#262C4A", color: "rgba(236,235,250,0.35)" }, { backgroundColor: col(i), color: "#FFFFFF" }, 0.12, at, "none");
      T(tl, t, { scale: 1 }, { scale: 1.12 }, 0.08, at, "power2.out"); T(tl, t, { scale: 1.12 }, { scale: 1 }, 0.16, at + 0.08, "power2.inOut");
    }
    if (p.title) { const ti = el("div", "o title", p.title); ti.style.left = "0"; ti.style.width = "1920px"; ti.style.top = (p.titleY ?? 300) + "px"; n.appendChild(ti); T(tl, ti, { y: 30, opacity: 0 }, { y: 0, opacity: 1 }, 0.3, s + (p.titleAt ?? 0)); if (!p.stay) slideOut(tl, ti, s + d - 0.3, 0.3, "u"); }
    if (p.sub) { const su = el("div", "o sub", p.sub); su.style.left = "0"; su.style.width = "1920px"; su.style.top = (p.subY ?? 660) + "px"; n.appendChild(su); T(tl, su, { y: 20, opacity: 0 }, { y: 0, opacity: 1 }, 0.3, s + (p.subAt ?? 0.3)); if (!p.stay) slideOut(tl, su, s + d - 0.3, 0.3, "u"); }
    if (!p.stay) toks.forEach((t, i) => T(tl, t, { y: 0, opacity: 1 }, { y: -40, opacity: 0 }, 0.22, s + d - 0.26 + i * 0.006, IN));
  };
  // ---- end title: dead centre of the frame, a pink rule button on the hit ----
  C.title = (n, p, tl, s, d) => {
    const ti = el("div", "o title", p.text); ti.style.left = "0"; ti.style.width = "1920px"; ti.style.top = (p.y ?? 470) + "px"; ti.style.lineHeight = "1"; n.appendChild(ti);
    if (p.size) ti.style.fontSize = p.size + "px";
    const letters = p.text.split("").map(ch => `<span style="display:inline-block">${ch === " " ? "&nbsp;" : ch}</span>`).join(""); ti.innerHTML = letters;
    Array.from(ti.children).forEach((c, i) => T(tl, c, { y: 40, opacity: 0 }, { y: 0, opacity: 1 }, 0.26, s + i * 0.05));
    if (p.sub) { const su = el("div", "o sub", p.sub); su.style.left = "0"; su.style.width = "1920px"; su.style.top = (p.subY ?? 640) + "px"; n.appendChild(su); T(tl, su, { y: 20, opacity: 0 }, { y: 0, opacity: 1 }, 0.3, s + (p.subAt ?? 1.0)); }
    if (p.ruleAt != null) { const r = el("div", "o rule"); r.style.left = "760px"; r.style.top = (p.ruleY ?? 620) + "px"; r.style.width = "400px"; r.style.transformOrigin = "50% 50%"; n.appendChild(r); T(tl, r, { scaleX: 0 }, { scaleX: 1 }, 0.3, s + p.ruleAt); }
  };

  // ---- navy board (under the Three.js lineage host, and the turn's board) ----
  C.board = (n, p, tl, s, d) => { const b = el("div", "board"); b.appendChild(el("div", "grain")); n.appendChild(b); };
  C.lineage = () => {};   // the Three.js board is a separate composition mounted under this chapter

  window.FK = {
    init(tl, rootSel) {
      const root = document.querySelector(rootSel); if (!root) return;
      window.__hf = window.__hf || {}; window.__hf.buildReady = window.__hf.buildReady || {};
      window.__hf.buildReady["fk" + rootSel] = Promise.all(["400 36px Oswald", "500 36px Oswald", "600 40px Oswald", "700 60px Oswald"].map(f => document.fonts.load(f).catch(() => null))).then(() => document.fonts.ready);
      const shake = root.querySelector(".shake");
      root.querySelectorAll(".fk[data-fk]").forEach(n => {
        let p; try { p = JSON.parse(n.getAttribute("data-fk")); } catch (e) { console.error("bad data-fk", n.id, e); return; }
        const s = parseFloat(n.getAttribute("data-start") || n.getAttribute("data-s") || "0"), d = parseFloat(n.getAttribute("data-duration") || n.getAttribute("data-d") || "1");
        if (n.classList.contains("fkw")) { tl.set(n, { display: "block" }, s); tl.set(n, { display: "none" }, s + d); }
        p.shake = shake; const fn = C[p.type]; if (!fn) { console.error("unknown fk type", p.type); return; }
        REG = []; fn(n, p, tl, s, d); pinStarts(tl, s);
      });
    },
    impact, T, GAMES, pinStarts, beginReg() { REG = []; }
  };
})();
