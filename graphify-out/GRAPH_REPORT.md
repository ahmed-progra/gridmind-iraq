# Graph Report - .  (2026-12-01)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 14 nodes · 19 edges · 2 communities
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `fde13316`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- snapshot_raw_data.py
- test_raw_manifest.py

## God Nodes (most connected - your core abstractions)
1. `snapshot()` - 5 edges
2. `csv_shape()` - 4 edges
3. `sha256()` - 3 edges
4. `sha256()` - 3 edges
5. `main()` - 2 edges
6. `test_raw_file_unchanged()` - 2 edges
7. `test_matches_prototype_pins()` - 2 edges
8. `r"""Snapshot GridMind Iraq raw data into data/raw/ and write a SHA-256 manifest.` - 1 edges
9. `(data rows, columns) for a CSV file; blanks for any other file type.` - 1 edges
10. `Raw data must never change.  1. Every file in data/raw/raw_manifest.csv still ha` - 1 edges

## Surprising Connections (you probably didn't know these)
- None detected - all connections are within the same source files.

## Import Cycles
- None detected.

## Communities (2 total, 0 thin omitted)

### Community 0 - "snapshot_raw_data.py"
Cohesion: 0.43
Nodes (7): csv_shape(), main(), Path, r"""Snapshot GridMind Iraq raw data into data/raw/ and write a SHA-256 manifest., (data rows, columns) for a CSV file; blanks for any other file type., sha256(), snapshot()

### Community 1 - "test_raw_manifest.py"
Cohesion: 0.47
Nodes (5): Path, Raw data must never change.  1. Every file in data/raw/raw_manifest.csv still ha, sha256(), test_matches_prototype_pins(), test_raw_file_unchanged()

## Suggested Questions
_Not enough signal to generate questions. This usually means the corpus has no AMBIGUOUS edges, no bridge nodes, no INFERRED relationships, and all communities are tightly cohesive. Add more files or run with --mode deep to extract richer edges._