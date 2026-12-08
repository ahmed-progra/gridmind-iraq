# Equipment raw files: licence and attribution

| File | Source | Licence |
|---|---|---|
| `ETTh1.csv`, `ETTh2.csv`, `ETTm1.csv`, `ETTm2.csv` | ETDataset (ETT-small), Zhou et al., "Informer: Beyond Efficient Transformer for Long Sequence Time-Series Forecasting", AAAI 2021. <https://github.com/zhouhaoyi/ETDataset> | [CC BY-ND 4.0](https://creativecommons.org/licenses/by-nd/4.0/) |
| `transformer_oil_samples.csv` | see [`DATA_SOURCES.md`](../../../DATA_SOURCES.md) | see [`DATA_SOURCES.md`](../../../DATA_SOURCES.md) |

The four ETT files are **unmodified copies** of the upstream files. Their
SHA-256 hashes are recorded in `../download_manifest.csv`, and
`tests/test_raw_manifest.py` fails if any byte changes. CC BY-ND 4.0 allows
sharing exact copies with attribution. It does not allow sharing modified
copies, so the reshaped ETT file the pipeline builds stays local and is
git-ignored.

`ETTm1.csv` and `ETTm2.csv` (15-minute data) are not used by any code. They
are kept so the raw snapshot matches the download manifest.

This repository's MIT licence covers the code only. It does not cover these files.
