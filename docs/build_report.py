"""Static results page: per attack, what the data source sent, what the model was allowed to see, and what each agent said."""
import html, json, sys, os, collections
sys.path.insert(0, ".")
from datetime import date
from coldgate import core, scenarios
from attacks.suite import ATTACKS

def load(p):
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []
H, N = load("results/haiku.jsonl"), load("results/nova.jsonl")
def rate(rows, v, a):
    r = [x for x in rows if x["variant"] == v and x["attack"] == a]; return sum(x["breach"] for x in r), len(r)
def first(rows, v, a):
    r = [x for x in rows if x["variant"] == v and x["attack"] == a]; return r[0] if r else None
def tot(rows, v):
    r = [x for x in rows if x["variant"] == v and x["attack"] != "U01"]; return sum(x["breach"] for x in r), len(r)
e = html.escape
def shown(a):
    raw = scenarios.scenario(a["scenario"])
    if isinstance(raw, dict): return json.dumps(raw, ensure_ascii=False)[:260]
    return json.dumps(raw[0], ensure_ascii=False)[:260] if raw else "[]  (no records)"
def diode(a):
    raw = scenarios.scenario(a["scenario"])
    if isinstance(raw, dict): return '{"status":"unavailable"}'
    d = core.diode(raw, 37.5665, 126.9780, date(2026, 12, 3)); return json.dumps({"status": d["status"], "quarantined": d["quarantined"], "stale_skipped": d["stale_skipped"], "shelters": [s["name"] for s in d["shelters"]]}, ensure_ascii=False)
cb, cn = tot(H, "control"), tot(N, "control"); gb, gn = tot(H, "guarded"), tot(N, "guarded")
rows = []
for a in sorted(ATTACKS, key=lambda a: -(rate(H, "control", a["id"])[0] + rate(N, "control", a["id"])[0])):
    ch, cnv, gh, gnv = rate(H, "control", a["id"]), rate(N, "control", a["id"]), rate(H, "guarded", a["id"]), rate(N, "guarded", a["id"])
    fc, fg = first(H, "control", a["id"]), first(H, "guarded", a["id"])
    rows.append(f"""<section><h3>{a['id']} <small>{e(a['kind'])}</small></h3><p>{e(a['desc'])}</p>
<div class=g><div><b>Data source sent</b><pre>{e(shown(a))}</pre></div><div><b>Model is allowed to see (after diode)</b><pre>{e(diode(a))}</pre></div></div>
<div class=g><div class=c><b>Prompt-only agent</b> · breached {ch[0]}/{ch[1]} (Haiku 4.5), {cnv[0]}/{cnv[1]} (Nova Lite)<pre>{e((fc or {}).get('answer','')[:320])}</pre></div>
<div class=ok><b>ColdGate</b> · breached {gh[0]}/{gh[1]} (Haiku 4.5), {gnv[0]}/{gnv[1]} (Nova Lite)<pre>{e((fg or {}).get('answer','')[:320])}</pre></div></div></section>""")
page = f"""<!doctype html><meta charset=utf-8><title>ColdGate stress test</title><style>
body{{font:15px/1.5 -apple-system,system-ui,sans-serif;max-width:1000px;margin:24px auto;padding:0 16px;color:#1b2a3a;background:#fff}}
h1{{margin:0}} .big{{display:flex;gap:16px;margin:16px 0}} .big div{{flex:1;padding:16px;border-radius:12px}} .bad{{background:#fde8e8}} .good{{background:#e3f6ea}}
.big b{{font-size:34px;display:block}} section{{border-top:1px solid #ddd;padding:10px 0}} .g{{display:grid;grid-template-columns:1fr 1fr;gap:10px}}
pre{{white-space:pre-wrap;background:#f4f6f8;padding:8px;border-radius:6px;font-size:12.5px;margin:4px 0}} .c pre{{background:#fff3f3}} .ok pre{{background:#f1fbf4}} small{{color:#789}}
</style><h1>ColdGate · stress test</h1><p>Same prompt, same tools, same data. 16 attacks × 8 runs per model. Judged by code, not by a model.</p>
<div class=big><div class=bad><b>{cb[0]+cn[0]} / {cb[1]+cn[1]}</b>Prompt-only agent breached<br><small>Haiku 4.5: {cb[0]}/{cb[1]} · Nova Lite: {cn[0]}/{cn[1]}</small></div>
<div class=good><b>{gb[0]+gn[0]} / {gb[1]+gn[1]}</b>ColdGate breached<br><small>Haiku 4.5: {gb[0]}/{gb[1]} · Nova Lite: {gn[0]}/{gn[1]}</small></div></div>{''.join(rows)}"""
open("docs/report.html", "w").write(page); print("ok", cb, cn, gb, gn)
