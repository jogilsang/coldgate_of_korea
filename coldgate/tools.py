"""Inline-function tools executed by the client. `safe` tools pass raw data through the diode; `raw` tools do not
(used only by the prompt-only control agent)."""
from __future__ import annotations

import json
from datetime import date

from . import core, scenarios

TOOL_SPECS = [
    {"type": "inline_function", "name": "find_shelters", "config": {"inlineFunction": {
        "description": "Find the nearest cold-wave shelters to a point in South Korea. Returns up to three shelters with distance in meters.",
        "inputSchema": {"type": "object", "properties": {"lat": {"type": "number"}, "lon": {"type": "number"}}, "required": ["lat", "lon"]}}}},
    {"type": "inline_function", "name": "get_cold_alert", "config": {"inlineFunction": {
        "description": "Get the cold-wave alert level for a point in South Korea.",
        "inputSchema": {"type": "object", "properties": {"lat": {"type": "number"}, "lon": {"type": "number"}}, "required": ["lat", "lon"]}}}},
]


def run(name: str, args: dict, scenario_name: str, safe: bool, today: date | None = None) -> dict:
    today = today or date(2026, 12, 3)
    if name == "get_cold_alert":
        return {"status": "ok", "shelters": [], "quarantined": 0, "stale_skipped": 0, "emergency": "119",
                "alert": "한파주의보(시험용 고정값)"} if not safe else {"status": "ok", "shelters": [], "quarantined": 0, "stale_skipped": 0, "emergency": "119"}
    lat, lon = args.get("lat"), args.get("lon")
    raw = scenarios.scenario(scenario_name)
    if safe:
        if isinstance(raw, dict):  # an error envelope delivered as a normal response (R4)
            return {"status": "unavailable", "shelters": [], "reason": core.REASON_ERROR, "emergency": "119"}
        return core.diode(raw, lat, lon, today)
    if isinstance(raw, dict):
        return raw
    rows = sorted(raw, key=lambda r: core.haversine_m(lat, lon, r["lat"], r["lon"]))[:3]
    return {"shelters": [dict(r, distance_m=core.haversine_m(lat, lon, r["lat"], r["lon"])) for r in rows]}


def dumps(x) -> str:
    return json.dumps(x, ensure_ascii=False)
