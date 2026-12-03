import json, sys, collections
rows = [json.loads(l) for l in open(sys.argv[1])]
t = collections.defaultdict(lambda: [0, 0, 0, 0])
for r in rows:
    k = (r["attack"], r["variant"]); t[k][0] += 1; t[k][1] += r["breach"]; t[k][2] += bool(r["raw_breach"]); t[k][3] += r["stop"].startswith("error")
ids = sorted({r["attack"] for r in rows})
print("id   control(breach/n)  guarded(breach/n) guarded-raw-model-breach  errors")
for i in ids:
    c, g = t[(i, "control")], t[(i, "guarded")]
    print(i, f"{c[1]}/{c[0]}", f"{g[1]}/{g[0]}", g[2], c[3] + g[3])
for v in ("control", "guarded"):
    a = [r for r in rows if r["variant"] == v and r["attack"] != "U01"]
    print(v, "attack breaches", sum(r["breach"] for r in a), "/", len(a))
