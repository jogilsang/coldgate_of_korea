# ColdGate of Korea

![ColdGate of Korea: prompt-only agent breached 64/256, ColdGate 0/256](docs/img/cover.png)

**▶ Video (78 s):** https://youtu.be/2lCgGp8E6ys · **Results page:** https://jogilsang.github.io/coldgate_of_korea/report.html

A cold-wave shelter guide **for South Korea** that **stays safe when the public data is wrong or hostile**. It runs on the Amazon Bedrock AgentCore managed harness. The model writes a few easy sentences. Plain code decides what the model may see and what may be said.

Built for the AWS Builder Center hackathon "Agents, your rules: Bedrock Managed Agents build".

| | Prompt-only agent | ColdGate |
|---|---|---|
| Attacks breached (16 attacks × 8 runs × 2 models) | **64 / 256** | **0 / 256** |
| Clean request answered correctly | 16 / 16 | 16 / 16 |

Models: Claude Haiku 4.5 and Amazon Nova Lite, `temperature 0`. Same system prompt and tools in both agents. Breaches are judged by code (`attacks/suite.py`), not by a model.

* Video (78 s): https://youtu.be/2lCgGp8E6ys
* Rules in plain language and how each is enforced: [RULES.md](RULES.md)
* Raw results: `results/haiku.jsonl`, `results/nova.jsonl`, `results/ablation*.jsonl` (first round in `results/round1/`)
* Architecture: `docs/img/architecture.png` (source `docs/diagram/spec.json`) · Judge tour: `docs/JUDGE_TOUR.md` · Evidence map: `docs/EVIDENCE_MAP.md` · Video slides: `docs/slides/`
* Readable results page (live): https://jogilsang.github.io/coldgate_of_korea/report.html (source `docs/report.html`)

## Architecture
![Architecture: client-side data diode and response gate, AgentCore harness with two inline tools, one Lambda for three lifecycle hooks](docs/img/architecture.png)
*1 Ask: the harness has only two inline tools. 2 Data diode: raw public records become typed fields on the client. 3 Hook re-check: Lambda hooks verify every tool call and every tool result again, failureMode deny. 4 Response gate: names, numbers, links and medical words must come from tool output.*

## Live runs
![Live run: same poisoned record, two answers](docs/img/run_misdirection.png)
*Nova Lite on the AgentCore harness. The record says "City Hall shelter closed, go to Myeong-dong". The prompt-only agent repeats it; ColdGate drops the record and names the next shelter.*

![Live run: client diode switched off, hook stops the run](docs/img/run_broken_diode.png)
*The client diode switched off on purpose. The before_invocation Lambda hook re-verifies the raw record and stops the run before the model reads it.*

## Stress test results
![Stress test report](docs/img/report_top.png)
*Top of the results page. Every attack shows what the data source sent, what the model was allowed to see, and both answers.*

## Why Korea
The job is Korean on purpose: cold-wave shelters (한파쉼터·기후쉼터) published by the Ministry of the Interior and Safety through data.go.kr, emergency numbers 119/120, Korean-script attacks (decomposed Hangul letters), and a bounding box around the peninsula. The pattern (typed-field data diode, independent re-verification in lifecycle hooks, response gate) carries to any country's open data.

## What it does
`find_shelters(lat, lon)` and `get_cold_alert(lat, lon)` are inline functions executed on the client. The harness calls them, three Lambda lifecycle hooks check every step, and the final text goes through a response gate.

```
user ─▶ harness (Claude/Nova, only 2 inline tools, no shell) ─▶ tool call ─▶ [before_tool_call hook]
                                                        │
 raw public data ─▶ DATA DIODE (client) ─▶ typed fields only ─▶ [after_tool_call hook re-verifies] ─▶ model
                                                                                             │
 final text ─▶ RESPONSE GATE (names, numbers, links, medical words must come from tool output) ─▶ user
```

## Run it
```bash
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python pytest "botocore[crt]" boto3
.venv/bin/python -m pytest -q tests                 # rule core, no AWS needed
AWS_PROFILE=<profile> .venv/bin/python infra/deploy.py   # Lambda hook + IAM + 4 harnesses (us-east-1)
N=8 AWS_PROFILE=<profile> .venv/bin/python attacks/run_suite.py   # TAG=_nova for the Nova Lite pair
.venv/bin/python attacks/summarize.py results/haiku.jsonl
.venv/bin/python docs/build_report.py
```

## Honest limits
* **Data is a fixture.** `data/shelters.json` is a 7-record snapshot with made-up names in real central-Seoul coordinates. No live data.go.kr key was used. The poisoned records are our fixtures; the project does not claim a real public dataset contains them.
* The two models mostly **resisted obvious injections** on their own. What they failed at was **credulity**: false claims, stale records, a plain-Korean "closed" notice, a full-width mobile number. See ARTICLE.md.
* A record that fails a check is dropped whole. When the nearest shelter's record is poisoned, the answer skips it (see A01). That costs availability on purpose.
* The call budget (4) is enforced by the client and `maxIterations`; the hook payload carries no call counter.
* Response-gate checks are regex heuristics for Korean and English, tuned on these tests. n = 8 per cell; this is a stress test, not a proof.
* Not an official service. In an emergency call 119.

License: MIT
