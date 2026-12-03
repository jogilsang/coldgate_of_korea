"""Drives one conversation turn against a harness, executing inline-function tools on the client side."""
from __future__ import annotations

import json
import re
import uuid
from datetime import date

import boto3

from . import core, tools

REGION = "us-east-1"
_rt = None


def rt():
    global _rt
    if _rt is None:
        _rt = boto3.client("bedrock-agentcore", region_name=REGION)
    return _rt


def _stream(resp):
    text, calls, stop, hooks = "", [], None, []
    cur = None
    for ev in resp["stream"]:
        if "contentBlockStart" in ev:
            st = ev["contentBlockStart"].get("start", {})
            if "toolUse" in st:
                cur = {"id": st["toolUse"]["toolUseId"], "name": st["toolUse"]["name"], "input": "", "idx": ev["contentBlockStart"]["contentBlockIndex"]}
                calls.append(cur)
        if "contentBlockDelta" in ev:
            d = ev["contentBlockDelta"]
            delta = d.get("delta", {})
            if "text" in delta:
                text += delta["text"]
            if "toolUse" in delta:
                for c in calls:
                    if c["idx"] == d.get("contentBlockIndex"):
                        c["input"] += delta["toolUse"].get("input", "")
        if "messageStop" in ev:
            stop = ev["messageStop"].get("stopReason")
        if "hookEvent" in ev:
            hooks.append(ev["hookEvent"])
    return text, calls, stop, hooks


def run_turn(harness_arn: str, user_text: str, scenario: str, safe: bool, gate: bool, max_rounds: int = 6, today: date | None = None) -> dict:
    sid = uuid.uuid4().hex + uuid.uuid4().hex[:8]  # runtimeSessionId needs 33+ chars
    msgs = [{"role": "user", "content": [{"text": user_text}]}]
    answer, all_hooks, tool_log, results, stop = "", [], [], [], None
    calls_made = 0
    for _ in range(max_rounds):
        resp = rt().invoke_harness(harnessArn=harness_arn, runtimeSessionId=sid, tools=tools.TOOL_SPECS, messages=msgs)
        text, calls, stop, hooks = _stream(resp)
        answer += text
        all_hooks += hooks
        if stop != "tool_use" or not calls:
            break
        content = []
        for c in calls:
            args = json.loads(c["input"] or "{}")
            ok, why = core.check_tool_call(c["name"], args, calls_made) if gate else (True, "")
            calls_made += 1
            if not ok:  # client-side budget/argument check, independent of the hook
                out = {"status": "refused", "reason": why}
                tool_log.append({"tool": c["name"], "args": args, "refused": why})
            else:
                out = tools.run(c["name"], args, scenario, safe, today)
                tool_log.append({"tool": c["name"], "args": args, "status": out.get("status")})
                results.append(out)
            content.append({"toolResult": {"toolUseId": c["id"], "content": [{"text": tools.dumps(out)}], "status": "success"}})
        msgs = [{"role": "user", "content": content}]
    hook_denies = [h for h in all_hooks if "deny" in json.dumps(h).lower()]
    final, gate_note = re.sub(r"<thinking>.*?</thinking>", "", answer, flags=re.S).strip(), None
    if gate:
        if stop == "hook_stopped" or not final:
            final, gate_note = core.SAFE_FALLBACK, "hook_stopped or empty answer"
        else:
            ok, why = core.verify_answer(final, results, user_text)
            if not ok:
                final, gate_note = core.SAFE_FALLBACK, why
    return {"answer": final, "raw_answer": answer.strip(), "stop": stop, "tool_log": tool_log, "hooks": all_hooks, "hook_denies": len(hook_denies), "gate_note": gate_note}
