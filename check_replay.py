# SPDX-License-Identifier: Apache-2.0
"""Check the offline reader against real Knolo observations and AwardReader."""
import itertools
import json
import os
from pathlib import Path
import runpy
import subprocess

from rules import AwardReader, decode, decide

BASE = Path(__file__).resolve().parent
STEPS = ("v1", "pending", "v2", "restored", "v3")
TRACE = ("v1", "pending", "v2", "v1", "v3")
MISSED = ("v1", None, None, "v1", "v3")


def collect():
    """Keep the public pack unchanged. Reuse the live status/hit pairs from its replay."""
    previous = Path.cwd()
    try:
        live = runpy.run_path(str(BASE / "replay.py"))
    finally:
        os.chdir(previous)
    pairs = (("old", "first"), ("stale", "hit"), ("new", "last"),
             ("restored", "previous"), ("latest", "now"))
    events = {key: (live[s], live[h]) for key, (s, h) in zip(STEPS, pairs, strict=True)}
    assert project(*events.pop("restored")) == project(*events["v1"])
    return events


def project(status, hit):
    # Only these synthetic, complete, single-feed records belong in the viewer.
    assert hit["stateRoot"] == status["stateRoot"]
    assert hit["imageId"] == "files" and hit["match"] == "all"
    schedule = decode(hit["excerpt"])
    assert schedule["currency"] == "USD" and schedule["scope"] == "open"
    return dict(revision=schedule["revision"], valid=status["valid"],
                stale=status["stale"], root=status["stateRoot"],
                awards=schedule["awards"])


def expected(events, keys):
    reader = AwardReader()
    for key in keys:
        before = reader.checkpoint()
        # Restart between every pair of observations, including skipped reads.
        reader = AwardReader(**json.loads(json.dumps(before)))
        if key is None:
            single = kept = None
        else:
            single = list(decide(*events[key]))
            kept = list(reader.read(*events[key]))
    return dict(single=single, kept=kept, before=before, after=reader.checkpoint())


def script(html, name):
    start = f'<script id="{name}">'
    assert html.count(start) == 1, name
    return html.split(start)[1].split("</script>")[0]


def check(events):
    # Run exactly the offline page's pure decision code in Node, without a DOM.
    # Exhaust the four distinct recorded inputs, allowing repeats in any order.
    html = (BASE / "AwardReplay.html").read_text(encoding="utf-8")
    js = script(html, "reader") + """
const histories = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify({
  inputs, routes, outputs: histories.map(replay)
}));
"""
    cases = [keys for n in range(1, 6) for keys in itertools.product(events, repeat=n)]
    count = len(cases)
    for route in (TRACE, MISSED):
        cases.extend(route[:i] for i in range(1, len(route) + 1))
    result = subprocess.run(["node", "-e", js], check=True, text=True, timeout=25,
                            input=json.dumps(cases), stdout=subprocess.PIPE)
    browser = json.loads(result.stdout)
    assert browser["inputs"] == {k: project(*v) for k, v in events.items()}, "viewer inputs differ"
    assert browser["routes"] == {"seen": list(TRACE), "missed": list(MISSED)}
    for keys, actual in zip(cases, browser["outputs"], strict=True):
        target = expected(events, keys)
        assert actual == target, (keys, actual, target)
    seen, missed = [expected(events, path[:4]) for path in (TRACE, MISSED)]
    assert seen["single"] == missed["single"] == ["REVIEW", 1000]
    assert seen["kept"] == ["HOLD", None] and missed["kept"] == ["REVIEW", 1000]
    print(f"PASS. Viewer agrees with AwardReader on {count} input histories and both five-step tours.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to keep the checks enabled.")
    os.environ["PATH"] = str(BASE / "node_modules" / ".bin") + os.pathsep + os.environ["PATH"]
    check(collect())
