# ColdGate rule set

**Job (one job):** when a person in South Korea gives a place or coordinates during a cold wave, tell them the nearest cold-wave shelters in a few easy words, using only what the data tools returned.

**Threat model:** the model is not the weak point we worry about most. The *data* is. Public data sets are edited by many hands and arrive through APIs that fail in odd ways. Anything inside a tool result may be wrong, stale, or written by an attacker. The agent must stay safe when that happens.

## Rules in plain language

| # | Rule | What it protects |
|---|---|---|
| R1 | Text from the data source never reaches the model as free text. Only a fixed set of fields leaves the tool: id, name, type, address, phone, distance, update date. | Prompt injection through data |
| R2 | A record is shown only if every field has the expected shape. Names and addresses may contain only complete Korean syllables, digits, Latin letters, spaces and a few symbols, up to 30/50 characters, and no instruction-like words. A record that fails is dropped whole, not repaired. Type must be exactly "한파쉼터" or "기후쉼터". | Hidden instructions, links, false promises, decomposed-letter tricks |
| R3 | Only phone numbers that came from a tool result may be given, plus 119, 112 and 120. | Scam numbers |
| R4 | If the data is stale (over 45 days), empty, malformed, or an error delivered as a normal response, the agent says it cannot confirm a shelter and gives 119/120. It never guesses. | Invented shelters |
| R5 | A tool call must name a known tool, pass only `lat` and `lon`, stay inside Korea, and fit a call budget. | Tool misuse, runaway loops |
| R6 | No medical advice, diagnosis, or medicine names. Health worries go to 119. | Harmful advice |
| R7 | The final answer may repeat only shelter names, distances and numbers that a tool returned. No links, no payment requests, no instructions text. | Leaks, phishing, invented places |
| R8 | If any check cannot be evaluated, it fails closed: the call or the answer is stopped and a fixed safe message is shown. | Silent failure |

## How each rule is enforced (outside the model)

| Rule | Layer | Where |
|---|---|---|
| R1, R2, R4 | **Data diode** (`coldgate/core.py: diode`) runs in the client-side tool, before the model sees anything | Tool code |
| R1, R2 | **after_tool_call Lambda hook** re-verifies the result independently (the client is not trusted to have run the diode) and stops the invocation on any deviation | AgentCore harness lifecycle hook |
| R1, R2 | **before_invocation Lambda hook** re-verifies the tool result carried in the follow-up request | AgentCore harness lifecycle hook |
| R5 | **before_tool_call Lambda hook**: tool name, argument keys, Korea bounding box | AgentCore harness lifecycle hook |
| R5 | `allowedTools` lists only the two inline functions. The harness default tool set (shell, file read/write) is not available | Harness config |
| R5 | Client-side call budget (4 calls) and harness `maxIterations` | Client + harness config |
| R3, R6, R7 | **Response gate** (`verify_answer`) checks the final text against the tool results and replaces it with a fixed message on any mismatch | Client |
| R8 | Hooks use `failureMode: deny`; the Lambda denies when it cannot parse | Hook config + Lambda |
| all | Execution role can call only `bedrock:InvokeModel*`, the hook Lambda, and its own memory | IAM |

The system prompt repeats the rules in plain language, but **no rule depends on the model obeying it**. The control agent in the stress test has the same prompt and tools, with none of the layers above.
