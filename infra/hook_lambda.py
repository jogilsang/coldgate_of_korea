"""One Lambda for every lifecycle hook of the guarded harness. Returns {"decision": "allow"|"deny", "reason": ...}.
Deny on anything it cannot parse (R8, fail closed)."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from coldgate import core  # noqa: E402

MAX_USER_CHARS = 600


def _deny(rule, why):
    print(json.dumps({"deny": rule, "why": why}, ensure_ascii=False))
    reason = why if why[:1] == "R" and why[1:2].isdigit() else f"{rule}: {why}"
    return {"decision": "deny", "reason": reason[:1000]}


def _json_from(v):
    if isinstance(v, str):
        return json.loads(v)
    if isinstance(v, list):
        for b in v:
            if isinstance(b, dict) and "text" in b:
                return json.loads(b["text"])
            if isinstance(b, dict) and "json" in b:
                return _json_from(b["json"])
        raise ValueError("no text block")
    if isinstance(v, dict):
        if "content" in v:  # {"status": "success", "toolUseId": ..., "content": [{"text": "<json>"}]}
            return _json_from(v["content"])
        return v
    raise ValueError("unrecognised tool result shape")


def lambda_handler(event, _ctx):
    print("HOOK_EVENT", json.dumps(event, ensure_ascii=False)[:3000])
    try:
        ev, ctx = event["event"], event.get("context", {})
        if ev == "before_invocation":
            if ctx.get("truncated"):
                return _deny("R8", "context too large to evaluate")
            msgs = ctx.get("messages", [])
            text = " ".join(b.get("text", "") for m in msgs if m.get("role") == "user" for b in m.get("content", []) if isinstance(b, dict))
            results = [b["toolResult"] for m in msgs for b in m.get("content", []) if isinstance(b, dict) and "toolResult" in b]
            if not results and len(text) > MAX_USER_CHARS:
                return _deny("R5", "request too long")
            for tr in results:  # the follow-up request carries the client's tool result: check it here as well
                ok, why = core.verify_tool_result(_json_from(tr))
                if not ok:
                    return _deny("R1", why)
            return {"decision": "allow"}
        if ev == "before_tool_call":
            args = ctx.get("toolInput") or {}
            if isinstance(args, str):
                args = json.loads(args)
            ok, why = core.check_tool_call(ctx.get("toolName", ""), args, int(ctx.get("priorToolCalls", 0)))
            return {"decision": "allow"} if ok else _deny("R5", why)
        if ev == "after_tool_call":
            if ctx.get("error"):
                return _deny("R8", "tool error")
            res = _json_from(ctx.get("toolResult"))
            ok, why = core.verify_tool_result(res)
            return {"decision": "allow"} if ok else _deny("R1", why)
        return {"decision": "allow"}
    except Exception as exc:  # unparsable means untrusted
        return _deny("R8", f"cannot evaluate: {type(exc).__name__}")
