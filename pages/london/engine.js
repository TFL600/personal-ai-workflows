/* Shared learning engine: streak with banked days, learn new cards, spaced-repetition quiz
   with difficulty, a log of what went well and what did not, confetti. One deck per page:
   the page defines window.DECK before loading this file. */
{
const D = window.DECK;
const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const pad = n => String(n).padStart(2, "0");
const dayKey = d => d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate());
const parseDay = k => { const [y, m, d] = k.split("-").map(Number); return new Date(y, m - 1, d); };
const addDays = (k, n) => { const d = parseDay(k); d.setDate(d.getDate() + n); return dayKey(d); };
const diffDays = (a, b) => Math.round((parseDay(a) - parseDay(b)) / 864e5);
const today = () => dayKey(new Date());
const shuffle = a => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
const pick = a => a[Math.floor(Math.random() * a.length)];
const INTERVAL = [0, 1, 2, 4, 7, 14, 30];
const LEVELS = D.levels || [["easy", "Easy"], ["normal", "Normal"], ["hard", "Hard"]];
let byId = Object.fromEntries(D.cards.map(c => [c.id, c]));
// Cards added later through the page's database (by the daily run) join the embedded ones.
function addCards(list) {
  let added = 0;
  for (const c of list) if (c && c.id && !byId[c.id]) { D.cards.push(c); byId[c.id] = c; added++; }
  D.cards.sort((a, b) => (a.order ?? 0) - (b.order ?? 0));
  return added;
}
D.cards.forEach((c, i) => { if (c.order == null) c.order = i; });
// Light markup for text that comes from the database: **bold**, *italic*, nothing else.
const md = s => esc(s).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/\*(.+?)\*/g, "<i>$1</i>");
const safeUrl = u => /^https:\/\//.test(u || "") ? u : null;
let canSearch = false, sample = null, dict = null, userId = null, feedbackRows = [], replies = {}, poll = null, questions = [];
// One document per person in each of "feedback" (feedback and pronunciation asks, read by the
// owner only) and "questions" (follow-up questions and Claude's answers). Replies from the daily
// run go in "replies/<person>", keyed by the item's time. Lists keep their last 200 items.
const own = { feedback: null, questions: null };
async function appendOwn(col, row) {
  if (!db || !userId) throw new Error("no db");
  if (!own[col]) { // never overwrite items saved earlier that this view has not read yet
    const sn = await db.doc(col + "/" + userId).get();
    const items = sn.exists ? (sn.data().items || []) : [];
    if (col === "feedback") feedbackRows = items.slice(); else questions = items.slice();
    own[col] = true;
  }
  const list = [...(col === "feedback" ? feedbackRows : questions), row].slice(-200);
  if (col === "feedback") feedbackRows = list; else questions = list;
  await db.doc(col + "/" + userId).set({ items: list, updated: row.at });
}
window.learnLog = (kind, row) => { appendOwn("feedback", { ...row, kind, at: new Date().toISOString(), by: userId }).catch(() => {}); };

/* ---------- state and storage ---------- */
let S = null, db = null, docRef = null, saveTimer = null, saving = false, pendingSave = false;
const LS = "learn-" + D.id;
const blank = () => ({ v: 1, cards: {}, days: {}, level: "normal", started: today() });
function seed(s) {
  for (const c of D.cards) if (c.seen && !s.cards[c.id]) s.cards[c.id] = { box: 1, due: today(), r: 0, w: 0, hist: [], learnedOn: null, seen: true };
  return s;
}
function lsGet() { try { return JSON.parse(localStorage.getItem(LS)); } catch { return null; } }
function lsSet() { try { localStorage.setItem(LS, JSON.stringify(S)); } catch {} }
function save() {
  lsSet();
  if (!docRef) return;
  clearTimeout(saveTimer);
  saveTimer = setTimeout(flush, 700);
}
async function flush() {
  if (saving) { pendingSave = true; return; }
  saving = true;
  try { await docRef.set({ ...JSON.parse(JSON.stringify(S)), summary: summary(), updatedAt: new Date().toISOString() }); note(""); }
  catch { note(D.saveHelp || "Progress is saved on this device only for now."); }
  saving = false;
  if (pendingSave) { pendingSave = false; flush(); }
}
function note(t) { const n = $("#ln-note"); if (n) { n.textContent = t; n.hidden = !t; } }

/* ---------- streak: every day needs its new-card goal and its quiz goal; extra work banks days ---------- */
function streakInfo() {
  const t = today();
  const keys = Object.keys(S.days).sort();
  if (!keys.length) return { streak: 0, bankN: 0, bankQ: 0, todayDone: false, covered: {} };
  let bankN = 0, bankQ = 0, streak = 0, covered = {}, todayDone = false;
  const needQ = k => (learnedBy(k) ? D.quizGoal : 0);
  for (let k = keys[0]; k <= t; k = addDays(k, 1)) {
    const d = S.days[k] || {};
    bankN += d.n || 0; bankQ += d.q || 0;
    const nq = needQ(k);
    if (bankN >= D.newGoal && bankQ >= nq) {
      bankN -= D.newGoal; bankQ -= nq; streak++; covered[k] = (d.n || d.q) ? "done" : "banked";
      if (k === t) todayDone = true;
    } else if (k !== t) { streak = 0; bankN = 0; bankQ = 0; covered[k] = "missed"; }
  }
  return { streak, bankN, bankQ, todayDone, covered };
}
// Whether any card had been learned by the start of that day's quiz (first day: the quiz needs something to ask).
function learnedBy(k) { return Object.values(S.cards).some(c => c.seen || (c.learnedOn && c.learnedOn <= k)); }
function bankedDays(si) {
  const t = today(), d = S.days[t] || {};
  let n = si.bankN, q = si.bankQ, days = 0;
  if (!si.todayDone) return 0;
  while (n >= D.newGoal && q >= D.quizGoal) { n -= D.newGoal; q -= D.quizGoal; days++; }
  return days;
}
function summary() {
  const si = streakInfo(), t = today(), d = S.days[t] || {};
  const learned = Object.keys(S.cards).length;
  const next = D.cards.find(c => !S.cards[c.id]);
  const weak = Object.entries(S.cards).filter(([, c]) => c.hist.length && !c.hist[c.hist.length - 1]).map(([id]) => id);
  return { streak: si.streak, banked: bankedDays(si), todayNew: d.n || 0, todayQuiz: d.q || 0, todayDone: si.todayDone, learned, total: D.cards.length, next: next ? next.id : null, weak, lastActive: lastActive(), level: S.level };
}
function lastActive() { const k = Object.keys(S.days).filter(k => S.days[k].n || S.days[k].q).sort(); return k[k.length - 1] || null; }
function bump(field, n = 1) { const t = today(); S.days[t] = S.days[t] || { n: 0, q: 0, qr: 0 }; S.days[t][field] = (S.days[t][field] || 0) + n; }

/* ---------- spaced repetition ---------- */
function learn(card) {
  S.cards[card.id] = { box: 1, due: addDays(today(), 1), r: 0, w: 0, hist: [], learnedOn: today() };
  bump("n");
}
function grade(card, right) {
  const c = S.cards[card.id];
  c.hist.push(right ? 1 : 0); if (c.hist.length > 8) c.hist.shift();
  if (right) { c.r++; c.box = Math.min(c.box + 1, INTERVAL.length - 1); c.due = addDays(today(), INTERVAL[c.box]); }
  else { c.w++; c.box = 1; c.due = today(); }
  c.last = today();
  S.run = [...(S.run || []), right ? 1 : 0].slice(-10);
  bump("q"); if (right) bump("qr");
}
// How the last ten answers went, as a push one way or the other: mostly right means new cards, mostly wrong
// means more quiz before adding any (30 Dec). In between, or with too few answers, nothing.
function nudge() {
  const run = S.run || [], n = run.reduce((a, x) => a + x, 0); if (run.length < 6) return null;
  const of = `${n} of your last ${run.length} right`;
  if (n / run.length >= .8 && D.cards.some(c => !S.cards[c.id])) return { go: "learn", text: `${of}. You are ready for something new.` };
  if (n / run.length <= .5) return { go: "quiz", text: `${of}. A bit more quiz first will help these stick.` };
  return null;
}
function choose(recent) {
  const t = today();
  let pool = Object.keys(S.cards).filter(id => byId[id]).map(id => ({ id, c: S.cards[id] }));
  if (!pool.length) return null;
  // quizWeight(card, progress): a deck can favour its current themes, 0 retires a card from the quiz (Dutch page, 2 Jan).
  const theme = p => D.quizWeight ? D.quizWeight(byId[p.id], p.c) : 1, live = pool.filter(p => theme(p) > 0);
  if (live.length >= 4) pool = live;
  // restDays: a card asked in the last few days rests, and cards never asked come first (Dutch page, 29 Dec).
  const rest = D.restDays ? pool.filter(({ c }) => !c.last || diffDays(t, c.last) >= D.restDays) : pool;
  if (rest.length >= 4) pool = rest;
  const avoid = new Set(recent.slice(-Math.min(3, pool.length - 1)));
  const w = ({ id, c }) => {
    if (avoid.has(id)) return 0;
    const due = diffDays(t, c.due) >= 0, weak = c.hist.length ? !c.hist[c.hist.length - 1] || c.w > c.r : c.box <= 1, strong = c.box >= 3;
    if (S.level === "easy") return (strong ? 4 : 0) + (due ? 2 : 0.5) + (weak ? 0.5 : 0) + 0.2;
    if (S.level === "hard" || S.level === "expert") return (weak ? 6 : 0) + (due ? 3 : 0) + (strong ? 0.2 : 1) + 0.1;
    return (due ? 4 : 0.6) + (weak ? 2 : 0) + 0.2;
  };
  const ws = pool.map(p => [p, w(p) && (w(p) + (D.restDays && !p.c.hist.length ? 12 : 0)) * (theme(p) || 1)]), tot = ws.reduce((a, [, x]) => a + x, 0);
  if (!tot) return byId[pool[0].id];
  let r = Math.random() * tot;
  for (const [p, x] of ws) { if ((r -= x) <= 0) return byId[p.id]; }
  return byId[ws[ws.length - 1][0].id];
}

/* ---------- helpers for decks ---------- */
const norm = s => String(s).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9 ]+/g, " ").replace(/\s+/g, " ").trim();
function lev(a, b) {
  const m = a.length, n = b.length, d = Array.from({ length: m + 1 }, (_, i) => [i]);
  for (let j = 1; j <= n; j++) d[0][j] = j;
  for (let i = 1; i <= m; i++) for (let j = 1; j <= n; j++) d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
  return d[m][n];
}
function typedCheck(input, answers) {
  const a = norm(input);
  let best = 0;
  for (const ans of [].concat(answers)) { const b = norm(ans); const sim = 1 - lev(a, b) / Math.max(a.length, b.length, 1); best = Math.max(best, sim); }
  return { right: best >= 0.86, exact: best === 1, sim: best };
}
// What was typed, whole, with the words that are not in the closest accepted answer marked.
function typedDiff(input, answers) {
  const list = [].concat(answers), a = norm(input);
  const best = list.slice().sort((x, y) => lev(a, norm(x)) - lev(a, norm(y)))[0] || "";
  const A = String(input).trim().split(/\s+/), B = String(best).trim().split(/\s+/), n = A.map(norm), m = B.map(norm);
  const L = Array.from({ length: A.length + 1 }, () => Array(B.length + 1).fill(0));
  for (let i = A.length - 1; i >= 0; i--) for (let j = B.length - 1; j >= 0; j--) L[i][j] = n[i] === m[j] ? 1 + L[i + 1][j + 1] : Math.max(L[i + 1][j], L[i][j + 1]);
  const out = []; let i = 0, j = 0;
  while (i < A.length) {
    if (j < B.length && n[i] === m[j]) { out.push(esc(A[i])); i++; j++; }
    else if (j < B.length && L[i][j + 1] >= L[i + 1][j]) j++;
    else out.push(`<mark>${esc(A[i])}</mark>`), i++;
  }
  return { html: out.join(" "), best };
}
const others = (card, f, n = 3, filter = () => true) => shuffle(D.cards.filter(c => c.id !== card.id && filter(c)).map(f).filter((v, i, a) => v && a.indexOf(v) === i && v !== f(card))).slice(0, n);
const H = { esc, md, safeUrl, shuffle, pick, others, typedCheck, norm, learned: () => Object.keys(S.cards).map(id => byId[id]).filter(Boolean), state: id => S.cards[id] };
D.helpers = H;

/* ---------- confetti ---------- */
function confetti() {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const cv = document.createElement("canvas"); cv.className = "ln-confetti"; document.body.append(cv);
  const ctx = cv.getContext("2d"), W = cv.width = innerWidth * devicePixelRatio, Hh = cv.height = innerHeight * devicePixelRatio;
  const cols = D.confetti || ["#ff6b00", "#21468b", "#ffffff", "#ffd300"];
  const ps = Array.from({ length: 140 }, () => ({ x: W / 2 + (Math.random() - .5) * W * .3, y: Hh * .35, vx: (Math.random() - .5) * 22, vy: -Math.random() * 22 - 6, r: Math.random() * 6 + 4, c: pick(cols), a: Math.random() * 6, va: (Math.random() - .5) * .4 }));
  let f = 0;
  (function step() {
    ctx.clearRect(0, 0, W, Hh);
    for (const p of ps) { p.vy += .55; p.vx *= .99; p.x += p.vx; p.y += p.vy; p.a += p.va; ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(p.a); ctx.fillStyle = p.c; ctx.fillRect(-p.r, -p.r / 2, p.r * 2, p.r); ctx.restore(); }
    if (++f < 150) requestAnimationFrame(step); else cv.remove();
  })();
}

/* ---------- layout ---------- */
const root = $("#app");
root.innerHTML = `
<header class="ln-top">
  <div class="ln-brand"><h1>${esc(D.title)}</h1><p>${esc(D.subtitle || "")}</p></div>
  <div class="ln-streak" id="ln-streak"></div>
</header>
<div class="ln-today" id="ln-today"></div>
<nav class="ln-tabs" role="tablist">
  <button role="tab" data-tab="learn">${esc(D.learnLabel || "New")}</button>
  <button role="tab" data-tab="quiz">Quiz</button>
  <button role="tab" data-tab="log">Log</button>
  ${(D.tabs || []).map(t => `<button role="tab" data-tab="${esc(t.id)}">${esc(t.label)}</button>`).join("")}
</nav>
<p class="ln-note" id="ln-note" hidden></p>
<main id="ln-main"></main>
<footer class="ln-foot">${D.footer || ""}</footer>`;
let tab = "learn";
root.querySelectorAll("[data-tab]").forEach(b => b.addEventListener("click", () => { tab = b.dataset.tab; render(); }));

function header() {
  const si = streakInfo(), t = today(), d = S.days[t] || {}, banked = bankedDays(si);
  const flame = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2c1 4 5 6 5 11a5 5 0 0 1-10 0c0-2 1-3.5 2-4.5 0 2 1 3 2 3-1-3 0-6 1-9.5z"/></svg>`;
  $("#ln-streak").innerHTML = `<div class="ln-flame ${si.todayDone ? "lit" : ""}">${flame}<b>${si.streak}</b></div><span>${si.streak === 1 ? "day" : "days"} streak${banked ? ` · ${banked} ${banked === 1 ? "day" : "days"} banked` : ""}</span>`;
  const hasLearned = learnedBy(t) || (d.n || 0) > 0;
  const nq = Math.min(d.q || 0, D.quizGoal), nn = Math.min(d.n || 0, D.newGoal);
  const ring = (v, max, label, sub) => `<button class="ln-ring ${v >= max ? "full" : ""}" data-go="${label === "Quiz" ? "quiz" : "learn"}"><svg viewBox="0 0 36 36"><circle cx="18" cy="18" r="15.5" class="bg"/><circle cx="18" cy="18" r="15.5" class="fg" stroke-dasharray="${(97.4 * v / max).toFixed(1)} 97.4"/></svg><span><b>${label}</b><small>${sub}</small></span></button>`;
  $("#ln-today").innerHTML =
    ring(nn, D.newGoal, D.learnLabel || "New", `${d.n || 0} of ${D.newGoal} today`) +
    ring(hasLearned ? nq : 0, D.quizGoal, "Quiz", hasLearned ? `${d.q || 0} of ${D.quizGoal} today` : "after your first") +
    `<p class="ln-rule">${si.todayDone ? (banked ? `Today is done, and ${banked} more ${banked === 1 ? "day is" : "days are"} covered.` : "Today is done. Anything more banks tomorrow.") : `Do ${D.newGoal} new and ${D.quizGoal} quiz to keep the streak. Do extra and it covers the next days.`}</p>`;
  $("#ln-today").querySelectorAll("[data-go]").forEach(b => b.addEventListener("click", () => { tab = b.dataset.go; render(); }));
  root.querySelectorAll("[data-tab]").forEach(b => b.setAttribute("aria-selected", b.dataset.tab === tab));
}

/* ---------- learn ---------- */
let browse = null; // id of a learned card being looked at again
// The learn tab opens on a button, never on a card (17 Dec: opening a card counts as reading it, so a card
// shown unasked would land in the quiz unread). A card counts as learned once the reader opens it.
let opened = null, pendingCheer = null;
const nounL = () => (D.noun || "card").toLowerCase();
function openNext(main) {
  const next = D.cards.find(c => !S.cards[c.id]);
  if (!next) { opened = null; render(); return; }
  const before = streakInfo().todayDone;
  learn(next); save();
  opened = next.id;
  const after = streakInfo().todayDone, dd = S.days[today()];
  if (dd.n === D.newGoal) pendingCheer = [(dd.q || 0) < D.quizGoal ? `That was today's ${D.newGoal === 1 ? nounL() : D.newGoal + " " + nounL() + "s"}. Now ${D.quizGoal} quick quiz questions.` : "New one done for today.", !before && after];
  render(); window.scrollTo(0, 0);
}
function leaveCard(go) {
  opened = null;
  if (pendingCheer) { const [m, big] = pendingCheer; pendingCheer = null; celebrate(m, big); return; }
  if (go === "next") return openNext();
  tab = go; render();
}
function renderLearn(main) {
  const t = today(), d = S.days[t] || {};
  const card = browse ? byId[browse] : opened ? byId[opened] : null;
  const next = D.cards.find(c => !S.cards[c.id]);
  if (!card) {
    if (!next) { main.innerHTML = `<section class="ln-card ln-empty"><h2>All ${D.cards.length} learned</h2><p>${esc(D.allDone || "New ones arrive soon. The quiz keeps going in the meantime.")}</p><button class="ln-btn" data-go="quiz">Go to the quiz</button></section>`; main.querySelector("[data-go]").onclick = () => { tab = "quiz"; render(); }; return; }
    const n = d.n || 0, left = Math.max(0, D.newGoal - n), nu = nudge(), more = nu && nu.go === "quiz";
    main.innerHTML = `<section class="ln-card ln-start"><p class="ln-meta">${left ? `${left} new ${left === 1 ? nounL() : nounL() + "s"} to go today` : "Today's new ones are done. More banks a day."}</p>${nu ? `<p class="ln-explain ln-nudge">${esc(nu.text)}</p>` : ""}
      <button class="ln-btn ${more ? "" : "primary "}ln-big" id="ln-open">${esc(n ? (D.showNext || `Show me the next ${nounL()}`) : (D.showFirst || `Show me today's first ${nounL()}`))}</button>
      ${Object.keys(S.cards).length ? `<button class="ln-btn${more ? " primary" : ""}" id="ln-toquiz">Go to quiz</button>` : ""}</section>`;
    main.querySelector("#ln-open").onclick = () => openNext();
    const tq = main.querySelector("#ln-toquiz"); if (tq) tq.onclick = () => { tab = "quiz"; render(); };
    return;
  }
  const n = D.cards.indexOf(card) + 1, extra = (d.n || 0) > D.newGoal && !browse;
  main.innerHTML = `<section class="ln-card ln-learn"><div class="ln-metarow"><div class="ln-meta">${browse ? "Looking back" : `${esc(D.noun || "Card")} ${n} of ${D.cards.length}`}${extra ? ` · extra, banks a day` : ""}</div>${srcHtml(card)}</div><div class="ln-body"></div>${videoHtml(card)}
  <div class="ln-actions">${browse ? `<button class="ln-btn" id="ln-back">Back</button>` : `${next ? `<button class="ln-btn primary" id="ln-next">${esc(D.nextLabel || "Next " + nounL())}</button>` : ""}<button class="ln-btn${next ? "" : " primary"}" id="ln-toquiz">Go to quiz</button>`}</div><div class="ln-askwrap"></div><button class="ln-link ln-fbcard" type="button">Feedback on this ${esc(nounL())}</button></section>`;
  D.renderLearn(card, main.querySelector(".ln-body"), H);
  askBox(card, main.querySelector(".ln-askwrap"));
  main.querySelector(".ln-fbcard").onclick = () => openFeedback(card);
  if (browse) { main.querySelector("#ln-back").onclick = () => { browse = null; tab = "log"; render(); }; return; }
  const nb = main.querySelector("#ln-next"); if (nb) nb.onclick = () => leaveCard("next");
  main.querySelector("#ln-toquiz").onclick = () => leaveCard("quiz");
}
// Now and then a multiple-choice question about what to add next (28 Dec). The daily run writes it to
// replies/<person>.poll as {id, q, options}; the answer is saved as a feedback item carrying the poll's id.
function pollOpen() { return !!(poll && poll.id && Array.isArray(poll.options) && poll.options.length && own.feedback && !feedbackRows.some(r => r.poll === poll.id)); }
function pollBox() {
  const p = poll, box = document.createElement("section"); box.className = "ln-card ln-poll";
  box.innerHTML = `<h3>${esc(p.q)}</h3><p class="ln-explain">Pick as many as you like.</p><div class="ln-chips">${p.options.map((o, i) => `<button type="button" class="ln-chip" aria-pressed="false" data-i="${i}">${esc(o)}</button>`).join("")}</div><div class="ln-actions"><button type="button" class="ln-btn primary">Send</button></div>`;
  box.querySelectorAll(".ln-chip").forEach(b => b.onclick = () => b.setAttribute("aria-pressed", b.getAttribute("aria-pressed") !== "true"));
  box.querySelector(".ln-btn").onclick = async () => {
    const sel = [...box.querySelectorAll('.ln-chip[aria-pressed="true"]')].map(b => p.options[+b.dataset.i]); if (!sel.length) return;
    try { await appendOwn("feedback", { kind: "feedback", poll: p.id, text: `${p.q} ${sel.join(", ")}`, at: new Date().toISOString(), tab: "learn", card: null }); box.innerHTML = `<p class="ln-explain">Thanks. The next batch follows your pick.</p>`; }
    catch { box.querySelector(".ln-actions").insertAdjacentHTML("beforeend", `<p class="ln-meta">Could not save just now.</p>`); }
  };
  return box;
}
function showPoll() { // it arrives after the first render; never redraw over something being read or typed
  const t = document.getElementById("ln-fbtext");
  if (tab === "learn" && !opened && !browse && pollOpen() && !$(".ln-poll") && !$(".ln-cheer") && !(t && t.value)) render();
}
function celebrate(msg, big) {
  confetti();
  const main = $("#ln-main");
  header();
  const si = streakInfo();
  main.innerHTML = `<section class="ln-card ln-cheer"><h2>${big ? `Streak: ${si.streak} ${si.streak === 1 ? "day" : "days"}` : "Nice"}</h2><p>${msg}</p><div class="ln-actions">
  ${(S.days[today()].q || 0) < D.quizGoal ? `<button class="ln-btn primary" data-go="quiz">Start the quiz</button>` : `<button class="ln-btn primary" data-go="quiz">Keep going: more quiz</button>`}
  <button class="ln-btn" data-go="learn">${esc(D.another || "Learn another")}</button></div></section>`;
  main.querySelectorAll("[data-go]").forEach(b => b.onclick = () => { tab = b.dataset.go; if (tab === "learn") openNext(); else render(); });
}

/* ---------- quiz ---------- */
let Q = null, recent = [];
function nextQuestion() {
  const card = choose(recent);
  if (!card) return null;
  recent.push(card.id); if (recent.length > 6) recent.shift();
  const q = D.makeQuestion(card, S.level, H);
  q.card = card;
  return q;
}
function renderQuiz(main) {
  if (!Object.keys(S.cards).length) { main.innerHTML = `<section class="ln-card ln-empty"><h2>Nothing to quiz yet</h2><p>Learn your first ${esc((D.noun || "card").toLowerCase())} and the quiz opens.</p><button class="ln-btn primary" data-go="learn">Learn one</button></section>`; main.querySelector("[data-go]").onclick = () => { tab = "learn"; render(); }; return; }
  if (!Q || Q.answered && Q.moved) Q = nextQuestion();
  const d = S.days[today()] || {}, done = d.q || 0;
  main.innerHTML = `<div class="ln-level" role="radiogroup" aria-label="Difficulty">${LEVELS.map(([k, l]) => `<button role="radio" aria-checked="${S.level === k}" data-level="${k}">${l}</button>`).join("")}</div>
  <p class="ln-levelnote">${esc((D.levelNotes || {})[S.level] || "")}</p>
  <section class="ln-card ln-q"><div class="ln-metarow"><div class="ln-meta">${done < D.quizGoal ? `Question ${done + 1} of ${D.quizGoal}` : `Extra question ${done - D.quizGoal + 1}`}</div>${srcHtml(Q.card)}</div><div class="ln-qbody"></div><div class="ln-answer"></div><div class="ln-feedback" aria-live="polite"></div><div class="ln-askwrap"></div></section>`;
  main.querySelectorAll("[data-level]").forEach(b => b.onclick = () => { S.level = b.dataset.level; save(); Q = nextQuestion(); render(); });
  drawQuestion(main);
}
function drawQuestion(main) {
  const q = Q, body = main.querySelector(".ln-qbody"), ans = main.querySelector(".ln-answer"), fb = main.querySelector(".ln-feedback");
  body.innerHTML = q.html || "";
  if (q.mount) q.mount(body, H);
  const finish = (right, chosenText, opts = {}) => {
    if (q.answered) return;
    q.answered = true; q.right = right;
    const wasDone = streakInfo().todayDone;
    grade(q.card, right); save();
    const d = S.days[today()];
    fb.innerHTML = `<div class="ln-verdict ${right ? "ok" : "no"}">${right ? (opts.almost ? "Right, nearly word for word" : pick(D.praise || ["Right", "Yes", "Spot on"])) : "Not quite"}</div>
      ${opts.typed && (!right || opts.almost) ? (t => `<p class="ln-typed"><small>You wrote</small>${t.html}</p>${q.showAccept ? `<p class="ln-typed"><small>Right answer</small>${esc(t.best)}</p>` : ""}`)(typedDiff(chosenText, q.accept)) : ""}
      ${!right || opts.almost ? `<p class="ln-correct">${opts.typed ? `<small>${q.showAccept ? "Whole sentence" : "Right answer"}</small>` : ""}${q.answerHtml || esc(q.answerText || "")}</p>` : ""}
      ${q.explain ? `<p class="ln-explain">${q.explain}</p>` : ""}
      ${!right && opts.typed ? `<button class="ln-link" id="ln-override">I had it right</button>` : ""}
      <div class="ln-actions"><button class="ln-btn primary" id="ln-next">${d.q === D.quizGoal ? "Finish" : "Next"}</button></div>`;
    const nu = d.q > D.quizGoal && d.q % 5 === 0 ? nudge() : null;
    if (nu) {
      const p = document.createElement("p"); p.className = "ln-explain ln-nudge"; p.textContent = nu.text + (nu.go === "learn" ? " " : "");
      if (nu.go === "learn") { const b = document.createElement("button"); b.className = "ln-link"; b.textContent = D.another || "Learn another"; b.onclick = () => { q.moved = true; tab = "learn"; openNext(); }; p.append(b); }
      fb.insertBefore(p, fb.querySelector(".ln-actions"));
    }
    if (q.reveal) q.reveal(body, right, H);
    if (!right) { // the same view as when it was learned, to revise
      const rv = document.createElement("div"); rv.className = "ln-revise";
      rv.innerHTML = `<p class="ln-meta">Revise</p><div class="ln-body"></div>${videoHtml(q.card)}`;
      D.renderLearn(q.card, rv.querySelector(".ln-body"), H);
      fb.insertBefore(rv, fb.querySelector(".ln-actions"));
    }
    askBox(q.card, main.querySelector(".ln-askwrap"));
    const ov = fb.querySelector("#ln-override");
    if (ov) ov.onclick = () => { const c = S.cards[q.card.id]; c.hist[c.hist.length - 1] = 1; if (S.run) S.run[S.run.length - 1] = 1; c.w--; c.r++; c.box = Math.min(2, INTERVAL.length - 1); c.due = addDays(today(), INTERVAL[c.box]); bump("qr"); save(); ov.replaceWith(Object.assign(document.createElement("p"), { className: "ln-explain", textContent: "Counted as right." })); };
    const nx = fb.querySelector("#ln-next");
    nx.onclick = () => {
      q.moved = true;
      if (d.q === D.quizGoal) { const nowDone = streakInfo().todayDone; celebrateQuiz(!wasDone && nowDone); }
      else render();
    };
    nx.focus({ preventScroll: true });
  };
  if (q.kind === "mc") {
    ans.innerHTML = `<div class="ln-opts">${q.options.map((o, i) => `<button class="ln-opt" data-i="${i}">${q.optionHtml ? q.optionHtml(o) : esc(o)}</button>`).join("")}</div>`;
    ans.querySelectorAll(".ln-opt").forEach(b => b.onclick = () => {
      if (q.answered) return;
      const i = +b.dataset.i, right = i === q.answer;
      ans.querySelectorAll(".ln-opt").forEach((x, j) => { x.disabled = true; if (j === q.answer) x.classList.add("ok"); });
      if (!right) b.classList.add("no");
      finish(right);
    });
  } else if (q.kind === "type") {
    ans.innerHTML = `<form class="ln-type"><input id="ln-in" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="${esc(q.placeholder || "Type your answer")}" aria-label="Your answer"><button class="ln-btn primary">Check</button></form>${q.hint ? `<button class="ln-link" id="ln-hint">Hint</button>` : ""}`;
    const f = ans.querySelector("form"), inp = ans.querySelector("input");
    f.onsubmit = e => { e.preventDefault(); if (q.answered || !inp.value.trim()) return; const r = typedCheck(inp.value, q.accept); inp.disabled = true; finish(r.right, inp.value, { typed: true, almost: r.right && !r.exact }); };
    const h = ans.querySelector("#ln-hint"); if (h) h.onclick = () => { h.replaceWith(Object.assign(document.createElement("p"), { className: "ln-explain", textContent: q.hint })); };
    setTimeout(() => inp.focus({ preventScroll: true }), 50);
  } else if (q.kind === "tap") {
    ans.innerHTML = `<p class="ln-explain">${esc(q.tapPrompt || "Tap the map.")}</p>`;
    q.onTap = right => finish(right);
  } else if (q.kind === "multi") {
    ans.innerHTML = `<div class="ln-chips">${q.options.map((o, i) => `<button class="ln-chip" aria-pressed="false" data-i="${i}">${q.optionHtml ? q.optionHtml(o) : esc(o)}</button>`).join("")}</div><div class="ln-actions"><button class="ln-btn primary" id="ln-check">Check</button></div>`;
    ans.querySelectorAll(".ln-chip").forEach(b => b.onclick = () => { if (!q.answered) b.setAttribute("aria-pressed", b.getAttribute("aria-pressed") !== "true"); });
    ans.querySelector("#ln-check").onclick = () => {
      if (q.answered) return;
      const sel = [...ans.querySelectorAll(".ln-chip")].filter(b => b.getAttribute("aria-pressed") === "true").map(b => +b.dataset.i);
      const want = new Set(q.answers), right = sel.length === want.size && sel.every(i => want.has(i));
      ans.querySelectorAll(".ln-chip").forEach((b, i) => {
        b.disabled = true; const picked = sel.includes(i), tag = t => b.insertAdjacentHTML("beforeend", `<em class="ln-mark">${t}</em>`);
        if (want.has(i) && picked) { b.classList.add("ok"); tag("&#10003; you picked, right"); }
        else if (want.has(i)) { b.classList.add("miss"); tag("missed"); }
        else if (picked) { b.classList.add("no"); tag("&#10007; you picked, wrong"); }
        else b.classList.add("off");
      });
      ans.querySelector("#ln-check").remove();
      finish(right);
    };
  }
}
function celebrateQuiz(big) {
  confetti();
  header();
  const si = streakInfo(), d = S.days[today()], main = $("#ln-main"), nNeeded = (d.n || 0) < D.newGoal;
  main.innerHTML = `<section class="ln-card ln-cheer"><h2>${big ? `Streak: ${si.streak} ${si.streak === 1 ? "day" : "days"}` : "Quiz done"}</h2><p>${d.qr || 0} of ${d.q} right today.${nNeeded ? ` One ${esc((D.noun || "card").toLowerCase())} still to learn for today.` : " On a roll? Keep going as long as you like."}</p>
  <div class="ln-actions"><button class="ln-btn primary" data-go="${nNeeded ? "learn" : "quiz"}">${nNeeded ? "Learn today's one" : "Keep going"}</button><button class="ln-btn" data-go="log">See the log</button></div></section>`;
  main.querySelectorAll("[data-go]").forEach(b => b.onclick = () => { tab = b.dataset.go; Q = null; render(); });
}

/* ---------- log ---------- */
function renderLog(main) {
  const si = streakInfo(), t = today();
  const ids = Object.keys(S.cards).filter(id => byId[id]);
  const all = Object.values(S.days).reduce((a, d) => ({ q: a.q + (d.q || 0), r: a.r + (d.qr || 0) }), { q: 0, r: 0 });
  const weak = ids.filter(id => { const c = S.cards[id]; return c.hist.length && (!c.hist[c.hist.length - 1] || c.w > c.r); });
  const good = ids.filter(id => { const c = S.cards[id]; return c.box >= 3 && c.hist.length && c.hist[c.hist.length - 1]; });
  const strip = Array.from({ length: 14 }, (_, i) => addDays(t, i - 13)).map(k => `<i class="${si.covered[k] || (k === t ? "today" : "")}" title="${k}"></i>`).join("");
  const item = id => { const c = S.cards[id]; return `<li><button class="ln-row" data-id="${esc(id)}"><span>${esc(D.label(byId[id]))}</span><small>${c.r} right · ${c.w} wrong</small></button></li>`; };
  main.innerHTML = `<section class="ln-card"><div class="ln-stats">
    <div><b>${ids.length}</b><small>of ${D.cards.length} learned</small></div>
    <div><b>${all.q}</b><small>quiz answers</small></div>
    <div><b>${all.q ? Math.round(100 * all.r / all.q) : 0}%</b><small>right</small></div></div>
    <div class="ln-strip" aria-label="Last 14 days">${strip}</div><p class="ln-key"><i class="done"></i> done <i class="banked"></i> covered by extra <i class="missed"></i> missed</p></section>
  <section class="ln-card"><h3>Needs work</h3>${weak.length ? `<ul class="ln-list">${weak.map(item).join("")}</ul>` : `<p class="ln-explain">Nothing yet. Misses land here and come back more often on Hard.</p>`}</section>
  <section class="ln-card"><h3>Going well</h3>${good.length ? `<ul class="ln-list">${good.map(item).join("")}</ul>` : `<p class="ln-explain">Cards you get right a few times in a row land here. Easy mode brings them back for confidence.</p>`}</section>
  <section class="ln-card"><h3>Everything learned</h3>${ids.length ? `<ul class="ln-list">${ids.map(item).join("")}</ul>` : `<p class="ln-explain">Nothing learned yet.</p>`}</section>
  <p class="ln-reset"><button class="ln-link" id="ln-reset">Reset all progress</button></p>`;
  main.querySelectorAll(".ln-row").forEach(b => b.onclick = () => { browse = b.dataset.id; tab = "learn"; render(); });
  main.querySelector("#ln-reset").onclick = e => {
    const b = e.target;
    if (b.dataset.sure) { S = seed(blank()); Q = null; save(); render(); return; }
    b.dataset.sure = 1; b.textContent = "Tap again to wipe the streak and every card";
  };
}

function render() {
  header();
  const main = $("#ln-main");
  if (tab !== "learn") { browse = null; opened = null; }
  if (tab === "learn") renderLearn(main);
  else if (tab === "quiz") renderQuiz(main);
  else if ((D.tabs || []).some(t => t.id === tab)) { main.innerHTML = ""; D.tabs.find(t => t.id === tab).render(main, H); }
  else renderLog(main);
  if (tab === "learn" && !opened && !browse && pollOpen()) main.append(pollBox());
  main.append(feedbackBox());
}

/* ---------- sources, videos ---------- */
function srcHtml(c) {
  const u = c && c.src && safeUrl(c.src.url);
  if (!c || !c.src) return "";
  return `<div class="ln-src">Source: ${u ? `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(c.src.label || "link")}</a>` : esc(c.src.label)}</div>`;
}
function videoHtml(c) {
  const u = c.video && safeUrl(c.video.url);
  return u ? `<a class="ln-video" href="${esc(u)}" target="_blank" rel="noopener"><span aria-hidden="true">&#9654;</span> ${esc(c.video.label || "Watch")}</a>` : "";
}

/* ---------- follow-up questions to Claude (decks with ask: true) ---------- */
function askBox(card, wrap) {
  if (!wrap || !D.ask || !sample) return;
  const prev = questions.filter(x => x.card === card.id);
  wrap.innerHTML = `<details class="ln-ask" ${prev.length ? "open" : ""}><summary>Ask about this</summary>
    <div class="ln-qa">${prev.map(x => `<p class="ln-you">${esc(x.q)}</p><p class="ln-claude">${md(x.a || "...")}</p>${srcLinks(x.sources)}`).join("")}</div>
    <form class="ln-askform"><textarea id="ask-${esc(card.id)}" rows="2" placeholder="${esc(D.askHint || "A question, or: so if I understand it right, ...")}"></textarea>
    <div class="ln-actions">${dict ? `<button type="button" class="ln-btn ln-mic">Speak</button>` : ""}<button class="ln-btn primary">Ask</button></div></form></details>`;
  const f = wrap.querySelector("form"), ta = f.querySelector("textarea"), qa = wrap.querySelector(".ln-qa");
  micButton(f.querySelector(".ln-mic"), ta);
  f.onsubmit = async e => {
    e.preventDefault();
    const q = ta.value.trim(); if (!q) return;
    ta.value = ""; const you = document.createElement("p"); you.className = "ln-you"; you.textContent = q;
    const ans = document.createElement("p"); ans.className = "ln-claude"; ans.textContent = "Thinking...";
    qa.append(you, ans);
    const searching = canSearch && !!D.askSearch;
    if (searching) ans.textContent = "Reading the source...";
    const history = prev.flatMap(x => [{ role: "user", content: x.q }, { role: "assistant", content: x.a || "" }]);
    const ctx = `${D.askContext || "You are a friendly tutor."}\nThe card the learner is on:\n${D.label(card)}\n${(card.text || card.en || "").replace(/<[^>]+>/g, "")}${card.src ? "\nSource: " + card.src.label + " " + (card.src.url || "") : ""}\n${searching ? "\nYou can search the web. When the card does not settle the question, search for the card's source (its title, authors or organisation) and answer from what the source itself says, naming the section or figure where you can. Prefer the newest sources." : ""}\nAnswer in at most ${searching ? 160 : 120} words, plain British English, no headings. If they state their understanding, say plainly what is right and what is off. If unsure, say so.`;
    try {
      const r = await sample([{ role: "user", content: ctx + "\n\nFirst question: " + (history.length ? history[0].content : q) }, ...history.slice(1), ...(history.length ? [{ role: "user", content: q }] : [])], { cache: false, ...(searching ? { webSearch: true } : {}), onText: ({ text }) => { ans.innerHTML = md(text); } });
      ans.innerHTML = md(r.text);
      const sources = (r.sources || []).filter(x => x && safeUrl(x.url)).slice(0, 4).map(x => ({ url: x.url, title: String(x.title || x.url).slice(0, 120) }));
      if (sources.length) ans.insertAdjacentHTML("afterend", srcLinks(sources));
      const row = { card: card.id, label: D.label(card), q, a: r.text, at: new Date().toISOString(), ...(sources.length ? { sources } : {}) };
      prev.push(row);
      appendOwn("questions", row).catch(() => {});
    } catch (err) { ans.textContent = err && err.code === "rate_limited" ? "Too many questions for now, try again in a minute." : "Could not reach Claude just now."; }
  };
}
function srcLinks(list) {
  const ok = (list || []).filter(x => x && safeUrl(x.url));
  return ok.length ? `<p class="ln-meta ln-srcs">Read: ${ok.map(x => `<a href="${esc(safeUrl(x.url))}" target="_blank" rel="noopener">${esc(x.title || x.url)}</a>`).join(" · ")}</p>` : "";
}
let micTa = null, micBtn = null, micOn = false;
function micButton(btn, ta) {
  if (!btn || !dict) return;
  btn.onclick = () => {
    if (micOn && micBtn === btn) { dict.stop(); return; }
    micTa = ta; micBtn = btn;
    dict.start().catch(() => { btn.remove(); });
  };
}
function wireDictation(d) {
  dict = d; if (!d) return;
  d.onFinal(({ text }) => { if (micTa) micTa.value = (micTa.value + " " + text).trim(); });
  d.onState(({ state }) => { micOn = state === "listening"; if (micBtn) micBtn.textContent = micOn ? "Stop" : "Speak"; });
}

/* ---------- feedback on the page itself ---------- */
function openFeedback() {
  const b = document.getElementById("feedback"); if (!b) return;
  b.open = true; const ta = b.querySelector("textarea");
  b.scrollIntoView({ behavior: "smooth", block: "center" }); setTimeout(() => ta && ta.focus({ preventScroll: true }), 300);
}
function feedbackBox() {
  const box = document.createElement("details");
  box.className = "ln-card ln-fb"; box.id = "feedback";
  const mine = feedbackRows.filter(r => r.kind === "feedback").slice(-5).map(r => ({ ...r, reply: replies[r.at] }));
  // Feedback is tied to the card on screen (learn: the open one; quiz: the question's), so the reader can say "change this photo".
  const fbCard = (tab === "learn" ? byId[browse || opened] : tab === "quiz" && Q ? Q.card : null) || null;
  box.innerHTML = `<summary>${esc(D.feedbackTitle || "Feedback: what should change?")}</summary>
    <p class="ln-explain">${esc(D.feedbackNote || "Anything: too easy, too hard, boring, a bug, an idea. It is read every day and the page changes.")}</p>
    ${mine.length ? `<div class="ln-qa">${mine.map(r => `<p class="ln-you">${esc(r.text)}</p>${r.reply ? `<p class="ln-claude">${md(r.reply)}</p>` : `<p class="ln-meta">Read tomorrow morning</p>`}`).join("")}</div>` : ""}
    <form>${fbCard ? `<label class="ln-about"><input type="checkbox" id="ln-fbabout" checked> About this ${esc(nounL())}: <b>${esc(D.label(fbCard))}</b></label>` : ""}<textarea id="ln-fbtext" rows="3" placeholder="Type here"></textarea>
    <div class="ln-actions">${dict ? `<button type="button" class="ln-btn ln-mic">Speak</button>` : ""}<button class="ln-btn primary">Send</button>${D.voiceLink ? `<a class="ln-btn" href="${esc(D.voiceLink)}" target="_blank" rel="noopener">${esc(D.voiceLabel || "Send a voice note")}</a>` : ""}</div></form>`;
  const f = box.querySelector("form"), ta = f.querySelector("textarea");
  micButton(f.querySelector(".ln-mic"), ta);
  f.onsubmit = async e => {
    e.preventDefault();
    const text = ta.value.trim(); if (!text) return;
    const about = box.querySelector("#ln-fbabout");
    const row = { kind: "feedback", text, at: new Date().toISOString(), tab, card: about && about.checked ? fbCard.id : null };
    ta.value = "";
    if (!db) { f.insertAdjacentHTML("beforeend", `<p class="ln-meta">Could not save: sign in to claude.ai.</p>`); return; }
    try { await appendOwn("feedback", row); const n = feedbackBox(); n.open = true; box.replaceWith(n); }
    catch { f.insertAdjacentHTML("beforeend", `<p class="ln-meta">Could not save just now.</p>`); }
  };
  return box;
}

/* ---------- boot: device copy first, then the saved copy from claude.ai ---------- */
S = seed(lsGet() || blank());
render();
(async () => {
  if (!window.claude || !claude.use) { note("Progress is saved on this device only."); return; }
  if (D.ask) claude.use("sample").then(async x => { sample = x; if (!x) return; try { const l = await x.limits(); canSearch = !!(l && l.webSearch); } catch {} render(); });
  claude.use("dictation").then(wireDictation);
  const timer = setTimeout(() => note("Still connecting. Progress is kept on this device meanwhile."), 10000);
  try {
    db = await claude.use("db");
    const user = await claude.use("user");
    const id = user && await user.id();
    if (!db || !id) { clearTimeout(timer); note("Sign in to claude.ai to keep progress across devices."); return; }
    const ref = db.doc("progress/" + id);
    const snap = await ref.get();
    clearTimeout(timer); note("");
    if (snap.exists) {
      const remote = snap.data(), local = S;
      // Take the copy with more work in it, so a fresh device never wipes progress.
      const work = s => Object.values(s.days || {}).reduce((a, d) => a + (d.n || 0) + (d.q || 0), 0);
      S = seed(work(local) > work(remote) ? local : JSON.parse(JSON.stringify(remote)));
      delete S.summary; delete S.updatedAt;
    }
    docRef = ref; userId = id;
    if (!snap.exists) flush();
    lsSet();
    if (D.dbCards) db.collection("cards").onSnapshot(sn => { if (addCards(sn.docs.map(d => ({ ...d.data(), id: d.id, fromDb: true }))) && !(Q && !Q.answered)) render(); }, () => {});
    db.doc("feedback/" + id).get().then(sn => { if (!own.feedback) { feedbackRows = sn.exists ? (sn.data().items || []).slice() : []; own.feedback = true; } showPoll(); }).catch(() => {});
    db.doc("replies/" + id).onSnapshot(sn => { replies = sn.exists ? { ...(sn.data().items || {}) } : {}; poll = sn.exists ? sn.data().poll || null : null; showPoll(); }, () => {});
    if (D.ask) db.doc("questions/" + id).get().then(sn => { if (!own.questions) { questions = sn.exists ? (sn.data().items || []).slice() : []; own.questions = true; } }).catch(() => {});
    render();
  } catch { clearTimeout(timer); note("Progress is saved on this device only for now."); }
})();
addEventListener("claude:export", e => e.detail.setRows("#ln-main", Object.keys(S.cards).filter(id => byId[id]).map(id => ({ Card: D.label(byId[id]), Right: S.cards[id].r, Wrong: S.cards[id].w }))));
}
