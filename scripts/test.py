import argparse
import json
import os
import sys

sys.path.append("../src")
import matplotlib.pyplot as plt
import numpy as np
import pytorch_lightning as L
import torch
from torch.utils.data import DataLoader

import testUtils
import trainUtils
import VirusDataset

"""Run evaluation/prediction using a trained checkpoint.

Usage:
    python scripts/test.py -p train/base_learning -i data/test.pkl -c last.ckpt -o outputs/

The script loads model and config from an experiment directory, runs the
checkpoint on the provided input pickle, and writes prediction outputs
and a histogram to the output directory.
"""

import argparse
import json
import os

import matplotlib.pyplot as plt
import numpy as np
import pytorch_lightning as L
import torch
from torch.utils.data import DataLoader

import testUtils
import trainUtils
import VirusDataset


def parseArgs() -> argparse.Namespace:
    """Parse CLI args for test script.

    Returns namespace with: path, devices, checkpoint, output, tracks, num, input, bayes
    """

    parser = argparse.ArgumentParser(
        prog="test.py",
        description="Run model prediction for a checkpoint and input dataset.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "-p",
        "--path",
        type=str,
        required=True,
        help="Experiment directory containing config.json and checkpoint.",
    )
    parser.add_argument(
        "-d",
        "--devices",
        type=int,
        nargs="+",
        default=[0],
        help="GPU device ids to use for prediction.",
    )
    parser.add_argument(
        "-c",
        "--checkpoint",
        type=str,
        default="last.ckpt",
        help="Checkpoint filename inside the experiment directory.",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=str,
        default=None,
        help="Directory to save outputs (CSV and histogram). If omitted, uses the experiment directory.",
    )
    parser.add_argument(
        "-t",
        "--tracks",
        type=str,
        nargs="+",
        default=["seq_t"],
        help="Which prediction tracks to evaluate (space separated).",
    )
    parser.add_argument(
        "-n",
        "--num",
        type=int,
        default=None,
        help="Limit number of samples to evaluate.",
    )
    parser.add_argument(
        "-i",
        "--input",
        type=str,
        required=True,
        help="Path to input pickle dataset to evaluate.",
    )
    parser.add_argument(
        "-b",
        "--bayes",
        type=int,
        default=-1,
        help="Bayesian prediction mode: -1 (off) or positive int.",
    )
    args = parser.parse_args()
    return args


def run() -> None:
    """Load model, run predictions and save results.

    The function preserves the original behavior but adds clearer comments
    to outline each logical step for maintainers and users.
    """

    args = parseArgs()
    assert os.path.isdir(args.path)

    # Decide output directory: default to experiment path when not provided.
    if args.output == None:
        args.output = args.path
    if not os.path.exists(args.output):
        os.makedirs(args.output)

    # Load experiment config and build model according to that config.
    with open(os.path.join(args.path, "config.json"), "r") as f:
        configs = json.load(f)
    print("load model")
    pretrain_model = trainUtils.loadPretrainModel(configs)

    # Build the model and load checkpoint weights from the experiment dir.
    model = trainUtils.buildModel(
        configs,
        pretrain_model,
        os.path.join(args.path, args.checkpoint),
    )

    # Optional Bayesian predictive mode (model-specific behavior).
    if args.bayes != -1:
        model.bayes_predict = args.bayes

    # Derive output filenames from checkpoint and input names.
    checkpoint_basename = os.path.basename(args.checkpoint)
    checkpoint_basename = checkpoint_basename[: checkpoint_basename.rfind(".")]
    dataset_basename = os.path.basename(args.input)
    dataset_basename = dataset_basename[: dataset_basename.rfind(".")]

    # Load input dataset (pickle created by feature extraction) and wrap it.
    print("load dataset")
    testdata = trainUtils.loadPickle(args.input)
    test_set = VirusDataset.ESM3MultiTrackDatasetTEST(
        testdata, tracks=args.tracks, trunc=args.num
    )
    dl = DataLoader(test_set, batch_size=1, shuffle=False)

    # Use PyTorch Lightning to run the forward pass over the dataset.
    trainer = L.Trainer(accelerator="gpu", devices=args.devices)
    res = trainer.predict(model, dl)

    # Reconstruct results into a dataframe and predictions array for saving.
    L.seed_everything(configs["train"]["seed"])
    df, pre = testUtils.resultDataframe(res, configs)

    # If the input contains IDs, attach them and set as index for output CSV.
    if "id" in testdata[0]:
        ids = [d["id"] for d in testdata]
        df["id"] = ids
        df = df.set_index("id")

    # Save a histogram of predictions and the CSV of per-sample outputs.
    plt.hist(pre)
    plt.savefig(
        os.path.join(args.output, "%s_%s.png" % (dataset_basename, checkpoint_basename))
    )

    df.to_csv(
        os.path.join(
            args.output, "%s_%s.csv" % (dataset_basename, checkpoint_basename)
        ),
        index=False,
    )


if __name__ == "__main__":
    run()
