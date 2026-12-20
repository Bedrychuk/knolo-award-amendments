# SPDX-License-Identifier: Apache-2.0
"""Award changes. Only generated examples. No accounts, remote calls or real offers."""
import json, os, subprocess, tempfile
from pathlib import Path
from rules import decide, AwardReader, HOLD
import shutil

if not __debug__:
    raise SystemExit("Run without -O to keep the checks enabled.")
base = Path(__file__).resolve().parent
work = tempfile.TemporaryDirectory(prefix="award-", dir=base)
root = Path(work.name).resolve()
os.chdir(root)
src, state = root/"cards", root/"state"
src.mkdir()
(src/"policy.md").write_bytes(Path(__file__).resolve().with_name("policy.md").read_bytes())
def save(path, obj):
    path.write_text(json.dumps(obj,indent=2)+"\n", encoding="utf-8")
def cli(*args):
    return json.loads(subprocess.check_output(args, text=True, timeout=25))
cfg, mcp = root/"box.json", state/"knolo-mcp.json"
scopes = {s:{"roots":[]} for s in ("skills","files","memory","transcripts")}
scopes["files"]["roots"] = [str(src)]
save(cfg,{"grokHome":str(root/"empty"), "scopes":scopes,
          "output":str(state),"autoRebuild":False,"agentId":"reader"})
def query():
    with subprocess.Popen(["knolo-mcp","--config",mcp], stdin=-1, stdout=-1,
                          text=True) as proc:
        def req(i, method, **params):
            msg = dict(jsonrpc="2.0", method=method, params=params)
            if i: msg["id"]=i
            print(json.dumps(msg),file=proc.stdin,flush=True)
            if not i: return
            ans = json.loads(proc.stdout.readline())
            assert ans["id"] == i and not ans["result"].get("isError"),ans
            return ans["result"]
        req(1,"initialize",protocolVersion="2025-03-26",capabilities={},
            clientInfo={"name":"award-check","version":"1"})
        req(0,"notifications/initialized")
        def tool(i,name,**kw):
            return req(i,"tools/call",name=name,arguments=kw)["structuredContent"]
        check = tool(2,"knolo_verify")["results"]
        row = tool(3,"knolo_search",query='"oriole award schedule"')
        proc.stdin.close()
        assert len(check)==1 and check[0]["valid"]
        assert len(row["hits"])==1 and row["hits"][0]["match"]=="all"
        hit = row["hits"][0]
        assert hit["stateRoot"]==check[0]["stateRoot"]
        return check[0],hit
def write_card(rev,kind):
    card=dict(scope="open",currency="USD",revision=rev,
              awards=[dict(slot=key,kind=kind,usd=x) for key,x in (("A",600),("B",400))])
    (src/"schedule.md").write_text("Oriole award schedule. Fictional.\nSCHEDULE="+
        json.dumps(card,separators=(",",":"))+"\n",encoding="utf-8")
def prove(label,expected):
    folder=root/label
    cli("knolo-box","build","--config",cfg)
    status,hit=query()
    assert decide(status,hit)==expected
    exp=cli("knolo-box","export","--config",cfg,"--scope","files",
            "--license","Apache-2.0","--out",folder)
    assert exp["ok"] and not exp["findings"] and not exp["overrides"]
    image,receipt=folder/"files.v5",folder/"receipt.json"
    cli("knolo","receipt","export",hit["receiptId"],"--config",mcp,
        "--redact","--out",receipt)
    verified=cli("knolo","receipt","verify",receipt,"--pack",image)
    cite=cli("knolo","receipt","cite",receipt,"--pack",image)
    assert verified["ok"] and verified["decision"]=="allow"
    assert verified["stateRoot"]==status["stateRoot"]==cite["pack"]["stateRoot"]
    assert verified["byteSha256"]==exp["images"][0]["sha256"]==cite["pack"]["byteSha256"]
    save(folder/"verify.json",verified)
    save(folder/"cite.json",cite)
    (folder/"schedule.md").write_bytes((src/"schedule.md").read_bytes())
    print(f"{label:10}  verify + cite OK  {verified['byteSha256']}")
    return status,hit
reader = AwardReader()
write_card(1,"cash")
old,first=prove("v1",("REVIEW",1000))
assert reader.read(old, first) == ("REVIEW",1000)
print("Original revision 1              REVIEW 1000")
write_card(2,"credit")
stale,hit=query()
assert stale["stale"] and stale["valid"] and hit["stateRoot"]==first["stateRoot"]
assert reader.read(stale,hit)==HOLD
print("Source updated before rebuild     HOLD")
new,last=prove("v2",("SKIP",0))
assert old["stateRoot"]!=new["stateRoot"]
assert reader.read(new, last) == ("SKIP",0)
print("Revised schedule 2               SKIP 0")
for name in ("v1","v2"):
    for file in ("files.v5","schedule.md"):
        assert (root/name/file).read_bytes() == (base/"evidence"/name/file).read_bytes()
assert cli("knolo","receipt","verify","v1/receipt.json","--pack","v1/files.v5")["ok"]
print("Both shipped images reproduced byte for byte")
save(root/"checkpoint.json",reader.checkpoint())
reader=AwardReader(**json.loads((root/"checkpoint.json").read_text()))

# Simulate an ordinary restore of an old backup followed by a clean rebuild.
shutil.copyfile(root/"v1"/"schedule.md", src/"schedule.md")
restored,previous=prove("restored",("REVIEW",1000))
assert restored["valid"] and restored["stale"] is False
assert restored["stateRoot"]==old["stateRoot"]
assert reader.read(restored,previous)==HOLD
assert reader.revision==2
print("Restored backup, fresh build     HOLD   (one-snapshot reader says REVIEW 1000)")
write_card(3,"cash")
latest,now=prove("v3",("REVIEW",1000))
assert reader.read(latest,now)==("REVIEW",1000)
assert reader.revision==3
print("Cash reinstated at revision 3    REVIEW 1000")
print("PASS. All amounts are fictional.")
os.chdir(base)
work.cleanup()
