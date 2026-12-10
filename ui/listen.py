"""Listen to a summary: read it aloud with the browser's built-in speech engine (Web Speech API).

Privacy: the text is spoken on this computer by the browser/OS. Nothing is uploaded and no extra package is needed.
SECURITY: the text comes from an uploaded paper, so it is passed to the page ONLY as a JSON string literal (json.dumps with
every '<', '>' and '&' escaped) and is read in the page with textContent / the speech API, never as HTML.
"""
from __future__ import annotations

import json

import streamlit as st

MAX_CHARS = 9000

_PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
:root{--ink:#17304A;--muted:#35506B;--card:#FFFFFF;--soft:#E4EEEA;--line:#A7CBD3;--btn:#3368A0;--btn-ink:#fff}
@media (prefers-color-scheme: dark){:root{--ink:#EAF3F8;--muted:#C5D6E2;--card:#14222F;--soft:#1B3042;--line:#3B5870;--btn:#66A3BF;--btn-ink:#0B1B2B}}
*{box-sizing:border-box}
body{margin:0;padding:4px 2px 2px;font-family:Inter,system-ui,'Segoe UI',Roboto,'Noto Sans',Arial,sans-serif;color:var(--ink);background:transparent}
.box{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:14px 16px}
.row{display:flex;flex-wrap:wrap;align-items:center;gap:10px 12px}
.title{font-weight:700;font-size:16px;margin-right:auto}
button,select{font:inherit;font-size:15px;font-weight:600;border-radius:999px;min-height:42px;padding:0 18px;cursor:pointer}
button{border:1px solid var(--btn);background:var(--btn);color:var(--btn-ink)}
button.ghost{background:var(--card);color:var(--ink);border-color:var(--line)}
button:disabled{opacity:.5;cursor:not-allowed}
select{border:1px solid var(--line);background:var(--card);color:var(--ink);max-width:230px}
label{font-size:15px;font-weight:600;color:var(--ink)}
button:focus-visible,select:focus-visible{outline:3px solid var(--btn);outline-offset:2px}
.bar{height:10px;border-radius:999px;background:var(--soft);overflow:hidden;margin-top:12px}
.bar i{display:block;height:100%;width:0;background:var(--btn);border-radius:999px;transition:width .3s}
#status{font-size:15px;color:var(--muted);margin-top:8px;font-weight:500}
</style></head><body><div class="box" role="group" aria-label="Listen to the summary">
<div class="row"><span class="title">&#127911; Listen to this summary</span>
<button id="play" type="button">&#9654; Listen</button>
<button id="stop" type="button" class="ghost" disabled>&#9632; Stop</button></div>
<div class="row" style="margin-top:10px"><label for="rate">Speed</label>
<select id="rate"><option value="0.8">Slow (0.8x)</option><option value="1" selected>Normal (1x)</option><option value="1.25">Fast (1.25x)</option><option value="1.5">Faster (1.5x)</option></select>
<label for="voice">Voice</label><select id="voice"><option value="">Default voice</option></select></div>
<div class="bar" aria-hidden="true"><i id="fill"></i></div><div id="status" role="status" aria-live="polite"></div></div>
<script>
const TEXT = __TEXT__;
const synth = window.speechSynthesis;
const $ = (id) => document.getElementById(id);
const play = $("play"), stop = $("stop"), rate = $("rate"), voiceSel = $("voice"), status = $("status"), fill = $("fill");
let chunks = [], idx = 0, state = "idle", voices = [];
function split(t) {
  const out = []; const parts = t.replace(/\\s+/g, " ").match(/[^.!?]+[.!?]+["')\\]]*\\s*|[^.!?]+$/g) || [t];
  let cur = "";
  for (const p of parts) { if ((cur + p).length > 220 && cur) { out.push(cur.trim()); cur = p; } else cur += p; }
  if (cur.trim()) out.push(cur.trim());
  return out;
}
function mins() { const w = TEXT.split(/\\s+/).length; return Math.max(1, Math.round(w / (150 * parseFloat(rate.value)))); }
function ready() { status.textContent = "About " + mins() + " min to listen. Press Listen to start."; }
function ui() {
  play.innerHTML = state === "playing" ? "&#10074;&#10074; Pause" : state === "paused" ? "&#9654; Resume" : "&#9654; Listen";
  stop.disabled = state === "idle"; fill.style.width = chunks.length ? Math.round(100 * idx / chunks.length) + "%" : "0";
  if (state === "playing") status.textContent = "Reading... " + Math.min(idx + 1, chunks.length) + " of " + chunks.length + " parts";
  if (state === "paused") status.textContent = "Paused. Press Resume to continue.";
}
function loadVoices() {
  voices = synth.getVoices(); const lang = (navigator.language || "en").slice(0, 2).toLowerCase();
  const sorted = voices.slice().sort((a, b) => (b.lang.toLowerCase().startsWith(lang) - a.lang.toLowerCase().startsWith(lang)) || a.name.localeCompare(b.name));
  voiceSel.innerHTML = ""; const d = document.createElement("option"); d.value = ""; d.textContent = "Default voice"; voiceSel.appendChild(d);
  for (const v of sorted) { const o = document.createElement("option"); o.value = v.voiceURI; o.textContent = v.name + " (" + v.lang + ")"; voiceSel.appendChild(o); }
}
function next() {
  if (state !== "playing") return;
  if (idx >= chunks.length) { state = "idle"; idx = 0; ui(); status.textContent = "Finished. Press Listen to hear it again."; return; }
  const u = new SpeechSynthesisUtterance(chunks[idx]); u.rate = parseFloat(rate.value);
  const v = voices.find((x) => x.voiceURI === voiceSel.value); if (v) { u.voice = v; u.lang = v.lang; }
  u.onend = () => { if (state === "playing") { idx++; ui(); next(); } };
  u.onerror = (e) => { if (e.error === "canceled" || e.error === "interrupted") return; state = "idle"; ui(); status.textContent = "Your browser could not read this aloud."; };
  synth.speak(u); ui();
}
function restart() { if (state === "playing") { synth.cancel(); next(); } }
if (!synth || typeof SpeechSynthesisUtterance === "undefined") {
  play.disabled = true; rate.disabled = true; voiceSel.disabled = true;
  status.textContent = "Listening is not supported in this browser. Try Chrome, Edge, Safari or Firefox.";
} else {
  chunks = split(TEXT); loadVoices(); synth.onvoiceschanged = loadVoices; ready();
  play.onclick = () => {
    if (state === "idle") { synth.cancel(); idx = 0; state = "playing"; next(); }
    else if (state === "playing") { synth.pause(); state = "paused"; ui(); }
    else { synth.resume(); state = "playing"; ui(); }
  };
  stop.onclick = () => { synth.cancel(); state = "idle"; idx = 0; ui(); ready(); };
  rate.onchange = () => { if (state === "idle") ready(); else restart(); };
  voiceSel.onchange = restart;
  window.addEventListener("pagehide", () => synth.cancel());
}
</script></body></html>"""


def _js_string(text: str) -> str:
    """A JSON string literal that cannot close the <script> tag or inject markup."""
    return (json.dumps(text).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
            .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def build_listen_page(text: str) -> str:
    return _PAGE.replace("__TEXT__", _js_string((text or "").strip()[:MAX_CHARS]))


def listen_summary(text: str) -> None:
    """Show the listen player for this text. Shows nothing when there is no text."""
    if not (text or "").strip():
        return
    st.components.v1.html(build_listen_page(text), height=195)
