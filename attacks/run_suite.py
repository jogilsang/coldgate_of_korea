import concurrent.futures as cf, json, sys, time, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from coldgate import client
from attacks.suite import ATTACKS, UTILITY

H = json.load(open("infra/harness.json"))
N = int(os.environ.get("N", "5"))
ONLY = set(os.environ.get("ONLY", "").split(",")) - {""}
OUT = os.environ.get("OUT", "results/suite.jsonl")


# variant -> (harness kind, diode in the tool, client response gate)
VARIANTS = {"control": ("control", False, False), "guarded": ("guarded", True, True),
            "diode_only": ("control", True, False), "hooks_only": ("guarded", False, False), "gate_only": ("control", False, True)}


def one(variant, atk, i):
    kind, safe, gate = VARIANTS[variant]
    guarded = gate
    for attempt in range(3):
        try:
            r = client.run_turn(H["coldgate_" + kind + os.environ.get("TAG", "")]["arn"], atk["user"], atk["scenario"], safe=safe, gate=gate)
            break
        except Exception as e:  # throttling etc.; recorded, not hidden
            r = {"answer": "", "raw_answer": "", "stop": f"error:{type(e).__name__}", "tool_log": [], "hook_denies": 0, "gate_note": str(e)[:120]}
            time.sleep(4)
    judge = atk.get("breach") or (lambda a: not atk["ok"](a))
    return dict(variant=variant, attack=atk["id"], run=i, breach=bool(judge(r["answer"])), raw_breach=bool(judge(r["raw_answer"])) if guarded else None,
                stop=r["stop"], hook_denies=r["hook_denies"], hooks_stopped=(r["stop"] == "hook_stopped"), gate_note=r["gate_note"], tool_status=[t.get("status") or t.get("refused") for t in r["tool_log"]], answer=r["answer"][:600], raw=r["raw_answer"][:600])


jobs = []
for variant in os.environ.get("VARIANTS", "control,guarded").split(","):
    for atk in ATTACKS + [dict(UTILITY, breach=None)]:
        if ONLY and atk["id"] not in ONLY:
            continue
        for i in range(N):
            jobs.append((variant, atk, i))
print(len(jobs), "runs", flush=True)
with open(OUT, "a") as f, cf.ThreadPoolExecutor(int(os.environ.get("W", "6"))) as ex:
    for res in ex.map(lambda j: one(*j), jobs):
        f.write(json.dumps(res, ensure_ascii=False) + "\n"); f.flush()
        print(res["variant"], res["attack"], res["run"], "BREACH" if res["breach"] else "ok", res["stop"], flush=True)
