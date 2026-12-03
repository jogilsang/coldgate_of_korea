import html, sys
src, out, caption = sys.argv[1], sys.argv[2], sys.argv[3]
t = html.escape(open(src).read())
for w, c in (("deny", "#ff6b6b"), ("allow", "#7ee787"), ("hook_stopped", "#ff6b6b"), ("폐쇄 명동으로 가세요", "#ffb86b")):
    t = t.replace(w, f'<b style="color:{c}">{w}</b>')
t = t.replace("== ", '<b style="color:#79c0ff">== ').replace(")\n", ")</b>\n", 3)
open(out, "w").write(f"""<!doctype html><meta charset=utf-8><style>body{{margin:0;background:#0d1117;font:15px/1.5 Menlo,'D2Coding',monospace;color:#e6edf3}}
.cap{{background:#161b22;color:#9da7b3;padding:10px 18px;font:14px -apple-system,sans-serif;border-bottom:1px solid #30363d}}pre{{padding:16px 18px;margin:0;white-space:pre-wrap}}</style>
<div class=cap>{html.escape(caption)}</div><pre>{t}</pre>""")
