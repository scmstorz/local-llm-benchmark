"""Small client installed as game-check inside the isolated Vibe session."""
import base64
import json
import os
from pathlib import Path
import sys
import urllib.request

arg = sys.argv[1] if len(sys.argv)>1 else "[]"
actions = json.loads(arg if arg.lstrip().startswith("[") else Path(arg).read_text())
req = urllib.request.Request(os.environ["CHECK_URL"], json.dumps(actions).encode())
with urllib.request.urlopen(req,timeout=42) as response:
    result = json.load(response)
if "png" in result:
    path = Path(os.environ["TMPDIR"])/"preview.png"
    path.write_bytes(base64.b64decode(result.pop("png")))
    print("Screenshot",path)
preview = result.pop("preview", [])
print(json.dumps(result,ensure_ascii=False,indent=2))
print("\n".join(preview))
