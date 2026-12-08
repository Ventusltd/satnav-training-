"""Independent manifest, schema, count, identity and exact byte readback."""
import hashlib
import json
import sys
from pathlib import Path
import duckdb
from build import collect, blob, digest, EXPECTED, TARGET

src, out = map(Path, sys.argv[1:3])
expected = {(r[0],r[3]):r for rows in collect(src).values() for r in rows}
m=json.loads((out/"manifest.json").read_text())
assert m["schema"]=="satnav-source-study.v1"
assert m["rows"]==EXPECTED and m["max_shard_bytes"]==TARGET
assert m["bytes"]==sum(p["bytes"] for p in m["partitions"])
assert m["source_bytes"]==sum(p["source_bytes"] for p in m["partitions"])
assert {p.relative_to(out).as_posix() for p in out.rglob("*.parquet")} == {p["path"] for p in m["partitions"]}
con=duckdb.connect()
seen=set()
for p in m["partitions"]:
    path=out/p["path"]
    assert path.resolve().is_relative_to(out.resolve())
    raw=path.read_bytes()
    assert len(raw)==p["bytes"]<=TARGET and digest(raw)==p["sha256"]
    rows=con.execute("SELECT * FROM read_parquet(?, hive_partitioning=false)",[str(path)]).fetchall()
    assert len(rows)==p["rows"] and sum(r[6] for r in rows)==p["source_bytes"]
    for r in rows:
        key=(r[0],r[3])
        assert r[0]==p["project"] and key not in seen and expected[key]==r
        seen.add(key)
        assert blob(r[8].encode())==r[4] and digest(r[8].encode())==r[5]
assert seen==set(expected)
print(f"PASS: {len(seen)} exact source identities, {len(m['partitions'])} shards, {m['bytes']} bytes")
