"""Build deterministic source-study Parquet from a verified SatNav checkout."""
import argparse
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path
import duckdb

PIN = "aa7ab06627b7d9b87ffe4268a5ad2d10a98a8074"
TARGET = 1_000_000
RAW_BUDGET = 700_000
EXPECTED = 77
SCHEMA = """project VARCHAR, upstream_repo VARCHAR, upstream_commit VARCHAR,
source_path VARCHAR, git_blob_sha VARCHAR, sha256 VARCHAR, byte_count BIGINT,
kind VARCHAR, source_text VARCHAR"""
def digest(raw):
    return hashlib.sha256(raw).hexdigest()
def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
def collect(root):
    rows = defaultdict(list)
    seen = set()
    for m in sorted(root.glob("*/*MANIFEST.json")):
        project = m.parent.name
        if not re.fullmatch(r"[a-z0-9-]+", project):
            raise ValueError(project)
        doc = json.loads(m.read_text())
        if doc["errors"]:
            raise ValueError("Upstream acquisition errors")
        for f in doc["files"]:
            path = m.parent / f["path"]
            if not path.resolve().is_relative_to(m.parent.resolve()) or path.is_symlink():
                raise ValueError("Unsafe source path")
            key = (project, f["path"])
            if key in seen:
                raise ValueError("Duplicate source identity")
            seen.add(key)
            raw = path.read_bytes()
            if blob(raw) != f["sha"]:
                raise ValueError("Source blob mismatch: " + str(path))
            name = path.name.upper()
            kind = ("licence" if name.startswith(("LICENSE", "COPYING", "GPL-", "LGPL-", "NOTICE", "AUTHORS")) or "LICENSES/" in f["path"] or name == "DEP5"
                    else "test" if "test" in f["path"].lower() else
                    "documentation" if path.suffix.lower() == ".md" else "source")
            rows[project].append((project,doc["upstream"],doc["commit"],f["path"],f["sha"],digest(raw),len(raw),kind,raw.decode("utf-8", errors="strict")))
    if sum(map(len, rows.values())) != EXPECTED:
        raise ValueError("Unexpected corpus count")
    return rows
def sqlpath(p):
    return "'" + str(p).replace("'", "''") + "'"
def pack(root, out):
    if out.exists():
        raise ValueError("Use a new output directory")
    out.mkdir(parents=True)
    groups = collect(root)
    con = duckdb.connect()
    con.execute("SET threads=1")
    con.execute("SET memory_limit='256MB'")
    con.execute("CREATE TABLE shard ("+SCHEMA+")")
    manifest = {"schema":"satnav-source-study.v1","source_repo":"Ventusltd/satnav","source_commit":PIN,
                "duckdb_version":duckdb.__version__,"max_shard_bytes":TARGET,"partitions":[]}
    for project, records in sorted(groups.items()):
        batches = []
        batch = []
        size = 0
        for row in sorted(records, key=lambda r:r[3]):
            if batch and size + row[6] > RAW_BUDGET:
                batches.append(batch)
                batch, size = [], 0
            batch.append(row)
            size += row[6]
        if batch:
            batches.append(batch)
        folder = out / ("project=" + project)
        folder.mkdir()
        index = 0
        while batches:
            batch = batches.pop(0)
            path = folder / f"part-{index:04d}.parquet"
            con.execute("DELETE FROM shard")
            con.executemany("INSERT INTO shard VALUES (?,?,?,?,?,?,?,?,?)",batch)
            con.execute("COPY (SELECT * FROM shard ORDER BY source_path) TO "+sqlpath(path)+" (FORMAT PARQUET, COMPRESSION ZSTD, ROW_GROUP_SIZE 2048)")
            if path.stat().st_size > TARGET:
                path.unlink()
                if len(batch)==1:
                    raise ValueError("Single source exceeds shard cap; review a lossless chunk schema")
                mid = len(batch)//2
                batches = [batch[:mid],batch[mid:]]+batches
                continue
            got = con.execute("SELECT * FROM read_parquet("+sqlpath(path)+", hive_partitioning=false) ORDER BY source_path").fetchall()
            if got != batch:
                raise ValueError("Parquet readback mismatch")
            for row in got:
                raw=row[8].encode("utf-8")
                if (blob(raw),digest(raw),len(raw)) != (row[4],row[5],row[6]):
                    raise ValueError("Readback byte mismatch")
            manifest["partitions"].append({"project":project,"path":path.relative_to(out).as_posix(),"rows":len(got),
                "bytes":path.stat().st_size,"sha256":digest(path.read_bytes()),
                "source_bytes":sum(row[6] for row in got)})
            index += 1
    manifest["rows"]=sum(p["rows"] for p in manifest["partitions"])
    manifest["bytes"]=sum(p["bytes"] for p in manifest["partitions"])
    manifest["source_bytes"]=sum(p["source_bytes"] for p in manifest["partitions"])
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    con.close()
    print(json.dumps(manifest,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    pack(a.source,a.output)
