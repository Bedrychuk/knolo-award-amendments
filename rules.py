# SPDX-License-Identifier: Apache-2.0
"""Local decision rule. Inputs are synthetic structured schedules, not arbitrary websites."""
import json

HOLD = ("HOLD", None)

def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Ambiguous schedule field")
        result[key] = value
    return result


def decode(text):
    separator = "SCHEDULE="
    if not isinstance(text, str) or text.count(separator) != 1:
        return None
    try:
        return json.loads(text.split(separator)[1], object_pairs_hook=unique_fields)
    except (ValueError, TypeError):
        return None

def decide(status, hit):
    if not isinstance(status, dict) or not isinstance(hit, dict):
        return HOLD
    if status.get("valid") is not True or status.get("stale") is not False:
        return HOLD
    if not isinstance(status.get("stateRoot"), str) or not status["stateRoot"].strip():
        return HOLD
    if status["stateRoot"] != hit.get("stateRoot"):
        return HOLD
    if hit.get("match") != "all" or hit.get("imageId") != "files":
        return HOLD
    row = decode(hit.get("excerpt", ""))
    if not isinstance(row, dict) or row.get("scope") != "open" or row.get("currency") != "USD":
        return HOLD
    rev = row.get("revision")
    if type(rev) is not int or rev < 1:
        return HOLD
    awards = row.get("awards")
    if not isinstance(awards, list) or not awards:
        return HOLD
    seen = set()
    total = 0
    for item in awards:
        if not isinstance(item, dict):
            return HOLD
        slot, kind, usd = (item.get(name) for name in ("slot", "kind", "usd"))
        if not isinstance(slot, str) or not slot.strip() or slot != slot.strip() or slot in seen:
            return HOLD
        if kind not in ("cash", "credit") or type(usd) is not int or usd <= 0:
            return HOLD
        seen.add(slot)
        if kind == "cash":
            total += usd
    return ("REVIEW" if total else "SKIP", total)

def cases(status,hit):
    """Exercise consumer-side decisions on copies, never edit the source or proof."""
    row = decode(hit["excerpt"])
    def simulate(**changes):
        return dict(hit,excerpt="SCHEDULE="+json.dumps(dict(row, **changes)))
    one, two = row["awards"]
    tests = [
        ("mixed",status,simulate(awards=[dict(one,kind="cash"),two]),("REVIEW",600)),
        ("duplicates",status,simulate(awards=[one,one]),HOLD),
        ("empty",status,simulate(awards=[]),HOLD),
        ("invalid amount",status,simulate(awards=[dict(one,usd=True)]),HOLD),
        ("unknown award",status,simulate(awards=[dict(one,kind="coupon")]),HOLD),
        ("eligibility",status,simulate(scope="invite"),HOLD),
        ("currency",status,simulate(currency="EUR"),HOLD),
        ("unknown revision",status,simulate(revision=None),HOLD),
        ("stale unknown",dict(status,stale=None),hit,HOLD),
        ("invalid",dict(status,valid=False),hit,HOLD),
        ("wrong revision",status,dict(hit,stateRoot="other"),HOLD),
        ("partial",status,dict(hit,match="partial"),HOLD),
        ("incomplete",status,dict(hit,excerpt="SCHEDULE={"),HOLD),
    ]
    for name, st, h, expected in tests:
        assert decide(st,h)==expected, name
    return len(tests)


class AwardReader:
    """One contest, one trusted feed. Preserve the latest accepted revision between reads."""

    def __init__(self, revision=0, root=None):
        if type(revision) is not int or revision < 0:
            raise ValueError("Invalid checkpoint revision")
        if (revision == 0 and root is not None) or (revision and
                (not isinstance(root, str) or not root.strip())):
            raise ValueError("A saved revision must include its image root")
        self.revision, self.root = revision, root

    def checkpoint(self):
        return {"revision": self.revision, "root": self.root}

    def read(self, status, hit):
        result = decide(status, hit)
        if result == HOLD:
            return HOLD
        revision = decode(hit["excerpt"])["revision"]
        root = status["stateRoot"]
        if revision < self.revision:
            return HOLD
        if revision == self.revision and root != self.root:
            return HOLD
        self.revision, self.root = revision, root
        return result
