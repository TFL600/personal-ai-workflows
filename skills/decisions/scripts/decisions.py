#!/usr/bin/env python3
"""decisions.py — ask a row of decisions as flashcards in a small browser window.

Reads a JSON spec on stdin (or a file path as arg 1), serves a one-card-at-a-time
page on localhost, opens it, and blocks until you submit. Prints the answers as
JSON on stdout and, if --out is given, also writes them there.

Spec:
    {
      "title": "Weekly review",                      # optional window heading
      "options": ["yes", "no"],                       # default option set
      "questions": [
        {"id": "q1", "q": "Ship the draft today?"},
        {"id": "q2", "q": "Which focus?", "options": ["deep work", "meetings", "admin"]},
        {"id": "q3", "q": "Which birthdays to be reminded of?",
         "options": ["Alice", "Bob", "Carol"], "multi": true},
        {"id": "q4", "q": "Past week recap:\n- did X\n- did Y\n\nAny follow-ups?", "freeform": true}
      ]
    }

An option string ending in ":" (e.g. "different bucket:") is a prompt-trigger, not a
complete answer — picking it (click or number key) opens the free-text box prefilled
with that label so you finish the thought, instead of recording the bare label.

Inside `q`, each line supports a few small conventions:
    "left|right"    right-aligns the part after the last "|" (e.g. an event
                    against its day: "Ns flex uitzetten|Thu (27 Aug)").
    "**text**"      renders bold, e.g. to highlight one line among several
    "~~text~~"      renders smaller and struck through, e.g. an already-ticked item
    "!!text!!"      renders red, e.g. a weekend event before midday to move later
                    (a specific event inside a day's full schedule).
    "[label](href)" renders as a styled link (blue, underlined), opening in a
                    new tab. Pass a real URI (e.g. an obsidian://open?vault=..
                    &file=.. link) if it should actually navigate somewhere;
                    with a non-navigable href it still reads visually as "this
                    is a file/path", which is the point for e.g. a vault path.
    "{{qid}}", "{{qid.<row>}}"  replaced by the current answer to an earlier
                    question (a matrix row by its label or the part before "|";
                    an unanswered row gives its preset). Unknown ids are left
                    as typed. (The old "{{label|a;b;c}}" click-to-expand was
                    dropped 2026-08-28 and never rendered.)

Cards that update from earlier answers (added 2026-11-22): `q` may be a list of
lines instead of a string, where an item may be
    {"if": <condition>, "then": <line or list>, "else": <line or list>}
condition = {"id": qid, "row"?: <matrix row>, one or more of "equals",
"notEquals", "includes", "notIncludes", "startsWith" (value or list of values,
any matches), "answered": true|false}, or {"all": [...]}, {"any": [...]},
{"not": cond}. Evaluated every time the card is shown. A "freeform" question may
carry "prefill" (string or the same line list): the text box opens holding it,
Enter accepts it as is, and the (edited) text is the answer. "mapping" on the
spec or on a card ({"Partner's": "yours"}) rewrites interpolated values.

A question can carry "skipUnless": <condition> — it's answered empty automatically
and never shown unless the condition holds. The usual form is
{"id": "<earlier question id>", "includes": "<value>"} on a multi-select answer, to
chain a meta multi-select ("which days") into per-day follow-ups.

Question modifiers (both optional, default false):
    "multi": true      Toggle any number of options (number keys toggle, Enter
                        confirms the selection). Answer comes back as an array
                        of the chosen option strings (possibly empty).
    "freeform": true   Skip the option buttons; only the free-text box (plus a
                        one-click "No" button) is shown, NOT focused by default
                        (press `a` to start typing, same as every other question
                        type). Use for informational cards (e.g. a recap) where
                        the only real question is an open "anything to flag?".
                        `q` may contain literal newlines - they render as line
                        breaks. Going back (arrow-left) is captured by the
                        textarea while it's focused, so first press Escape to
                        blur it, then arrow-left to go to the previous question.
    "quick": [...]     On a "freeform" question, replaces the single "No" button
                        with one or two quick-answer buttons, picked with the
                        number keys. A label ending in ":" opens the free-text
                        box prefilled with it (same convention as an option
                        ending in ":") instead of recording the bare label.
                        Default when absent: ["No"], recording "no".
                        e.g. "quick": ["Yes", "No, instead:"] - a one-press yes,
                        and a no that makes you say what instead.

Keys in the window:
    1-9   pick an option (1 = first) / toggle an option when "multi" is set
    Enter confirm the selection on a "multi" question, or submit while typing
    a     start typing a free answer
    n     on a "freeform" question, the last quick button (default: "No")
    1-2   on a "freeform" question with "quick" set, pick that quick button
    `     skip the question (empty answer, or [] on a "multi" question)
    left  go back to the previous question

Output: one JSON object, {id: answer, ...}. Skipped = "" ([] for "multi").
A free answer is the text you gave; a "multi" selection is an array. Text typed on a
"multi" card comes back as its last entry, "_text: <note>", next to the picks.

Exit codes: 0 = submitted, 1 = cancelled / timed out / bad input.

Done screen: after submit, the window says it can be closed. The /action endpoint can
open local apps from done-screen buttons (macOS `open -a`): add them to doneHtml() and
to the candidates mapping in the handler.
"""
import argparse
import http.server
import json
import socket
import subprocess
import sys
import threading
import webbrowser
from urllib.parse import urlparse

TIMEOUT_S = 21600  # 6 hours. Was 1800; a weekly review got abandoned mid-round and the
                   # window died before the user came back to it (17 Oct 2026).
# After submit, the answers are written/printed immediately but the server keeps
# serving for up to this long, so any done-screen buttons
# still have something to POST to. It exits as soon as the page is closed, via a
# sendBeacon to /close. Without this the process exited on submit and every
# done-screen button failed with a network error. Caught 2026-08-28.
GRACE_S = 600


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
  :root { color-scheme: light dark; }
  * { box-sizing: border-box; }
  body { margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Inter,sans-serif;
         background:#f4f5f7; color:#1c1c1e; display:flex; min-height:100vh;
         align-items:center; justify-content:center; padding:24px; }
  @media (prefers-color-scheme: dark){ body{ background:#1c1c1e; color:#f4f5f7; } }
  .card { width:100%; max-width:620px; background:#fff; border-radius:16px;
          box-shadow:0 10px 40px rgba(0,0,0,.12); padding:32px 34px 28px; }
  @media (prefers-color-scheme: dark){ .card{ background:#2c2c2e; box-shadow:0 10px 40px rgba(0,0,0,.5);} }
  /* Matrix cards get the room: at 620px the
     option buttons ellipsised ("Left...", "Toas..."). Widened 2026-11-30. */
  .card.wide { max-width:min(1100px, 94vw); }
  .prog { font-size:12px; letter-spacing:.14em; text-transform:uppercase; opacity:.55; margin-bottom:8px; }
  .progbar { height:4px; border-radius:2px; background:rgba(127,127,127,.18); margin-bottom:18px; overflow:hidden; }
  .progbar .fill { height:100%; background:#3b82f6; transition:width .15s; }
  .q { font-size:22px; line-height:1.5; font-weight:600; margin:0 0 22px; }
  .q.long { font-size:16px; font-weight:500; }
  /* Only a line that actually has a right-aligned half becomes a flex row. A plain
     line stays a normal block: as a flex container it would treat each inline child
     (e.g. a link) as its own item and space-between would scatter them across the
     width. Caught 2026-08-28 - links in an Actions list rendered pushed apart. */
  .qline.split { display:flex; justify-content:space-between; align-items:baseline; gap:14px; }
  .qline:empty { height:0.6em; }
  .qline .r { opacity:.65; white-space:nowrap; font-weight:500; }
  /* A run of consecutive bullet lines is one group joined by a single vertical
     rule, instead of a column of loose dots. 17 Oct 2026: "if 2 events
     are on the same day, can you connect them with a vertical line rather than
     have separate dots?" - a run of bullets under a day heading IS that day, and
     the dots made each line look independent. A lone bullet keeps its dot, since
     there is nothing to connect. */
  .bgroup { border-left:2px solid currentColor; padding-left:12px; margin:3px 0 3px 3px; }
  .bgroup { border-left-color:rgba(127,127,127,.38); }
  .bgroup .qline.bullet::before { content:none; }
  .qline.bullet.lone::before { content:'• '; opacity:.55; }
  /* Matrix question: one row per day, the options laid out across it, so a whole
     week is decided on one card instead of seven. 18 Oct 2026 (meal plan):
     "Ideally, I would make that decision for all the days of the week in one card.
     Maybe the different options are placed horizontally next to that day of the
     week with the time." A flat option list cannot do this - 7 days x 5 options
     is 35 options against a 9-key limit. */
  .mtx { display:flex; flex-direction:column; gap:7px; margin-bottom:18px; }
  .mrow { display:flex; align-items:center; gap:10px; padding:7px 9px; border-radius:10px;
          border:1.5px solid transparent; }
  .mrow.cur { border-color:rgba(127,127,127,.45); background:rgba(127,127,127,.07); }
  .mrow.cur .mlab { font-weight:700; }
  /* 23% leaves room for six options without truncating "Leftovers"/"Toasties";
     at 27% they ellipsised on every row once Social was added (18 Oct 2026). */
  .mlab { flex:0 0 23%; min-width:0; display:flex; justify-content:space-between; gap:8px;
          font-size:14px; font-weight:600; }
  /* The right half wraps instead of forcing the label column wider: a long one
     ("Class 18:00-20:00, then to a friend's") was squeezing that row's options
     down to "So..." while every other row stayed readable. 18 Oct 2026. */
  .mlab .r { opacity:.6; font-weight:500; min-width:0; overflow-wrap:anywhere; }
  /* nowrap + flex:1 1 0 + min-width:0 keeps a day on ONE line however many options
     it has: the buttons shrink together instead of spilling onto a second row,
     which broke the "scan down the column" reading the card exists for. */
  .mopts { flex:1; display:flex; gap:5px; flex-wrap:nowrap; min-width:0; }
  .mopt { flex:1 1 0; min-width:0; padding:7px 3px; border-radius:9px; font-size:12px;
          border:1.5px solid rgba(127,127,127,.3); background:transparent;
          color:inherit; cursor:pointer; white-space:nowrap;
          overflow:hidden; text-overflow:ellipsis; }
  .mopt .num { opacity:.45; font-size:11px; margin-right:3px; }
  .mopt.sel { border-color:currentColor; background:rgba(127,127,127,.2); font-weight:700; }
  /* A pre-populated guess the user has not confirmed yet reads as provisional: dashed,
     lighter fill. Once the user presses a number on that row it becomes a solid pick. */
  .mopt.sel.guess { border-style:dashed; background:rgba(127,127,127,.1); font-weight:600; }
  .mopt.sel .num { opacity:.8; }
  .mrow.done .mopt:not(.sel):not(.off) { opacity:.4; }
  /* An option prefixed "-" is unavailable on that row (hall shut, already
     committed elsewhere). It stays IN PLACE rather than being removed, so key 3
     means the same thing on every row - the whole reason the number keys are fast. */
  .mopt.off { opacity:.25; cursor:default; border-style:dashed;
              text-decoration:line-through; }
  .opts { display:flex; flex-direction:column; gap:9px; }
  .opt { display:flex; align-items:center; gap:12px; padding:13px 15px; border-radius:11px;
         border:1.5px solid rgba(127,127,127,.28); background:transparent; color:inherit;
         font-size:16px; text-align:left; cursor:pointer; transition:.12s; }
  .opt:hover, .opt:focus { border-color:#3b82f6; background:rgba(59,130,246,.08); outline:none; }
  .opt.sel { border-color:#3b82f6; background:rgba(59,130,246,.18); }
  .num { flex:0 0 26px; height:26px; border-radius:7px; background:rgba(127,127,127,.16);
         display:grid; place-items:center; font-size:13px; font-weight:700; font-variant-numeric:tabular-nums; }
  .opt.sel .num { background:#3b82f6; color:#fff; }
  .confirm { margin-top:9px; }
  .arr { opacity:.45; margin:0 .45em; font-weight:400; }
  .opt > span:last-child { flex:1; display:flex; justify-content:space-between; gap:14px; align-items:baseline; }
  .opt .or { opacity:.65; font-size:14px; text-align:right; }
  /* Once a note is typed there is one way to submit, and it sends picks + note. */
  .card.typed .confirm { display:none; }
  .hint { margin-top:20px; font-size:12.5px; opacity:.6; line-height:1.7; }
  .hint kbd { font-family:inherit; background:rgba(127,127,127,.18); border-radius:5px;
              padding:1px 6px; font-weight:600; }
  .free { margin-top:12px; display:none; }
  .free.on { display:block; }
  .free textarea { width:100%; min-height:70px; border-radius:10px; padding:11px 13px; font-size:15px;
                   border:1.5px solid #3b82f6; background:transparent; color:inherit; resize:vertical; }
  .free .row { display:flex; gap:10px; margin-top:9px; }
  .btn { padding:8px 15px; border-radius:9px; border:none; font-size:14px; font-weight:600; cursor:pointer; }
  .btn.no { background:rgba(127,127,127,.16); color:inherit; }
  .btn.quick { display:inline-flex; align-items:center; gap:8px; }
  .btn.quick .num { background:rgba(127,127,127,.34); }
  .btn.go { background:#3b82f6; color:#fff; }
  .btn:disabled { opacity:.6; cursor:default; }
  .done { text-align:center; }
  .done h2 { font-weight:600; }
  .doneRow { display:flex; gap:10px; justify-content:center; margin-top:20px; }
  .pathlink { color:#3b82f6; text-decoration:underline; }
  .qline.sub { font-size:.85em; opacity:.8; padding-left:22px; }
  .qline.sub2 { padding-left:44px; }
  .qline.sub3 { padding-left:66px; }
  .done-item { text-decoration:line-through; font-size:.85em; opacity:.6; }
  /* Colour alone was too weak to pull the eye on a long card (confirmed
     2026-10-10: "the !! doesn't help to highlight, can you highlight more by
     using colour maybe?"). Now a filled highlight block, not just red text. */
  .flag, .flag .r { color:#8c1d16; font-weight:700; background:#fde4e2;
                    box-shadow:inset 3px 0 0 #d93025; border-radius:3px;
                    padding:2px 6px 2px 9px; }
</style></head>
<body>
  <div class="card" id="card"></div>
<script>
const SPEC = __SPEC__;
const DEFAULT_OPTS = SPEC.options && SPEC.options.length ? SPEC.options : ["yes","no"];
const Q = SPEC.questions || [];
const answers = {};
let i = 0;

const card = document.getElementById('card');
const optsOf = q => (q.options && q.options.length ? q.options : DEFAULT_OPTS);
let selected = new Set();
// Matrix state: which row is highlighted, and the per-row picks so far.
let mrow = 0;
let mpick = {};
let mtouched = {};
let mseeded = -1;
// Matrix note typed in the free-text box. Kept outside the DOM because every row
// pick re-renders the card; 15 Nov 2026 the note vanished as soon as the user picked an
// option after typing it. Survives re-renders, sent as `_text` on confirm.
let mtext = '';

// A question with "skipUnless": <condition> is auto-answered empty and never shown
// unless the condition holds. The historic form {"id": otherId, "includes": val}
// (a multi-select answer includes `val`) behaves exactly as before; any condition
// accepted by evalCond below works too.
function shouldShow(q){
  if (!q.skipUnless) return true;
  return evalCond(q.skipUnless);
}

// ---- Cards that update from earlier answers (added 2026-11-22) -------------------
// the user asked for later cards to reflect what the user answered on earlier ones (the
// answer to a clash card showing up in the balance card), and for a last card holding
// the ready-to-send sleep message to a partner. Everything below is evaluated at render
// time against the answers so far, so going back and changing an answer updates the
// later cards on the way forward again.
//   q / prefill: a string (as before) or a list of lines; a list item may be
//     {"if": <condition>, "then": <line or list>, "else": <line or list>}.
//   condition: {"id": qid, "row": <matrix row label or its part before "|">,
//     "equals"|"notEquals"|"includes"|"notIncludes"|"startsWith": value or [values],
//     "answered": true|false}; or {"all": [...]}, {"any": [...]}, {"not": cond}.
//   {{qid}} / {{qid.<row>}} inside a line: the current answer; an unanswered matrix
//     row gives its preset. Unknown ids are left untouched. Values pass through the
//     card's "mapping", then the spec's "mapping" ({"Partner's": "yours"}).
const MAPPING = SPEC.mapping || {};
function qById(id){ return Q.find(x => x.id === id); }
function rowKey(l){ return String(l).split('|')[0].trim(); }
function findRow(q, ref){
  if (!q || !q.matrix) return null;
  const rows = matrixRows(q);
  return rows.find(r => r.label === ref) || rows.find(r => rowKey(r.label) === String(ref).trim()) || null;
}
function answerOf(id, row){
  const a = answers[id];
  if (row === undefined || row === null) return a;
  const r = findRow(qById(id), row);
  if (a && typeof a === 'object' && !Array.isArray(a)){
    if (r && a[r.label] !== undefined) return a[r.label];
    if (a[row] !== undefined) return a[row];
  }
  return (r && r.preset != null) ? r.preset : undefined;
}
function isAnswered(v){
  if (v === undefined || v === null || v === '') return false;
  if (Array.isArray(v)) return v.length > 0;
  if (typeof v === 'object') return Object.keys(v).some(k => k !== '_text');
  return true;
}
function evalCond(c){
  if (!c) return true;
  if (Array.isArray(c)) return c.every(evalCond);
  if (c.all) return c.all.every(evalCond);
  if (c.any) return c.any.some(evalCond);
  if (c.not) return !evalCond(c.not);
  const v = answerOf(c.id, c.row);
  const list = x => Array.isArray(x) ? x : [x];
  const vals = Array.isArray(v) ? v : (v === undefined || v === null ? [] : [v]);
  const has = x => Array.isArray(v) ? v.includes(x) : (typeof v === 'string' && v.includes(x));
  const eq = x => Array.isArray(v) ? (v.length === 1 && v[0] === x) : v === x;
  let ok = true;
  if ('equals' in c) ok = ok && list(c.equals).some(eq);
  if ('notEquals' in c) ok = ok && !list(c.notEquals).some(eq);
  if ('includes' in c) ok = ok && list(c.includes).some(has);
  if ('notIncludes' in c) ok = ok && !list(c.notIncludes).some(has);
  if ('startsWith' in c) ok = ok && list(c.startsWith).some(x => vals.some(s => typeof s === 'string' && s.startsWith(x)));
  if ('answered' in c) ok = ok && (isAnswered(v) === !!c.answered);
  return ok;
}
function resolveLines(x){
  if (x === undefined || x === null) return [];
  if (typeof x === 'string') return [x];
  if (Array.isArray(x)) return x.flatMap(resolveLines);
  if (typeof x === 'object' && 'if' in x) return resolveLines(evalCond(x.if) ? x.then : x.else);
  return [String(x)];
}
function fmtAnswer(v, map){
  const m = x => (typeof x === 'string' && Object.prototype.hasOwnProperty.call(map, x)) ? map[x] : x;
  if (v === undefined || v === null) return '';
  if (Array.isArray(v)) return v.filter(x => !String(x).startsWith('_text: ')).map(m).join(', ');
  if (typeof v === 'object') return Object.keys(v).filter(k => k !== '_text').map(k => rowKey(k) + ': ' + m(v[k])).join(', ');
  return String(m(v));
}
function interp(s, q){
  const map = Object.assign({}, MAPPING, (q && q.mapping) || {});
  return String(s).replace(/\{\{([^{}]+?)\}\}/g, (m, ref) => {
    let id = ref.trim(), row = null;
    if (!qById(id)){
      const dot = ref.indexOf('.');
      if (dot < 0) return m;
      id = ref.slice(0, dot).trim(); row = ref.slice(dot + 1).trim();
      if (!qById(id)) return m;
    }
    const src = qById(id);
    if (row === null && src.matrix){
      // Whole matrix: every row, presets standing in for untouched rows.
      return matrixRows(src).map(r => [r, answerOf(id, r.label)]).filter(p => p[1] !== undefined)
        .map(p => rowKey(p[0].label) + ': ' + fmtAnswer(p[1], map)).join(', ');
    }
    return fmtAnswer(answerOf(id, row), map);
  });
}
function resolveText(x, q){ return resolveLines(x).map(l => interp(l, q)).join('\n'); }
// Edits to a prefilled box survive going back and forth, as long as the generated
// text underneath is unchanged; if an earlier answer changed it, the new text wins.
const prefillMem = {};

// Renders q.q as real lines (not just pre-wrap text) so individual lines can use
// a few small conventions: "left|right" right-aligns the right half (e.g. an event
// name against its day) — use this consistently within a list or not at all, never
// mixed, since a lone right-aligned line among plain ones reads as misaligned, not
// intentional; **text** renders bold (e.g. highlighting one line among several);
// ~~text~~ renders smaller and struck through (e.g. items already ticked off, shown
// for context rather than for a decision); !!text!! renders red (e.g. a weekend event
// scheduled before midday, flagged for moving later);
// [label](href) renders as a styled link (e.g. a vault file path — pass a real
// obsidian://open?... URI as href if it should actually open something, opens in
// a new tab so the card stays put); and a line starting with a tab renders as a
// smaller, indented sub-line (e.g. a file's contents under its own "N items" line)
// — no click-to-expand, tried and dropped 2026-08-28 as unneeded complexity for
// what's simpler as an always-visible sub-list.
// Escaped first for safety, markup applied after.
// "->" is drawn as a quiet arrow (27 Dec 2026, "make arrows nicer"). Display only:
// answers keep the option string exactly as the spec wrote it.
function pretty(s){ return esc(s).replace(/\s*-&gt;\s*/g, '<span class="arr">\u2192</span>'); }
// An option "left|right" gets the same split as a list line: what it is, then the detail.
function optHtml(o){
  const p = String(o).split('|');
  if (p.length < 2) return `<span>${pretty(o)}</span>`;
  const r = p.pop();
  return `<span>${pretty(p.join('|'))}</span><span class="or">${pretty(r)}</span>`;
}
function styled(s){
  let out = pretty(s);
  out = out.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
  out = out.replace(/~~(.+?)~~/g, '<span class="done-item">$1</span>');
  out = out.replace(/!!(.+?)!!/g, '<span class="flag">$1</span>');
  out = out.replace(/\[([^\]]+)\]\(([^)]+)\)/g, (m, label, href) =>
    `<a href="${href}" target="_blank" rel="noopener" class="pathlink">${label}</a>`);
  return out;
}
function qHtml(text){
  // Consecutive bullet lines are wrapped in one .bgroup so a day's events read as
  // one connected block rather than separate dots. 17 Oct 2026.
  const raw = text.split('\n');
  const isBullet = s => s.replace(/^\t+/, '').startsWith('• ');
  const runLen = [];
  for (let k = 0; k < raw.length; k++){
    if (!isBullet(raw[k])){ runLen[k] = 0; continue; }
    let n = 0, j = k;
    while (j < raw.length && isBullet(raw[j])){ n++; j++; }
    for (let m = k; m < j; m++){ runLen[m] = n; }
    k = j - 1;
  }
  let out = '', open = false;
  raw.forEach((line, k) => {
    const grouped = runLen[k] > 1;
    if (grouped && !open){ out += '<div class="bgroup">'; open = true; }
    if (!grouped && open){ out += '</div>'; open = false; }
    out += lineHtml(line, runLen[k] > 0, runLen[k] === 1);
  });
  if (open){ out += '</div>'; }
  return out;
}
function lineHtml(line, isBul, isLone){
  return [line].map(line => {
    // Leading tabs set the nesting depth, up to 3. One level was not enough: a
    // sub-item under a parent bullet needs its own depth or the nesting flattens
    // and reads as a wrong proposal. Confirmed 2026-09-27.
    let depth = 0;
    while (depth < 3 && line.startsWith('\t')){ line = line.slice(1); depth++; }
    const isSub = depth > 0;
    // A whole line wrapped in !! goes red as a line — the inline form cannot span
    // a "left|right" split, since each half is styled separately.
    let isFlag = false;
    if (line.startsWith('!!') && line.endsWith('!!') && line.length > 4){
      isFlag = true; line = line.slice(2, -2);
    }
    if (isBul){ line = line.replace(/^• /, ''); }
    const parts = line.split('|');
    let inner, split = '';
    if (parts.length > 1){
      const right = parts.pop();
      inner = `<span>${styled(parts.join('|'))}</span><span class="r">${styled(right)}</span>`;
      split = ' split';
    } else {
      inner = styled(line);
    }
    const subCls = isSub ? ' sub' + (depth > 1 ? ' sub' + depth : '') : '';
    const bulCls = isBul ? ' bullet' + (isLone ? ' lone' : '') : '';
    return `<div class="qline${split}${subCls}${bulCls}${isFlag ? ' flag' : ''}">${inner}</div>`;
  }).join('');
}

// A matrix row is either a plain label (using the question's own options) or
// {label, options} when that row's choices differ — e.g. a weekday where the
// dining hall is shut has no "Hall" option at all, rather than offering one
// that is not really available.
function matrixRows(q){
  return (q.rows || []).map(r =>
    (typeof r === 'string') ? {label: r, options: optsOf(q), preset: null}
                            : {label: r.label,
                               options: (r.options && r.options.length) ? r.options : optsOf(q),
                               preset: r.preset === undefined ? null : r.preset});
}
function optOff(o){ return typeof o === 'string' && o.startsWith('-'); }
function optLabel(o){ return optOff(o) ? o.slice(1) : o; }
function mtxHtml(q){
  return `<div class="mtx">` + matrixRows(q).map((r, ri) => {
    const parts = r.label.split('|');
    const right = parts.length > 1 ? `<span class="r">${styled(parts.pop())}</span>` : '';
    return `<div class="mrow${ri === mrow ? ' cur' : ''}${mpick[r.label] !== undefined ? ' done' : ''}" data-r="${ri}">
      <div class="mlab"><span>${styled(parts.join('|'))}</span>${right}</div>
      <div class="mopts">${r.options.map((o, n) => `
        <button class="mopt${optOff(o) ? ' off' : ''}${mpick[r.label] === o ? (mtouched[r.label] ? ' sel' : ' sel guess') : ''}" data-r="${ri}" data-n="${n}"${optOff(o) ? ' disabled' : ''}><span class="num">${n+1}</span>${esc(optLabel(o))}</button>`).join('')}</div>
    </div>`;
  }).join('') + `</div>`;
}
function mtxPick(ri, n){
  const rows = matrixRows(Q[i]);
  const r = rows[ri];
  if (!r || n >= r.options.length) return;
  if (optOff(r.options[n])) return;
  mpick[r.label] = r.options[n];
  mtouched[r.label] = true;
  // Advance to the next row still undecided, so a week is answered by just
  // pressing numbers; stop on the last row rather than wrapping.
  const rowOpen = r => r.options.some(o => !optOff(o)) && mpick[r.label] === undefined;
  let nx = ri + 1;
  while (nx < rows.length && !rowOpen(rows[nx])) nx++;
  mrow = (nx < rows.length) ? nx : ri;
  render();
}
function confirmMatrix(){
  const out = {};
  matrixRows(Q[i]).forEach(r => { if (mpick[r.label] !== undefined) out[r.label] = mpick[r.label]; });
  const ta = document.getElementById('ta');
  const txt = (ta ? ta.value : mtext).trim();
  if (txt) out._text = txt;
  answer(out);
}

function render(){
  while (i < Q.length && !shouldShow(Q[i])){ answers[Q[i].id] = Q[i].matrix ? {} : (Q[i].multi ? [] : ''); i++; }
  if (i >= Q.length){ return finish(); }
  const q = Q[i];
  const isFree = !!q.freeform;
  const isMulti = !!q.multi;
  const isMtx = !!q.matrix;
  if (isMtx){ return renderMatrix(q); }
  const opts = isFree ? [] : optsOf(q);
  const qtext = resolveText(q.q, q);
  const hasPre = isFree && q.prefill !== undefined;
  selected = new Set();
  card.classList.remove('wide');
  card.innerHTML = `
    <div class="prog">Question ${i+1} of ${Q.length}</div>
    <div class="progbar"><div class="fill" style="width:${Math.round((i)/Q.length*100)}%"></div></div>
    <div class="q${qtext.length > 140 ? ' long' : ''}">${qHtml(qtext)}</div>
    ${isFree ? '' : `<div class="opts">${opts.map((o,n)=>`
      <button class="opt" data-n="${n}"><span class="num">${n+1}</span><span>${optHtml(o)}</span></button>`).join('')}
    </div>` }
    ${isMulti ? '<button class="btn go confirm" id="confirmMulti">Confirm selection (Enter)</button>' : ''}
    <div class="free" id="free">
      <textarea id="ta" placeholder="Type your answer..."></textarea>
      <div class="row">
        ${isFree ? quickOf(q).map((lbl,n)=>`
          <button class="btn no quick" data-n="${n}"><span class="num">${n+1}</span><span>${esc(lbl)}</span></button>`).join('') : ''}
        <button class="btn go" id="send">${hasPre ? 'Use this text (Enter)' : 'Enter to submit'}</button>
      </div>
    </div>
    <div class="hint">
      ${hasPre
        ? `<kbd>Enter</kbd> use as is &nbsp; <kbd>a</kbd> edit &nbsp; <kbd>&#8984;</kbd>+<kbd>Enter</kbd> submit (while editing) &nbsp; <kbd>Esc</kbd> stop editing &nbsp; ${quickOf(q).map((lbl,n)=>`<kbd>${n+1}</kbd> ${esc(lbl)}`).join(' &nbsp; ')} &nbsp; <kbd>\`</kbd> skip &nbsp; <kbd>&larr;</kbd> back`
        : isFree
        ? `<kbd>a</kbd> type &nbsp; ${quickOf(q).map((lbl,n)=>`<kbd>${n+1}</kbd> ${esc(lbl)}`).join(' &nbsp; ')} &nbsp; <kbd>Enter</kbd> submit (while typing) &nbsp; <kbd>\`</kbd> skip &nbsp; <kbd>&larr;</kbd> back`
        : isMulti
          ? `<kbd>1</kbd>-<kbd>${opts.length}</kbd> toggle &nbsp; <kbd>Enter</kbd> confirm &nbsp; <kbd>a</kbd> type &nbsp; <kbd>\`</kbd> skip &nbsp; <kbd>&larr;</kbd> back`
          : `<kbd>1</kbd>-<kbd>${opts.length}</kbd> pick &nbsp; <kbd>a</kbd> type &nbsp; <kbd>\`</kbd> skip &nbsp; <kbd>&larr;</kbd> back`}
    </div>`;
  if (isMulti){
    card.querySelectorAll('.opt').forEach(b => b.onclick = () => toggleMulti(+b.dataset.n));
    const cm = card.querySelector('#confirmMulti');
    if (cm) cm.onclick = confirmMulti;
  } else if (!isFree){
    card.querySelectorAll('.opt').forEach(b =>
      b.onclick = () => pickOption(opts[+b.dataset.n]));
  }
  card.querySelector('#send').onclick = sendFree;
  markTyped();
  if (isFree){
    showFree();
    const qk = quickOf(q);
    card.querySelectorAll('.btn.quick').forEach(b =>
      b.onclick = () => pickQuick(qk[+b.dataset.n]));
  }
  if (hasPre){
    // Editable prefilled text: the box opens holding the generated text (e.g. the
    // week's sleep message to a partner); whatever is in it on submit is the answer.
    const gen = resolveText(q.prefill, q);
    const mem = prefillMem[q.id];
    const ta = card.querySelector('#ta');
    ta.value = (mem && mem.gen === gen) ? mem.text : gen;
    ta.style.minHeight = (ta.value.split('\n').length * 1.5 + 1.6) + 'em';
    ta.style.fontFamily = 'inherit';  // a message, not code: no monospace
    ta.oninput = () => { prefillMem[q.id] = {gen, text: ta.value}; };
  }
}

// Rows arrive with Claude's best guess already selected, so a week is confirmed
// rather than filled in. 18 Oct 2026: "keep all options open, just
// pre-populate what you think it is". Seeded once on arrival at the question so
// their own changes are never overwritten by a re-render.
function seedPresets(q){
  if (mseeded === i) return;
  mseeded = i;
  // Coming back to a matrix already answered: restore those picks (and the note)
  // rather than resetting the grid to the presets. Matters now that later cards
  // depend on it, so going back to change one row must not undo the others.
  const prev = answers[q.id];
  if (prev && typeof prev === 'object' && !Array.isArray(prev)){
    matrixRows(q).forEach(r => {
      if (prev[r.label] !== undefined){ mpick[r.label] = prev[r.label]; mtouched[r.label] = true; }
    });
    if (prev._text) mtext = prev._text;
  }
  matrixRows(q).forEach(r => {
    if (r.preset && r.options.indexOf(r.preset) >= 0 && mpick[r.label] === undefined){
      mpick[r.label] = r.preset;
      mtouched[r.label] = false;
    }
  });
}
function renderMatrix(q){
  seedPresets(q);
  const rows = matrixRows(q);
  // Never leave the highlight parked on a row with nothing pickable (every option
  // "-"), or the number keys would silently do nothing on arrival.
  if (rows[mrow] && !rows[mrow].options.some(o => !optOff(o))){
    const nx = rows.findIndex(r => r.options.some(o => !optOff(o)));
    if (nx >= 0) mrow = nx;
  }
  const maxOpts = rows.reduce((m, r) => Math.max(m, r.options.length), 0);
  const open = rows.filter(r => r.options.some(o => !optOff(o)));
  const left = open.filter(r => mpick[r.label] === undefined).length;
  const guessed = open.filter(r => mpick[r.label] !== undefined && !mtouched[r.label]).length;
  const qtext = resolveText(q.q, q);
  card.classList.add('wide');
  card.innerHTML = `
    <div class="prog">Question ${i+1} of ${Q.length}</div>
    <div class="progbar"><div class="fill" style="width:${Math.round((i)/Q.length*100)}%"></div></div>
    <div class="q${qtext.length > 140 ? ' long' : ''}">${qHtml(qtext)}</div>
    ${mtxHtml(q)}
    <button class="btn go confirm" id="confirmMtx">${left ? `Confirm (${left} still open)`
       : guessed ? `Confirm (${guessed} still my guess)` : 'Confirm (Enter)'}</button>
    <div class="free" id="free">
      <textarea id="ta" placeholder="Type your answer..."></textarea>
      <div class="row"><button class="btn go" id="send">Enter to submit</button></div>
    </div>
    <div class="hint">
      <kbd>1</kbd>-<kbd>${maxOpts}</kbd> pick for the highlighted row &nbsp;
      <kbd>&uarr;</kbd><kbd>&darr;</kbd> move row &nbsp; <kbd>Enter</kbd> confirm &nbsp;
      <kbd>a</kbd> type &nbsp; <kbd>\`</kbd> skip &nbsp; <kbd>&larr;</kbd> back
    </div>`;
  card.querySelectorAll('.mopt').forEach(b =>
    b.onclick = () => mtxPick(+b.dataset.r, +b.dataset.n));
  card.querySelectorAll('.mrow').forEach(b =>
    b.onclick = e => { if (e.target === b || e.target.closest('.mlab')){ mrow = +b.dataset.r; render(); } });
  card.querySelector('#confirmMtx').onclick = confirmMatrix;
  card.querySelector('#send').onclick = sendFree;
  const ta = card.querySelector('#ta');
  ta.value = mtext;
  ta.oninput = () => { mtext = ta.value; };
  // Leave the box open (but unfocused, so number keys still pick) once a note exists.
  if (mtext) showFree();
  markTyped();
}

// Toggles the "typed" look: with text in the box the Confirm button goes and only
// "Enter to submit" is left, which always sends the picks together with the note.
// Added 27 Dec 2026.
function markTyped(){
  const ta = document.getElementById('ta');
  card.classList.toggle('typed', !!(ta && ta.value.trim()));
}
card.addEventListener('input', markTyped);

function answer(val){ answers[Q[i].id] = val; i++; mrow = 0; mpick = {}; mtouched = {}; mseeded = -1; mtext = ''; render(); }
// Steps back over auto-skipped (skipUnless) questions too; landing on one used to
// bounce straight forward again, so back did nothing past a skipped card.
function back(){
  let j = i - 1;
  while (j >= 0 && !shouldShow(Q[j])) j--;
  if (j >= 0){ i = j; mrow = 0; mpick = {}; mtouched = {}; mseeded = -1; mtext = ''; render(); }
}
// Shows the free-text box without focusing it — typing needs an explicit `a` first,
// same affordance as every other question type, rather than stealing focus on arrival.
function showFree(){ const f=document.getElementById('free'); if(f){ f.classList.add('on'); } }
function openFree(){ showFree(); const ta=document.getElementById('ta'); if(ta) ta.focus(); }
// An option ending in ":" (e.g. "different bucket:") opens the free-text box prefilled
// with that label instead of recording the label itself — for options that are really
// "pick this, then tell me the specifics" rather than a complete answer on their own.
function prefill(label){
  openFree();
  const ta = document.getElementById('ta');
  if (ta){ ta.value = label.trim() + ' '; ta.selectionStart = ta.selectionEnd = ta.value.length; markTyped(); }
}
function pickOption(opt){
  if (opt.trim().endsWith(':')){ prefill(opt); } else { answer(opt); }
}
// Quick-answer buttons on a freeform question. Default is the historic single
// "No" button, whose recorded value stays the lowercase "no" every caller expects.
function quickOf(q){ return (Array.isArray(q.quick) && q.quick.length) ? q.quick.slice(0,2) : ['No']; }
function pickQuick(lbl){
  if (lbl === undefined) return;
  if (lbl.trim().endsWith(':')){ prefill(lbl); return; }
  answer(lbl === 'No' ? 'no' : lbl);
}
// Free text on a MATRIX question is a comment on the grid, not a replacement for
// it. Confirmed 2026-11-01: a whole week of meal picks was lost because typing a
// note ("rest all correct") submitted the string alone and discarded every row,
// including the presets. So a matrix sends its row map as usual and hangs the
// text off a `_text` key. Readers must skip `_text` when iterating rows.
// Other question types keep the historic behaviour, where the text IS the answer.
function sendFree(){
  const ta = document.getElementById('ta');
  if (!ta) return;
  const txt = ta.value.trim();
  const q = Q[i];
  if (q && q.matrix){
    const out = {};
    matrixRows(q).forEach(r => { if (mpick[r.label] !== undefined) out[r.label] = mpick[r.label]; });
    if (txt) out._text = txt;
    answer(out);
    return;
  }
  // Multi: the picks plus the note as a last "_text: ..." entry (27 Dec 2026; it used
  // to send the text alone and drop every toggle).
  if (q && q.multi){
    answer(multiPicks().concat(txt ? ['_text: ' + txt] : []));
    return;
  }
  answer(txt);
}
function multiPicks(){
  const opts = optsOf(Q[i]);
  return Array.from(selected).sort((a,b)=>a-b).map(n=>opts[n]);
}
function toggleMulti(n){
  if (selected.has(n)) selected.delete(n); else selected.add(n);
  card.querySelectorAll('.opt').forEach((b,idx)=> b.classList.toggle('sel', selected.has(idx)));
}
function confirmMulti(){
  const ta = document.getElementById('ta');
  const txt = ta ? ta.value.trim() : '';
  answer(multiPicks().concat(txt ? ['_text: ' + txt] : []));
}

document.addEventListener('keydown', e => {
  const q = Q[i];
  const free = document.getElementById('free');
  const inFree = free && free.classList.contains('on');
  // A matrix with its note box open but not focused still takes number keys for the rows.
  const mtxKeys = q && q.matrix && !(document.activeElement && document.activeElement.id === 'ta');
  if (inFree && !mtxKeys){
    const taFocused = document.activeElement && document.activeElement.id === 'ta';
    if (e.key === 'Escape'){
      if (!q.freeform){ free.classList.remove('on'); } else { document.getElementById('ta').blur(); }
      e.preventDefault();
    }
    // A prefilled card holds a multi-line message, so while editing plain Enter is a
    // newline and Cmd/Ctrl+Enter submits; unfocused, plain Enter accepts it as is.
    else if (q.freeform && q.prefill !== undefined && e.key === 'Enter'){
      if (!taFocused || e.metaKey || e.ctrlKey){ e.preventDefault(); sendFree(); }
    }
    else if (e.key === 'Enter' && !e.shiftKey && taFocused){ e.preventDefault(); sendFree(); }
    else if (e.key === 'a' && !taFocused){
      e.preventDefault(); const ta = document.getElementById('ta'); ta.focus();
      if (q.prefill !== undefined){ ta.selectionStart = ta.selectionEnd = ta.value.length; }
    }
    else if (e.key.toLowerCase() === 'n' && !taFocused && q.freeform){
      const qk = quickOf(q); e.preventDefault(); pickQuick(qk[qk.length - 1]);
    }
    else if (q.freeform && !taFocused && e.key >= '1' && e.key <= '9'){
      const qk = quickOf(q); const n = +e.key - 1;
      if (n < qk.length){ e.preventDefault(); pickQuick(qk[n]); }
    }
    else if (e.key === '`' && !taFocused){ e.preventDefault(); answer(q.multi ? [] : ''); }
    else if (e.key === 'ArrowLeft' && !taFocused){ e.preventDefault(); back(); }
    return;
  }
  if (q.matrix){
    const rows = matrixRows(q);
    if (e.key >= '1' && e.key <= '9'){ e.preventDefault(); mtxPick(mrow, +e.key - 1); }
    else if (e.key === 'ArrowDown'){ e.preventDefault(); mrow = Math.min(mrow + 1, rows.length - 1); render(); }
    else if (e.key === 'ArrowUp'){ e.preventDefault(); mrow = Math.max(mrow - 1, 0); render(); }
    else if (e.key === 'Enter'){ e.preventDefault(); confirmMatrix(); }
    else if (e.key === 'a'){ e.preventDefault(); openFree(); }
    else if (e.key === '`'){ e.preventDefault(); answer({}); }
    else if (e.key === 'ArrowLeft'){ e.preventDefault(); back(); }
    return;
  }
  if (q.multi){
    if (e.key >= '1' && e.key <= '9'){
      const opts = optsOf(q); const n = +e.key - 1;
      if (n < opts.length){ e.preventDefault(); toggleMulti(n); }
    } else if (e.key === 'Enter'){ e.preventDefault(); confirmMulti(); }
    else if (e.key === 'a'){ e.preventDefault(); openFree(); }
    else if (e.key === '`'){ e.preventDefault(); answer([]); }
    else if (e.key === 'ArrowLeft'){ e.preventDefault(); back(); }
    return;
  }
  if (e.key >= '1' && e.key <= '9'){
    const opts = optsOf(q); const n = +e.key - 1;
    if (n < opts.length){ e.preventDefault(); pickOption(opts[n]); }
  } else if (e.key === 'a'){ e.preventDefault(); openFree(); }
  else if (e.key === '`'){ e.preventDefault(); answer(''); }
  else if (e.key === 'ArrowLeft'){ e.preventDefault(); back(); }
});

function finish(){
  card.innerHTML = '<div class="done"><div class="prog">Sending</div><h2>Saving your answers...</h2></div>';
  fetch('/submit', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(answers)})
    .then(()=>{ card.innerHTML = doneHtml(); wireDoneButtons(); })
    .catch(()=>{ card.innerHTML = '<div class="done"><h2>Could not reach the local script. Answers:</h2><pre>'+esc(JSON.stringify(answers,null,2))+'</pre></div>'; });
}

// Optional one-click buttons for manual steps after a round (none by default). Each one
// POSTs to /action, which opens a local app with macOS `open -a`.
function doneHtml(){
  return '<div class="done"><h2>Done. You can close this window.</h2>' +
    '<div class="doneRow">' +
    '</div></div>';
}
function wireDoneButtons(){
  // A button <button class="btn go" data-action="<name>">...</button> in doneHtml() opens that app.
  document.querySelectorAll('.doneRow button[data-action]').forEach(b => { b.onclick = () => fireAction(b.dataset.action, b); });
}
// fetch() only rejects on a network error, so a non-2xx (e.g. the app not being
// found) still lands in .then() — check response.ok explicitly or a silent no-op
// reports itself as "Opened". Caught this on 2026-08-28.
function fireAction(which, btn){
  btn.disabled = true;
  const orig = btn.textContent;
  fetch('/action', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({which})})
    .then(r => { btn.textContent = r.ok ? 'Opened' : 'Failed — open it manually'; })
    .catch(()=>{ btn.textContent = 'Failed — open it manually'; });
  setTimeout(()=>{ btn.textContent = orig; btn.disabled = false; }, 2500);
}

function esc(s){ return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
// Let the script exit promptly instead of waiting out its post-submit grace period.
window.addEventListener('pagehide', () => { try { navigator.sendBeacon('/close'); } catch(e){} });
render();
</script></body></html>
"""


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec", nargs="?", default="/dev/stdin",
                    help="path to JSON spec (default: stdin)")
    ap.add_argument("--out", help="also write answers JSON to this path")
    ap.add_argument("--no-open", action="store_true")
    args = ap.parse_args()

    try:
        with open(args.spec, encoding="utf-8") as fh:
            spec = json.load(fh)
        assert spec.get("questions"), "spec needs a non-empty 'questions' list"
    except Exception as e:
        print(f"decisions: bad spec: {e}", file=sys.stderr)
        sys.exit(1)

    page = (PAGE
            .replace("__TITLE__", str(spec.get("title", "Decisions")))
            .replace("__SPEC__", json.dumps(spec)))

    result = {}
    done = threading.Event()
    closed = threading.Event()

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            if urlparse(self.path).path in ("/", "/index.html"):
                body = page.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_response(404)
                self.end_headers()

        def do_POST(self):
            path = urlparse(self.path).path
            if path == "/submit":
                n = int(self.headers.get("Content-Length", 0))
                try:
                    result.update(json.loads(self.rfile.read(n) or b"{}"))
                except Exception:
                    pass
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"ok")
                done.set()
            elif path == "/action":
                # Manual-step buttons on the done screen. Shells out via `open -a`
                # rather than a URL scheme — local-only, no args
                # come from outside this process's own fixed mapping.
                n = int(self.headers.get("Content-Length", 0))
                try:
                    which = json.loads(self.rfile.read(n) or b"{}").get("which")
                except Exception:
                    which = None
                # Candidate app names per action, tried in order (an app's name can differ
                # from what you expect, so allow a fallback list).
                candidates = {}.get(which, [])  # e.g. {"notes": ["Notes"]}
                ok = False
                for app in candidates:
                    if subprocess.run(["open", "-a", app],
                                      capture_output=True).returncode == 0:
                        ok = True
                        break
                self.send_response(200 if ok else 500)
                self.end_headers()
                self.wfile.write(b"ok" if ok else b"failed")
            elif path == "/close":
                # Page was closed: stop waiting out the grace period.
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"ok")
                closed.set()
            else:
                self.send_response(404)
                self.end_headers()

    port = free_port()
    srv = http.server.HTTPServer(("127.0.0.1", port), Handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()

    url = f"http://127.0.0.1:{port}/"
    print(f"decisions: open {url}", file=sys.stderr)
    if not args.no_open:
        webbrowser.open(url)

    ok = done.wait(timeout=TIMEOUT_S)
    if not ok:
        srv.shutdown()
        print("decisions: timed out", file=sys.stderr)
        sys.exit(1)

    # Write and print the answers straight away - nothing downstream should wait on
    # the grace period below.
    out = json.dumps(result)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(out)
    print(out)
    sys.stdout.flush()

    # Stay up so the done-screen buttons work; exit as soon as the page is closed.
    closed.wait(timeout=GRACE_S)
    srv.shutdown()


if __name__ == "__main__":
    main()
