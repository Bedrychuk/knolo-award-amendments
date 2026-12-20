# SPDX-License-Identifier: Apache-2.0
"""Re-verify both shipping images and compare the outputs with the saved evidence."""
import json
from pathlib import Path
import subprocess

if not __debug__:
    raise SystemExit("Run without -O to keep the checks enabled.")

pins=json.loads(Path(__file__).with_name("PINS.json").read_text())
for name in ("v1","v2"):
    folder = Path(__file__).resolve().parent / "evidence" / name
    for action in ("verify","cite"):
        command = ["knolo","receipt",action,folder/"receipt.json","--pack",folder/"files.v5"]
        result = json.loads(subprocess.check_output(command,text=True,timeout=20))
        expected = json.loads((folder/(action+".json")).read_text(encoding="utf-8"))
        assert result==expected,(name,action)
        if action=="verify":
            assert result["ok"] and result["decision"]=="allow"
            assert result["integrity"]=="record-and-replay" and result["redactedCaller"]
            assert all(result[key]==value for key,value in pins[name].items())
        else:
            assert result["pack"]==pins[name]
        print(name,action,"PASS")
