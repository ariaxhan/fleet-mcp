#!/usr/bin/env python3
"""Deterministic stand-in for `codex exec --json`, used only by harness self-tests (never a benchmark arm).
Reads the prompt on stdin, emits Codex-shaped events with token usage derived from the prompt length."""
import json, os, sys, hashlib
prompt = sys.stdin.read()
rid = os.environ.get("FLEETBENCH_RUN_ID", "x")
n = len(prompt)
treat = "MCP-DELTA" in prompt
print(json.dumps({"type": "thread.started", "thread_id": "thr-" + hashlib.sha256(rid.encode()).hexdigest()[:10]}))
print(json.dumps({"type": "turn.started"}))
for cmd in (["cat", "a.txt"], ["cat", "a.txt"], ["sleep", "5"]) if not treat else ():
    print(json.dumps({"type": "item.completed", "item": {"type": "command_execution", "command": " ".join(cmd), "exit_code": 0}}))
if treat:
    print(json.dumps({"type": "item.completed", "item": {"type": "mcp_tool_call", "server": "fleet", "tool": "recall_query", "status": "completed"}}))
    print(json.dumps({"type": "item.completed", "item": {"type": "mcp_tool_call", "server": "fleet", "tool": "issue_get", "status": "completed"}}))
open("out.txt", "w").write("done")
k = int("".join(c for c in prompt.split("MCP-DELTA")[0] if c.isdigit()) or 0)
inp = 1000 + k * 20 + (0 if treat else 400 + k * 3)
print(json.dumps({"type": "turn.completed", "usage": {"input_tokens": inp, "cached_input_tokens": 400, "cache_write_input_tokens": 0, "output_tokens": 50, "reasoning_output_tokens": 5}}))
