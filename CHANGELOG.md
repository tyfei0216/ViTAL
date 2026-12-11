# Release notes

## Unreleased

- Replace machine-specific paths with a [repository-local data and output layout](docs/DATA_LAYOUT.md), including notebook inputs, example configurations, and logs.
- Resolve configuration file paths relative to the repository root in all model command-line scripts; notebook subprocesses use their selected kernel's Python and the repository working directory.
- Normalize legacy structure-track fields at dataset loading and sample processing without overwriting an existing `structure_t` value.
- Clear saved notebook outputs that contain old machine paths or correspond to changed code cells.
- Fix `scripts/test.py` to preserve sequence IDs in prediction CSVs and apply `--num` consistently to predictions and identifiers.
- Fix `scripts/get_embed.py` CLI usage documentation and preserve 2D CSV output for single-sequence inputs.
- Fix epoch bookkeeping in `src/models.py` and the callback type annotation in `src/callbacks.py`. Preserve the original training initialization order for reproduction of the reported runs.
- Pass condensed pairwise distances to the linkage routine in `notebooks/tree.ipynb` and preserve the existing iTOL display branch lengths.
- Align notebook kernels with `esm3_workflows` and `scanpy_analysis`. Use the notebook kernel's PATH to locate MMseqs2 instead of assuming a named fallback environment.
- Update `notebooks/MERL.ipynb` terminology to `IonImbalanceScore`, `MembranePerturbationScore`, and `OligomericStructureScore` while preserving version 4 Table S6 headers on validation and export.
- Add a portable `notebooks/interpretation.ipynb` workflow using `train/interpretation/` model assets and writing attention/saliency maps and the M2 figure to `outputs/interpretation/`. Disable Flash Attention for inspectable weights and support the legacy attention API in ESM 3.1–3.3.
- Align base/active-learning configuration paths with the `data/base_learning/` and `data/active_learning/` dataset layout and the local base-learning checkpoint.
- Document the public final model at [tyfei216/ViTAL](https://huggingface.co/tyfei216/ViTAL), including a fixed download revision, SHA-256 checksum, architecture configuration, and prediction/embedding commands for `final_learning.pth`.
- Add the version-specific Zenodo DOI to the software citation metadata.
- Add the directly imported `matplotlib` dependency to the ESM/training environment requirements.
- Include a two-sequence synthetic FASTA for a small input/output workflow check.
- Clarify remaining data requirements, notebook environments, evaluation limitations, and [known issues and workarounds](docs/KNOWN_ISSUES.md).

The existing GitHub/Zenodo 1.0 archive is unchanged. Model architecture and experiment hyperparameters in the example configurations remain unchanged; see `docs/KNOWN_ISSUES.md` for remaining evaluation-configuration and external-asset notes.

## 1.0 — 2026-11-04

Initial software release, archived at [doi:10.5281/zenodo.23954401](https://doi.org/10.5281/zenodo.23954401), Git tag `1.0`, commit `ab3856d` (software version `1.0.0` in `CITATION.cff`).

- ESMC FASTA token preparation, base-learning and active-learning training, checkpoint prediction, and embedding export.
- Analysis notebooks for dataset inspection, sequence grouping, transmembrane comparison, embedding-derived trees, and MERL reconstruction.
- Example experiment configurations, separate model/analysis dependency inventories, MIT license, and citation metadata.

The source archive does not include trained weights, manuscript workbooks, or the external derived datasets. The final weights are now available separately on Hugging Face; see the current README for access instructions.
