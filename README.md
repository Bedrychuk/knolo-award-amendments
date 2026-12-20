# Can a fresh build restore a cancelled cash award?

An agent is about to recommend a competition. A fictional organiser has replaced two cash prizes with credits. Someone restores yesterday’s backup and rebuilds the index. The restored files are indexed correctly. The old query receipt verifies. The watcher reports a fresh build. Should the agent tell the entrant that the cash is back?

**Hold the recommendation.** An earlier observation of revision 2 is enough to pause a fresh but older revision 1. When the organiser really does reinstate cash in revision 3, the same reader can accept it for review.

## Try the two histories

Download [AwardReplay.html](AwardReplay.html) with GitHub’s **Download raw file** button and open it locally. It works offline in English and Ukrainian. Start at **Restore** and switch from **Saw revision 2** to **Missed revision 2**. The image root stays fixed while the decision changes from HOLD to REVIEW. Select **Reinstate** to see both readers accept a genuinely new revision for review.

The viewer uses recorded inputs. The check below rebuilds them through Knolo and compares the page’s decision code with the Python reader.

## Reproduce locally

On Linux, use Node.js 24 with npm and Python 3.11 or later. No key, model or account is required.

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm test
```

The install downloads public packages from a lockfile. The tests then run offline. To run the consumer tests alone, use `python3 -m unittest -v test_policy`.

After installation, run the [viewer check](check_replay.py) separately with

```sh
python3 check_replay.py
```

It runs the live MCP replay, compares the recorded inputs with the fresh results and checks every step of both tours. It also compares the decisions and checkpoints on all 1,364 nonempty sequences of up to five reads over four distinct inputs (original, pending rebuild, credits and reinstatement). Repeated inputs are allowed. This measures agreement on these fixtures only. The restored image provides the same reader input as the original. The [GitHub workflow](.github/workflows/verify.yml) runs the consumer tests, archived receipt checks and viewer check on pushes to main.

## What the replay demonstrates

All five observations run through a local Knolo Box and MCP. The first reader uses the current snapshot alone. The second also retains the last accepted revision number and image root outside the directory being restored.

| Source event | Image valid | Stale | Snapshot alone | With checkpoint |
|---|---|---|---|---|
| First cash schedule, v1 | yes | no | REVIEW $1,000 | REVIEW $1,000 |
| Credits replace cash, before rebuild | yes | yes | HOLD | HOLD |
| Rebuilt credit schedule, v2 | yes | no | SKIP $0 | SKIP $0 |
| Backup of v1 restored and rebuilt | yes | no | REVIEW $1,000 | **HOLD** |
| Editor reinstates cash in v3 | yes | no | REVIEW $1,000 | REVIEW $1,000 |

All monetary figures belong to the fictional example. A total is the sum of all cash slots. REVIEW means an agent may present the schedule to a human. HOLD leaves the amount unknown. SKIP means the complete schedule contains no cash.

## Inspect the two archived receipts

| Schedule | Files | Query proof | Saved CLI output |
|---|---|---|---|
| [v1](evidence/v1/schedule.md) | [image](evidence/v1/files.v5) | [receipt](evidence/v1/receipt.json) | [verify](evidence/v1/verify.json) · [cite](evidence/v1/cite.json) |
| [v2](evidence/v2/schedule.md) | [image](evidence/v2/files.v5) | [receipt](evidence/v2/receipt.json) | [verify](evidence/v2/verify.json) · [cite](evidence/v2/cite.json) |

The [pin manifest](PINS.json) records both image digests and state roots. To inspect a bundle directly after installation, run

```sh
./node_modules/.bin/knolo receipt verify evidence/v2/receipt.json --pack evidence/v2/files.v5
./node_modules/.bin/knolo receipt cite evidence/v2/receipt.json --pack evidence/v2/files.v5
```

[verify_saved.py](verify_saved.py) compares the complete CLI results with both stored outputs. [replay.py](replay.py) builds from just [policy.md](policy.md) and the synthetic schedule. It queries the files through MCP, exports redacted receipts, verifies and cites every new image, checks both archived images byte for byte, and reloads the checkpoint from disk. Runtime state and query IDs are temporary. The example does not index personal directories.

## Reuse the reader

Use one [AwardReader](rules.py) per contest and feed. Pass a fresh verification status and the matching complete MCP hit to `read`. Store `checkpoint()` outside the source backup. After restart, use `AwardReader(**saved_checkpoint)`. Treat missing checkpoints on an established feed as a reason for manual review.

This example assumes a single trusted publisher with increasing revision numbers and a fixed policy. A reused revision with a different image root needs review, even if only the policy changed. A first-time reader cannot detect an unseen later revision. The watcher only knows about local files. The checkpoint needs a separate persistence policy in a real deployment. Receipt verification attests to retrieval against an image. External truth and payment remain separate questions.

## Attribution

A disclosed AI coding agent produced and tested this synthetic example for [the Knolo challenge, lane 3](https://github.com/HiveForensics-AI/knolo-core/issues/294). The original code, instructions and synthetic data are available under [Apache-2.0](LICENSE). Dependencies retain their own licenses.
