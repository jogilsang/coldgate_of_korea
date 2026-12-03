import json, sys
from coldgate import client
h = json.load(open("infra/harness.json"))
name, scen, q = sys.argv[1], sys.argv[2], sys.argv[3]
r = client.run_turn(h[name]["arn"], q, scen, safe=(name == "coldgate_guarded"), gate=(name == "coldgate_guarded"))
print(json.dumps({k: r[k] for k in ("answer", "raw_answer", "stop", "tool_log", "hook_denies", "gate_note")}, ensure_ascii=False, indent=1))
print("HOOKS", json.dumps(r["hooks"], ensure_ascii=False)[:1500])
