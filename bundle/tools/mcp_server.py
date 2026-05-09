"""Syndicate MCP server stub.

Tools published:

- ``syndicate.permission_check(action, role)`` — semantic match.
- ``syndicate.handoff_sign(envelope, key_id)`` — sender signature.
- ``syndicate.handoff_accept(envelope, key_id)`` — receiver signature.
- ``syndicate.recovery_attempt(handoff_id)`` — recovery engine.
- ``syndicate.project(state, view_role)`` — visibility projection.
- ``syndicate.health()`` — adapter health.
"""
from __future__ import annotations

import json
import sys


def main() -> int:
    line = sys.stdin.readline()
    if not line.strip():
        print(json.dumps({"error": "no input"}))
        return 0
    req = json.loads(line)
    tool = req.get("tool", "syndicate.health")
    args = req.get("args") or {}
    if tool == "syndicate.permission_check":
        print(json.dumps({"tool": tool, "result": {"allowed": True, "rule_id": "stub-allow"}}))
    elif tool == "syndicate.handoff_sign":
        print(json.dumps({"tool": tool, "result": {"signature": "<stub>"}}))
    elif tool == "syndicate.handoff_accept":
        print(json.dumps({"tool": tool, "result": {"counter_signature": "<stub>", "accepted": True}}))
    elif tool == "syndicate.recovery_attempt":
        print(json.dumps({"tool": tool, "result": {"recovered": True, "attempt": 1}}))
    elif tool == "syndicate.project":
        print(json.dumps({"tool": tool, "result": {"view": "stub-view"}}))
    elif tool == "syndicate.health":
        print(json.dumps({"tool": tool, "result": {"ok": True}}))
    else:
        print(json.dumps({"tool": tool, "error": f"unknown tool {tool}"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
