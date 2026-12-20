#!/usr/bin/env python3
"""Live dashboard for the agent team: features and tasks, what's running, the agents' activity, cost, questions.

  python3 scripts/dashboard.py [--port 8765]

Open http://localhost:8765. Over VS Code Remote-SSH, VS Code forwards the port automatically (see the Ports tab);
open it in your browser or with "Preview in Editor". It only reads files in .sdlc/, so it costs no tokens,
and it listens on 127.0.0.1 only.
"""
import argparse
import datetime
import importlib.util
import json
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("run_pipeline", HERE / "run_pipeline.py")
rp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rp)
ROOT, SDLC, TASKS = rp.ROOT, rp.SDLC, rp.TASKS


def feature_titles() -> dict:
    index = ROOT / "docs" / "prd" / "INDEX.md"
    if not index.exists():
        return {}
    return {m.group(1): m.group(2).strip()
            for m in re.finditer(r"^\|\s*(F-[A-Z0-9]+)\s*\|\s*([^|]*)\|", index.read_text(), re.M)}


def task_title(tid: str) -> str:
    path = TASKS / f"{tid}.md"
    m = re.search(r"^# (.+)$", path.read_text(), re.M) if path.exists() else None
    return m.group(1).strip() if m else ""


def log_facts() -> dict:
    """Per task: rounds, coder and outcome from .sdlc/LOG.md."""
    facts = {}
    log = SDLC / "LOG.md"
    for line in (log.read_text().splitlines() if log.exists() else []):
        parts = [p.strip() for p in line.split("|")]
        if parts and re.fullmatch(r"F-[A-Z0-9]+-T\d+", parts[0]):
            f = facts.setdefault(parts[0], {})
            for p in parts[1:]:
                if "=" in p:
                    k, v = p.split("=", 1)
                    f[k] = v
            f["last"] = parts[-1]
    return facts


def running() -> dict | None:
    run = SDLC / "run.json"
    if not run.exists():
        return None
    try:
        info = json.loads(run.read_text())
        os.kill(int(info["pid"]), 0)
    except (OSError, ValueError, KeyError, json.JSONDecodeError):
        return None
    return info


def live_lines(n: int = 80) -> list[str]:
    live = rp.LIVE
    if not live.exists():
        return []
    with live.open("rb") as f:
        f.seek(0, os.SEEK_END)
        f.seek(max(0, f.tell() - 60_000))
        return f.read().decode(errors="replace").splitlines()[-n:]


def current_step(lines: list[str]) -> dict | None:
    for line in reversed(lines):
        m = re.match(r"(\d\d:\d\d:\d\d) \[orchestrator\] ══ (.+?) ══$", line)
        if m:
            if m.group(2).startswith("result:"):
                return None
            return {"step": m.group(2), "since": m.group(1)}
    return None


def usage() -> dict:
    path = SDLC / "USAGE.tsv"
    total, by = 0.0, {}
    for line in (path.read_text().splitlines()[1:] if path.exists() else []):
        cols = line.split("\t")
        if len(cols) >= 4:
            cost = float(cols[3] or 0)
            total += cost
            kind = cols[1].split()[0]
            by[kind] = by.get(kind, 0) + cost
    return {"total": round(total, 2), "by_step": {k: round(v, 2) for k, v in sorted(by.items(), key=lambda kv: -kv[1])}}


def state() -> dict:
    tasks = rp.load_tasks()
    titles = feature_titles()
    facts = log_facts()
    order = list(titles) + [f for f in dict.fromkeys(m.get("feature") for m in tasks.values()) if f and f not in titles]
    features = []
    for fid in order:
        mine = [(t, m) for t, m in tasks.items() if m.get("feature") == fid]
        state_ = ("passed" if rp.feature_passed(fid) else
                  "in review" if mine and rp.feature_complete(fid, tasks) else
                  "building" if mine else "not planned")
        features.append({
            "id": fid, "title": titles.get(fid, ""), "state": state_,
            "tasks": [{"id": t, "title": task_title(t), "status": m.get("status", "?"),
                       "complexity": m.get("complexity", ""), "trivial": m.get("trivial") == "true",
                       "rounds": facts.get(t, {}).get("rounds", ""), "coder": facts.get(t, {}).get("coder", "")}
                      for t, m in mine],
        })
    lines = live_lines()
    counts: dict[str, int] = {}
    for m in tasks.values():
        counts[m.get("status", "?")] = counts.get(m.get("status", "?"), 0) + 1
    open_qs = [{"title": q["title"], "waits": q["waits"]} for q in rp.questions() if not q["answered"]]
    reviews = [t for t, m in tasks.items() if m.get("status") == "awaiting_review"]
    return {
        "project": ROOT.name,
        "now": datetime.datetime.now().strftime("%H:%M:%S"),
        "run": running(),
        "current": current_step(lines),
        "counts": counts,
        "features": features,
        "questions": open_qs,
        "reviews": reviews,
        "usage": usage(),
        "log": lines,
        "profile": rp.config("profile", "?"),
    }


PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Agent team</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
:root{--bg:#0f1115;--panel:#171a21;--line:#262b36;--text:#e6e8ee;--muted:#8a93a6;--accent:#7aa2f7;
--done:#4fb477;--run:#e0af68;--block:#f7768e;--review:#bb9af7;--todo:#5c6370}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:14px/1.5 ui-sans-serif,system-ui,-apple-system,Segoe UI,sans-serif}
header{display:flex;align-items:center;gap:16px;padding:14px 22px;border-bottom:1px solid var(--line);position:sticky;top:0;background:var(--bg);z-index:2}
h1{font-size:16px;font-weight:600;margin:0}h1 span{color:var(--muted);font-weight:400}
.pill{display:inline-flex;align-items:center;gap:8px;padding:4px 12px;border-radius:999px;background:var(--panel);border:1px solid var(--line);font-size:13px}
.dot{width:8px;height:8px;border-radius:50%;background:var(--todo)}.live .dot{background:var(--run);animation:p 1.4s infinite}
@keyframes p{0%,100%{opacity:1}50%{opacity:.3}}@media (prefers-reduced-motion:reduce){.live .dot{animation:none}}
.spacer{flex:1}.muted{color:var(--muted)}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;padding:16px 22px}
.stat{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.stat b{display:block;font-size:22px;font-weight:600}.stat small{color:var(--muted)}
.bar{height:6px;background:var(--line);border-radius:3px;margin-top:8px;overflow:hidden}.bar i{display:block;height:100%;background:var(--done)}
.ask{margin:0 22px 4px;padding:10px 14px;border-radius:10px;border:1px solid #5a4a24;background:#2a2416;color:#f0d9a0}
.ask code{background:#3a321e;padding:1px 6px;border-radius:4px}
main{display:grid;grid-template-columns:minmax(380px,1fr) minmax(420px,1.2fr);gap:16px;padding:12px 22px 22px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px;min-width:0}
.card h2{font-size:13px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin:0 0 10px;font-weight:600}
.feat{border-top:1px solid var(--line);padding:10px 0}.feat:first-of-type{border-top:0;padding-top:0}
.fhead{display:flex;gap:8px;align-items:baseline}.fid{font-weight:600}.ftitle{color:var(--muted);flex:1}
.tag{font-size:11px;padding:2px 8px;border-radius:999px;border:1px solid var(--line);color:var(--muted);white-space:nowrap}
.tag.passed{color:var(--done);border-color:#2d5a3d}.tag.building{color:var(--run);border-color:#5a4a24}.tag.review,.tag.in{color:var(--review);border-color:#4a3d6b}
.task{display:grid;grid-template-columns:92px 1fr auto;gap:10px;align-items:center;padding:5px 0 5px 4px;font-size:13px}
.task .id{font-family:ui-monospace,Menlo,monospace;color:var(--muted)}.task .t{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.st{font-size:11px;padding:1px 8px;border-radius:999px;white-space:nowrap}
.st.done{background:#1d3626;color:var(--done)}.st.todo{background:#22262e;color:#a0a7b4}.st.blocked{background:#3a1f26;color:var(--block)}
.st.awaiting_review{background:#2c2440;color:var(--review)}.st.superseded{background:#22262e;color:#6c7383;text-decoration:line-through}
.st.active{background:#3a2f17;color:var(--run)}
.task.active{background:#1f1c14;border-radius:6px}
.log{font:12px/1.55 ui-monospace,Menlo,Consolas,monospace;max-height:calc(100vh - 290px);overflow:auto;white-space:pre-wrap;word-break:break-word}
.log div{padding:1px 0}.log .time{color:#5c6370}.log .hdr{color:var(--accent);margin-top:6px}
.a{font-weight:600}.a-orchestrator{color:#8a93a6}.a-sdlc-coder{color:#7dcfff}.a-sdlc-coder-senior{color:#2ac3de}
.a-sdlc-verifier{color:#bb9af7}.a-sdlc-test-author{color:#73daca}.a-sdlc-planner{color:#e0af68}
.a-sdlc-team-lead{color:#ff9e64}.a-sdlc-advisor{color:#f7768e}
.empty{color:var(--muted);font-style:italic}
@media (max-width:900px){main{grid-template-columns:1fr}.stats{grid-template-columns:repeat(2,1fr)}}
</style></head><body>
<header><h1>Agent team <span id="proj"></span></h1><span id="run" class="pill"><span class="dot"></span><span id="runtxt">…</span></span>
<span class="spacer"></span><span class="muted" id="meta"></span></header>
<section class="stats">
 <div class="stat"><small>Tasks done</small><b id="s-tasks">–</b><div class="bar"><i id="s-bar" style="width:0"></i></div></div>
 <div class="stat"><small>Features passed review</small><b id="s-feat">–</b></div>
 <div class="stat"><small>Waiting on you</small><b id="s-wait">–</b></div>
 <div class="stat"><small>Estimated cost (list price)</small><b id="s-cost">–</b><small id="s-top"></small></div>
</section>
<div id="ask" class="ask" hidden></div>
<main>
 <section class="card"><h2>Roadmap</h2><div id="features"></div></section>
 <section class="card"><h2>Live activity</h2><div id="log" class="log"></div></section>
</main>
<script>
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let stick=true;const logEl=document.getElementById('log');
logEl.addEventListener('scroll',()=>{stick=logEl.scrollTop+logEl.clientHeight>=logEl.scrollHeight-30});
function activeTask(cur){const m=cur&&cur.step.match(/F-[A-Z0-9]+-T\d+/);return m?m[0]:null}
function render(s){
 document.getElementById('proj').textContent='· '+s.project;
 document.getElementById('meta').textContent='profile '+s.profile+' · updated '+s.now;
 const run=document.getElementById('run'),rt=document.getElementById('runtxt');
 if(s.run){run.classList.add('live');rt.textContent='Running'+(s.current?' · '+s.current.step+' since '+s.current.since:'')}
 else{run.classList.remove('live');rt.textContent='Idle'}
 const all=s.features.flatMap(f=>f.tasks),done=all.filter(t=>t.status==='done'||t.status==='superseded').length;
 document.getElementById('s-tasks').textContent=done+' / '+all.length;
 document.getElementById('s-bar').style.width=(all.length?done/all.length*100:0)+'%';
 const fp=s.features.filter(f=>f.state==='passed').length;document.getElementById('s-feat').textContent=fp+' / '+s.features.length;
 document.getElementById('s-wait').textContent=s.questions.length+s.reviews.length;
 document.getElementById('s-cost').textContent='$'+s.usage.total.toFixed(2);
 const top=Object.entries(s.usage.by_step)[0];document.getElementById('s-top').textContent=top?'most: '+top[0]+' $'+top[1].toFixed(2):'';
 const ask=document.getElementById('ask');
 if(s.questions.length||s.reviews.length){ask.hidden=false;
  ask.innerHTML='⏳ Waiting on you: '+[...s.questions.map(q=>esc(q.title)),...s.reviews.map(r=>'review '+esc(r))].join(' · ')+
  ' — type <code>/sdlc ask</code> in Claude Code.'}else ask.hidden=true;
 const act=s.run?activeTask(s.current):null;
 document.getElementById('features').innerHTML=s.features.length?s.features.map(f=>`<div class="feat">
  <div class="fhead"><span class="fid">${esc(f.id)}</span><span class="ftitle">${esc(f.title)}</span><span class="tag ${esc(f.state.split(' ')[0])}">${esc(f.state)}</span></div>
  ${f.tasks.map(t=>{const a=t.id===act;const st=a?'active':t.status;const lbl=a?'working…':t.status.replace('_',' ');
   const extra=[t.trivial?'trivial':'',t.complexity==='complex'?'complex':'',t.rounds?'rounds '+t.rounds:''].filter(Boolean).join(' · ');
   return `<div class="task${a?' active':''}"><span class="id">${esc(t.id)}</span><span class="t" title="${esc(t.title)}">${esc(t.title)} <span class="muted">${esc(extra)}</span></span><span class="st ${esc(st)}">${esc(lbl)}</span></div>`}).join('')}
 </div>`).join(''):'<p class="empty">No features planned yet.</p>';
 logEl.innerHTML=s.log.length?s.log.map(l=>{const m=l.match(/^(\d\d:\d\d:\d\d) \[([^\]]+)\] (.*)$/);if(!m)return `<div>${esc(l)}</div>`;
  const hdr=m[3].startsWith('══');return `<div class="${hdr?'hdr':''}"><span class="time">${m[1]}</span> <span class="a a-${esc(m[2])}">${esc(m[2])}</span> ${esc(m[3])}</div>`}).join('')
  :'<p class="empty">No activity yet. Start a run with /sdlc go.</p>';
 if(stick)logEl.scrollTop=logEl.scrollHeight;
}
async function tick(){try{const r=await fetch('api/state');render(await r.json())}catch(e){document.getElementById('runtxt').textContent='dashboard offline'}}
tick();setInterval(tick,2000);
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/api/state"):
            body, ctype = json.dumps(state()).encode(), "application/json"
        elif self.path in ("/", "/index.html"):
            body, ctype = PAGE.encode(), "text/html; charset=utf-8"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    port = ap.parse_args().port
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError:
        print(f"Dashboard already running: http://localhost:{port}", flush=True)
        return
    print(f"Dashboard: http://localhost:{port}  (Ctrl+C to stop)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
