# Viroporin discovery with Transformer-based Active Learning

[![DOI](assets/zenodo-doi.svg)](https://doi.org/10.5281/zenodo.23954400)

The final model weights are available on [Hugging Face: tyfei216/ViTAL](https://huggingface.co/tyfei216/ViTAL). The [version 1.0 source archive](https://doi.org/10.5281/zenodo.23954401) and [software citation metadata](CITATION.cff) identify the archived code release. See the [release notes](CHANGELOG.md) and [known issues and workarounds](docs/KNOWN_ISSUES.md) when reproducing results.

ViTAL (Viroporin discovery with Transformer-based Active Learning) is the computational workflow accompanying the manuscript **“Active learning with a protein language model expands the viral ion channel repertoire.”** It combines ESM/ESMC feature extraction, PyTorch Lightning training, checkpoint-based prediction, sequence grouping, transmembrane-segment comparison, multimodal evidence ranking, and embedding-derived tree construction.

The project supports:

- Feature extraction from FASTA using ESMC (`scripts/esmc_feature.py`)
- Base training and active learning training with PyTorch Lightning (`scripts/train.py`)
- Checkpoint evaluation/prediction (`scripts/test.py`)
- Embedding export from trained checkpoints (`scripts/get_embed.py`)
- Notebook-based dataset inspection, sequence grouping, transmembrane comparison, training, tree export, and model interpretation (`notebooks/`)

## Installation

Python 3.10 was used for the release workflows. The project uses two dedicated conda environments because the `esm3` package and `scanpy` currently conflict during installation. Create and install them separately from the repository root:

The command examples use Bash syntax. The requirement files specify minimum versions rather than a locked environment; record the resolved package versions, PyTorch/CUDA versions, and hardware for each run. They are not a guarantee of compatibility with every newer dependency release.

```bash
conda create -n esm3_workflows python=3.10
conda activate esm3_workflows
python -m pip install -r requirements-esm.txt

conda create -n scanpy_analysis python=3.10
conda activate scanpy_analysis
python -m pip install -r requirements-analysis.txt
```

The environments support:

- `esm3_workflows`: feature extraction, training, prediction, embedding export, `dataset.ipynb`, `train.ipynb`, and `interpretation.ipynb`
- `scanpy_analysis`: `grouping.ipynb`, `Transmembrane_compare.ipynb`, `tree.ipynb`, and `MERL.ipynb`

Run the optional embedding-generation cell in `tree.ipynb` using `esm3_workflows`, then switch to `scanpy_analysis` for clustering, or generate embeddings separately with `scripts/get_embed.py`. The analysis environment does not install the model inference dependencies.

Select the matching environment when opening a notebook (`esm3_workflows` or `scanpy_analysis`). `requirements.txt` remains a combined dependency inventory; use the environment-specific files for installation.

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
│   ├── tree.ipynb              # Build Newick tree from embeddings + Table S1
│   ├── interpretation.ipynb    # Per-residue attention and saliency analysis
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
│   ├── active_learning/config.json
│   └── interpretation/config.json  # Interpretation model architecture
├── examples/example.fasta       # Synthetic inputs for a small workflow check
├── docs/DATA_LAYOUT.md          # Expected local data and output directories
├── docs/KNOWN_ISSUES.md         # Remaining limitations and workarounds
├── CHANGELOG.md                # Archived release and unreleased changes
├── CITATION.cff                # Software citation and version 1.0.0 metadata
├── requirements-esm.txt        # ESMC/training environment dependencies
├── requirements-analysis.txt   # Analysis environment dependencies
├── requirements.txt            # Combined dependency inventory
├── LICENSE                     # MIT License
└── README.md
```

## Data Expectations

### Published datasets

The ViTAL dataset release contains 29,828 annotated positive base-learning records, the 3,358-record active-learning pool, and 295 candidate records across five active-learning rounds. Counts and provenance are documented in the dataset card. The inventory below was checked against the [Hugging Face dataset release](https://huggingface.co/datasets/tyfei216/ViTAL_datasets/tree/aadead3c2e5b3f907892429d8f61ee6975dbd935).

| Release files | Records | Contents |
| --- | ---: | --- |
| `base_learning/Archaea.pkl` | 210 | Archaeal ion-channel records |
| `base_learning/Bacteria.pkl` | 3,959 | Bacterial ion-channel records |
| `base_learning/Eukaryota.part01.pkl` through `Eukaryota.part04.pkl` | 25,396 | One eukaryotic ion-channel dataset distributed in four binary parts |
| `base_learning/Viruses.pkl` | 263 | Viral ion-channel reference records |
| `base_learning/known_viroporins.pkl` | 78 | Known-viroporin records for interpretation analysis |
| `active_learning/active_learning.pkl` | 3,358 | Full active-learning pool corresponding to Table S1 |
| `active_learning/R1.pkl` | 61 | Round 1 candidate records |
| `active_learning/R2.pkl` | 57 | Round 2 candidate records |
| `active_learning/R3.pkl` | 59 | Round 3 candidate records |
| `active_learning/R4.pkl` | 58 | Round 4 candidate records |
| `active_learning/R5.pkl` | 60 | Round 5 candidate records |

The dataset files total approximately 7.15 GB. The four eukaryotic parts belong to a single pickle. The release includes `base_learning/SHA256SUMS` and `reconstruct_eukaryota.py` for that archive. Download the Hub directories to `data/base_learning/` and `data/active_learning/`, and reconstruct `Eukaryota.pkl` in `data/base_learning/` before training. The manuscript workbooks, negative base-learning samples, model checkpoints, and analysis intermediates are separate assets. Only deserialize pickle files from sources you trust.

### Manuscript source data

The published dataset inventory corresponds to version 7 of the manuscript's supplementary tables. The notebooks also document their analysis-specific inputs, including the version 4 workbooks used as the MERL reference. Obtain the workbook version specified for the analysis you are reproducing. The supplementary workbooks are separate from the Git and Hugging Face releases.

| Notebook/workflow | Released source or result data |
| --- | --- |
| `dataset.ipynb`, base learning | Table S1, sheet `baseLearningDataset` |
| Active-learning pool and candidate sequences | Table S1, sheet `activeLearningDataset` |
| Active-learning experimental rankings | Table S6, sheet `active_learning` |
| `MERL.ipynb` | Tables S4 (Ca²⁺ traces), S5 (viability), and S6 (annotations/ranking); candidate sequences are in Table S1 |
| `grouping.ipynb` | Table S8, sheets `high_scoring_candidates` and `group_summary`; intermediate FASTA, H5AD, CSV, and alignment files are derived artifacts |
| `Transmembrane_compare.ipynb` | Candidate/group inputs from Table S8 and channel annotations from Table S1; final matrices are released in Table S9 |
| `tree.ipynb` | Table S1, sheet `activeLearningDataset`, supplies identifiers and host annotations. The Hub release includes the active-learning pool. The tree also requires a separate row-aligned embedding matrix. |

The supplementary workbooks contain source tables and final results, not every intermediate model feature, checkpoint, or analysis artifact. The configured pickle datasets are model-ready derivatives of these sources.

### Pickle dataset format

Most training/testing scripts expect a list of dictionaries, commonly with fields such as:

- `id`
- `ori_seq`
- `seq_t`
- optional tracks depending on workflow (`structure_t`, `sasa_t`, `second_t`)

`structure_t` is the canonical structure-track field throughout the project. Dataset loading and sample processing normalize older serialized records to this spelling. If both spellings are present, the existing `structure_t` value is preserved and the obsolete field is removed.

### External assets

The source repository includes a small synthetic FASTA for checking the input/output workflow. Full manuscript reproduction also requires the supplementary workbooks and the original experiment-specific checkpoints, metadata, and derived assets. See the [synthetic example](examples/example.fasta) and [data and output layout](docs/DATA_LAYOUT.md).

### Download the released model

The model repository provides `final_learning.pth` (27,273,553 bytes), a raw PyTorch state dictionary containing the classifier, LoRA adapters, and other saved model parameters. It omits frozen ESMC backbone parameters; the workflow also loads the pretrained `esmc_600m` backbone through the `esm` package, requiring access to its model files or an existing local cache. This `.pth` file is intended for inference and embedding export; it is not a Lightning training-resume checkpoint.

The repository also provides `base_learning.pth`. The base-learning model is only for demonstration and data reproducibility.

For a reproducible download, use the inspected Hugging Face revision rather than the moving `main` branch:

```bash
mkdir -p models/vital
cp train/base_learning/config.json models/vital/config.json
curl --fail --location \
  https://huggingface.co/tyfei216/ViTAL/resolve/d114e78bbc3704b31cb1f73d4d92a9b542ccd5a0/final_learning.pth \
  --output models/vital/final_learning.pth
```

The file's SHA-256 checksum is:

```text
1c82889bbe9956d395ca3a0221a2788387f0368c31c2630b1668494ceebb93e7
```

The copied base-learning configuration supplies the `esmc_600m` architecture, classifier dimensions, auxiliary-label order, and LoRA settings used to construct the model. The saved tensor names and dimensions were inspected against these settings. End-to-end GPU inference remains unverified for this checkout. Keep the `.pth` extension, since the loader handles `.pth` state dictionaries and `.ckpt` Lightning checkpoints differently.

### Config format

Training/evaluation relies on `config.json` under an experiment folder. The example configurations use repository-relative data, log, and checkpoint paths:

- `train/base_learning/config.json`
- `train/active_learning/config.json`
- `train/interpretation/config.json`

The command-line scripts resolve paths inside these configurations relative to the repository root, independently of the working directory. Explicit absolute paths in your own configurations are also supported. CLI input, output, experiment, and checkpoint arguments follow the usual working-directory conventions; `scripts/test.py` resolves its checkpoint filename within the selected experiment directory.

The current config style includes sections:

- `train`
- `augmentation`
- `dataset`
- `pretrain_model`
- `model`

## Quick Start

Run the examples from the repository root. Create `data/` and supply the required input files before running them; see the [data layout](docs/DATA_LAYOUT.md) for the training and analysis inputs.

For a small input/output check, copy the bundled synthetic sequences:

```bash
mkdir -p data
cp examples/example.fasta data/Viruses.fasta
```

These artificial sequences have no experimental labels and are not manuscript data. Their predictions do not validate biological performance. To analyze your own proteins, supply your FASTA at `data/Viruses.fasta` instead.

For inference with the released model, complete the model download above, generate features in step 1, and continue to step 3. Training in step 2 is optional and requires the external training datasets. Feature extraction, training, and prediction require a suitable CUDA GPU; embedding export can also run on CPU.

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
  -c train/base_learning/last.ckpt
```

### 3) Predict/test with a checkpoint

```bash
python scripts/test.py \
  -p models/vital \
  -c final_learning.pth \
  -i data/Viruses.esmc.pkl \
  -o data \
  -d 0
```

This writes:

- prediction CSV (`<dataset>_<checkpoint>.csv`)
- histogram image (`<dataset>_<checkpoint>.png`)

With the example filenames, the outputs are `data/Viruses.esmc_final_learning.csv` and `data/Viruses.esmc_final_learning.png`. When the input pickle contains `id` fields, the prediction CSV preserves `id` as the first column, including when `--num` is used to evaluate a prefix subset. See [known issues and workarounds](docs/KNOWN_ISSUES.md) for remaining notes on embedding exports and evaluation configurations.

### 4) Export embeddings from a checkpoint

```bash
python scripts/get_embed.py \
  -p models/vital \
  -c models/vital/final_learning.pth \
  -i data/Viruses.esmc.pkl \
  -d 0
```

If `-o` is omitted, output is written to the experiment path with an auto-generated file name. Embedding export uses the selected CUDA device when available and otherwise runs on CPU.

The example writes `models/vital/final_learning_Viruses.esmc.csv`. Preserve the input row order and identifiers alongside this matrix; embedding CSVs do not contain sequence IDs.

## Notebook Guide

| Notebook | Kernel | Purpose | Main generated outputs |
| --- | --- | --- | --- |
| `dataset.ipynb` | `esm3_workflows` | Inspect serialized datasets and generate ESMC features from FASTA | `data/Viruses.esmc.pkl` |
| `train.ipynb` | `esm3_workflows` | Review and launch base-learning and active-learning runs | Lightning logs and checkpoints at configured paths |
| `interpretation.ipynb` | `esm3_workflows` | Compute per-residue attention and embedding-gradient saliency for known viroporins | Maps and M2 demonstration figure in `outputs/interpretation/` |
| `grouping.ipynb` | `scanpy_analysis` | Combine MMseqs2 graph components, embedding distances, and HDBSCAN; refine Poxviridae labels | Alignment tables, grouping CSV/XLSX files, revised annotations |
| `Transmembrane_compare.ipynb` | `scanpy_analysis` | Compare known and predicted viroporin TM fragments with curated ion-channel families | FASTA, MMseqs2, CSV, H5AD, and figure files |
| `tree.ipynb` | `scanpy_analysis` | Build a host-aware hierarchical tree from ESM embeddings | `data/tree/tree.nwk` |
| `MERL.ipynb` | `scanpy_analysis` | Reproduce and validate the 295-candidate multimodal evidence-ranked list from Table S4 calcium traces, Table S5 viability measurements, and Table S6 annotations | Batch/candidate assay scores, reproduced Table S6 CSV/XLSX, analysis configuration, and validation results in `outputs/merl/` |

Run notebooks from the repository root or the `notebooks/` directory. Each notebook begins with its inputs, workflow, environment, and output behavior. Cells that launch training, model inference, MMseqs2, or exports can overwrite existing artifacts. For `MERL.ipynb`, set `CA_PATH`, `VIABILITY_PATH`, and `REFERENCE_PATH` to the corresponding supplementary Excel files before running. The interpretation workflow supports the legacy attention API in ESM 3.1–3.3 and explicitly disables Flash Attention so it can retain per-head weights.

The example training configurations fit all labeled samples and reuse some samples for validation; their validation metrics are training diagnostics rather than held-out performance estimates. For independent evaluation, prepare disjoint training/evaluation data and separate active-learning lists. Also note that configuration dictionaries displayed in `train.ipynb` are not written to disk: edit the experiment's `config.json` before launching its training cell. Review [known issues and workarounds](docs/KNOWN_ISSUES.md) for remaining evaluation and external-asset notes.

## License

ViTAL is released under the [MIT License](LICENSE). See `LICENSE` for the full license text and copyright notice.
