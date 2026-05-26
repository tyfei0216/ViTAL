# ViTAL

ViTAL (Viroporin discovery using PLM (Transformers) and active learning) is a protein-language-model workflow for ion channel and viroporin discovery.

The project supports:
- Feature extraction from FASTA using ESMC (`scripts/esmc_feature.py`)
- Base training and active learning training with PyTorch Lightning (`scripts/train.py`)
- Checkpoint evaluation/prediction (`scripts/test.py`)
- Embedding export from trained checkpoints (`scripts/get_embed.py`)
- Notebook-based dataset preparation, clustering, and tree export (`notebooks/`)

## Environments

This project was run with conda environments named:
- `esm3`
- `nextstrain`

Required Python libraries used in this repository include:
- `torch` (PyTorch)
- `pytorch-lightning`
- `scanpy`
- `esm`/`esm3` (ESM model APIs used by ESM3/ESMC code paths)
- `numpy`, `pandas`, `matplotlib`, `scipy`, `tqdm`

Optional tool used in clustering notebook:
- `mmseqs` (for all-vs-all sequence search in `notebooks/cluster.ipynb`)

### Suggested setup

If your environments already exist, just activate them:

```bash
conda activate esm3
```

For clustering/MMseqs workflows:

```bash
conda activate nextstrain
```

If you need to install Python packages in `esm3`:

```bash
pip install torch pytorch-lightning scanpy numpy pandas matplotlib scipy tqdm
```

Note: installation of the ESM stack can vary by source/channel; use your existing working `esm3` environment when possible.

## Repository Layout

```text
ionChannel_release/
├── data/                       # Input/output data artifacts (FASTA, pkl, csv, nwk)
├── notebooks/
│   ├── dataset.ipynb           # Dataset inspection and ESMC feature generation
│   ├── train.ipynb             # Config preparation examples for training
│   ├── tree.ipynb              # Build Newick tree from embeddings + metadata
│   └── cluster.ipynb           # Sequence-clustering workflow (MMseqs-based)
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
└── train/
    ├── base_learning/config.json
    └── active_learning/config.json
```

## Data Expectations

### Pickle dataset format

Most training/testing scripts expect a list of dictionaries, commonly with fields such as:
- `id`
- `ori_seq`
- `seq_t`
- optional tracks depending on workflow (`structure_t`, `sasa_t`, `second_t`)

`src/trainUtils.py::loadPickle` also normalizes a typo key (`strcture_t` -> `structure_t`) if present.

### Config format

Training/evaluation relies on `config.json` under an experiment folder. Existing examples:
- `train/base_learning/config.json`
- `train/active_learning/config.json`

The current config style includes sections:
- `train`
- `augmentation`
- `dataset`
- `pretrain_model`
- `model`

## Quick Start

Important: scripts currently use relative `sys.path` assumptions (`../src`), so run them from the `scripts/` directory.

```bash
cd scripts
```

### 1) Generate ESMC features from FASTA

```bash
python esmc_feature.py \
  -f ../data/Viruses.fasta \
  -s ../data/Viruses.esmc.pkl \
  -m esmc_600m \
  -d 0
```

### 2) Train (base learning)

```bash
python train.py \
  -p ../train/base_learning \
  -d 0
```

To resume from a checkpoint:

```bash
python train.py \
  -p ../train/base_learning \
  -d 0 \
  -c /path/to/checkpoint.ckpt
```

### 3) Predict/test with a checkpoint

```bash
python test.py \
  -p ../train/base_learning \
  -c last.ckpt \
  -i ../data/Viruses.esmc.pkl \
  -o ../data \
  -d 0
```

This writes:
- prediction CSV (`<dataset>_<checkpoint>.csv`)
- histogram image (`<dataset>_<checkpoint>.png`)

### 4) Export embeddings from a checkpoint

```bash
python get_embed.py \
  -p ../train/base_learning \
  -c /path/to/checkpoint.ckpt \
  -i ../data/Viruses.esmc.pkl \
  -d 0
```

If `-o` is omitted, output is written to the experiment path with an auto-generated file name.

## Notebook Guide

- `notebooks/dataset.ipynb`
  - Inspect serialized dataset records
  - Run `esmc_feature.py` for FASTA -> feature pickle

- `notebooks/tree.ipynb`
  - Load embedding matrix and metadata
  - Perform PCA and distance computation
  - Build hierarchical clustering tree and export `tree.nwk`

- `notebooks/train.ipynb`
  - Contains config-building examples for training experiments

- `notebooks/cluster.ipynb`
  - Documents MMseqs all-vs-all search and filtering workflow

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

## Known Practical Notes

- Scripts are path-sensitive due to relative imports; running from `scripts/` is recommended.
- Several configs and notebooks point to external absolute data paths; update these paths for your machine before running.
- GPU is expected for model-heavy workflows; adjust `-d/--devices` as needed.

## License

No license file is currently provided in this repository. Add one if you plan to distribute ViTAL publicly.
