# SatNav training — CC-001

Dedicated, non-runtime, columnar engineering learning corpus. Source of truth: [SatNav PR10 pinned corpus](https://github.com/Ventusltd/satnav/tree/aa7ab06627b7d9b87ffe4268a5ad2d10a98a8074/research/upstream). No national OSM or production changes.

## Contract
- One row per original file; original UTF-8 bytes losslessly represented as text, no overlapping chunks or embeddings.
- Partition by upstream project and ordered shard, not geographic coordinates (these are source files, not road edges).
- ZSTD Parquet, 1,000,000-byte hard cap per shard; 700,000 raw-byte packing target; recursively split a too-large group, fail closed if a single file exceeds the cap.
- Preserve repo, commit, original path, Git blob, SHA256, size and source type. Original licence and notice files remain inside the corresponding project partition; source corpus carries third-party licences, not a blanket Apache relicensing.
- The JSON manifest records exact shard paths, counts, sizes, SHA256 and version. Local DuckDB queries need no dedicated runtime server.
- CI checks source pin, exact byte readback, all 77 identities and two-build byte reproducibility before a non-force push to the exclusive branch. No automatic merge.

## Query
```sql
SELECT project, source_path, upstream_commit, git_blob_sha
FROM read_parquet('data/corpus-v1/project=*/*.parquet', hive_partitioning=false)
WHERE kind='source' AND contains(lower(source_text),'restriction');
```

Select only relevant project files when possible. Use source_path and upstream_commit to cite exact original source. Extract licence rows before reuse; no production incorporation authorised.

## Coordination
Neural Link [issue 135](https://github.com/Ventusltd/neural-link-between-agents/issues/135), [size discipline](https://github.com/Ventusltd/neural-link-between-agents/issues/135#issuecomment-7511145870), [claim](https://github.com/Ventusltd/neural-link-between-agents/issues/135#issuecomment-7512303789). Reference-only; not model training, no milestones accepted.
