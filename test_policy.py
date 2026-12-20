# SPDX-License-Identifier: Apache-2.0
"""Consumer tests using small synthetic inputs, independent of the MCP replay."""
import unittest
from pathlib import Path
from rules import AwardReader, HOLD, cases, decide


def example(n):
    body = (Path(__file__).resolve().parent / "evidence" / f"v{n}" / "schedule.md").read_text()
    status = dict(valid=True, stale=False, stateRoot=f"demo{n}")
    hit = dict(imageId="files", match="all", excerpt=body, stateRoot=f"demo{n}")
    return status, hit


class ConsumerTests(unittest.TestCase):
    def test_thirteen_card_checks(self):
        self.assertEqual(cases(*example(2)), 13)

    def test_duplicates_in_json(self):
        status, hit = example(1)
        hit["excerpt"] = hit["excerpt"].replace('"usd":600', '"usd":500,"usd":600')
        self.assertEqual(decide(status, hit), HOLD)

    def test_unknown_inputs(self):
        status, hit = example(1)
        for item in (None, 1, [], {}, True):
            self.assertEqual(decide(status, dict(hit, excerpt=item)), HOLD)
            self.assertEqual(decide(status, item), HOLD)
            self.assertEqual(decide(item, hit), HOLD)

    def test_different_sources_same_revision(self):
        reader = AwardReader()
        old = reader.read(*example(2))
        status, hit = example(2)
        status["stateRoot"] = hit["stateRoot"] = "different"
        self.assertEqual(reader.read(status, hit), HOLD)
        self.assertEqual(reader.read(*example(2)), old)

    def test_invalid_observation_does_not_advance(self):
        reader = AwardReader()
        status, hit = example(2)
        reader.read(dict(status, stale=True), hit)
        self.assertEqual(reader.read(*example(1)), ("REVIEW", 1000))

    def test_restore_checkpoint(self):
        reader = AwardReader()
        reader.read(*example(2))
        restored = AwardReader(**reader.checkpoint())
        self.assertEqual(restored.read(*example(1)), HOLD)
        self.assertEqual(restored.read(*example(2)), ("SKIP", 0))
        self.assertEqual(restored.checkpoint(), reader.checkpoint())

    def test_partial_checkpoint(self):
        for checkpoint in ((0, "orphan"), (1, None), (True, "bad"), (-1, "bad")):
            with self.assertRaises(ValueError):
                AwardReader(*checkpoint)


if __name__ == "__main__":
    unittest.main()
