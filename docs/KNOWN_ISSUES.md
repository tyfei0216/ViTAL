# Known issues and workarounds

The findings below were identified in GitHub release `1.0` and remain unresolved. Subsequent path-portability and structure-track normalization fixes do not resolve these separate implementation issues. This list records review findings, not a full end-to-end validation of every workflow.

## Prediction exports

In [`scripts/test.py`](../scripts/test.py), sequence IDs are moved to the dataframe index and then excluded by `to_csv(index=False)`. Prediction rows retain input order for the documented single-GPU command, but the saved CSV has no identifier column. Preserve the exact input pickle and its ordered IDs alongside the CSV. Do not align predictions to a separately reordered sequence table by position.

The `--num` option truncates predictions without truncating the IDs assigned afterward. With ID-bearing inputs, this can raise a length-mismatch error. For a subset prediction, prepare a separate input pickle containing only that subset and omit `--num`.

Embedding exports also omit identifiers. Preserve the row-aligned input IDs with every exported embedding matrix.

## Evaluation configurations

Both example configurations in [`train/`](../train/) set `dataset.all_for_train` to `true`. In [`src/VirusDataset.py`](../src/VirusDataset.py), validation samples are selected from data that are also retained for training. The active-learning configuration additionally points `train_list` and `val_list` to the same round-specific files. Their validation metrics do not estimate performance on independent held-out samples.

All-data fitting can be appropriate for producing a final model after independent evaluation. For a separate evaluation run, use disjoint training/evaluation sets, set `all_for_train` to `false`, and supply independent active-learning lists. A random split alone does not establish independence between homologous proteins; use the split definition appropriate to the intended biological claim.

## Training initialization and epoch bookkeeping

[`scripts/train.py`](../scripts/train.py) constructs the model before `buildTrainer()` calls `seed_everything()`. The configured training seed therefore does not control initialization of the classifier and adapters. In addition, `loadBalancedDatasetesm3args()` does not forward `dataset.seed` to the data module, which uses its default seed of `1509`. Fixed configuration seeds alone do not establish reproducible training with the present entry point.

In [`src/models.py`](../src/models.py), the epoch-end method is named `on_training_epoch_end`, while [Lightning calls `on_train_epoch_end`](https://lightning.ai/docs/pytorch/stable/common/lightning_module.html). The intended epoch aggregation and clearing of accumulated training outputs are skipped. The same method contains `self.self.log_dict`, so correcting only its name would introduce an error when that line executes. These are implementation issues without a configuration-only fix. They do not require retraining to use the released weights for inference.

## Tree construction and Newick export

[`notebooks/tree.ipynb`](../notebooks/tree.ipynb) passes a square distance matrix to `scipy.cluster.hierarchy.linkage`. [SciPy treats two-dimensional input as observation vectors](https://docs.scipy.org/doc/scipy/reference/generated/scipy.cluster.hierarchy.linkage.html), rather than as precomputed pairwise distances. The resulting clustering therefore differs from average-linkage clustering of the intended cosine-plus-host-penalty distances.

The Newick helper also writes each parent height directly as the edge length instead of subtracting the child's height. This distorts path lengths. Tree generation requires an implementation correction before the output can represent the stated distances and hierarchy. The current README does not claim that either issue has been repaired.

The tree is derived from learned embeddings with a host-mismatch penalty; it should be described as a clustering tree rather than evidence of evolutionary ancestry.

## Notebook execution

- Configuration dictionaries shown in [`train.ipynb`](../notebooks/train.ipynb) are not saved by those cells. Its launch commands read the experiment's on-disk `config.json`; edit that file to change a run.
- Optional embedding generation in `tree.ipynb` needs the `esm3_workflows` environment. Use `scanpy_analysis` for its later clustering cells, or generate embeddings separately first.
- Inputs and outputs now use the repository-local directories described in [DATA_LAYOUT.md](DATA_LAYOUT.md). Supply the required external assets there or update the corresponding configuration. A successful import does not establish that inputs are available.

The saved Scanpy import error in `grouping.ipynb` was removed as output cleanup. This does not indicate that the notebook was rerun successfully.

## Dependencies and checkpoint formats

The requirements specify minimum versions and are not an exact record of the original environments. Record resolved versions for reproducibility; compatibility with all newer releases is unverified. `requirements-esm.txt` now explicitly includes `matplotlib`, which prediction imports directly.

The public `final_learning.pth` was inspected as a raw state dictionary, without a Lightning `hyper_parameters` wrapper. Keep its `.pth` extension so the existing loader takes the raw-state-dictionary branch. For inference, use the base-learning architecture configuration described in the README; the active-learning configuration otherwise loads `train/base_learning/last.ckpt` for initialization first.

For other, full Lightning `.ckpt` files, [`torch.load` defaults to `weights_only=True` from PyTorch 2.6](https://docs.pytorch.org/docs/2.6/notes/serialization.html#torch-load-with-weights-only-true). Checkpoints containing the custom `IonclfConfig` object may require an explicit compatible loading policy. This risk has not been verified against the original experiment checkpoints; do not assume it also applies to the inspected raw `.pth` state dictionary.

## Remaining reproducibility assets

The final model is publicly downloadable. Manuscript supplementary workbooks, model-ready training datasets, grouping intermediates, and original tree metadata still require separate access or regeneration. A public source-table download URL and complete regeneration instructions for every derived artifact are not currently provided. The final model alone does not make every manuscript analysis reproducible.
