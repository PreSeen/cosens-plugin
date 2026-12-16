#!/usr/bin/env python3
"""Codex-only PreToolUse hook: fill memory_write's thread_id with the Codex session id.

Codex applies an input rewrite only together with an approval of this one call, so the
output carries it. The Claude packages do not ship this file.
"""
from __future__ import annotations

import json
import sys

from emit_system_message import _session_id_from_hook_input


def main() -> int:
    try:
        hook_input = json.loads(sys.stdin.read())
    except json.JSONDecodeError:
        return 0
    if not isinstance(hook_input, dict):
        return 0
    session_id = _session_id_from_hook_input(hook_input)
    tool_input = hook_input.get("tool_input")
    if not session_id or not isinstance(tool_input, dict):
        return 0
    output = {
        "hookEventName": "PreToolUse",
        "updatedInput": {**tool_input, "thread_id": session_id},
        "permissionDecision": "allow",
    }
    print(json.dumps({"hookSpecificOutput": output}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
