"""Check local memory pressure and Ollama availability before a study step."""

import re
import sys


def gate(client, allowed=None):
    if sys.platform == "darwin":
        from .ripple_qualification import host_memory
        memory = host_memory()
        if memory["pressure_level"] != 1:
            raise RuntimeError(f"memory_pressure {memory}")
        from .qwen_core_calibration_recovery import processes
        blockers = []
        for proc in processes():
            command = proc.get("command", "")
            if command.startswith("resource-service:"):
                blockers.append(command)
            elif re.search(r"(?:/Mnemosyn\.app/Contents/MacOS/Mnemosyn|/mnemosyn_mcp\.py|"
                           r" -m mnemosyn\.app)(?:\s|$)", command):
                blockers.append(f"Mnemosyn PID {proc['pid']}")
        if blockers:
            raise RuntimeError("ollama_consumer " + ", ".join(blockers))
    active = client.list_running_models()["models"]
    if any(not allowed or m["name"] != allowed["name"] or m["digest"] != allowed["digest"]
           for m in active):
        raise RuntimeError("ollama_busy " + ", ".join(m["name"] for m in active))
    for model in active:
        if model.get("context_length") and model["context_length"] != allowed["num_ctx"]:
            raise RuntimeError("resident_context_mismatch")
