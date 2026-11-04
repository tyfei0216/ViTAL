# ViTAL

[![DOI](assets/zenodo-doi.svg)](https://doi.org/10.5281/zenodo.23954400)

ViTAL (Viroporin discovery by protein language models (Transformers) and Active Learning) is the computational workflow accompanying the manuscript **“Active learning with a protein language model expands the viral ion channel repertoire.”** It combines ESM/ESMC feature extraction, PyTorch Lightning training, checkpoint-based prediction, sequence grouping, transmembrane-segment comparison, multimodal evidence ranking, and embedding-derived tree construction.

The project supports:

- Feature extraction from FASTA using ESMC (`scripts/esmc_feature.py`)
- Base training and active learning training with PyTorch Lightning (`scripts/train.py`)
- Checkpoint evaluation/prediction (`scripts/test.py`)
- Embedding export from trained checkpoints (`scripts/get_embed.py`)
- Notebook-based dataset inspection, sequence grouping, transmembrane comparison, training, and tree export (`notebooks/`)

## Installation

Python 3.10 was used for the release workflows. The project uses two dedicated conda environments because the `esm3` package and `scanpy` currently conflict during installation. Create and install them separately from the repository root:

```bash
conda create -n esm3_workflows python=3.10
conda activate esm3_workflows
python -m pip install -r requirements-esm.txt

conda create -n scanpy_analysis python=3.10
conda activate scanpy_analysis
python -m pip install -r requirements-analysis.txt
```

The environments support:

- `esm3_workflows`: feature extraction, training, prediction, embedding export, `dataset.ipynb`, and `train.ipynb`
- `scanpy_analysis`: `grouping.ipynb`, `Transmembrane_compare.ipynb`, `tree.ipynb`, and `MERL.ipynb`

Select the matching environment when opening a notebook. Some notebooks retain the original kernel names `esm3`, `nextstrain`, or `Python 3`; reselect `esm3_workflows` or `scanpy_analysis` as appropriate. `requirements.txt` remains a combined dependency inventory; use the environment-specific files for installation.

MMseqs2 is an external executable used by the grouping and transmembrane notebooks. It is not installed by `pip`; install it in the `scanpy_analysis` environment with conda:

```bash
conda install -n scanpy_analysis -c conda-forge -c bioconda mmseqs2
```

GPU-backed ESMC workflows require a CUDA-compatible PyTorch installation. If the generic wheel does not match your CUDA runtime, install PyTorch using the official PyTorch package selector before installing the remaining requirements.

To expose existing environments as Jupyter kernels:

```bash
conda activate esm3_workflows
python -m ipykernel install --user --name esm3_workflows --display-name esm3_workflows

conda activate scanpy_analysis
python -m ipykernel install --user --name scanpy_analysis --display-name scanpy_analysis
```

## Repository Layout

```text
ViTAL/
├── notebooks/
│   ├── dataset.ipynb           # Dataset inspection and ESMC feature generation
│   ├── grouping.ipynb          # MMseqs/embedding grouping and Pox refinement
│   ├── train.ipynb             # Base and active-learning training workflows
│   ├── Transmembrane_compare.ipynb
│   │                            # TM-segment similarity analysis
│   ├── tree.ipynb              # Build Newick tree from embeddings + metadata
│   └── MERL.ipynb              # Reproduce multimodal evidence-ranked list
├── scripts/
│   ├── esmc_feature.py         # FASTA -> ESMC token/features pickle
│   ├── train.py                # Train with config.json in experiment dir
│   ├── test.py                 # Run prediction from checkpoint on input pickle
│   └── get_embed.py            # Export embeddings for input pickle + checkpoint
├── src/
│   ├── trainUtils.py           # Model/data/trainer builders and config dispatch
│   ├── models.py               # Lightning models and classifier heads
│   ├── VirusDataset.py         # Dataset/datamodule and augmentation logic
│   ├── testUtils.py            # Embedding extraction and result utilities
│   └── ioutils.py              # FASTA and CSV sequence IO helpers
├── train/
│   ├── base_learning/config.json
│   └── active_learning/config.json
├── CITATION.cff                # Software citation and version 1.0.0 metadata
├── requirements-esm.txt        # ESMC/training environment dependencies
├── requirements-analysis.txt   # Analysis environment dependencies
├── requirements.txt            # Combined dependency inventory
├── LICENSE                     # MIT License
└── README.md
```

## Data Expectations

### Manuscript source data

The released source tables are the version 4 supplementary tables accompanying the manuscript. Each notebook also states its sources in its opening section.

| Notebook/workflow | Released source or result data |
| --- | --- |
| `dataset.ipynb`, base learning | Table S1, sheet `baseLearningDataset` |
| Active-learning pool and candidate sequences | Table S1, sheet `activeLearningDataset` |
| Active-learning experimental rankings | Table S6, sheet `active_learning` |
| `MERL.ipynb` | Tables S4 (Ca²⁺ traces), S5 (viability), and S6 (annotations/ranking); candidate sequences are in Table S1 |
| `grouping.ipynb` | Table S8, sheets `high_scoring_candidates` and `group_summary`; intermediate FASTA, H5AD, CSV, and alignment files are derived artifacts |
| `Transmembrane_compare.ipynb` | Candidate/group inputs from Table S8 and channel annotations from Table S1; final matrices are released in Table S9 |
| `tree.ipynb` | Underlying sequences are cross-referenced to Table S1 and, for high-scoring candidates, Table S8; tree-specific checkpoints, metadata, embeddings, and Newick files are not included in Tables S1–S12 |

The supplementary workbooks contain source tables and final results, not every intermediate model feature, checkpoint, or analysis artifact. The configured pickle datasets are model-ready derivatives of these sources.

### Pickle dataset format

Most training/testing scripts expect a list of dictionaries, commonly with fields such as:

- `id`
- `ori_seq`
- `seq_t`
- optional tracks depending on workflow (`structure_t`, `sasa_t`, `second_t`)

`src/trainUtils.py::loadPickle` also normalizes a typo key (`strcture_t` -> `structure_t`) if present.

### External assets

No example FASTA, model-ready pickle, checkpoint, or tree metadata is bundled in the source archive. Paths such as `data/Viruses.fasta` are illustrative: create `data/` locally and supply the corresponding inputs. Several training configurations and analysis notebooks reference external datasets, checkpoints, and companion analysis tables using original absolute paths under `/data`, `/data2`, `/mnt/hdd1`, and `/home/tyfei/ionChannel`. Update these paths for your system before running the affected workflow. Full reproduction requires the supplementary tables, serialized model features, and trained checkpoints.

### Config format

Training/evaluation relies on `config.json` under an experiment folder. Existing examples preserve the manuscript's external data paths and must be configured before use:

- `train/base_learning/config.json`
- `train/active_learning/config.json`

The current config style includes sections:

- `train`
- `augmentation`
- `dataset`
- `pretrain_model`
- `model`

## Quick Start

Run commands from the repository root. Create `data/` and supply the input files before running these illustrative commands; update the experiment configuration paths first.

### 1) Generate ESMC features from FASTA

```bash
python scripts/esmc_feature.py \
  -f data/Viruses.fasta \
  -s data/Viruses.esmc.pkl \
  -m esmc_600m \
  -d 0
```

### 2) Train (base learning)

```bash
python scripts/train.py \
  -p train/base_learning \
  -d 0
```

To resume from a checkpoint:

```bash
python scripts/train.py \
  -p train/base_learning \
  -d 0 \
  -c /path/to/checkpoint.ckpt
```

### 3) Predict/test with a checkpoint

```bash
python scripts/test.py \
  -p train/base_learning \
  -c last.ckpt \
  -i data/Viruses.esmc.pkl \
  -o data \
  -d 0
```

This writes:

- prediction CSV (`<dataset>_<checkpoint>.csv`)
- histogram image (`<dataset>_<checkpoint>.png`)

### 4) Export embeddings from a checkpoint

```bash
python scripts/get_embed.py \
  -p train/base_learning \
  -c /path/to/checkpoint.ckpt \
  -i data/Viruses.esmc.pkl \
  -d 0
```

If `-o` is omitted, output is written to the experiment path with an auto-generated file name. Embedding export uses the selected CUDA device when available and otherwise runs on CPU.

## Notebook Guide

| Notebook | Kernel | Purpose | Main generated outputs |
| --- | --- | --- | --- |
| `dataset.ipynb` | `esm3_workflows` | Inspect serialized datasets and generate ESMC features from FASTA | `data/Viruses.esmc.pkl` |
| `train.ipynb` | `esm3_workflows` | Review and launch base-learning and active-learning runs | Lightning logs and checkpoints at configured paths |
| `grouping.ipynb` | `scanpy_analysis` | Combine MMseqs2 graph components, embedding distances, and HDBSCAN; refine Poxviridae labels | Alignment tables, grouping CSV/XLSX files, revised annotations |
| `Transmembrane_compare.ipynb` | `scanpy_analysis` | Compare known and predicted viroporin TM fragments with curated ion-channel families | FASTA, MMseqs2, CSV, H5AD, and figure files |
| `tree.ipynb` | `scanpy_analysis` | Build a host-aware hierarchical tree from ESM embeddings | `data/tree.nwk` |
| `MERL.ipynb` | `scanpy_analysis` | Reproduce and validate the 295-candidate multimodal evidence-ranked list from Table S4 calcium traces, Table S5 viability measurements, and Table S6 annotations | Batch/candidate assay scores, reproduced Table S6 CSV/XLSX, analysis configuration, and validation results in `release_scores_and_list/` |

Run notebooks from the repository root or the `notebooks/` directory. Each notebook begins with its inputs, workflow, environment, and output behavior. Cells that launch training, model inference, MMseqs2, or exports can overwrite existing artifacts. For `MERL.ipynb`, set `CA_PATH`, `VIABILITY_PATH`, and `REFERENCE_PATH` to the corresponding supplementary Excel files before running.

## Active Learning Notes

The active-learning configuration (`train/active_learning/config.json`) uses:

- dataset type: `balancedesm3list`
- list-based training/validation samples (`train_list`, `val_list`)
- stage: `active_learning`

Base training uses `balancedesm3` in `train/base_learning/config.json`.

## Reproducibility Tips

- Keep `seed` values fixed in config (`train.seed`, dataset-related seeds).
- Use explicit checkpoint paths for resumed runs.
- Keep metadata row order aligned with embedding matrix rows for tree and clustering workflows.
- Record the checkpoint path and external dataset versions used for each run.
- Review output paths before executing export cells; many analysis cells intentionally overwrite existing files.

## Known Practical Notes

- Scripts can be run from the repository root or `scripts/`; imports resolve relative to each script's location.
- Several configs and notebooks preserve original absolute data paths; update these paths for your machine before running.
- Feature extraction, training, and prediction require a suitable GPU; embedding export can fall back to CPU.
- MMseqs2 searches can create large temporary directories and result tables.
- Install `requirements-esm.txt` and `requirements-analysis.txt` in their respective environments; the combined requirements file is an inventory, not an installation target.

## Citation

Software citation metadata for version **1.0.0** is provided in `CITATION.cff`. After archiving the corresponding GitHub release on Zenodo, cite the version-specific DOI for exact reproducibility or the concept DOI for the software project.

## License

ViTAL is released under the [MIT License](LICENSE). See `LICENSE` for the full license text and copyright notice.
