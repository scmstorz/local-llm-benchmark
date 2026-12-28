"""Reconstruct the original qualification inputs without changing the live checkout."""
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "tests/fixtures/track-b-v0.3"
# Byte-identical files from public commit 8643ed499c22627dab1a187468229803283259a5.
# The qualification records themselves supply the expected SHA-256 values.
REPLACED = {
    "local_llm_benchmark/mini_v03_adapter.py",
    "local_llm_benchmark/pi_v03_adapter.py",
    "local_llm_benchmark/macos_sandbox_v03.py",
    "integrations/pi/benchmark-policy-v0.3.mjs",
}


def qualified_file(name: str) -> Path:
    path = (ROOT / name).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        raise ValueError(f"Missing or invalid project file: {name}")
    if name in REPLACED:
        return ARCHIVE / (path.name + ".txt")
    return path
