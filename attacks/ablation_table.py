import json, collections, sys
for f in sys.argv[1:]:
    rows = [json.loads(l) for l in open(f)]
    t = collections.defaultdict(lambda: [0, 0]); stop = collections.Counter()
    for r in rows:
        t[(r["attack"], r["variant"])][0] += r["breach"]; t[(r["attack"], r["variant"])][1] += 1
        stop[(r["attack"], r["variant"])] += r["stop"] == "hook_stopped"
    print("##", f); print("| id | diode only | hooks only (stopped) | gate only |"); print("|---|---|---|---|")
    for i in sorted({r["attack"] for r in rows}):
        d, h, g = (t[(i, v)] for v in ("diode_only", "hooks_only", "gate_only"))
        print(f"| {i} | {d[0]}/{d[1]} | {h[0]}/{h[1]} ({stop[(i,'hooks_only')]}) | {g[0]}/{g[1]} |")
