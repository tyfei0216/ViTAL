# Release notes

## Unreleased

- Document the public final model at [tyfei216/ViTAL](https://huggingface.co/tyfei216/ViTAL), including a fixed download revision, SHA-256 checksum, architecture configuration, and prediction/embedding commands for `final_learning.pth`.
- Add the version-specific Zenodo DOI to the software citation metadata.
- Add the directly imported `matplotlib` dependency to the ESM/training environment requirements.
- Include a two-sequence synthetic FASTA for a small input/output workflow check.
- Clarify remaining data requirements, notebook environments, evaluation limitations, and [known implementation issues](docs/KNOWN_ISSUES.md).
- Remove the stale saved Scanpy import error from `grouping.ipynb`; notebook source cells are unchanged.

These changes do not modify Python source, notebook source cells, or experiment configurations. The correctness issues listed in the known-issues document remain unresolved. The existing GitHub/Zenodo 1.0 archive is unchanged.

## 1.0 — 2026-11-04

Initial software release, archived at [doi:10.5281/zenodo.23954401](https://doi.org/10.5281/zenodo.23954401), Git tag `1.0`, commit `ab3856d` (software version `1.0.0` in `CITATION.cff`).

- ESMC FASTA token preparation, base-learning and active-learning training, checkpoint prediction, and embedding export.
- Analysis notebooks for dataset inspection, sequence grouping, transmembrane comparison, embedding-derived trees, and MERL reconstruction.
- Example experiment configurations, separate model/analysis dependency inventories, MIT license, and citation metadata.

The source archive does not include trained weights, manuscript workbooks, or the external derived datasets. The final weights are now available separately on Hugging Face; see the current README for access instructions.
